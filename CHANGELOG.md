# Changelog

## Unreleased

- Replace the Space watcher with a daily GitHub Actions scan and one tracking issue in this repository. Hugging Face access is read-only; no paid resources or Hub token are needed.

## 0.3.1 - 2026-12-03

- Put installation, a short doctor example, strict audit tiers and limits at the top of the README.
- Move detailed audits, benchmarks, scale results and release verification into docs, with bash and PowerShell examples.
- Exclude evaluation outputs, large examples and publication material from the source archive; keep runtime registries and tests.
- Make watcher dry runs use public reads without credentials, state writes or discussion posts.
- Check free CPU Space eligibility before uploading. The deployment attempt returned HTTP 402 because the account needs a PRO plan; no Space was created.

Matching logic and registry contents are unchanged. No training effect has been measured.

## 0.3.0 - 2026-12-02

- Bundle five typed, hash-only registries with pinned source files and evidence.
- Add `doctor` JSON/CSV/HTML reports and `propose` copies with verified replacements.
- Audit a bounded Hub cohort with every query, exclusion, checksum and zero recorded.
- Respect negative KTO labels; keep source-specific deletions opt-in and ambiguous rewrites unchanged.
- Add advisory Python/TRL integration, a guarded update watcher, and a resumable three-seed Colab notebook.

The [strict summary](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/tiers.md) separates five substantial preference matches from three evaluation copies. The broader 22-of-43 inventory remains available with its weak-match breakdown. [All 15 TRL edit overlaps](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/trl-edits.md) are Alpaca output changes, not old UltraFeedback preferences. The original Orca result remains 1,966/1,966 with 100% precision/recall against recorded changes. SQL remains equally accurate and faster for that exact detection task. Training effects are unmeasured.

## 0.2.0 - 2026-12-02

prefdiff now supports reusable registry audits, additional preference formats and disk-backed exact comparison, with a public Python API and a GitHub Action.

- Expose `compare`, `check_downstream` and `check_registry` through the Python API used by the CLI.
- Add a hash-only registry of 1,966 Intel/Argilla reversals and `check-registry` JSON, CSV and self-contained HTML reports.
- Audit seven original-data downstream datasets at pinned revisions with file checksums and per-split results. Save reproducible discussion drafts and publication scripts.
- Add explicit serialization mappings, optional mapped scores, tie handling and full multi-turn context identities.
- Add opt-in anchored edit matching with separate `edited_same` and `edited_and_reversed` classes. Exact matching remains the default; fuzzy candidates never enter the exact registry or downstream reversal set.
- Add DuckDB streaming through the `stream` extra. A generated two-million-row-per-revision comparison completed in 406.37 seconds at 682.88 MiB peak process memory with a 512 MB engine limit. The earlier 128 MB attempt did not complete successfully. Export is excluded from that timing.
- Add a reusable action that writes a job summary and can post counts on pull requests.
- Add MIT licensing, package metadata, citation information and six OS/Python CI jobs, with network checks opt-in.

Validation preserves all 1,966 recorded Intel/Argilla flips at 100% precision and recall. The independent normalized SQL baseline still gives identical classifications and was faster in the original benchmark. A second published UltraFeedback revision pair has 247 exact swaps; a seeded manual review verified 30 of them.

The synthetic exact detector has 100% precision, 71.43% recall over all intended swaps and 100% recall over exact-eligible swaps. Duplicate identities and edited answers explain its misses. The raw difflib baseline reaches 57.14% recall. Fuzzy matching at threshold 0.8 raises recall to 85.71% on that suite, but a separate near-replacement challenge demonstrates false positives; it is a lexical heuristic, not a quality judgment.

The three-seed paired Qwen DPO experiment is complete as a recipe but has not run because no CUDA GPU was available. No training-effect estimate is claimed. Registry disagreements reflect Argilla's LLM-based re-rating, not objective answer errors. Publication outcomes and remaining steps are recorded in [RELEASE.md](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/releases.md).

## 0.1.0

Initial exact comparison, downstream checking and static reports. Repeated prompts are informational when pair identities remain unique. Duplicate identities and identical normalized answers stay ambiguous. Committed reports are small samples; full artifacts stay in ignored output directories.
