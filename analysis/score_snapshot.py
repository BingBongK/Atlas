"""Score saved Colab outputs offline. No network, model calls or training."""
import ast
import csv
import json
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from atlas_compare import review_variants

# Historical evaluation cohorts. Never consulted in atlas_compare or atlas_structured.
ORIGINAL = "1-0 1-1 1-2 8-0 8-1 10-0 10-1 10-2 63-0 63-1 67-0 138-0".split()
PAIRS = {(306,312), (310,315), (311,314)}
MODES = dict(A="Baseline", B="Retrieval", C="Relationships", D="Numbers", E="Combined")


def metrics(records, ranking, rows):
    """Citations are a proxy for retrieval relevance, even if later disputed."""
    lang = {a["i"]: a["lang"] for a in rows}
    cases, other = [], []
    by_language = {}
    for v in records:
        if not v["final"]:
            continue
        ids = set(ast.literal_eval(v["final_ids"]))
        top = ranking[v["key"]]
        if (len(top) != min(len(rows), 10) or len(set(top)) != len(top)
                or not (ids | set(top)) <= lang.keys()):
            raise ValueError("Invalid ranking for " + v["key"])
        cases.append((ids, top))
        for i in ids:
            by_language.setdefault(lang[i], []).append(i in top)
        # Only English drafts with a non-English citation. No language filter in inference.
        if re.match(r"[\u3400-\u9fff]", v["final"]):
            continue
        target = {i for i in ids if lang[i] != "en"}
        if target:
            other.append((target, top))
    def hits(subset, k):
        return sum(bool(ids.intersection(top[:k])) for ids, top in subset)
    return dict(n=len(cases), hit1=hits(cases, 1), hit3=hits(cases, 3), hit10=hits(cases, 10),
                links=sum(len(ids) for ids, _ in cases),
                recovered=sum(len(ids.intersection(top)) for ids, top in cases),
                cross_n=len(other), cross3=hits(other, 3), cross10=hits(other, 10),
                languages={k:[sum(v),len(v)] for k,v in by_language.items()})


def assess(variants, grades):
    result = {}
    for mode in MODES:
        outcomes = {}
        for k, grade in grades.items():
            v = variants[k][mode]
            if not v["ids"]:
                outcome = "held"
            elif v["state"] == "review":
                outcome = "flagged"
            elif v["text"] == grade.get("correction") and set(v["ids"]) <= set(grade["allowed"]):
                outcome = "supported"
            elif v["text"] != variants[k]["A"]["text"]:
                outcome = "ungraded change"
            elif set(grade["unsupported"]) & set(v["ids"]):
                outcome = "unsupported"
            else:
                outcome = "supported"
            outcomes[k] = outcome
        result[mode] = outcomes
    return result


def pair_metrics(groups, expected):
    found = {p for g in groups for p in combinations(sorted(g), 2)}
    return dict(matched=sorted(found & expected), missed=sorted(expected - found),
                extra=sorted(found - expected))


def validate(rows, records, relations, grades):
    articles = {a["i"]:a for a in rows}
    keys = {r["key"] for r in records}
    if len(articles) != len(rows) or len(keys) != len(records) or not grades.keys() <= keys:
        raise ValueError("Duplicate or missing record")
    pairs = {}
    for r in records:
        ids = ast.literal_eval(r["final_ids"])
        if bool(ids) != bool(r["final"]) or not set(ids) <= articles.keys():
            raise ValueError("Inconsistent baseline")
        if r["key"] in grades and not set(grades[r["key"]]["unsupported"]) <= set(ids):
            raise ValueError("Grading a missing citation")
        for i in ids:
            pairs[f"{r['key']}/{i}"] = articles[i]
    if pairs.keys() != relations.keys():
        raise ValueError("Missing or additional relationship decisions")
    for k,e in relations.items():
        q = e["quote"]
        if e["exact"] != (bool(q.strip()) and any(q in pairs[k][f] for f in ("body","title"))):
            raise ValueError("Source quote mismatch " + k)


