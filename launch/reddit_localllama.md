Title: I built prefdiff to inspect DPO label swaps and check downstream mixes

Five preference datasets have at least 100 old-version rows from reversals, chosen-answer changes or corrections, after excluding controls, fixtures, KTO, edits, removals and incomplete parsing. Three evaluation copies are reported separately.

A bounded exact-match audit with explicit zeros and exclusions, not a prevalence estimate or quality judgment. The second preference comparison has 247 exact reversals between two pinned H4 UltraFeedback revisions. Doctor checks typed published changes; propose writes a reviewable copy. Full audit: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_AUDIT.md

I built a small Python CLI for a specific dataset maintenance question: when a preference pair changes from choosing answer A to choosing answer B, which downstream copies still store the original choice?

`prefdiff` compares JSONL, Parquet or pinned Hugging Face files. Its default identity is the normalized prompt plus an unordered pair of answer hashes, so row order and IDs do not matter. Normalization is limited to Unicode NFC and whitespace. Duplicate identities are reported as ambiguous, and malformed rows retain their source coordinates.

The useful output is an HTML report you can open locally or attach to a PR: prompt once, old/new chosen and rejected answers side by side, coordinates, and a downstream status. JSON and CSV are available too. The scanner makes no model calls.

The pinned Intel/Argilla comparison recovered **1,966 of 1,966 recorded swaps, with 100% precision and recall**. Argilla used LLM-based re-rating; this checks agreement with its recorded changes, not whether an answer is objectively better.

For those same 1,966 keys, exact checks found original Intel orientations in:

- `mlabonne/chatml_dpo_pairs`: 1,966.
- `jan-hq/bagel_dpo_binarized`: 1,832 in train and 94 in test.

Those are stored dataset labels at pinned revisions, not evidence that a particular model trained on them. The cleaned-source llmat mix was a control: its 3,961 Orca-origin rows all matched Argilla, so finding zero original-orientation reversals there was expected.

I included a DuckDB SQL baseline. It gives identical classifications and runs faster; the reports, source coordinates and downstream audit workflow are the additions here.

The limits are in the repo. Synthetic recall is 71.43% across all intended swaps and 100% on exact-eligible swaps; edited answers and duplicated identities explain the misses. Optional fuzzy suggestions are separate and have measured false positives. The paired DPO training recipe has **not run** because this machine has no usable CUDA GPU, so I have no training-effect result.

[Source and examples](https://github.com/JOJOCUP1/prefdiff) · [v0.2.0 wheel and source release](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0)

For now, use the release wheel or clone the repo and run `python -m pip install .`; PyPI publication is pending. The hash registry is included in the repository.

If you curate or remix preference datasets, I'd like feedback on the audit workflow: which input formats matter, and what evidence would make a reported retained label worth investigating?

The broader 22-of-43 inventory includes tiny matches, Alpaca formatting/wording edits, removals, fixtures and controls; it is not the headline result. Tier details: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_TIERS.md
