"""Compare the same parent drafts under fixed source eligibility and archived grades."""
from collections import Counter
import csv
from html import escape
import json
from atlas_nli import supported
from retest_atoms import inputs, load, OUT, ROOT
from score_snapshot import ORIGINAL


def grade(text, ids, ref, original):
    if not ids:
        return 'held'
    if text == ref.get('correction') and set(ids)<=set(ref['allowed']):
        return 'supported'
    if text != original:
        raise ValueError('Unreviewed wording change')
    return 'unsupported' if set(ref['unsupported']).intersection(ids) else 'supported'


def compare(passage=False, judge=None):
    rows,drafts,eligible,checks = inputs()
    result = json.loads((OUT/('nli-passages.json' if passage else 'nli.json')).read_text(encoding='utf8'))
    if drafts!=result['drafts'] or result['atoms']!=load('atoms.json')['atoms']:
        raise ValueError('Input mismatch')
    saved = json.loads((OUT/'Atlas-scores.json').read_text(encoding='utf8'))
    refs = {**load('grades.json'),**load('fresh_grades.json')}
    all_rows = {}
    for k,text in drafts.items():
        cohort = saved if k in saved['variants'] else saved['fresh']
        old = cohort['variants'][k]
        prior = old['E']
        if prior['ids'] and prior['text']!=text:
            raise ValueError('Different wording in combined variant')
        edges = {int(i):v for i,v in result['edges'][k].items()}
        atoms = result['atoms'][k]
        if set(edges)!=set(checks[k]) or any(len(v)!=len(atoms)+1 for v in edges.values()):
            raise ValueError('Incomplete evidence')
        ids = eligible[k]
        decisions = edges
        if judge is not None:
            decisions = {}
            for i in edges:
                codes = judge[f'{k}/{i}']
                if len(codes)!=len(atoms) or not set(codes)<=set("ENC"):
                    raise ValueError("Invalid verdicts")
                labels = dict(E='entailment',N='neutral',C='contradiction')
                decisions[i] = [edges[i][0]]+[dict(label=labels[x]) for x in codes]
        retained = {mode:supported(decisions,ids,mode) for mode in ('whole','atomic','both')}
        retained['stacked'] = supported(decisions,prior['ids']) if prior['state']!='review' else []
        outcomes = {}
        if k in refs:
            outcomes['previous'] = cohort['scores']['E'][k]
            for mode,kept in retained.items():
                flagged = prior['state']=='review' if mode=='stacked' else old['D']['state']=='review'
                outcomes[mode] = 'flagged' if flagged else grade(text,kept,refs[k],old['A']['text'])
        all_rows[k] = dict(text=text,ids=ids,edges=edges,atoms=atoms,retained=retained,
                           scores=outcomes,note=refs.get(k,{}).get('issue',''))
    return all_rows


