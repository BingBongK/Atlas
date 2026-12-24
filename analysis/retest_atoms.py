"""Frozen Malaysia experiment. No grades are used during inference."""
import ast
import csv
import json
import sys
from pathlib import Path
from atlas_nli import audit, classify
from atlas_structured import numeric_guard

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'datasets/private'
OUT = ROOT/'reports/private'


def load(name):
    return json.loads((DATA/name).read_text(encoding='utf8'))


def inputs():
    rows = load('atlas304.json')+load('unseen.json')
    lookup = {a['i']:a for a in rows}
    with (DATA/'study/baseline.txt').open(encoding='utf-8-sig',newline='') as f:
        records = list(csv.DictReader(f))
    records += load('study/blind.txt')['records']
    drafts, eligible, checks = {}, {}, {}
    for r in records:
        k = r['key']
        ids = ast.literal_eval(r['final_ids'])
        eligible[k] = ids
        drafts[k] = (numeric_guard(r['final'],[lookup[i] for i in ids])['text']
                     if ids else r['original'])
        checks[k] = list(dict.fromkeys(ids+ast.literal_eval(r.get('original_ids','[]'))+
                                      [int(k.split('-')[0])]))
    # Include the new event peers for a separate cross-source diagnostic.
    for g in load('study/models.txt')['groups']:
        for i in g:
            checks[str(i)+'-0'] = [i]+[j for j in g if j!=i]
    # Cover otherwise uncited articles using the best available frozen retrieval rank.
    # Retrieval probes have no power to promote new citations or previously held drafts.
    ranks = load('study/result.txt')['ranking']
    for i in sorted(lookup.keys()-{j for v in checks.values() for j in v}):
        _,key = min((v.index(i),k) for m in ranks.values() for k,v in m.items() if i in v)
        checks[key].append(i)
    if len(rows)!=328 or len(drafts)!=220 or {i for v in checks.values() for i in v}!=lookup.keys():
        raise ValueError("Wrong snapshot")
    return rows,drafts,eligible,checks


def run():
    rows,drafts,eligible,checks = inputs()
    split = load('atoms.json')
    if drafts!=split['drafts']:
        raise ValueError("Stale split")
    atoms = split['atoms']
    print(len(drafts),sum(map(len,atoms.values())),sum(map(len,checks.values())),flush=True)
    edges = audit(rows,drafts,checks,atoms,lambda pairs:classify(pairs,ROOT/'models/nli'))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'nli.json').write_text(json.dumps(dict(drafts=drafts,atoms=atoms,edges=edges)),encoding='utf8')


if __name__=='__main__':
    run()
