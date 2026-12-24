"""Private benchmark replay. Only allowlisted data and code enter this package."""
import json
import zipfile
from pathlib import Path
import sys, tempfile, subprocess, hashlib

root=Path("datasets/private")
out=Path("reports/private")
repo=Path("analysis")
bundle=out/"Atlas-verification-replay.zip"
artifacts=["Atlas-comparison.csv","Atlas-new-articles.csv","Atlas-review.html","Atlas-scores.json"]
with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
    for src in [*repo.glob("*.py"),repo/"README.md"]:
        z.write(src,"analysis/"+src.name)
    for filename in ["study/baseline.txt","study/result.txt","study/blind.txt","study/models.txt",
                     "grades.json","unseen.json","atlas304.json","fresh_reference.json","fresh_grades.json",
                     "pilot.json","indices.json"]:
        z.write(root/filename,"data/"+filename)
    urls=json.loads((root/"set.json").read_text(encoding="utf8"))
    rows=json.loads((root/"atlas304.json").read_text(encoding="utf8"))
    for r,a in zip(rows,urls,strict=True):
        assert r["i"]==a["i"] and r["title"]==a["title"]
        r["url"]=a["url"]
    z.writestr("data/set.json",json.dumps(rows,ensure_ascii=False))
    for file in artifacts:
        z.write(out/file,"results/"+file)
    z.writestr("START-HERE.txt","""ATLAS  /  Malaysia evidence review
Open results/Atlas-review.html in a browser to explore the results offline.
The source links lead to publisher websites. Keep this package private.
It contains archived article excerpts and saved model outputs.

To reproduce all scores and tables on Python 3.10 or later, run from this folder

python -B analysis/report.py data reproduced
python -B -m unittest discover -s analysis

The first command writes to reproduced. No API key, models or internet required.
See analysis/README.md to run a new experiment in Colab. New drafts need new labels.
""")
with tempfile.TemporaryDirectory(dir=root) as folder:
    with zipfile.ZipFile(bundle) as z:
        assert z.testzip() is None
        z.extractall(folder)
    subprocess.run([sys.executable,"-B","analysis/report.py","data","reproduced"],cwd=folder,check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","analysis"],cwd=folder,check=True)
    for file in artifacts:
        assert (Path(folder)/"reproduced"/file).read_bytes()==(out/file).read_bytes(),file
print("Verified all four outputs from the zip",bundle.stat().st_size)
