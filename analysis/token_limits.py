"""Paired LaBSE token budget experiment, CPU only. No model generation."""
import time

LIMITS = (96,128,192,256,512)


def run_limits(original, translated):
    import numpy as np
    import torch
    import sentence_transformers as st
    name='sentence-transformers/LaBSE'
    model=st.SentenceTransformer(name,device='cpu',trust_remote_code=False)
    maximum=model[0].auto_model.config.max_position_embeddings
    keys=list(original)
    assert set(keys)==set(translated) and len(keys)==481
    article=[keys.index('a'+str(i)) for i in range(304)]
    queries=[i for i,k in enumerate(keys) if k.startswith('q')]
    unique=list(dict.fromkeys([*original.values(),*translated.values()]))
    lengths=dict(zip(unique,model.tokenizer(unique,truncation=False,verbose=False,return_length=True)['length']))
    print('LaBSE capacity',maximum,'longest input',max(lengths.values()),'unique',len(unique),flush=True)
    result=dict(capacity=maximum,torch=str(torch.__version__),st=st.__version__,
                revision=getattr(model[0].auto_model.config,'_commit_hash',None),runs={})
    cache={}
    for label,texts in [('original',original),('english',translated)]:
        out=result['runs'][label]=dict(lengths={k:int(lengths[v]) for k,v in texts.items()},ranks={})
        for limit in LIMITS:
            if limit>maximum:
                continue
            start=time.monotonic()
            model.max_seq_length=limit
            # Cache only identical strings with identical effective token budgets.
            ids=[(texts[k],min(limit,lengths[texts[k]])) for k in keys]
            todo=list(dict.fromkeys(k for k in ids if k not in cache))
            if todo:
                emb=model.encode([v for v,n in todo],normalize_embeddings=True,
                                 batch_size=12,show_progress_bar=False)
                cache.update(zip(todo,emb))
            vectors=np.stack([cache[k] for k in ids])
            assert np.isfinite(vectors).all()
            scores=vectors[queries] @ vectors[article].T
            out['ranks'][str(limit)]={keys[j][1:]:np.argsort(-s,kind='stable')[:10].tolist()
                                      for j,s in zip(queries,scores)}
            print(label,limit,'truncated',sum(n>limit for n in out['lengths'].values()),
                  'encoded',len(todo),'seconds',round(time.monotonic()-start,1),flush=True)
    return result
