"""Local audit trail with original excerpts and selected sentences."""
import csv
from html import escape as h
from score_evidence import MODES, REPORT, read


def render():
    data = read('evidence-trial.json')
    indexed = read('indexed-trial.json')
    t = read('trial2.json')
    sources = {str(r['i']):r for r in read('fresh2.json')}
    with (REPORT/'evidence-decisions.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    page = ['''<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Atlas · Evidence comparison</title>
    <style>body{margin:3% auto;padding:0 4%;max-width:970px;color:#123049;font:16px/1.55 system-ui}
    table{width:100%;text-align:left}th,td,details{padding:8px;border-bottom:1px solid #c0d4d9}
    summary{cursor:pointer;font-weight:600}a,b{color:#00695d}small{color:#4d6270}
    .FP,.FN{color:#ac350b}section{overflow:auto}li{margin-bottom:9px}</style>
    <small>ATLAS / MALAYSIA · 24 DEC 2026 SAMPLE</small>
    <h1>How evidence changes verification</h1>
    <p>18 frozen drafts · 42 individual statements · 4 languages · Free Colab CPU and Gemini 3.5 Flash Lite.
    The baseline uses the saved verdicts. Repeat reruns the same verifier.
    Relations adds annotations with exact copied spans (only 3 articles received any).
    Multi and dense select sentences separately using BGE-M3.
    Indexed is an exploratory follow-up using numbered source passages for annotations.
    All methods keep the headline and the earlier relationship and numeric checks.</p>
    <section><table><tr><th>Method</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th>
    <th>Precision</th><th>Recall</th><th>Accuracy</th></tr>''']
    for m in MODES:
        tp,fp,fn,tn = [sum(r[m]==c for r in rows) for c in ['TP','FP','FN','TN']]
        page.append(f'<tr><td>{m.title()}</td><td>{tp}</td><td>{fp}</td><td>{fn}</td><td>{tn}</td>'
                    f'<td>{tp/(tp+fp):.1%}</td><td>{tp/(tp+fn):.1%}</td><td>{(tp+tn)/len(rows):.1%}</td></tr>')
    page.append('''</table></section><p>TP means a supported draft passed. FP means an unsupported draft passed.
    FN means a supported draft was held. TN means an unsupported draft was held.
    The original AI grades measure support in the excerpts. Cases 334 and 342 are borderline.
    This is a small development set with no independent human adjudication.</p>
    <h2>Inspect each decision</h2><p>E means supported, N means insufficient evidence and C means contradiction.
    Codes follow the order of the individual statements. The earlier numeric check holds 341 regardless of codes.</p>''')
    for r in rows:
        i = r['id']
        k = i+'-0/'+i
        a = sources[i]
        page.append(f'<details><summary>{i} · {a["lang"]} · {h(a["name"])} · ' +
                    ' / '.join(f'<span class="{r[m]}">{m} {r[m]}</span>' for m in MODES) +
                    f'</summary><p><a href="{h(a["url"])}">{h(a["title"])}</a></p>'
                    f'<p>{h(t["drafts"][i+"-0"])}</p><ol>')
        page.extend(f'<li>{h(s)}</li>' for s in t['atoms'][i+'-0'])
        page.append('</ol>'+' · '.join(m+' '+r[m+'_codes'] for m in MODES))
        page.append('<p><b>Original lead</b> · Multi selected '+r['multi_sentences']+' · Dense selected '+r['dense_sentences']+'</p><ol>')
        page.extend(f'<li>{h(s)}</li>' for s in data['scores'][k]['parts'])
        page.append('</ol><b>Extracted relationships and exact spans</b><ul>')
        page.extend('<li>'+h(' · '.join(filter(None,v[:-1])))+'<br><small>'+h(v[-1])+'</small></li>' for v in data['frames'][k])
        page.append('</ul><b>Follow-up relationships using numbered passages</b><ul>')
        page.extend('<li>'+h(' · '.join(filter(None,v[:-1])))+'<br><small>'+h(v[-1])+'</small></li>' for v in indexed['frames'][k])
        page.append('</ul></details>')
    (REPORT/'private/Atlas-evidence-trials.html').write_text(''.join(page)+'</html>',encoding='utf-8')


if __name__=='__main__':
    render()
