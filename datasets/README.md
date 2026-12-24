# Atlas datasets

The Malaysia RSS publisher lists are in my.txt and extra.txt. Each row
contains the language, publisher, domain and feed URL separated by pipes.

Git excludes the following local files and directories.

| Location relative to repository root | Purpose |
| --- | --- |
| datasets/private/ | Saved articles, grading references, vectors and model outputs |
| datasets/history/ | Original one-off working scripts preserved with their historical paths |
| models/ | E5 and NLI tokenizers and model weights |
| reports/private/ | Generated HTML, claim text, scores and private replay results |
| archives/ | Original application and benchmark ZIP files |
| Daily Brief.html | Local rolling edition |

For an offline replay on another machine, privately transfer archives/Atlas-verification.zip.
Extract its data folder as datasets/private so that datasets/private/study/baseline.txt
exists. Keep the original set.json if present. The portable version contains
shorter excerpts. Run the following from the repository root.

~~~sh
python -B analysis/report.py datasets/private reports/private/replay
~~~

Open reports/private/replay/Atlas-review.html to inspect the evidence.
The archive does not include raw RSS feeds or the Pahang vector files.
For the vector check, extract archives/Atlas-Pahang-test.zip into
datasets/private/bench and use the current scripts in benchmarks/pahang.
Keep private archives backed up separately from Git.
