"""Second experiment. Select one verbatim sentence per assertion by E5 similarity."""
import json
import re
from atlas_nli import classify
from retest_atoms import ROOT, OUT, load, inputs


def passages(row):
    parts = [row['title'], *re.split(r'(?<=[.!?])\s+|(?<=。)',row['body'])]
    return list(dict.fromkeys(s.strip() for s in parts if s.strip()))


def encode(texts, folder):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(folder/'tokenizer.json'))
    tok.enable_truncation(max_length=192)
    tok.enable_padding(pad_id=tok.token_to_id('<pad>'),pad_token='<pad>')
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    session = ort.InferenceSession(str(folder/'model_quantized.onnx'), opts,
                                   providers=['CPUExecutionProvider'])
    vectors = {}
    ordered = sorted(texts,key=len)
    for j in range(0,len(ordered),8):
        batch = ordered[j:j+8]
        packed = tok.encode_batch(['query: '+t for t in batch])
        x = {k:np.array([getattr(a,f) for a in packed],dtype=np.int64)
             for k,f in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
        emb = session.run(None,{p.name:x[p.name] for p in session.get_inputs()})[0]
        mask = x['attention_mask'][:,:,None]
        mean = (emb*mask).sum(1)/mask.sum(1)
        vectors.update(zip(batch,mean/np.linalg.norm(mean,axis=1,keepdims=True)))
    return vectors


def audit_passages(rows,drafts,atoms,sources,embed,predict):
    spans = {a['i']:passages(a) for a in rows}
    texts = list(dict.fromkeys([*drafts.values(),*(q for v in atoms.values() for q in v),
                                *(p for v in spans.values() for p in v)]))
    vectors = embed(texts)
    requests = {}
    links = {}
    for k,draft in drafts.items():
        links[k] = {}
        for i in sources[k]:
            links[k][i] = []
            for q in [draft,*atoms[k]]:
                p = max(spans[i],key=lambda s: vectors[s] @ vectors[q])
                index = requests.setdefault((p,q),len(requests))
                links[k][i].append((index,p))
    scores = predict(list(requests))
    return {k:{i:[dict(scores[n],passage=p) for n,p in pairs] for i,pairs in v.items()}
            for k,v in links.items()}


if __name__=='__main__':
    rows,drafts,eligible,checks = inputs()
    split = load('atoms.json')
    if drafts!=split['drafts']:
        raise ValueError('Stale split')
    edges = audit_passages(rows,drafts,split['atoms'],checks,
                           lambda t:encode(t,ROOT/'models/e5'),
                           lambda pairs:classify(pairs,ROOT/'models/nli'))
    (OUT/'nli-passages.json').write_text(json.dumps(dict(split,edges=edges)),encoding='utf8')
