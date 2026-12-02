prefdiff 0.3.0 adds typed registries, doctor reports and reviewable dataset copies.

Five preference datasets have at least 100 old-version rows from reversals, chosen-answer changes or corrections, after excluding controls, fixtures, KTO, edits, removals and incomplete parsing. Three evaluation copies are reported separately.

The bounded cohort, source pins, exclusions and zeros are documented in eval/HUB_AUDIT.md. UltraFeedback has 247 exact reversals between the pinned H4 revisions, with chosen changes and removals reported separately. Original Orca precision/recall remains 100% against recorded changes; the SQL baseline is equally accurate and faster.

This release adds an advisory pre-training API, a guarded watcher and a resumable Colab recipe. No GPU training result or continuous free-Space uptime is claimed.

The loose 22-of-43 inventory is retained with its weak-match breakdown in eval/HUB_TIERS.md. TRL's 15 old edits are Alpaca overlaps; its preference identities match the newer H4 snapshot and it has zero old UltraFeedback registry matches.
