# Atlas verification experiment register

Frozen before running. Use the 18 December 24 articles (5 English, 7 Malay, 3 Tamil, 3 Chinese), 42 saved English atoms and original reference grades. Score whole drafts. Positive means keep. All atoms and original relationship and number checks must pass. Count review as held. No score thresholds or event-specific rules.

0. Replay original decisions and repeat Gemini with an empty cache to measure variation.
1. Source-first relationships. Extract multiple relationships without seeing the draft, require exact spans and add these annotations alongside original text for the same atomic judge.
2. BGE-M3 multi-vector. Keep title and union of best matching body sentences, one per atom using mean query-token MaxSim. Original order, same judge, no annotations.
3. Dense control. Same passage selection with BGE-M3 CLS cosine instead of token vectors.
4. Future replication on unseen events before combining changes.

Each option starts independently from step 0. Tests within-source evidence selection, not clustering, independent corroboration or truth. Small previously reviewed development sample. Grades stay local.

5. Follow-up after low annotation coverage in option 1. Extract one article per call using zero-based passage IDs, look up verbatim evidence locally and use the same judge and scoring rules. Preserve original arm. The observed coverage failure motivated this protocol change. No grade or threshold changes.

## Results from the frozen sample

| Option | True positives | False positives | False negatives | True negatives | Precision | Recall | Decision accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 Saved baseline | 9 | 4 | 4 | 1 | 69.2% | 69.2% | 55.6% |
| 0 Repeat | 9 | 4 | 4 | 1 | 69.2% | 69.2% | 55.6% |
| 1 Exact copied relationships | 11 | 4 | 2 | 1 | 73.3% | 84.6% | 66.7% |
| 2 Multi-vector | 4 | 2 | 9 | 3 | 66.7% | 30.8% | 38.9% |
| 3 Dense | 4 | 2 | 9 | 3 | 66.7% | 30.8% | 38.9% |
| 5 Indexed relationships | 10 | 4 | 3 | 1 | 71.4% | 76.9% | 61.1% |

Free Colab CPU, Gemini 3.5 Flash Lite. See [per-draft decisions](evidence-decisions.csv) and [source links](fresh-decisions.csv). The original AI grades mark 13 drafts supported and 5 insufficiently supported, including borderline attribution 334 and transliteration 342. The latter accounts for one of the two apparent BGE gains. No independent human review.

- Option 1 produced just 7 usable relationships in 3 articles. Both recovered drafts (329 and 331) had no annotations. This result cannot establish an extraction benefit.
- Options 2 and 3 selected different sets only for 341, which the earlier number check held. Both held 337 and 342, and lost 330, 333, 338, 339 and 343. Article 330 had just one sentence. Its evidence was unchanged. Shortening excerpts can remove valid evidence and a hold does not demonstrate the verifier understood the error.
- Option 5 produced 76 relationships across 17 articles. It recovered 329 and 331 but lost 332. No annotation survived for 329. Among the 17 annotated drafts the number of errors was unchanged. A matching span or valid passage ID alone cannot guarantee the relation is faithful.
- Gemini judged batches of up to eight, caching identical prompts. Changing a neighbour can change a verdict. One run per option cannot separate this effect from generation variability. No live changes recommended.

## Remaining options in order

6. Run a matched single-draft control and single-draft relationship experiment. Measure repeat variability. Keep the saved baseline for comparison.
7. Highlight BGE-M3 passages while retaining all context, separately from option 6.
8. Test multilingual quantity parsing alone, with the same original drafts and grades.
9. Test longer publisher excerpts separately with new blind evidence grading, since changing the evidence can change the correct label.
10. Replicate promising options on new events as proposed in option 4 before considering combinations.

## NewsSense and embedding comparisons

Completed the paired citation benchmark for options 11–14. See [protocol and findings](304-plan.md),
[paired outcomes](304-pairs.csv), [metrics](304-metrics.csv) and [rankings](304-retrieval.csv).
The full event-clustering and independently annotated contradiction tests remain open.

11. Compare the existing event-level Atlas extraction with [NewsSense-style claim matching](https://aclanthology.org/2023.emnlp-demo.39/) on the same frozen multi-article events. Fix the claims, source pool and evidence windows. Independently label each claim and source pair as support, contradiction or insufficient. Track single-source additions separately and collapse syndicated copies. Score attribution to the original source separately from support anywhere in the event. Do not compare these scores directly with the 18 single-source drafts.
12. Freeze the original 304-article retrieval inputs. Run the same multilingual encoder on original text and on cached English translations, keeping existing English text unchanged. Hold sentence boundaries and evidence content fixed. Report truncation, recall at 3, event precision and recall by language pair on labelled events.
13. Use exactly the same translations with an English encoder. Compare to both controls in 12 to separate the effect of translation from the encoder change.
14. Compare fused original and English rankings against the same baseline at the same candidate budget. Verify against original passages and measure downstream false positives and negatives separately. Use free compute only. No label-based threshold tuning.

15. Completed the [LaBSE token comparison](token-limits.md) at 96, 128, 192, 256 and 512 tokens. Original 128 recovered one supported Chinese link. English-first decisions were unchanged at every limit.

## Replay

The [Colab notebook](https://colab.research.google.com/drive/1UCEl4essfT8Zttn6GpiGYq7Pvc0W0krK#scrollTo=EslMuPpFSmG3) contains the standalone frozen run followed by the indexed experiment. Private inputs and raw exports stay outside Git. Run analysis/score_fresh.py, analysis/score_evidence.py and analysis/evidence_report.py in that order for offline scoring on this machine. The local report is reports/private/Atlas-evidence-trials.html.
