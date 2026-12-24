Atlas | Pahang multilingual matching experiment
20 December 2026, 21:57:48 UTC RSS snapshot

Open groups.csv and filter case_reference to 1 to review the nine identified stories.
Use lead_group to look for other members of the same cluster. Group identifiers are
arbitrary and separate between the title and lead runs. The other events have not
been manually validated. The case set was identified by searching title and body
for English, Malay, Tamil and Chinese names and terms, followed by manual review.
Language codes come from the publisher feed and FMT /bahasa/ URL exception.
These are publisher language labels, not automated language detection.

To rerun grouping offline, install NumPy and run python benchmarks/pahang/check.py from the repository root.
The two arrays contain 384-dimensional unit vectors aligned by zero-based row i.
No API key, article body files or model downloads are needed to rerun clustering.
embed.py documents the original vector generation step, which requires the original
private datasets/private/set.json and the Xenova/multilingual-e5-small ONNX quantized model and
tokenizer. Use models/e5/ for those files. The local inputs stay outside Git. Input used original titles alone or title,
newline and first 600 characters of cleaned longer RSS description/encoded field.
E5 used query prefix, 192-token truncation, masked mean pooling, L2 normalization.
The grouping script centers each language, renormalizes, compares all pairs by
cosine similarity, links up to five neighbors per article by margin above the
language-specific cutoff, then merges linked articles into connected groups.
Thresholds were explored on this same case, not selected on a separate dataset.

For OpenAI cost estimation, cl100k_base token counts without E5 prefix or truncation
are 8208 (titles), 78372 (titles plus leads), 168842 (titles plus available RSS text).
These prices are estimates for an alternative embedding pass, not a model comparison.
