# Atlas 304 paired comparison

Protocol recorded before inference. All methods search the same 304 Malaysian publisher articles. Reuse the archived 177 retrieval queries and 96-token title plus first body sentence representation. Freeze the archived LaBSE top three, the existing numeric and relationship checks and original Gemini atomic verdicts. Score all 152 previously graded citation links from the 88 reviewed drafts with citations. Twelve held drafts lack graded links. Keep the two previously graded numerical corrections. Positive means that this particular source supports the complete checked wording. Unjudged articles are never counted as negatives.

Use a common retrieval and verification baseline for the comparison. A link passes if it ranks in the top three and passes the unchanged prior checks and all atomic decisions. Also show verification alone with all 152 pairs provided and retrieval alone on the same pairs. The top-three evaluation budget is the previous retrieval metric, not a change to live filters. A fixed budget can miss support for drafts with many citations. For citation retrieval across 177 drafts, report any original citation in three separately. Evaluate non-anchor links as a separate subset. Article ID in the draft key is the event anchor, not necessarily its author.

1. NewsSense-inspired alignment. Extract source-side atomic propositions without the target. Match target atoms to source propositions and classify support, contradiction or insufficient evidence with the original headline and lead present. Compare all graded event links, without relevance pruning within the pair. Preserve the original retrieval and prior checks. Repeat the unmodified Gemini verifier to expose variation. This is an adaptation to existing Atlas event drafts, not a reproduction of the paper.
2. Translate non-English retrieval text to English once and use LaBSE, preserving original evidence for verification.
3. Reuse identical translations with English all-MiniLM-L6-v2.
4. Fuse baseline and English-model rankings using reciprocal rank fusion with constant 60, equal weights, top ten per list and article ID tie break. Maintain three results.

Run separately. Never feed grades to inference. Do not tune a threshold, adjust individual articles or combine verification experiments with embedding changes. Score original AI-reviewed source support, not real-world truth or publisher independence. Check language and event coverage. No paid fallback.

## Observed results

| Method | FP | FN | Precision | Recall | Accuracy | Queries with an existing citation in top 3 |
|---|---:|---:|---:|---:|---:|---:|
| Archived baseline | 8 | 38 | 91.7% | 69.8% | 69.7% | 170/177 |
| Repeated verifier | 8 | 41 | 91.4% | 67.5% | 67.8% | 170/177 |
| NewsSense-style | 12 | 32 | 88.7% | 74.6% | 71.1% | 170/177 |
| English + LaBSE | 9 | 31 | 91.3% | 75.4% | 73.7% | 174/177 |
| English + MiniLM | 9 | 34 | 91.1% | 73.0% | 71.7% | 174/177 |
| Fused | 9 | 33 | 91.2% | 73.8% | 72.4% | 174/177 |

There were 126 supported links and 26 with evidence gaps. The 152 links include 48 English, 58 Malay, 40 Chinese and six Tamil citations. Only 29 of 88 drafts had multiple citations. The 69 non-anchor links include sources that may share reporting. On these links, the baseline had 2 FP and 21 FN, NewsSense-style matching had 7 FP and 18 FN, and English + LaBSE had 2 FP and 17 FN.

The translation change recovered 10 supported links and lost 3. The only additional FP for all three retrieval variants involved the unverified name in 246-0. Chinese FN fell from 15 to 8, English from 7 to 6, Malay rose from 16 to 17, and Tamil remained at 0. The 96-token cap truncated 54 original LaBSE inputs, 26 translated LaBSE inputs and 32 translated MiniLM inputs. The improvement may partly reflect token coverage. Input 182 stayed in Malay and was retrieved for the same single query in every run, with the same final decision. Some of the 856 source propositions also retained original-language text. Outputs were left unchanged.

Without a top-three constraint, the archived checks had 9 FP and 20 FN, the repeat had 9 FP and 25 FN, and NewsSense-style verification had 15 FP and 13 FN. The repeat used the reviewed subset in new batches. This measures both regrouping and possible model variability. NewsSense-style alignment operates on the same event draft across sources, using Gemini to match propositions in each cited source separately. It does not check every possible source pair. The repeated control does not receive source propositions. Neither the outputs nor the reference annotations establish independent truth. Citation retrieval across all 177 queries is a separate proxy and includes disputed links. Results do not estimate precision on newly discovered ungraded sources.

## Replay

The [executed notebook](https://colab.research.google.com/drive/1UCEl4essfT8Zttn6GpiGYq7Pvc0W0krK#scrollTo=3g2n2p8rU4vX) uses the built-in Gemini 3.5 Flash Lite integration and CPU models. No paid API fallback. To prepare a standalone input notebook run python analysis/prepare_archive.py in the local repository with the original private archive. The resulting reports/private/Atlas-304-replay.ipynb contains news excerpts and no grades. Keep it private. To replay scoring from the saved outputs run python analysis/score_archive.py followed by python analysis/archive_report.py. Save any new model outputs separately to preserve this run. Use the same original archive for comparisons.
