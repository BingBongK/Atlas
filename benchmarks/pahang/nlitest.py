import json,re,csv
from pathlib import Path
import numpy as np, onnxruntime as ort, tokenizers
idx=[int(a['i']) for a in csv.DictReader(open('datasets/private/bench/groups.csv',encoding='utf-8-sig')) if a['lead_group']=='13']
r=json.loads(Path('datasets/private/set.json').read_text(encoding='utf8'))
sources=[r[i] for i in idx]
claims=['Fuziah said PH could bring down the BN state government by supporting PN.','Fuziah said PH prioritised political stability.','Wan Rosdy challenged PH to go ahead if it dared.','Lee said Pahang PH had never discussed switching support to PN.','Pahang PAS rejected cooperation with PH.','UMNO asked Fuziah to read the coalition agreement again.','PH won eight seats in the Pahang assembly.','PH has already withdrawn support from the Pahang government.','The Pahang state government has fallen.']
opts=ort.SessionOptions();opts.intra_op_num_threads=4
def run(model,seqs):
 t=tokenizers.Tokenizer.from_file('models/'+model+'/tokenizer.json')
 t.enable_truncation(max_length=360)
 t.enable_padding(pad_id=t.token_to_id('[PAD]') or t.token_to_id('<pad>') or 0)
 s=ort.InferenceSession('models/'+model+'/model_quantized.onnx',opts,providers=['CPUExecutionProvider'])
 vectors=[]
 for i in range(0,len(seqs),4):
  b=t.encode_batch(seqs[i:i+4])
  x={k:np.array([getattr(a,v) for a in b],dtype=np.int64) for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
  out=s.run(None,{p.name:x[p.name] for p in s.get_inputs()})[0]
  if model=='e5':
   m=x['attention_mask'][:,:,None];out=(out*m).sum(1)/m.sum(1)
   out/=np.linalg.norm(out,axis=1,keepdims=True)
  else:
   out=np.exp(out-out.max(1,keepdims=True));out/=out.sum(1,keepdims=True)
  vectors.extend(out)
 return np.array(vectors)

if __name__ == "__main__":
    passages=[]
    for a in sources:
     body=re.split('The post |Artikel ini',a['body'])[0]
     sentences=[s.strip() for s in re.split(r'(?<=[.!?])\s+|(?<=。)',body) if len(s.strip())>=10]
     for j in range(len(sentences)):
      passages.append((a['i'],j,' '.join(sentences[j:j+2])))
    print(len(passages),'passages',flush=True)
    v=run('e5',['query: '+q for q in claims+[p[2] for p in passages]])
    sim=v[:len(claims)]@v[len(claims):].T
    pairs=[]
    for ci,c in enumerate(claims):
     for i in idx:
      j=max((j for j,p in enumerate(passages) if p[0]==i),key=lambda j:sim[ci,j])
      pairs.append((ci,i,passages[j][1],passages[j][2],c))
    np.save('datasets/private/nli-pairs.npy',np.array(pairs))
    pred=run('nli',[(p,c) for ci,i,j,p,c in pairs])
    np.save('datasets/private/pred.npy',pred)
    print(idx)
    print(pred[:,0].reshape(len(claims),-1).round(2))
    with open('reports/private/Pahang-model-audit.csv','w',encoding='utf-8-sig',newline='') as f:
     w=csv.writer(f);w.writerow(['Hypothesis','Source ID','Publisher','Language','Start sentence (0-based)','Supports','Neutral','Contradicts','Source link'])
     for (ci,i,j,p,c),scores in zip(pairs,pred):
      w.writerow([c,i,r[i]['name'],r[i]['lang'],j,*scores.round(4),r[i]['url']])
