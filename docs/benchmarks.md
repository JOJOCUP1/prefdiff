# Evaluation results

Pinned inputs were verified on 2026-12-02; hashes and file checksums are in `examples/manifest.json`.

| Dataset | Revision |
| --- | --- |
| Intel/orca_dpo_pairs | `624952e3f420ae18d88b31977ee2ea436c833abb` |
| argilla/distilabel-intel-orca-dpo-pairs | `0b10ec0df32c919f95126b203c8f5962b6875896` |
| llmat/dpo-orpo-mix-50k | `d1eec72c709d5b1cde9ca47aae6b39934f8dab01` |

Only the mapped prompt, chosen and rejected columns enter the scanner. Evaluation reads `status`, `original_chosen` and `original_rejected` separately after scanning.

## Accuracy

| Measure | Value |
| --- | ---: |
| Answer-key rows | 12,859 |
| Swapped answer-key pairs | 1,966 |
| Detected reversals | 1,966 |
| Precision, all answer-key swaps | 100.0000% |
| Recall, all answer-key swaps | 100.0000% |
| Eligible pairs | 12,857 |
| Eligible swapped pairs | 1,966 |
| Precision within eligible pairs | 100.0000% |
| Recall within eligible pairs | 100.0000% |
| False positives / false negatives | 0 / 0 |
| Unmatched old / new rows | 0 / 0 |
| Ambiguous old / new rows | 2 / 2 |
| Raw / normalized marker inconsistencies | 0 / 0 |

Exact status counts: swapped = 1,966, tie = 4,009, unchanged = 6,884.

Exclusion counts by reason (reasons can overlap): `identical_answers` = 2. Identical-answer exclusions are identical after normalization, not necessarily before it.

Informational notes per finding: `duplicate_prompt_new` = 364, `duplicate_prompt_old` = 364. These notes do not change eligibility or classification.

Eligible pairs have the same normalized prompt and unordered answers in both revisions, a unique pair key on each side, distinct answers, and original-answer orientation that agrees with Intel. A repeated prompt alone does not exclude a pair. All-marker recall keeps excluded swap markers in its denominator; eligible recall does not.

## Policy change

The earlier prompt-level ambiguity rule missed 41 swaps despite each having a unique pair key. The key already includes both answers, so a repeated prompt with different answer pairs has an unambiguous exact match. Repeated prompts are now informational notes. Only a repeated pair key within a revision or identical normalized answers makes a pair ambiguous. The SQL baseline uses the same policy.

## Disagreements

Every disagreement is listed with zero-based original row coordinates in `disagreements.csv`; every excluded row is in `excluded_rows.csv`. All rows were checked, not sampled.

No disagreements: every marked swap was recovered, with no false positives or marker inconsistencies.

Duplicate pair keys cannot be matched confidently by row order or IDs, and identical normalized answers have no meaningful orientation. These remain exclusions. Repeated prompts with distinct answer pairs are matched normally.

The prompt mapping uses Intel `question` and Argilla `input`. The separate `system` column is not part of this configured identity; neither are IDs, ratings, rationales, or status. Changing an answer or prompt beyond NFC/whitespace normalization prevents exact matching. Ties are retained as unchanged chosen/rejected orientation because the scanner cannot see tie metadata.

## SQL baseline

Medians of 5 warm-cache trials on Python 3.11.18, Windows-10-10.0.26200-SP0. Runs alternate order after one untimed warmup per implementation. Downloads and answer-key auditing are excluded.

| Scope | Python | DuckDB SQL |
| --- | ---: | ---: |
| Local input through classified results | 1.9438 s | 1.2029 s |
| Comparison with indexes/keys prepared | 0.0688 s | 0.0354 s |

The SQL baseline independently performs NFC/whitespace normalization, SHA-256 identities, duplicate detection and orientation comparison. It uses native DuckDB JSONL/Parquet readers, an in-memory temporary key table and the default thread count. Python uses its normal loader and in-memory indexes. Neither receives precomputed identities from the other. The comparison-only row excludes both implementations' preparation work and must not be read as total runtime.

SQL produces exactly the same classification for every key, including every reversal and ambiguous pair. It is as good for detecting these exact swaps; prefdiff adds a reusable loader, source coordinates, explicit decisions and a CLI. Python retains records and coordinates in its findings; this SQL baseline materializes keys, classes and row counts. Their results agree but their memory use and returned data differ. This benchmark does not establish a general performance advantage. Raw timings, versions and scopes are in `metrics.json`.

## Reproduce

macOS/Linux (bash):

```bash
python -m pip install -e '.[dev,eval]'
python -m eval.run --manifest examples/manifest.json --output eval --trials 5
```

Windows (PowerShell):

```powershell
python -m pip install -e '.[dev,eval]'
python -m eval.run --manifest examples/manifest.json --output eval --trials 5
```

The command downloads the pinned old/new files if local `--old` and `--new` paths are omitted, verifies SHA-256 checksums, runs the scanner, audits the separate answer key, checks all SQL classifications and writes these results. This evaluation measures recorded preference reversals; the downstream check is reported separately in `eval/DOWNSTREAM.md`.

## Other measurements

- [Synthetic exact matching and difflib](synthetic.md)
- [Optional fuzzy matching and false positives](fuzzy.md)
- [Second real UltraFeedback comparison](ultrafeedback.md)
- [Two-million-row streaming run](scale.md)
