"""Replay the December 24 frozen trial from local evidence. No model calls."""
import csv
import json
from html import escape as esc
from pathlib import Path

from atlas_compare import review_variants

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'reports'


def read(name):
    return json.loads((ROOT / 'datasets/private' / name).read_text(encoding='utf-8-sig'))


def main():
    rows = read('fresh2.json')
    trial = read('trial2.json')
    gaps = read('trial2-grades.json')
    variants = review_variants(rows, trial['records'], trial['relations'], {})
    assert len(rows) == len(variants) == 18 and len(gaps) == 5
    labels = {'E': 'Supported', 'N': 'Insufficient', 'C': 'Contradiction'}
    scores, cards = [], []
    for row in rows:
        i = str(row['i'])
        k = i + '-0'
        v = variants[k]['E']
        draft = trial['drafts'][k]
        codes = trial['verdicts'][k + '/' + i]
        atoms = trial['atoms'][k]
        assert v['text'] == draft and v['ids'] == [int(i)]
        assert len(codes) == len(atoms) > 0
        prior = v['state'] in ('retained', 'corrected')
        atomic = set(codes) == {'E'}
        keep = prior and atomic
        valid = i not in gaps
        scores.append(dict(id=i, language=row['lang'], publisher=row['name'],
                           supported=valid, previous=prior, atomic=atomic,
                           combined=keep, codes=codes, url=row['url']))
        result = ('Kept' if keep else 'Held') + (' · supported' if valid else ' · evidence gap')
        items = ''.join(f'<li><b>{labels[c]}</b> · {esc(a)}</li>' for a,c in zip(atoms,codes))
        warning = esc(' '.join(v['warnings']))
        cards.append(f"""<details><summary>{i} · {esc(row['name'])} · {row['lang']}
            <span class="{'ok' if keep == valid else 'error'}">{result}</span></summary>
            <p><a href="{esc(row['url'])}">{esc(row['title'])}</a></p>
            <blockquote>{esc(row['body'])}</blockquote><b>Draft</b><p>{esc(draft)}</p>
            <p><b>Reference review</b> · {esc(gaps.get(i, 'Supported by the headline and lead.'))}</p>
            <p>Earlier checks · {esc(v['state'])} {warning}</p>
            <b>Gemini decisions on the individual claims</b><ol>{items}</ol></details>""")
    metrics = []
    for key in ('previous', 'atomic', 'combined'):
        tp = sum(s[key] and s['supported'] for s in scores)
        fp = sum(s[key] and not s['supported'] for s in scores)
        fn = sum(not s[key] and s['supported'] for s in scores)
        tn = len(rows)-tp-fp-fn
        print(key, 'TP FP FN TN', tp, fp, fn, tn)
        metrics.append(f'<tr><td>{key.title()}</td><td>{tp}/{tp+fp} ({tp/(tp+fp):.1%})</td>'
                       f'<td>{tp}/{tp+fn} ({tp/(tp+fn):.1%})</td><td>{tp+tn}/{len(rows)}</td></tr>')
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Atlas | Malaysia verification audit</title>
    <style>body{{max-width:850px;margin:auto;padding:4%;font:16px/1.55 system-ui;color:#18364b}}
    table{{width:100%;text-align:left}}td,th,details{{padding:10px;border-bottom:1px solid #cedddd}}
    summary{{cursor:pointer;font-weight:600}}span{{display:inline-block;margin-left:1em}}
    .ok,a,b{{color:#00685d}}.error{{color:#a43a10}}blockquote{{margin:1em;padding-left:1em;border-left:3px solid #aedbd2}}</style>
    <small>ATLAS / MALAYSIA · 24 DEC 2026</small><h1>Which drafts can we trust?</h1>
    <p>18 new RSS articles from six Malaysian publishers, including international coverage.
    First three eligible items per feed after exclusions. Two feeds had none.
    English 5 · Malay 7 · Chinese 3 · Tamil 3.</p>
    <p>Free Colab Gemini 3.5 Flash Lite generated one English draft per article and checked 42 individual claims.
    A separate AI review graded whole drafts against headlines and excerpts before inspecting verdicts.
    This measures source support only. No independent human review or cross-source fact check.</p>
    <table><tr><th>Checks</th><th>Supported among kept</th><th>Valid drafts kept</th><th>Correct decisions</th></tr>
    {''.join(metrics)}</table>
    <p>Combined requires both previous checks and all individual claims to pass. Review counts as held.
    The extra check caught one weak draft and held three more valid drafts.
    If both borderline cases (334 and 342) count as supported, combined precision rises to 11/13 (84.6%).</p>
    <h2>Evidence and decisions</h2><p>Expand any entry to compare the source, draft and individual decisions.
    Orange marks disagreements with the reference review.</p>{''.join(cards)}</html>"""
    (REPORT / 'private').mkdir(parents=True, exist_ok=True)
    (REPORT / 'private/Atlas-fresh.html').write_text(page, encoding='utf-8')
    with (REPORT / 'fresh-decisions.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=scores[0])
        writer.writeheader()
        writer.writerows(scores)


if __name__ == '__main__':
    main()