def report():
    items = compare()
    short = compare(True)
    judge = load('judged.json') if (ROOT/'datasets/private/judged.json').exists() else None
    alt_items = compare(judge=judge) if judge else {}
    for k,v in items.items():
        if v['scores']:
            v['scores']['sentence'] = short[k]['scores']['atomic']
            v['scores']['sentence stacked'] = short[k]['scores']['stacked']
            if judge:
                v['scores']['Gemini'] = alt_items[k]['scores']['atomic']
                v['scores']['Gemini stacked'] = alt_items[k]['scores']['stacked']
    articles = {a['i']:a for a in load('set.json')+load('unseen.json')}
    modes = ['previous','whole','atomic','both','stacked','sentence','sentence stacked']
    if judge:
        modes += ['Gemini','Gemini stacked']
    archive = list(load('grades.json'))
    later = list(load('fresh_grades.json'))
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Atlas | Atomic claim audit</title>
    <style>body{margin:3em auto;padding:0 5%;max-width:940px;background:#f5f5ee;color:#123235;font:16px/1.5 system-ui}
    h1,h2{font-family:Georgia,serif}h1{border-top:6px solid #146053;padding-top:.5em}
    table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid #bdcdc5;text-align:left;padding:8px}
    tr:last-child{background:#ddede3}details{background:white;padding:14px;margin:8px 0;border-radius:6px}
    summary{cursor:pointer}small,a{color:#13665c}section{overflow:auto}b{color:#8a401e}input{padding:9px;width:85%}
    </style><main><h1>Atlas · Atomic claim audit</h1>
    <p>Malaysia · 304 archive articles and 24 later articles · 220 saved drafts across both samples.
    Gemini split the drafts into individual assertions. A local multilingual mDeBERTa model checked each against its source title and lead.
    Grades measure support for the complete draft in every surviving citation. They cannot establish independent truth.</p>
    <p><strong>Previous</strong> uses the last combined review. <strong>Whole</strong> requires NLI support for the draft.
    <strong>Atomic</strong> requires support for every separate assertion from the same citation.
    <strong>Both</strong> requires both tests. These three replace the relationship check and preserve the original numeric flags.
    <strong>Stacked</strong> adds the atomic test to the previous combined review without relaxing its filters.</p>
    <p><strong>Sentence</strong> repeats the atomic test using the closest original sentence or headline per assertion selected by multilingual E5 Small.
    <strong>Sentence stacked</strong> runs that check on the previous combined review. These are exploratory follow-ups after the full-lead test.</p>
    <p>Precision excludes held and flagged claims. The supported count shows how much usable information remains.
    The 24 later items were already examined in the previous experiment. The 12 development items overlap the 100.</p>''']
    if judge:
        parts.append('<p><strong>Gemini</strong> and <strong>Gemini stacked</strong> repeat the full-lead atomic checks with Gemini as the NLI judge. This exploratory comparison uses the same model family for extraction and verification. The grades are frozen from the prior review.</p>')
    for name,keys in [('Archive',archive),('Later sample',later),('Development',ORIGINAL),('Additional random sample',archive[20:])]:
        parts.append(f'<h2>{name} · {len(keys)}</h2><section><table><tr><th>Check</th><th>Supported</th><th>Unsupported</th><th>Held</th><th>Flagged</th><th>Precision</th></tr>')
        for mode in modes:
            c=Counter(items[k]['scores'][mode] for k in keys)
            n=c['supported']+c['unsupported']
            rate = f"{c['supported']/n:.1%}" if n else '—'
            print(name,mode,rate, *[c[v] for v in ['supported','unsupported','held','flagged']])
            parts.append(f'<tr><td>{mode.title()}</td>'+''.join(f'<td>{c[v]}</td>' for v in ['supported','unsupported','held','flagged'])+f'<td>{rate}</td></tr>')
        parts.append('</table></section>')
    parts.append("""<h2>Inspect the evidence</h2><p>Each row shows the previous result and the added atomic checks. Open a draft to see source links and model decisions.
    Numbers beside labels are model scores for the winning class. Diagnostic sources cannot qualify as citations.
    Neutral means insufficient model support. A contradiction prediction needs review.</p>
    <input type="search" placeholder="Filter by publisher, ID or topic" aria-label="Search" oninput="document.querySelectorAll('details').forEach(d=>d.hidden=!d.textContent.toLowerCase().includes(this.value.toLowerCase()))">""")
    with (ROOT/'reports/atomic-decisions.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['sample','claim_id','atom_count',*modes])
        for k in archive+later:
            v=items[k]
            w.writerow(['archive' if k in archive else 'later',k,len(v['atoms']),*v['scores'].values()])
    for k,v in sorted(items.items(),key=lambda kv: not kv[1]['scores']):
        s=v['scores']
        state = 'Previous '+s['previous']+' · mDeBERTa '+s['stacked'] if s else 'ungraded'
        if s and judge:
            state += ' · Gemini '+s['Gemini stacked']
        parts.append(f'<details><summary><small>{escape(k)} · {state}</small> {escape(v["text"])}</summary>')
        parts.append('<p>'+escape(v['note'])+'</p><p>'+' · '.join(m+' '+a for m,a in s.items())+'</p>')
        for i,decisions in v['edges'].items():
            a=articles[i]
            if not a['url'].startswith(('https://','http://')):
                raise ValueError('Unexpected link')
            tag = 'eligible' if i in v['ids'] else 'diagnostic'
            if judge and i in alt_items[k]['retained']['stacked']:
                tag += ' · Gemini stacked citation'
            parts.append(f'<p><a href="{escape(a["url"])}">{escape(a["name"])} · {i}</a> ({tag}) · {escape(a["title"])}</p>')
            parts.append('<p>'+escape(a['body'][:600])+'</p>')
            for j,r in enumerate(decisions):
                statement = 'Whole draft' if j==0 else escape(v['atoms'][j-1])
                label = r['label']
                parts.append(f'<div><b>{label} {r["scores"][label]:.0%}</b> · {statement}</div>')
                if j and judge:
                    code = judge[f'{k}/{i}'][j-1]
                    parts.append('<small>Gemini · '+dict(E='entailment',C='contradiction',N='neutral')[code]+'</small>')
                alt = short[k]['edges'][i][j]
                if alt['passage'] not in a['title'] and alt['passage'] not in a['body'][:600]:
                    raise ValueError('Stale source passage')
                parts.append(f'<blockquote>Sentence · {alt["label"]} · {escape(alt["passage"])}</blockquote>')
        parts.append('</details>')
    (OUT/'Atlas-atomic.html').write_text('\n'.join(parts+['</main></html>']),encoding='utf8')


if __name__=='__main__':
    report()
