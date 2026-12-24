"""Generate the private, offline Atlas review page from a scored snapshot."""
import ast
import csv
import json
import sys
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from score_snapshot import MODES, ORIGINAL, export

HEAD = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atlas · Malaysia evidence review</title>
<style>
*{box-sizing:border-box}body{background:#f7f6f0;color:#18332f;margin:0;font:16px/1.55 system-ui,sans-serif}
main{max-width:1030px;margin:auto;padding:32px 24px 90px}
header{border-top:6px solid #103e37;padding:22px 0 12px;border-bottom:1px solid #adbfba}
small,.eyebrow{font:600 12px/1.5 system-ui,sans-serif;letter-spacing:1.15px;text-transform:uppercase;color:#53665e}
h1,h2{font-family:Georgia,serif;font-weight:500;letter-spacing:-.035em;line-height:1.12}
h1{font-size:clamp(38px,6vw,62px);margin:14px 0}h2{font-size:34px;margin:38px 0 14px}
h3{margin:26px 0 12px}p{max-width:83ch;margin:12px 0}a{color:#006258;text-underline-offset:3px}
nav{display:flex;flex-wrap:wrap;gap:10px 22px;margin:16px 0;font-size:14px}
.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap}
td,th{text-align:right;border-bottom:1px solid #ced8d2;padding:10px 12px}th{color:#48645b;font-size:13px}
td:first-child,th:first-child{text-align:left;padding-left:4px}
tbody tr:last-child{background:#e2ece5}details{background:white;border:1px solid #d4ddd7;border-radius:7px;padding:14px 18px;margin:8px 0;overflow-wrap:anywhere}
summary{cursor:pointer}summary:hover{color:#006258}summary small{display:inline-block;margin-right:10px}
.note{color:#52655f;font-size:14px}blockquote{margin:8px 0 16px;padding-left:15px;border-left:3px solid #96b2a8;font-size:15px}
.mark{color:#964300}.supported{color:#026454}
.controls{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:15px 0}input,select{font:inherit;color:inherit;padding:8px;border-radius:4px;background:white;border:1px solid #83988f;max-width:100%}
input{flex:1 1 260px}.card{padding:16px 20px;margin:16px 0;border-left:4px solid #bf712d;background:#ffefe0}
@media print{.controls,nav{display:none}details{break-inside:avoid}}
</style><main><header><div class="eyebrow">Atlas &nbsp; / &nbsp; Malaysia &nbsp; / &nbsp; December 2026</div>
<h1>How well do the sources<br>support each claim?</h1>
<p>304 archived articles in four languages. 196 original drafts. 100 reviewed claims. A separate check on 24 later articles from eight publishers.</p>
<nav><a href="#archive">Archive</a><a href="#models">Retrieval</a><a href="#fresh">New reports</a><a href="#evidence">Claim explorer</a><a href="#method">Method</a></nav></header>"""

FILTERS = """<h2 id="evidence">Claim explorer</h2>
<p>Open a claim to see the draft, source links, original-language passages and model decisions. The review label refers to the combined version. A citation can contain an exact quote and still fail to support the whole sentence.</p>
<div class="controls"><input type="search" id="query" aria-label="Search claims" placeholder="Find a claim, publisher or ID">
<select id="sample" aria-label="Sample"><option value="">All drafts</option><option value="core">First 12</option><option value="archive">Reviewed 100</option><option value="fresh">New 24</option></select>
<select id="status" aria-label="Review result"><option value="">All results</option><option>supported</option><option>unsupported</option><option>held</option><option>flagged</option><option>not sampled</option></select>
<span id="count"></span></div>"""

FOOT = """<script>
const el = id => document.getElementById(id);
function filter(){
 let n=0;
 for (const d of document.querySelectorAll('details')){
  d.hidden=!(d.textContent.toLowerCase().includes(el('query').value.toLowerCase().trim())
    && (!el('sample').value||d.dataset.sample.split(' ').includes(el('sample').value))
    && (!el('status').value||d.dataset.status===el('status').value));
  if (!d.hidden) n++;
 }
 el('count').textContent=n+' shown';
}
document.querySelector('.controls').addEventListener('input',filter); filter();
</script></main></html>"""


def table(headers, rows):
    def row(tag, cells):
        return "<tr>"+"".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in cells)+"</tr>"
    return ('<div class="scroll"><table><thead>'+row("th",headers)+"</thead><tbody>"+
            "".join(row("td",cells) for cells in rows)+"</tbody></table></div>")


def ratio(x,n):
    return f"{x}/{n} ({x/n:.1%})" if n else "—"


def compare(scores, keys):
    rows = []
    for mode,label in MODES.items():
        c = Counter(scores[mode][k] for k in keys)
        n = c["supported"]+c["unsupported"]
        if c["ungraded change"]:
            raise ValueError("Unreviewed rewrite")
        rows.append([label, ratio(c["supported"],n), c["unsupported"], c["held"], c["flagged"],
                     f"{c['supported']}/{len(keys)}"])
    return table(["Check","Supported among kept","Unsupported","Held","Flagged","Supported / all"],rows)


def link(a):
    url = a["url"]
    if urlsplit(url).scheme not in ("http","https"):
        raise ValueError("Invalid article URL")
    return (f'<a target="_blank" rel="noopener noreferrer" href="{escape(url)}">'
            f'{escape(a["name"])} · {a["lang"].upper()} · {a["i"]}</a>')


def card(r, data, grades, edges, lookup, fresh):
    k = r["key"]
    versions = data["variants"][k]
    result = versions["E"]
    state = data["scores"]["E"].get(k,"not sampled")
    sample = "fresh" if fresh else ("archive" if k in grades else "other")
    if k in ORIGINAL:
        sample += " core"
    draft = r.get("original",r["final"])
    title = result["text"] or r["final"] or draft
    tone = "supported" if state == "supported" else "mark" if k in grades else ""
    out = [f'<details data-sample="{sample}" data-status="{state}"><summary>'
           f'<small class="{tone}">{escape(k)} · {state}</small>{escape(title)}</summary>']
    if k in grades:
        out.append('<p class="note">'+" · ".join(label+" "+data["scores"][m][k] for m,label in MODES.items())+'</p>')
        out.append("<p><b>Baseline assessment</b> &nbsp;"+escape(grades[k]["issue"])+"</p>")
    if draft != r["final"] and r["final"]:
        out.append("<p><b>Initial draft</b> &nbsp;"+escape(draft)+"</p>")
    if r["final"] and result["text"] != r["final"]:
        out.append("<p><b>Baseline</b> &nbsp;"+escape(r["final"])+"</p>")
    notes = result.get("changes",[])+result.get("warnings",[])+result.get("common_origin",[])
    out.append('<p><b>Combined decision</b> &nbsp;'+escape(" · ".join([result["state"]]+notes))+"</p>")
    for i in dict.fromkeys(result["ids"] + ast.literal_eval(r["final_ids"]) +
                            ast.literal_eval(r.get("original_ids","[]"))):
        a = lookup[i]
        e = edges.get(f"{k}/{i}")
        flag = "retained" if i in result["ids"] else "excluded" if e else "removed before this test"
        out.append("<p>"+link(a)+" &nbsp; "+flag+"<br>"+escape(a["title"])+"</p>")
        if e:
            out.append('<div class="note">'+escape(" · ".join(x for x in
                (e["verdict"],e["actor"],e["verb"],e["object"],e["modality"],e["date"],
                 "Speaker "+e["speaker"] if e["speaker"] else "",e["upstream"]) if x))+"</div>")
            if e["exact"]:
                out.append("<blockquote>"+escape(e["quote"])+"</blockquote>")
    out.append("</details>")
    return "".join(out)


def build(root, output):
    results = export(root, output)
    def load(name):
        return json.loads((root/name).read_text(encoding="utf-8-sig"))
    with (root/"study/baseline.txt").open(encoding="utf-8-sig", newline="") as f:
        records = list(csv.DictReader(f))
    grades, labels = load("grades.json"), load("fresh_grades.json")
    lookup = {a["i"]:a for a in load("set.json")+load("unseen.json")}
    saved, blind, probe = (load("study/"+k+".txt") for k in ("result","blind","models"))
    fresh = results["fresh"]
    scores = results["scores"]
    parts = [HEAD,'<h2 id="archive">The 100-claim review</h2>',
             '<p><b>Recommendation for this snapshot</b> &nbsp; Use BGE-M3 to find candidate sources when time permits. Keep LaBSE for the faster daily search. Show number and relationship warnings to a reviewer before changing any text or dropping sources.</p>',
             compare(scores,grades)]
    a, e = scores["A"], scores["E"]
    gains = [k for k in grades if a[k]!="supported" and e[k]=="supported"]
    losses = [k for k in grades if a[k]=="supported" and e[k]!="supported"]
    parts.append(f"""<div class="card">The combined check recovered {len(gains)} previously unsupported claims and set aside {len(losses)} previously supported claims. The last column counts supported claims against the full sample, including withheld drafts.</div>
    <p>Retrieval only changes the reading order. The relationship check examines who said or did what and removes citations lacking a matching passage. The number check compares units, bounds and the quantity a percentage describes. A flag sends a draft to review. A hold leaves no usable citation.</p>
    <h3>Original six events · 12 development claims</h3>""")
    parts.append(compare(scores, ORIGINAL))
    parts.append('<p>These known cases informed the rules. The numeric check distinguishes a fraction of a holding from an ownership share, and checks whether a cited percentage was rounded.</p>')
    for k in ("8-0","63-1"):
        v = results["variants"][k]
        parts.append(f'<p><s>{escape(v["A"]["text"])}</s><br><b>{escape(v["D"]["text"])}</b><br>'+
                     " &nbsp; ".join(link(lookup[i]) for i in v["D"]["ids"])+"</p>")
    parts.append('<h3>Other 80 sampled drafts</h3>'+compare(scores,list(grades)[20:]))
    combined = [v["E"] for v in results["variants"].values()]
    usable = [v for v in combined if v["state"] in ("corrected","retained")]
    multi = [v for v in usable if len(v["publishers"])>1]
    parts.append(f"""<p>Across all 196 archived drafts, {len(usable)} remain after the combined checks. {len(multi)} cite multiple publishers, of which {sum(bool(v['common_origin']) for v in multi)} show possible overlap in speaker, upstream provider, wording or publisher. Separate publishers may rely on the same evidence. These are coverage counts.</p>
    <h2 id="models">Can a model find the cited articles?</h2>
    <p>Each model searched all 304 articles for each of 177 retained claims. A hit means at least one previous citation appeared in the first one, three or ten results. The last column counts individual links. A match can still contradict the claim.</p>""")
    parts.append(table(["Model","First","First 3","First 10","Cross-language in 3","Links in 10"],
         [[name.split("/")[-1],*[ratio(m["hit"+str(k)],m["n"]) for k in (1,3,10)],
           ratio(m["cross3"],m["cross_n"]),ratio(m["recovered"],m["links"])] for name,m in results["retrieval"].items()]))
    parts.append('<p class="note">Cross-language hits require an English draft to retrieve a cited non-English article. The table below breaks down individual links in the first ten by source language.</p>')
    parts.append(table(["Model","English","Malay","Chinese","Tamil"],[[name.split("/")[-1]]+
        [ratio(*m["languages"][lang]) for lang in ("en","ms","zh","ta")] for name,m in results["retrieval"].items()]))
    parts.append('<p class="note">Elapsed time for 481 inputs on the free Colab CPU, including model loading, was 143 seconds for LaBSE, 486 for BGE-M3 and 458 for E5 Large. Cache state and hardware affect timing. The combined arm used LaBSE throughout.</p>')
    parts.append('<h2 id="fresh">24 new articles</h2><p>One English draft per article, judged against its own headline and lead. This tests extraction on later material. It uses a different task from the archived multi-source drafts.</p>')
    parts.append(compare(fresh["scores"],labels))
    f = fresh["retrieval"]
    parts.append(f'<p>LaBSE retrieved the original article first for {f["hit1"]} of {f["n"]} new drafts, and in the first three for {f["hit3"]}. The combined review caught a misnamed arresting authority and an incorrect speaker. It missed an attribution problem and an unsupported description of a forthcoming film.</p>')
    p = fresh["pairs"]
    got = len(p["matched"])
    parts.append(f'<h3>Which reports cover the same event?</h3><p>Pair precision was {ratio(got,got+len(p["extra"]))}. Recall was {ratio(got,got+len(p["missed"]))}. Only three matching pairs were identified in advance.</p>')
    for state, pairs in p.items():
        for i,j in pairs:
            parts.append("<p><b>"+state.title()+"</b> &nbsp; "+link(lookup[i])+" + "+link(lookup[j])+"<br>"+escape(lookup[i]["title"])+"</p>")
    if probe["comparisons"]:
        parts.append("<h3>Could another report support the same draft?</h3><p>These separate checks never add citations to the scored claims. The model assessed the central relationship only. Figures and other details still need review.</p>")
        parts.append('<div class="card">Of six comparisons, five received a support verdict, but only three whole drafts were supported by the second excerpt. The shorter fraud report omitted the platform, and the second account of the arrest did not validate the garbled name for the authority. The two resit reports use very similar wording.</div>')
        by_key = {r["key"]:r for r in blind["records"]}
        for k,v in probe["comparisons"].items():
            source, peer = k.split("/")
            parts.append("<p>"+escape(by_key[source]["final"])+"<br>"+link(lookup[int(source.split('-')[0])])+" → "+link(lookup[int(peer)])+" · "+escape(v["verdict"])+"</p>")
    parts.append('<h2 id="method">How to read this test</h2>')
    parts.append("""<p>One AI-assisted editorial assessment checked support in the supplied headline and lead for each cited source. Incorrect names, changed certainty, attributed remarks presented as facts and missing material details count against a claim. A failure can mean insufficient evidence. The test cannot establish the underlying truth, political neutrality or independent corroboration.</p>
    <p>The archive preserves 186 event groups and earlier review decisions. The sample uses the first 20 drafts from the previous exercise and 80 drawn from the remainder with seed 304. The first 12 are a subset of the 20. Drafts without citations remain held. The later sample uses three new feed items per publisher, with 600-character excerpts and unchanged grouping rules. The same Gemini model drafted and checked the later claims. Results may differ on rerun.</p>""")
    if (root/"pilot.json").exists():
        parts.append("<h3>Entity and relation model probes</h3>")
        for name,note in load("pilot.json").items():
            parts.append("<p><b>"+escape(name)+"</b> &nbsp; "+escape(note)+"</p>")
    parts.append(FILTERS)
    for r in sorted(records, key=lambda r:(r["key"] not in ("8-0","63-1"),r["key"] not in grades)):
        parts.append(card(r,results,grades,saved["relations"],lookup,False))
    for r in blind["records"]:
        parts.append(card(r,fresh,labels,blind["relations"],lookup,True))
    (output/"Atlas-review.html").write_text("\n".join(parts+[FOOT]),encoding="utf8")


if __name__=="__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]))
