"""Offline paired scoring of the 304-article comparison, no model calls."""
from collections import Counter
from pathlib import Path
import csv
import json
from archive_inputs import packet
from retest_atoms import inputs, load, OUT
from score_atoms import grade

REPORT = OUT.parent
MODES = ['baseline','repeat','news','translated','english','fusion']


def fuse(left,right):
    if left.keys()!=right.keys():
        raise ValueError('Mismatched queries')
    ranks = {}
    for k in left:
        score = Counter()
        for ranking in (left[k],right[k]):
            for rank,i in enumerate(ranking[:10],1):
                score[i]+=1/(60+rank)
        ranks[k] = sorted(score,key=lambda i:(-score[i],i))[:10]
    return ranks


def outcome(valid,keep):
    return ('TP' if valid else 'FP') if keep else ('FN' if valid else 'TN')


def save(name,rows):
    with (REPORT/name).open('w',encoding='utf8',newline='') as f:
        w = csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def stats(rows,mode,stage):
    counts = Counter(row[mode+stage] for row in rows)
    tp,fp,fn,tn = (counts[k] for k in ('TP','FP','FN','TN'))
    assert tp+fp+fn+tn==len(rows)
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,
                precision=round(100*tp/(tp+fp),1) if tp+fp else None,
                recall=round(100*tp/(tp+fn),1) if tp+fn else None,
                accuracy=round(100*(tp+tn)/len(rows),1))


def main():
    rows,drafts,eligible,_ = inputs()
    data = packet()
    prior = json.loads((OUT/'Atlas-scores.json').read_bytes())['variants']
    ref = load('grades.json')
    frozen = load('judged.json')
    new = load('arch-NewsVerdicts.json')
    facts = load('arch-NewsFacts.json')
    assert facts.keys()==data['sources'].keys()
    print('Source propositions',sum(map(len,facts.values())))
    base = load('study/result.txt')['ranking']['sentence-transformers/LaBSE']
    results = load('arch-TranslatedLabse.json'),load('arch-EnglishRanks.json')
    texts = load('arch-Translations.json')
    assert texts.keys()==data['texts'].keys()
    assert all(texts[k]==v for k,v in data['texts'].items() if k not in data['translate'])
    print('Translated inputs',len(data['translate']),'truncation',*[len(m['truncated']) for m in results])
    ranks = dict(baseline=base,repeat=base,news=base,translated=results[0]['ranks'],
                 english=results[1]['ranks'],fusion=fuse(base,results[1]['ranks']))
    retrieval = []
    for m,rank in ranks.items():
        assert set(rank)=={k[1:] for k in data['texts'] if k.startswith('q')} and len(rank)==177
        assert all(len(v)==len(set(v))==10 and set(v)<=set(range(304)) for v in rank.values())
        hits = sum(bool(set(v[:3]).intersection(eligible[k])) for k,v in rank.items())
        print(m,hits,'/177')
        for k,v in rank.items():
            retrieval.append(dict(method=m,query=k,found=bool(set(v[:3]).intersection(eligible[k])),
                                  top3=' '.join(map(str,v[:3]))))
    save('304-retrieval.csv',retrieval)
    pairs = []
    for k,ids in data['links'].items():
        p = prior[k]['E']
        if p['ids']:
            assert drafts[k]==p['text']
        for i in ids:
            key = f'{k}/{i}'
            valid = grade(drafts[k],[i],ref[k],prior[k]['A']['text'])=='supported'
            guard = p['state'] in ('retained','corrected') and i in p['ids']
            row = dict(claim=k,source=i,lang=rows[i]['lang'],peer=i!=int(k.split('-')[0]),
                       supported=valid,prior_pass=guard)
            for m in MODES:
                found = i in ranks[m][k][:3]
                codes = new[{'repeat':'control','news':'news'}[m]][key] if m in ('repeat','news') else frozen[key]
                assert len(codes)==len(data['atoms'][k]) and set(codes)<=set('ENC')
                passed = guard and set(codes)=={'E'}
                row[m+'_retrieval'] = outcome(valid,found)
                row[m+'_verification'] = outcome(valid,passed)
                row[m] = outcome(valid,found and passed)
                row[m+'_codes'] = codes
            pairs.append(row)
    assert len(pairs)==152 and len({r['claim'] for r in pairs})==88
    save('304-pairs.csv',pairs)
    totals = []
    for subset,part in [('all',pairs),('non-anchor',[r for r in pairs if r['peer']])]+[
        (l,[r for r in pairs if r['lang']==l]) for l in ['en','ms','ta','zh']]:
        for stage in ('','_retrieval','_verification'):
            for m in MODES:
                delta = Counter((r['baseline'+stage],r[m+stage]) for r in part)
                record = dict(subset=subset,stage=stage.strip('_') or 'combined',method=m,
                              **stats(part,m,stage),recovered=delta['FN','TP'],lost=delta['TP','FN'],
                              blocked=delta['FP','TN'],introduced=delta['TN','FP'])
                totals.append(record)
                if (subset=='all' and (not stage or m not in ('repeat','news') and stage=='_retrieval'
                                      or m in MODES[:3] and stage=='_verification')) or (subset=='non-anchor' and not stage):
                    print(subset,stage,m,*list(record.values())[3:])
    save('304-metrics.csv',totals)


if __name__=='__main__':
    main()
