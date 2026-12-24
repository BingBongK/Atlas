"""Build the frozen archive inference packet, without labels."""
import csv
import re
from retest_atoms import DATA, inputs, load


def packet():
    rows, drafts, eligible, checks = inputs()
    rows = rows[:304]
    assert [r['i'] for r in rows]==list(range(304))
    with (DATA/'study/baseline.txt').open(encoding='utf-8-sig',newline='') as f:
        q = {v['key']:v['final'] for v in csv.DictReader(f) if v['final']}
    reviewed = set(load('grades.json'))
    links = {k:eligible[k] for k in q if k in reviewed}
    selected = {i for ids in links.values() for i in ids}
    sources = {str(r['i']):[r['title'],r['body']] for r in rows if r['i'] in selected}
    texts = {'a'+str(r['i']):r['title']+' '+re.split(r'(?<=[.!?])\s+|。',r['body'])[0] for r in rows}
    texts.update({'q'+k:v for k,v in q.items()})
    translate = ['a'+str(r['i']) for r in rows if r['lang']!='en']
    translate += ['q'+k for k,v in q.items() if re.match(r'[\u3400-\u9fff]',v)]
    atoms = load('atoms.json')['atoms']
    assert len(texts)==481 and sum(map(len,links.values()))==152
    return dict(texts=texts,translate=translate,links=links,
                atoms={k:atoms[k] for k in links},sources=sources)
