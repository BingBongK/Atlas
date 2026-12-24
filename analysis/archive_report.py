"""Build a private side-by-side evidence report from local scores."""
import csv
from html import escape as h
from score_archive import REPORT, OUT, MODES, load

NAMES = ['Original LaBSE','Verifier repeat','NewsSense-style','English + LaBSE',
         'English + MiniLM','Fused rankings']


def read(name):
    with (REPORT / ('304-'+name+'.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def report():
    pairs,metrics = read('pairs'),read('metrics')
    source = load('atlas304.json')
    urls = load('set.json')
    assert all(a['title']==b['title'] for a,b in zip(source,urls,strict=True))
    claims = load('atoms.json')
    facts = load('arch-NewsFacts.json')
    texts = load('arch-Translations.json')
    grades = load('grades.json')
    page = ['''<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Atlas · Malaysia 304</title><style>
    body{font:16px/1.55 system-ui;color:#132f44;max-width:1060px;margin:4% auto;padding:0 4%}
    table{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums}
    th,td{padding:.47em;border-bottom:1px solid #d1e0df}th:first-child,td:first-child{text-align:left}
    section{overflow:auto}a,b,small{color:#006256}table tr:nth-child(2){background:#e6f6f3}
    summary{cursor:pointer}details{padding:.7rem 0;border-bottom:1px solid #d1e0df}
    .FP,.FN{color:#aa3807;font-weight:bold}select{padding:6px;margin:5px}li{margin-bottom:.4em}
    </style><small>ATLAS / MALAYSIA · ORIGINAL 304 ARTICLES</small>
    <h1>Which sources support each draft?</h1>
    <p>177 queries searched 304 articles. The paired evaluation covers 152 reviewed links between
    88 drafts and 139 articles. Of those links, 126 support the full wording and 26 have evidence gaps
    under the original AI grades. Sources without grades do not count as negatives.</p>
    <p>FP means an unsupported citation passed. FN means a supported citation was missed or held.
    Precision is the supported share among accepted links. Recall is the share of all supported links recovered.
    A valid link can be lost even when the draft survives with a different citation.</p>''']
    for subset,stage,label in [('all','combined','Search and verification'),('non-anchor','combined','69 links outside the event anchor'),
                               ('all','verification','Verification with all graded sources supplied'),
                               ('all','retrieval','Top three retrieval against graded support')]:
        page.append(f'<h2>{label}</h2><section><table><tr><th>Method</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th><th>Precision</th><th>Recall</th><th>Accuracy</th></tr>')
        for s in metrics:
            if s['subset']==subset and s['stage']==stage:
                page.append('<tr><td>'+NAMES[MODES.index(s['method'])]+'</td>'+''.join(
                    '<td>'+s[k]+('%' if k in ['precision','recall','accuracy'] else '')+'</td>'
                    for k in ['tp','fp','fn','tn','precision','recall','accuracy'])+'</tr>')
        page.append('</table></section>')
    page.append('''<p><b>Reading the results.</b> Translating before LaBSE recovered ten valid links, lost three
    and introduced one unsupported link. The net gain in valid links came from Chinese sources.
    NewsSense-style matching recovered six valid links but introduced five unsupported links while blocking one.
    The ranking budget is experimental and ungraded results were excluded.</p>
    <p>All methods reuse the archived relationship and numerical checks. NewsSense-style alignment adds
    source propositions to Gemini's comparison with the original lead. The repeat uses the same new batch
    order without those propositions. Embedding options only change which sources land in the first three.
    Translations use headlines and first sentences. One Malay input (182) came back unchanged. Some
    source propositions remained in their original language. Input lengths exceeded the 96-token cap
    on 54 original LaBSE inputs, 26 translated LaBSE inputs and 32 MiniLM inputs out of 481.
    Ranks are fused at equal weight. These results assess
    excerpt support, not publisher independence or truth. The prior grades have no independent human validation.</p>
    <h2>Evidence by citation</h2><p>E = supported · N = insufficient · C = contradiction.
    Codes follow the target statements in order. Highlighted outcomes disagree with the saved grade.</p>
    <label>Language <select id="language"><option value="">All</option><option>en</option><option>ms</option><option>zh</option><option>ta</option></select></label>
    <label>Show <select id="show"><option value="">All pairs</option><option value="changed">Changed decisions</option>
    <option value="peer">Outside anchor</option><option value="weak">Unsupported citations</option></select></label>
    <span id="count"></span>''')
    for row in pairs:
        k,i = row['claim'],row['source']
        a = source[int(i)]
        changed = len(set(row[m] for m in MODES))>1
        flags = ' '.join(f for f,c in [('changed',changed),('peer',row['peer']=='True'),('weak',row['supported']=='False')] if c)
        page.append(f'<details data-lang="{row["lang"]}" data-flags="{flags}"><summary>{k} / {i} · {h(a["name"])} · {row["lang"]} · '+
                    ' '.join(f'<span class="{row[m]}">{row[m]}</span>' for m in MODES)+
                    f'</summary><p><b>Checked wording</b> · {h(claims["drafts"][k])}</p><ol>')
        page.extend('<li>'+h(v)+'</li>' for v in claims['atoms'][k])
        page.append(f'</ol><p><a href="{h(urls[int(i)]["url"])}">{h(a["title"])}</a></p><p>{h(a["body"])}</p>'
                    f'<p><b>English retrieval input</b> · {h(texts["a"+i])}</p>'
                    f'<p><b>Reference support</b> · {row["supported"]} · Earlier checks passed · {row["prior_pass"]}</p>')
        if row['supported']=='False':
            page.append('<p>'+h(grades[k]['issue'])+'</p>')
        page.append('<section><table><tr><th>Method</th><th>In top 3</th><th>Codes</th><th>Decision</th></tr>')
        for m,name in zip(MODES,NAMES):
            page.append(f'<tr><td>{name}</td><td>{row[m+"_retrieval"] in ("TP","FP")}</td><td>{row[m+"_codes"]}</td><td class="{row[m]}">{row[m]}</td></tr>')
        page.append('</table></section><p>Source propositions generated for comparison</p><ul>')
        page.extend('<li>'+h(v)+'</li>' for v in facts[i])
        page.append('</ul></details>')
    page.append('''<script>
    function filterPairs(){
      const lang=document.querySelector('#language').value,flag=document.querySelector('#show').value;
      let n=0;for(const el of document.querySelectorAll('details')){
        el.hidden=!!((lang&&el.dataset.lang!==lang)||!el.dataset.flags.includes(flag));
        if(!el.hidden)n++;
      }document.querySelector('#count').textContent=n+' links';
    }document.addEventListener('change',filterPairs);filterPairs()
    </script></html>''')
    (OUT/'Atlas-304.html').write_text(''.join(page),encoding='utf8')


if __name__=='__main__':
    report()
