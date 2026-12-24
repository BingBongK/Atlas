# Malaysia experiments

Run from the Atlas root. The scripts use the local files described in
[datasets](../datasets/README.md). Create reports/private before running
the historical scripts on a new machine.

* stats.ps1 reads archived feed XML from datasets/private/my and calculates
  coverage relative to the current time. The original dated results remain
  in reports/coverage.
* parse.py rebuilds datasets/private/reparsed.json using the original
  observation times in reports/coverage/Malaysia-RSS.csv.
* fresh.py fetches later items from public feeds and writes new-sample.json
  and new-sample-input.txt under datasets/private. It preserves the scored sample.
* pahang/check.py reruns the original vector comparison with NumPy.
  pahang/embed.py regenerates vectors with the local E5 model.
* pahang/extract.py, nlitest.py and blind.py reproduce the earlier
  case-specific diagnostics. Their reference IDs and experimental rules
  apply only to that snapshot. The ONNX scripts need NumPy, onnxruntime,
  tokenizers and matching local model files in models/e5 and models/nli.

For the later 304-article experiment see the [analysis guide](../analysis/README.md).
Atlas-Colab.ipynb checks model loading on synthetic data.
Atlas-Verification.ipynb is a portable replay of the verification stage.
The original live Colab session with private inputs and outputs remains in Drive.

To rebuild the private ZIP from the original local results, run
`python -B tools/package.py`. It writes reports/private/Atlas-verification-replay.zip
and checks that the extracted package reproduces the saved results.
