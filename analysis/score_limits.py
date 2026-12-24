"""Paired offline scoring with the saved Atlas 304 grades and verification outcomes."""
import csv
from collections import Counter
from score_archive import REPORT, load, inputs, outcome, stats, save
from token_limits import LIMITS


def classify(pair,ranking):
    supported = pair['supported']=='True'
    found = int(pair['source']) in ranking[:3]
    passed = pair['prior_pass']=='True' and set(pair['baseline_codes'])=={'E'}
    return outcome(supported,found),outcome(supported,found and passed)


def transitions(pairs,before,after):
    delta=Counter((p[before],p[after]) for p in pairs)
    return dict(recovered=delta['FN','TP'],lost=delta['TP','FN'],
                blocked=delta['FP','TN'],introduced=delta['TN','FP'])


def compare(result):
    with (REPORT/'304-pairs.csv').open(encoding='utf8') as f:
        pairs=list(csv.DictReader(f))
    assert len(pairs)==152 and sum(r['supported']=='True' for r in pairs)==126
    _,_,eligible,_=inputs()
    archived={'original':load('study/result.txt')['ranking']['sentence-transformers/LaBSE'],
              'english':load('arch-TranslatedLabse.json')['ranks']}
    keys={'a'+str(i) for i in range(304)}|{'q'+q for q in archived['original']}
    assert set(result['runs'])==set(archived) and len(keys)==481
    metrics,bylang,queries=[],[],[]
    label_cols=['claim','source','lang','peer','supported','prior_pass','baseline_codes','baseline','translated']
    for lang,run in result['runs'].items():
        lengths=run['lengths']
        assert lengths.keys()==keys and all(n>0 for n in lengths.values())
        assert {int(v) for v in run['ranks']}=={v for v in LIMITS if v<=result['capacity']}
        reference=archived[lang]
        field='baseline' if lang=='original' else 'translated'
        assert sum(v>96 for v in lengths.values())=={'original':54,'english':26}[lang]
        print(lang,'longest',max(lengths,key=lengths.get),
              'replayed top 3 order differences',
              sum(run['ranks']['96'][k][:3]!=v[:3] for k,v in reference.items()))
        previous=None
        for cap,ranks in run['ranks'].items():
            assert ranks.keys()==reference.keys()
            assert all(len(v)==len(set(v))==10 and set(v)<=set(range(304)) for v in ranks.values())
            name=lang+'_'+cap
            label_cols.extend([name,name+'_rank'])
            hits=0
            for k,v in ranks.items():
                hit=bool(set(v[:3])&set(eligible[k]))
                hits+=hit
                queries.append(dict(text=lang,limit=cap,query=k,found=hit,top3=' '.join(map(str,v[:3]))))
            for p in pairs:
                k,i=p['claim'],int(p['source'])
                assert classify(p,reference[k])==(p[field+'_retrieval'],p[field])
                p[name+'_retrieval'],p[name]=classify(p,ranks[k])
                p[name+'_rank']=ranks[k].index(i)+1 if i in ranks[k] else '>10'
            retrieval=stats(pairs,name,'_retrieval')
            truncated=[k for k,v in lengths.items() if v>int(cap)]
            if previous is not None and previous[0]>=max(lengths.values()) and int(cap)>=previous[0]:
                assert ranks==previous[1], 'Identical tokenized inputs changed rank'
            previous=int(cap),ranks
            item=dict(text=lang,limit=cap,truncated=len(truncated),
                      truncated_queries=sum(k.startswith('q') for k in truncated),
                      hits=hits,changed_top3=sum(set(v[:3])!=set(reference[k][:3]) for k,v in ranks.items()),
                      **stats(pairs,name,''),**transitions(pairs,field,name),
                      **{'vs_original_'+k:v for k,v in transitions(pairs,'baseline',name).items()},
                      retrieval_fp=retrieval['fp'],retrieval_fn=retrieval['fn'])
            metrics.append(item)
            for l in ['en','ms','zh','ta','non-anchor']:
                part=[p for p in pairs if (p['peer']=='True' if l=='non-anchor' else p['lang']==l)]
                bylang.append(dict(text=lang,limit=cap,subset=l,n=len(part),**stats(part,name,''),
                                   **transitions(part,field,name)))
    return metrics,bylang,queries,[{k:p[k] for k in label_cols} for p in pairs]


def main():
    result=load('arch-Token.json')
    print('Capacity',result['capacity'],'versions',result['st'],result['torch'])
    for label,data in result['runs'].items():
        print(label,'longest input',max(data['lengths'].values()))
    tables=compare(result)
    for name,rows in zip(['metrics','languages','retrieval','pairs'],tables):
        save('token-'+name+'.csv',rows)
    for item in tables[0]:
        print(*list(item.values())[:17])


if __name__=='__main__':
    main()
