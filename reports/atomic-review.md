# Atomic verification · Malaysia

The study reuses the same 304 archived articles and 24 later articles, original
groups and saved drafts. The later articles had already been reviewed. Treat this
as a repeat comparison. No new external ground truth was collected.

| Method | Archive supported / retained | Later supported / retained |
| --- | ---: | ---: |
| Previous combined | 64/79 | 15/17 |
| Combined plus mDeBERTa on atomic claims | 11/11 | 3/3 |
| Combined plus sentence retrieval and mDeBERTa | 14/14 | 2/2 |
| Combined plus Gemini on atomic claims | 65/74 | 15/17 |
| Gemini replacing relationship review | 71/79 | 19/22 |

The original 100 and 24 grading records are the denominators for yield.
The 100 retained-or-withheld archive drafts include 12 development cases.
See [individual decisions](atomic-decisions.csv) for all arms. Previous means
the existing combined check. Whole, atomic and both replace relationship review
with mDeBERTa on the parent, every atom or both. Sentence uses E5 Small to
select one sentence per atom. Stacked variants preserve existing review flags
and source exclusions. Gemini uses the entire headline and lead per source.

Gemini split 196 archive and 24 later drafts into 441 and 47 assertions.
Each article was checked. Only 245 archive articles and 24 later articles
were eligible as original final citations. Diagnostic pairs include original
draft links, event anchors, later event peers and coverage probes from prior
retrieval ranks. They cannot qualify as new sources. Of 752 atomic comparisons,
601 involved eligible citations. The local classifier used its highest scoring
class without a tuned threshold. Its neutral predictions dominated, including
all 24 eligible Tamil comparisons. The sentence and Gemini arms were follow-ups
after observing over-rejection. The same Gemini model split and judged text.

The strict Gemini addition removed unsupported links from four archive claims,
held two insufficiently supported drafts and withheld three supported ones.
The Pahang switch to PN retained only article 12. In the later sample the
split for 314-0 dropped a garbled authority name. A supported decomposition
can omit errors in the original. Only the full parent wording and remaining
citations were scored against frozen support labels. These labels are AI-assisted
editorial judgements about source fidelity. No result measures political neutrality.

## Running the checks

From the repository root, run python -B -m unittest discover -s analysis.
The private replay requires the earlier snapshot plus reports/private/Atlas-scores.json,
datasets/private/atoms.json and optionally datasets/private/judged.json. To re-score
saved predictions, use python -B analysis/score_atoms.py.

For local inference use numpy, tokenizers and onnxruntime with the saved
MoritzLaurer/mDeBERTa-v3-base-mnli-xnli quantized ONNX files in models/nli
and multilingual E5 Small under models/e5. Run analysis/retest_atoms.py then
analysis/atomic_passages.py before scoring. The HTML audit and raw predictions
are in reports/private. The 220-row replay uses frozen decompositions. Fresh
generations can vary and must be rechecked before reusing labels.

For a new review in Colab with the analysis folder on the Python path, use
the following after review_variants. This sends eligible drafts and cited
leads to Colab's Gemini service, subject to its available quota. There is no
paid fallback. The local NLI path in atlas_nli.verify_drafts also accepts an
injected text generator for splitting.

~~~python
from atomic_judge import verify_combined
from colab_benchmark import colab_generate
checked = verify_combined(rows, variants, colab_generate, cache={})
~~~

The returned verdict strings align with the listed atoms. E means entailment,
N means neutral and C means contradiction. A kept source must support every
atom. The daily email job remains unchanged.
