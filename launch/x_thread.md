1/7 I built prefdiff, a local Python CLI that finds chosen/rejected answer swaps across preference dataset revisions and checks downstream copies. It writes JSON, CSV and self-contained HTML with source coordinates. https://github.com/JOJOCUP1/prefdiff

2/7 Exact matching uses the normalized prompt and unordered answer pair, so IDs and row order do not matter. Only Unicode NFC and whitespace are normalized. Duplicate identities stay ambiguous. The scanner makes no model calls.

3/7 On pinned Intel and Argilla Orca revisions: 1,966/1,966 recorded swaps recovered, 100% precision and recall. This measures agreement with Argilla's LLM-based re-rating, not independent answer quality.

4/7 SQL detects the same exact swaps faster. The added value is a readable audit: Mlabonne retains 1,966 old-orientation pairs; Bagel retains 1,832 in train and 94 in test. These are stored labels, not evidence that a model trained on them.

5/7 Synthetic exact recall is 71.43% across all intended swaps, 100% on exact-eligible swaps, with no false positives. Optional fuzzy matching can confuse replacements with edits: its challenge precision was 50%, not a real-world precision estimate.

6/7 The paired DPO recipe has not run: this machine has no usable CUDA GPU. Training effects remain unmeasured. The hash registry ships in the repo; hosted Hugging Face publication is pending.

7/7 v0.2.0 wheel/source: https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0
Use the wheel or clone + python -m pip install .; PyPI publication is pending. What report detail would make this useful in a dataset review?
