from nlitest import run, r, np, csv, re
from extract import arts, verbs
out=[]
for a in arts:
 text=re.split('The post |©',a['body'])[0]
 parts=[x.strip() for x in re.split(r'(?<=[.!?])\s+|(?<=。)',text) if x.strip()]
 for j,s in enumerate(parts):
  if re.search(verbs,s,re.I):
   out.append((a['i'],j+1,s))
print('unprompted candidates',len(out),flush=True)
v=run('e5',['query: '+s for i,j,s in out]);sim=v@v.T
pairs=[]
for k,(i,j,s) in enumerate(out):
 seen={r[i]['name']}
 for m in np.argsort(-sim[k]):
  ii,jj,ss=out[m]
  if r[ii]['name'] in seen or {i,ii} in ({101,140},{98,196}):continue
  seen.add(r[ii]['name'])
  pairs.append([i,j,s,ii,jj,ss,sim[k,m]])
  if len(seen)>=4:break
probs=run('nli',[(a[5],a[2]) for a in pairs])
print('pairs',len(pairs),'entailments',sum(probs.argmax(1)==0))
with open('reports/private/Pahang-statement-matches.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['Source','Sentence','Candidate publisher','Candidate sentence','Similarity','Model support','Neutral','Contradiction','Source link','Candidate link'])
 for k in np.argsort(-probs[:,0]):
  i,j,s,ii,jj,ss,score=pairs[k]
  if probs[k,0]>.45: print(i,j,ii,jj,round(float(probs[k,0]),2),s[:52],ss[:52])
  w.writerow([r[i]['name'],j,r[ii]['name'],jj,round(float(score),3),*probs[k].round(3),r[i]['url'],r[ii]['url']])
