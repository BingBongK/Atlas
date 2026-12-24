# Atlas 304 · LaBSE input length

Protocol fixed before scoring. Evaluate 96, 128, 192, 256 and 512 tokens up to the checkpoint's position limit. Include every setting even if multiple caps produce identical inputs. Run both the archived original text and the saved English-first text. Keep the same headline and first sentence, 177 queries, 304 articles, top three candidates, 152 previously graded links, earlier checks and Gemini decisions. No new translations or model judgments. Report false positives and false negatives against the original 96-token benchmark and against the matching 96-token language control. Check that fresh controls reproduce archived decisions. Reading more tokens does not add new sentences. The original language tags and previously recorded translation exceptions apply.

## Results

| Text | Tokens | Articles truncated | Top-three hits / 177 | FP | FN | Precision | Recall | Accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 96 | 54 | 170 | 8 | 38 | 91.7% | 69.8% | 69.7% |
| Original | 128 | 10 | 171 | 8 | 37 | 91.8% | 70.6% | 70.4% |
| Original | 192 | 1 | 171 | 8 | 37 | 91.8% | 70.6% | 70.4% |
| Original | 256 | 1 | 171 | 8 | 37 | 91.8% | 70.6% | 70.4% |
| Original | 512 | 0 | 171 | 8 | 37 | 91.8% | 70.6% | 70.4% |
| English-first | 96 | 26 | 174 | 9 | 31 | 91.3% | 75.4% | 73.7% |
| English-first | 128 | 6 | 174 | 9 | 31 | 91.3% | 75.4% | 73.7% |
| English-first | 192 | 1 | 174 | 9 | 31 | 91.3% | 75.4% | 73.7% |
| English-first | 256 | 1 | 174 | 9 | 31 | 91.3% | 75.4% | 73.7% |
| English-first | 512 | 0 | 174 | 9 | 31 | 91.3% | 75.4% | 73.7% |

Both 96-token controls reproduced all 177 ordered top-three lists. No query was truncated. Citation 261-0 / 261 from [Oriental Daily](https://www.orientaldaily.com.my/news/nation/2026/12/20/871752) moved from ninth to third at 128 tokens on the original text. It ranked first at every English-first limit. No other graded decision changed within either text setting. Even with zero truncation the English-first version missed six fewer supported links and accepted one extra unsupported link. Of its 31 missed links, 14 fell outside the top three and the remaining 17 failed the frozen checks.

Scores use the previous 126 supported and 26 unsupported links across 88 drafts. Results are conditional on these AI grades. Hits count queries with any archived citation in the top three, including disputed links. The saved English-first data includes one unchanged Malay article. No thresholds were fitted. Keep the English-first 96 control for coverage comparisons and original 128 for comparisons seeking fewer unsupported links.

## Artifacts

[Executed CPU notebook](https://colab.research.google.com/drive/1UCEl4essfT8Zttn6GpiGYq7Pvc0W0krK#scrollTo=ZZOQ7VgacxEq) · [metrics](token-metrics.csv) · [per-source-language scores](token-languages.csv) · [paired decisions](token-pairs.csv) · [rankings](token-retrieval.csv).

Using the original private data, run analysis/prepare_limits.py to regenerate the standalone replay notebook. The private output arch-Token.json is scored with analysis/score_limits.py and analysis/token_report.py. The run used Sentence Transformers 5.7.0 and PyTorch 2.14.1 on CPU. Cached embeddings were reused only for identical text and effective input length.
