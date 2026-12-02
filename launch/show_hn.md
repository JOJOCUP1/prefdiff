Title: Show HN: Prefdiff, a local CLI for inspecting preference label reversals

Five preference datasets have at least 100 old-version rows from reversals, chosen-answer changes or corrections, after excluding controls, fixtures, KTO, edits, removals and incomplete parsing. Three evaluation copies are reported separately.

A bounded exact-match audit with explicit zeros and exclusions, not a prevalence estimate or quality judgment. The second preference comparison has 247 exact reversals between two pinned H4 UltraFeedback revisions. Doctor checks typed published changes; propose writes a reviewable copy. Full audit: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_AUDIT.md

URL: https://github.com/JOJOCUP1/prefdiff

I built prefdiff to inspect changes to preference datasets: rows containing a prompt, a chosen answer and a rejected answer. It finds cases where the same two answers exchanged labels, even if IDs or row order changed.

The default comparison uses exact identities after Unicode NFC and whitespace normalization. Duplicate identities remain ambiguous. It writes JSON, CSV and a self-contained HTML report with old/new answers and source coordinates, and can check whether a downstream dataset retains either orientation. It runs locally without model calls or a server.

On pinned Intel/orca_dpo_pairs and Argilla revisions, it recovered all 1,966 recorded swaps with 100% precision and recall. That measures agreement with Argilla's LLM-based re-rating, not independent answer quality. Among those pairs, the pinned mlabonne/chatml_dpo_pairs stores all 1,966 original orientations; jan-hq/bagel_dpo_binarized stores 1,832 in train and 94 in test. Stored labels do not establish which rows a model trained on.

A DuckDB SQL baseline produces identical classifications and runs faster. I built the reporting and downstream checks to make the findings easier to review and reproduce.

There are deliberate limits: synthetic recall is 71.43% across all intended swaps, versus 100% for exact-eligible swaps. Edited answers and duplicate identities account for the misses. An optional fuzzy mode produces separately labeled suggestions and has documented false positives. The paired DPO experiment remains unrun because this machine has no usable CUDA GPU; training effects are unmeasured.

Source: https://github.com/JOJOCUP1/prefdiff

Release wheel and source: https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0

Use the release wheel or clone the repo and run `python -m pip install .`. PyPI publication is pending.

I'd appreciate feedback from people who review dataset updates: what would you need in a report before using it in a dataset PR, and which formats or ambiguity cases would stop you adopting this workflow?

The broader 22-of-43 inventory includes tiny matches, Alpaca formatting/wording edits, removals, fixtures and controls; it is not the headline result. Tier details: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_TIERS.md
