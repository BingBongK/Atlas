import csv, json
from pathlib import Path
import numpy as np

base=Path(__file__).resolve().parents[2]/'datasets/private/bench'
rows=list(csv.DictReader(open(base/'articles.csv',encoding='utf-8-sig')))
lang=np.array([a['lang'] for a in rows])
def group(mode,same=.42,cross=.30):
    x=np.load(base/(mode+'.npy'))
    for l in set(lang):
        x[lang==l]-=x[lang==l].mean(0)
    x/=np.linalg.norm(x,axis=1,keepdims=True)
    similarity=x@x.T
    margin=similarity-np.where(lang[:,None]==lang[None,:],same,cross)
    np.fill_diagonal(margin,-np.inf)
    mask=np.zeros_like(margin,dtype=bool)
    mask[np.arange(len(x))[:,None],np.argsort(-margin,axis=1)[:,:5]]=True
    adj=(mask|mask.T)&(margin>=0)
    todo=set(range(len(x)));labels=np.zeros(len(x),int)
    n=0
    while todo:
        n+=1
        stack=[min(todo)];todo.remove(stack[0])
        while stack:
            i=stack.pop();labels[i]=n
            near=set(np.where(adj[i])[0].tolist())&todo
            todo-=near;stack.extend(near)
    return labels,similarity,adj
if __name__=='__main__':
    target={12,98,101,140,192,196,204,253,256}
    for mode in ['title','lead']:
        for same,cross in [(.42,.30),(.4,.28),(.44,.32),(.46,.34),(.38,.26)]:
            labels,s,adj=group(mode,same,cross)
            groups=[set(np.where(labels==i)[0].tolist()) for i in sorted(set(labels[list(target)]))]
            print(mode,same,cross,max(labels),[(len(g&target),len(g)) for g in groups])
            if same==.42:
                for i,a in enumerate(rows):
                    a[mode+'_group']=labels[i]
                    a['case_reference']=int(i in target)
                if mode=='lead':
                    for i in sorted(target):
                        print(i,[(int(j),round(float(s[i,j]),3)) for j in np.where(adj[i])[0] if i<j])
    with open(base/'groups.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
