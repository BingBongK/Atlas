# Atlas event checks in Colab

This is the Python stage after LaBSE. The Apps Script email job stays unchanged.
The experiment is in the [private notebook](https://colab.research.google.com/drive/1UCEl4essfT8Zttn6GpiGYq7Pvc0W0krK).
Its last validation cell supersedes the earlier one-quote-per-article experiment.

For another run, upload atlas_events.py to the Colab runtime. Use the saved rows
and parts variables from the clustering cells. Each row needs an integer i, name,
title and body. Include url for clickable evidence. Each initial group holds IDs.
The callback sends publisher text to Gemini through Colab. No API key or paid
fallback is configured. Quotas and model availability can change.

```python
from google.colab import ai
from atlas_events import run_atlas
def generate(prompt):
    return ai.generate_text(prompt, model_name="google/gemini-3.5-flash-lite")

# Set review_ids to None for extraction across every event.
result = run_atlas(rows, parts.values(), generate, review_ids=set.union(*map(set, batches), gold))
```

The review set selects whole separated events after grouping. It never enters
the Gemini prompts. A split cannot reunite articles from separate starting groups.
All calls use the same instructions. Invalid JSON or partitions get one retry.
Keep the raw result for reproducible review. Model reruns may vary.

Only checked.accepted spans passed exact same-article matching. Offsets count
Unicode code points in title or body. Multiple quotes can support a claim from
one article. Publisher count does not establish independence. A match does
not verify numbers, scope, attribution, or meaning. Review these before use.
Run python -B analysis/test_events.py from the repository root for offline checks.

## Semantic review

Upload atlas_semantic.py alongside atlas_events.py. Run this after the call to
run_atlas above. To cover all stories set review_ids=None when calling run_atlas.

```python
from atlas_semantic import verify_atlas
cache = {}
reviewed = verify_atlas(rows, result, generate, cache)
for key, decision in reviewed["final_review"].items():
    print(key, decision["status"], decision["text"], decision["source_ids"])
```

The key is the minimum article index in an event followed by the zero-based claim
index. First, Gemini checks each claim against the passages and surrounding leads.
Another call checks which articles support the proposed wording without seeing
the first rationale. A claim with no supporting source is held. The number pass
uses a separate prompt that only sees original sources. It collects quantity
notes for claims containing digits, then compares the draft with those notes.
Quantities written entirely in words receive only the initial checks. Numeric
notes can contain model mistakes. The final wording is a suggestion for review.
Source IDs are restricted to those that passed exact matching, and publishers
may still share upstream reports. The same model makes the decisions throughout.

For the December snapshot the notebook replays the original 304 vectors and
186 event assignments, retains 20 original claims from 10 events and extracts
one main claim for each of 176 additional events. This differs from running
the regular extractor on all events, which may return up to three claims each.
Only the frozen six-event sample has a 12-claim baseline. Corpus decisions are
coverage counts, not independently verified accuracy. Reuse the same cache only
with the same generator. Keep it private because it includes source text.

Offline tests from the repository root

```
python -B -m unittest discover -s analysis
```

## Structured comparison

The final notebook cells test three additions after semantic review. The
production email and feed filters are unchanged. The private replay archive
contains article excerpts, original URLs, baseline decisions, rankings,
relationship outputs, labels and the review page. It is kept outside Git.

Run these commands from the extracted archive with Python 3.10 or newer.
The offline report uses only the standard library.

```
python -B analysis/report.py data reproduced
python -B -m unittest discover -s analysis
```

Open reproduced/Atlas-review.html and filter by cohort or decision. The
two CSVs show drafts, retained links and scores. Atlas-scores.json includes
the full variant decisions, candidate IDs, number spans and model retrieval
statistics. The model relationship records are in data/study/result.txt.
For another dataset, use the modules below. The scorer is deliberately
specific to this archived cohort.

### Run after verify_atlas

Upload atlas_structured.py and atlas_compare.py alongside the earlier modules.
Use the same article IDs and headline and lead excerpts as the evidence audit.
Install sentence-transformers from PyPI in the runtime if needed. The encoder
is downloaded from Hugging Face. Generation uses the provided Colab callback.

```python
from atlas_compare import run_structured
from sentence_transformers import SentenceTransformer
encoder = SentenceTransformer("sentence-transformers/LaBSE", device="cpu")
encoder.max_seq_length = 96
audit = run_structured(rows, reviewed, encoder, generate, cache={})
for key, versions in audit["variants"].items():
    result = versions["E"]
    print(key, result["state"], result["text"], result["ids"])
```

* A preserves the prior final wording and citations. Already held claims stay held.
* B ranks all titles plus the first sentence of each lead against each retained
  claim using normalized dot products. The top ten can reorder existing
  citations. They cannot add a source or certify support.
* C asks Gemini to extract actor, action, object, speaker, certainty, time,
  upstream source, verdict and quote per citation. Only support decisions with
  an exact same-source passage survive. A matching fragment can still miss
  material context. Name grouping uses exact normalized English strings only.
  Common speakers, news providers, publishers and near-duplicate leads are
  warnings. They cannot establish independence.
* D parses a limited set of numbers, bounds, scales and units, compares all
  cited leads, and proposes narrowly scoped English percentage edits. It
  cannot reliably match every entity to a value, interpret every script,
  reconcile mixed written and numeric units, or verify dates and counts.
  Missing data and conflicting scope can cause false alarms.
* E applies B, then C, then D. C evaluates the pre-edit text and deliberately
  leaves numerical precision to D. Recheck any new wording with its sources.
  Treat held and flagged items as ineligible. Retained and corrected items
  are drafts for editorial review.

### New model run

In a fresh Colab CPU session, unpack the private archive. From the extracted
folder, run the following if the account has access to Colab's free text
generation. No billing fallback or API key is configured. This sends headlines,
leads and proposed claims to the selected model. A live rerun consumes quota
and can differ from saved results.

```python
import sys
sys.path.insert(0, "analysis")
from colab_benchmark import run
run("data", "new_model_outputs")
```

This runs LaBSE, BGE-M3 and multilingual E5 Large in sequence on the archive.
The E5 inputs use query and passage prefixes. The later 24 reports use LaBSE
with the existing 0.45 average-linkage distance and original state rule,
followed by Gemini event separation. One independent English draft per
article is checked against its source. A separate comparison checks the
draft against other articles in its predicted event. The latter never adds
citations to the original draft. The small entity model probes are diagnostic
notebook cells and have no role in the scored decisions.

### Evaluation

The original 12 are a development subset of the first 20 drafts. An additional
80 were selected using sorted(random.Random(304).sample(range(20,196),80)).
The combined 100 include earlier holds. For each reviewed statement, the
reference lists citations with insufficient support. It permits explicitly
reviewed rewrites and their source sets. An unreviewed wording change stops
report generation. For another run, regrade new text and IDs before scoring.
Never feed labels to the generators. The fresh sample uses the first three
qualifying later articles from each of eight feeds after checking archived
URLs and titles. Reference event pairs are used only for evaluation.

Report the share supported among retained claims alongside the absolute
number supported out of all attempts. Flagged and held claims are excluded
from the first denominator only. Language-specific retrieval uses previous
citations as targets, including disputed ones. These scores measure evidence
fidelity and retrieval within this snapshot. They cannot measure underlying
truth, editorial bias, or independence of reporting.