def safe(s):
    return "'" + s if str(s).lstrip().startswith(("=", "+", "-", "@")) else s


def write_csv(target, records, variants, scores, grades, links):
    with target.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Key", "Initial draft", "Baseline text", "Combined text", "Baseline sources",
                    "Retained sources", "Retained links", "Baseline review", *MODES.values(),
                    "Notes", "Initial links"])
        for r in records:
            k = r["key"]
            v = variants[k]
            final = v["E"]
            notes = final.get("warnings", []) + final.get("common_origin", []) + final.get("changes", [])
            w.writerow([safe(s) for s in [
                k, r.get("original", r["final"]), v["A"]["text"], final["text"],
                v["A"]["ids"], final["ids"], " ".join(links[i] for i in final["ids"]),
                grades.get(k, {}).get("issue", ""), *(scores[m].get(k, "not sampled") for m in MODES),
                " / ".join(notes), " ".join(links[i] for i in ast.literal_eval(r.get("original_ids", r["final_ids"])))
            ]])


def export(root, output):
    def load(name):
        return json.loads((root/name).read_text(encoding="utf-8-sig"))
    output.mkdir(parents=True, exist_ok=True)
    with (root/"study/baseline.txt").open(encoding="utf-8-sig", newline="") as f:
        records = list(csv.DictReader(f))
    rows = load("atlas304.json")
    data = load("study/result.txt")
    grades = load("grades.json")
    links = {r["i"]:r["url"] for r in load("set.json")}
    if (len(records), len(rows), len(grades)) != (196,304,100):
        raise ValueError("Wrong archive or reference set")
    validate(rows, records, data["relations"], grades)
    ranks = data["ranking"]
    retrieved = {m:metrics(records, r, rows) for m,r in ranks.items()}
    variants = review_variants(rows, records, data["relations"], ranks["sentence-transformers/LaBSE"])
    scores = assess(variants, grades)
    results = dict(retrieval=retrieved, variants=variants, scores=scores)
    print(retrieved)
    for mode,items in scores.items():
        print(mode, Counter(items.values()), Counter(items[k] for k in ORIGINAL))
    write_csv(output/"Atlas-comparison.csv", records, variants, scores, grades, links)
    if (root/"study/blind.txt").exists() and (root/"study/models.txt").exists():
        blind, probe = load("study/blind.txt"), load("study/models.txt")
        fresh = load("unseen.json")
        marks = load("fresh_grades.json") if (root/"fresh_grades.json").exists() else {}
        if len(blind["records"]) != 24 or Counter(i for g in probe["groups"] for i in g) != Counter(a["i"] for a in fresh):
            raise ValueError("Incomplete fresh sample")
        validate(fresh, blind["records"], blind["relations"], marks)
        peers = {i:[j for j in g if j != i] for g in probe["groups"] for i in g}
        others = []
        for r in blind["records"]:
            i, = ast.literal_eval(r["final_ids"])
            if peers[i]:
                others.append(dict(r, final_ids=str(peers[i])))
        validate(fresh, others, probe["comparisons"], {})
        versions = review_variants(fresh, blind["records"], blind["relations"], probe["ranking"])
        outcomes = assess(versions, marks)
        pairs = pair_metrics(probe["groups"], PAIRS)
        print("Fresh", pairs, Counter(outcomes["A"].values()), Counter(outcomes["E"].values()))
        results["fresh"] = dict(variants=versions, scores=outcomes, pairs=pairs,
                                retrieval=metrics(blind["records"], probe["ranking"], fresh))
        write_csv(output/"Atlas-new-articles.csv", blind["records"], versions, outcomes, marks,
                  {a["i"]:a["url"] for a in fresh})
    (output/"Atlas-scores.json").write_text(json.dumps(results,ensure_ascii=False), encoding="utf8")
    return results


if __name__ == "__main__":
    export(Path(sys.argv[1]), Path(sys.argv[2]))
