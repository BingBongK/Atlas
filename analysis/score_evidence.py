"""Score exported Colab experiments locally, keeping grades separate from inputs."""
import csv
from collections import Counter
from math import isfinite
from score_fresh import read, REPORT
from evidence_trials import select
from atomic_judge import examples_for

MODES = ['baseline','repeat','relations','multi','dense','indexed']


def outcome(valid, keep):
    return ('TP' if valid else 'FP') if keep else ('FN' if valid else 'TN')


def main():
    t = read('trial2.json')
    e = read('evidence-trial.json')
    indexed = read('indexed-trial.json')
    e['indexed'] = indexed['relations']
    e['baseline'] = t['verdicts']
    inputs = examples_for(read('fresh2.json'), t['atoms'],
                          {k:[int(k.split('-')[0])] for k in t['atoms']})
    with (REPORT/'fresh-decisions.csv').open(encoding='utf-8') as f:
        grades = list(csv.DictReader(f))
    assert len(grades) == len(inputs) == 18
    assert sum(len(a) for _,_,a in inputs.values()) == 42
    for mode in MODES:
        assert inputs.keys() == e[mode].keys()
    selected = {mode:select(inputs,e['scores'],mode) for mode in ('multi','dense')}
    results = []
    for g in grades:
        i = g['id']
        k = f'{i}-0/{i}'
        title, body, atoms = inputs[k]
        scores = e['scores'][k]
        assert g['codes'] == e['baseline'][k]
        assert all(r[-1] and (r[-1] in title or r[-1] in body) for r in e['frames'][k])
        assert ''.join(body.split()) == ''.join(''.join(scores['parts']).split())
        row = dict(id=i,language=g['language'],frames=len(e['frames'][k]),
                   indexed_frames=len(indexed['frames'][k]),
                   parts=len(scores['parts']))
        assert all(r[-1] in [title]+scores['parts'] for r in indexed['frames'][k])
        for m in selected:
            assert len(scores[m]) == len(atoms)
            assert all(len(s)==row['parts'] and all(map(isfinite,s)) for s in scores[m])
            ids = sorted({s.index(max(s))+1 for s in scores[m]})
            row[m+'_sentences'] = ' '.join(map(str,ids))
        for m in MODES:
            codes = e[m][k]
            assert len(codes)==len(atoms) and set(codes)<=set('ENC')
            keep = g['previous']=='True' and set(codes)=={'E'}
            if m=='baseline':
                assert keep == (g['combined']=='True')
            row[m] = outcome(g['supported']=='True',keep)
            row[m+'_codes'] = codes
        results.append(row)
        print(i,g['language'],row['frames'],row['parts'],row['multi_sentences'],row['dense_sentences'],*[row[m] for m in MODES])
    print('Frames',sum(r['frames'] for r in results))
    for m in MODES:
        print(m,Counter(r[m] for r in results))
    with (REPORT/'evidence-decisions.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)


if __name__=='__main__':
    main()
