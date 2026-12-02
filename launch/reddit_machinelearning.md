Title: [P] prefdiff: exact preference-reversal audits with reports and downstream checks

Five preference datasets have at least 100 old-version rows from reversals, chosen-answer changes or corrections, after excluding controls, fixtures, KTO, edits, removals and incomplete parsing. Three evaluation copies are reported separately.

A bounded exact-match audit with explicit zeros and exclusions, not a prevalence estimate or quality judgment. The second preference comparison has 247 exact reversals between two pinned H4 UltraFeedback revisions. Doctor checks typed published changes; propose writes a reviewable copy. Full audit: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_AUDIT.md

I built `prefdiff`, a local Python CLI and API for comparing preference dataset revisions. Given prompt/chosen/rejected rows, it detects when the same normalized prompt and unordered answer pair survive but the preferred answer changes. IDs and row order are ignored. Default normalization is Unicode NFC plus whitespace collapse; duplicate identities and equal answers remain ambiguous.

The outputs are a JSON summary, a CSV of findings, and self-contained HTML with source coordinates and old/new answers side by side. A downstream check looks for those reversed identities in another dataset. A hash-only registry in the repo supports checks without downloading both reference datasets. The scanner makes no model calls.

On pinned `Intel/orca_dpo_pairs` and `argilla/distilabel-intel-orca-dpo-pairs`, exact detection recovers **1,966/1,966 recorded swaps, with 100% precision and recall**. Evaluation reads Argilla's original-answer fields and swap markers separately; the scanner does not use them. These metrics measure agreement with Argilla's LLM-based re-rating, not independent answer quality.

Among those 1,966 reversed keys, pinned downstream checks find the original Intel orientation in all 1,966 pairs in `mlabonne/chatml_dpo_pairs`, and in 1,832 train plus 94 test pairs in `jan-hq/bagel_dpo_binarized`. The latter's provenance is inferred from exact content overlap; its card does not provide a source recipe. These are stored-label observations, not proof of model exposure or harm.

I included two baselines and made the denominators explicit:

- A normalized DuckDB SQL comparison agrees on every class and is faster on the real comparison. Its five-trial median is 1.2029 seconds versus 1.9438 seconds for the Python path, excluding downloads, evaluation and reports. The returned data differs: Python retains full records and coordinates.
- Across 108 synthetic trials, exact matching has 3,075 true positives, zero false positives and 1,230 misses: **71.43% recall across all intended swaps, 100% on exact-eligible swaps**. The misses comprise 615 duplicate-key abstentions and 615 edited-and-swapped events. A raw-line reversal baseline reaches 57.14% recall.
- Optional fuzzy matching returns separate edited-pair suggestions. At its default threshold, a deliberately constructed challenge suite gives 615 true positives and 615 false positives: 50% precision. Near replacements can look identical to edited swaps; that artificial prevalence is not a real-world precision estimate.

The project includes a paired DPO experiment recipe, but it is **NOT RUN** because this machine has no usable CUDA GPU. No training accuracy, effect size or confidence interval has been measured.

[Source, evaluation and sample report](https://github.com/JOJOCUP1/prefdiff) · [v0.2.0 release wheel and source](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0)

Install the release wheel, or clone the repository and run `python -m pip install .`. PyPI and hosted Hugging Face registry publication are pending; the registry files are available in the repository.

I'd welcome criticism of the eligibility denominator, ambiguity policy and provenance claims, as well as suggestions for the evidence a dataset maintainer would need before acting on an audit finding.

The broader 22-of-43 inventory includes tiny matches, Alpaca formatting/wording edits, removals, fixtures and controls; it is not the headline result. Tier details: https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_TIERS.md
