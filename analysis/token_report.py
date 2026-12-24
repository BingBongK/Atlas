"""Generate a private local report, with a paired citation change inspector."""
from html import escape as h
import csv
from score_archive import REPORT, OUT, load


def read(name):
    with (REPORT/('token-'+name+'.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def report():
    metrics=read('metrics')
    pairs=read('pairs')
    languages=read('languages')
    articles=load('set.json')
    drafts=load('atoms.json')['drafts']
    names={'original':'Original','english':'English-first'}
    page=['''<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Atlas · LaBSE input length</title>
    <style>
    body{margin:3rem auto;padding:0 5%;max-width:1050px;color:#183247;font:16px/1.55 system-ui}
    small,b,a{color:#126953}h1{letter-spacing:-.04em;line-height:1.15}h2{margin-top:2rem}
    section{overflow:auto}table{border-collapse:collapse;text-align:right;width:100%;font-variant-numeric:tabular-nums}
    th,td{padding:.5em .65em;border-bottom:1px solid #dae4e9;white-space:nowrap}
    th:first-child,td:first-child{text-align:left}tr.ref{background:#eef4f7}
    .FP,.FN{color:#aa440c;font-weight:600}.TP,.TN{color:#056459}
    details{padding:.7em 0;border-bottom:1px solid #d9e2ea}summary{cursor:pointer}
    select{padding:.35rem;margin-right:.8rem;font-size:1rem}
    </style><small>ATLAS / MALAYSIA · PAIRED RETRIEVAL TEST</small>
    <h1>Does reading more tokens recover valid citations?</h1>
    <p>304 articles · 177 queries · 152 graded citation links across 88 drafts.
    Each run keeps three search results and uses the same saved verification decisions.
    We compare the original headlines and opening sentences with the archived English-first versions.
    The evidence and grades stay fixed. One Malay input remained untranslated.</p>
    <h2>Search and verification</h2><section><table><tr><th>Text</th><th>Limit</th>
    <th>Cut short</th><th>Hits / 177</th><th>FP</th><th>FN</th><th>Precision</th><th>Recall</th><th>Accuracy</th></tr>''']
    for r in metrics:
        ref='ref' if r['limit']=='96' else ''
        page.append(f'<tr class="{ref}"><td>{names[r["text"]]}</td>'+
                    ''.join('<td>'+r[k]+('</td>' if k not in ['precision','recall','accuracy'] else '%</td>')
                            for k in ['limit','truncated','hits','fp','fn','precision','recall','accuracy'])+'</tr>')
    page.append('''</table></section><p>The shaded rows are the 96-token controls. Cut short counts articles and queries
    exceeding the cap, out of 481 inputs. Hits count queries with at least one archived citation in the first three,
    regardless of support. A false positive (FP) is an unsupported link accepted. A false negative (FN) is a supported link missed or held.
    The original AI review classified 126 links as supported and 26 as insufficiently supported.
    These grades assess the supplied excerpts. Independent truth and ungraded links are outside this test.</p>
    <h2>Errors by source language</h2><section><table><tr><th>FP / FN</th><th>English · 48</th><th>Malay · 58</th>
    <th>Chinese · 40</th><th>Tamil · 6</th></tr>''')
    for r in metrics:
        page.append('<tr><td>'+names[r['text']]+' · '+r['limit']+'</td>'+''.join(
            '<td>'+s['fp']+' / '+s['fn']+'</td>' for s in languages if s['text']==r['text'] and
            s['limit']==r['limit'] and s['subset']!='non-anchor')+'</tr>')
    page.append('''</table></section><h2>Inspect citation decisions</h2>
    <p>Rank above 10 means the source fell outside the saved shortlist. The change filter compares each
    higher limit with the 96-token result for the same text.</p>
    <select aria-label="Comparison" id="filter"><option value="decision">Decision changed</option>
    <option value="rank">Rank changed</option><option value="all">All graded citations</option></select>
    <span id="total"></span>''')
    for p in pairs:
        def changed(suffix):
            return any(p[m['text']+'_'+m['limit']+suffix]!=p[m['text']+'_96'+suffix] for m in metrics)
        flags='all'+(' rank' if changed('_rank') else '')+(' decision' if changed('') else '')
        i=int(p['source'])
        a=articles[i]
        page.append(f'<details data-show="{flags}"><summary>{p["claim"]} / {i} · {h(a["name"])} · {p["lang"]} · '
                    +('Supported' if p['supported']=='True' else 'Evidence gap')+'</summary><p>'+h(drafts[p['claim']])+
                    f'</p><p><a href="{h(a["url"])}">{h(a["title"])}</a></p><section><table><tr><th>Rank · outcome</th>')
        caps=[r['limit'] for r in metrics if r['text']=='original']
        page.extend('<th>'+v+'</th>' for v in caps)
        page.append('</tr>')
        for lang,name in names.items():
            page.append('<tr><td>'+name+'</td>')
            for cap in caps:
                k=lang+'_'+cap
                page.append(f'<td class="{p[k]}">{h(p[k+"_rank"])} · {p[k]}</td>')
            page.append('</tr>')
        page.append('</table></section></details>')
    page.append('''<script>
    const f=document.querySelector('#filter');
    function refresh(){
      let n=0;
      for(const e of document.querySelectorAll('details')){
        e.hidden=!e.dataset.show.includes(f.value);
        if(!e.hidden)n++;
      }
      document.querySelector('#total').textContent=n+' links';
    }
    f.addEventListener('change',refresh);refresh();
    </script></html>''')
    (OUT/'Atlas-token-limits.html').write_text(''.join(page),encoding='utf8')


if __name__=='__main__':
    report()
