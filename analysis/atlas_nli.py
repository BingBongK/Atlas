"""Offline, per-source multilingual verification using a local ONNX checkpoint."""
import json
from pathlib import Path
from atlas_atoms import split_claims


def classify(pairs, folder, batch=4):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    folder = Path(folder)
    cfg = json.loads((folder/'config.json').read_text(encoding='utf8'))
    labels = [cfg['id2label'][str(i)].lower() for i in range(3)]
    if set(labels) != {'entailment','neutral','contradiction'}:
        raise ValueError("Unexpected classifier labels")
    tok = Tokenizer.from_file(str(folder/'tokenizer.json'))
    tok.no_padding()
    tok.no_truncation()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    model = ort.InferenceSession(str(folder/'model_quantized.onnx'), options,
                                 providers=['CPUExecutionProvider'])
    inputs = {p.name for p in model.get_inputs()}
    encoded = tok.encode_batch(list(pairs))
    limit = cfg['max_position_embeddings']
    ordered = sorted(range(len(pairs)), key=lambda i:len(encoded[i].ids))
    result = [None]*len(pairs)
    for start in range(0,len(ordered),batch):
        indices = ordered[start:start+batch]
        size = max(len(encoded[i].ids) for i in indices)
        if size > limit:
            raise ValueError("Input exceeds checkpoint limit. Split the evidence before scoring.")
        tensors = {}
        for name,field,pad in [('input_ids','ids',cfg['pad_token_id']),
                               ('attention_mask','attention_mask',0),('token_type_ids','type_ids',0)]:
            if name in inputs:
                seqs = [getattr(encoded[i],field) for i in indices]
                tensors[name] = np.array([v+[pad]*(size-len(v)) for v in seqs],dtype=np.int64)
        logits = model.run(None,tensors)[0]
        if not np.isfinite(logits).all():
            raise ValueError("Nonfinite classifier result")
        probs = np.exp(logits-logits.max(axis=1,keepdims=True))
        probs /= probs.sum(axis=1,keepdims=True)
        for i,p in zip(indices,probs,strict=True):
            result[i] = dict(label=labels[int(p.argmax())],scores=dict(zip(labels,map(float,p))))
        if start%100 == 0:
            print(start,len(pairs),flush=True)
    return result


def audit(rows, drafts, sources, atoms, predict):
    """Keep raw title and lead together so evidence may span multiple sentences."""
    lookup = {a['i']:a for a in rows}
    if len(lookup)!=len(rows) or drafts.keys()!=atoms.keys() or drafts.keys()!=sources.keys():
        raise ValueError("Inconsistent inputs")
    requests = {}
    links = {}
    for k,text in drafts.items():
        if not text.strip() or not isinstance(atoms[k],list) or not atoms[k]:
            raise ValueError("Missing statement")
        links[k] = {}
        for i in sources[k]:
            if i in links[k] or type(i) is not int or i not in lookup:
                raise ValueError("Invalid source")
            a = lookup[i]
            premise = a['title']+'\n'+a['body']
            links[k][i] = [requests.setdefault((premise,q),len(requests)) for q in [text,*atoms[k]]]
    answers = predict(list(requests)) if requests else []
    if len(answers)!=len(requests):
        raise ValueError("Incomplete NLI output")
    return {k:{i:[answers[n] for n in indices] for i,indices in v.items()} for k,v in links.items()}


def supported(edges, allowed, mode='atomic'):
    """Never combine incomplete citations into one full-draft endorsement."""
    if mode not in ('whole','atomic','both'):
        raise ValueError(mode)
    out = []
    for i in allowed:
        checks = edges.get(i,[])
        if len(checks)<2:
            continue
        chosen = checks[:1] if mode=='whole' else checks[1:] if mode=='atomic' else checks
        if all(c['label']=='entailment' for c in chosen):
            out.append(i)
    return out


def verify_drafts(rows, drafts, sources, generate, folder, cache=None):
    atoms = split_claims(drafts,generate,cache)
    edges = audit(rows,drafts,sources,atoms,lambda pairs:classify(pairs,folder))
    return {k:dict(text=text,atoms=atoms[k],checks=edges[k],
                   ids=supported(edges[k],sources[k])) for k,text in drafts.items()}
