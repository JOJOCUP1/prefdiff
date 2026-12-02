I built prefdiff to make published dataset changes easier to review.

Five preference datasets have at least 100 old-version rows from reversals, chosen-answer changes or corrections, after excluding controls, fixtures, KTO, edits, removals and incomplete parsing. Three evaluation copies are reported separately.

A bounded exact-match audit with explicit zeros and exclusions, not a prevalence estimate or quality judgment. The second preference comparison has 247 exact reversals between two pinned H4 UltraFeedback revisions. Doctor checks typed published changes; propose writes a reviewable copy. Full audit: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_AUDIT.md

The original Orca evaluation recovers all 1,966 recorded swaps with 100% precision and recall against the revision's markers. A DuckDB SQL baseline detects the same swaps faster. The added work is extraction, source coordinates, readable reports and downstream checks.

Superseded means agreement with a cited older version. It does not establish that an answer is objectively inferior or that a model trained on it. Some copies intentionally retain old versions. A three-seed Colab training recipe is available, but training effects have not been measured.

Source: https://github.com/JOJOCUP1/prefdiff

PyPI and hosted publication are pending; the source checkout is usable now.

The broader 22-of-43 inventory includes tiny matches, Alpaca formatting/wording edits, removals, fixtures and controls; it is not the headline result. Tier details: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_TIERS.md
