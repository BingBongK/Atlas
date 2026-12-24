import numpy as np, onnxruntime as ort, tokenizers, json, time, os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
data=root/'datasets/private'
rows=json.loads((data/'set.json').read_text(encoding='utf8'))
tok=tokenizers.Tokenizer.from_file(str(root/'models/e5/tokenizer.json'))
tok.enable_padding(pad_token='<pad>',pad_id=tok.token_to_id('<pad>'))
opts=ort.SessionOptions();opts.intra_op_num_threads=4
s=ort.InferenceSession(str(root/'models/e5/model_quantized.onnx'),opts,providers=['CPUExecutionProvider'])
print([a.name for a in s.get_inputs()],flush=True)
for mode in ('lead','title'):
 st=time.time();vectors=[]
 tok.enable_truncation(max_length=192)
 texts=['query: '+r['title']+('\n'+r['body'][:600] if mode=='lead' else '') for r in rows]
 for i in range(0,len(rows),8):
  b=tok.encode_batch(texts[i:i+8])
  x={'input_ids':np.array([t.ids for t in b],dtype=np.int64),'attention_mask':np.array([t.attention_mask for t in b],dtype=np.int64),'token_type_ids':np.array([t.type_ids for t in b],dtype=np.int64)}
  out=s.run(None,{t.name:x[t.name] for t in s.get_inputs()})[0]
  m=x['attention_mask'][:,:,None]
  v=(out*m).sum(1)/m.sum(1)
  vectors.extend(v/np.linalg.norm(v,axis=1,keepdims=True))
 np.save(data/'bench'/(mode+'.npy'),vectors)
 print(mode,time.time()-st,flush=True)
