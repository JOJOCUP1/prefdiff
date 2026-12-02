# prefdiff

Find examples whose chosen and rejected answers swapped between two preference dataset revisions, even when row order or IDs changed. Runs locally with Python 3.11. No model calls, server, or database service.

This is the evaluation checkpoint. The loader, exact identities, comparison CLI, answer-key evaluation, and DuckDB baseline are implemented. HTML reporting, the final CSV/report module, and downstream scanning are deferred until the evaluation is reviewed.

## Install and try it

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev,eval]'
prefdiff compare examples/old.jsonl examples/new.jsonl --old-mapping examples/simple.mapping.json --new-mapping examples/simple.mapping.json
python -m pytest -q
```

On macOS/Linux, activate with `source .venv/bin/activate`. For the measured dependency versions, install `requirements.lock` before installing the project: `python -m pip install -r requirements.lock`, then `python -m pip install -e . --no-deps`. The package needs only its base dependencies for comparisons; DuckDB and pytest are evaluation/development extras.

The small example prints one reversal and one unchanged pair. `prefdiff compare --help` lists all options. Add `--findings-json findings.json` to save every classification, original text, and source coordinates alongside the summary. Existing output files are replaced; inputs and mapping files are protected from being overwritten by that option.

## Inputs and matching

Read a local JSONL or Parquet file, or a Hugging Face dataset at a full commit hash. A mapping file selects exactly three distinct string columns:

```json
{"prompt": "question", "chosen": "chosen", "rejected": "rejected"}
```

Normalize text with Unicode NFC and whitespace collapse only. The identity combines the normalized prompt with an unordered pair of answer hashes. Chosen-answer orientation is separate, so exchanging the two answers keeps the identity and reverses the orientation. IDs, row order, and all unmapped fields are ignored.

Each pair key receives exactly one class:

| Class | Meaning |
| --- | --- |
| `same_orientation` | Same prompt, answers, and preferred answer |
| `reversed` | Same prompt and answers; preferred answer changed |
| `only_in_old` | Identity appears only in the old revision |
| `only_in_new` | Identity appears only in the new revision |
| `ambiguous` | Repeated prompt, repeated identity, or answers equal after normalization |

A repeated normalized prompt anywhere in either revision makes every identity for that prompt ambiguous. This is intentionally conservative, including cases with distinct answer pairs. Counts describe pair keys; row counts are reported separately because duplicate identities may contain multiple rows. Every row retains its file and zero-based row index. JSONL indexes count physical lines, including blank lines; Parquet indexes count rows.

Hugging Face input requires a full 40-character revision hash. Use `--old-file` and `--new-file` for explicit repository paths; repeat them for shards. Without a file selection, discovery succeeds only when the pinned repository has exactly one supported data file. This avoids silently mixing train and test splits.

```powershell
prefdiff compare Intel/orca_dpo_pairs argilla/distilabel-intel-orca-dpo-pairs --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json --old-revision 624952e3f420ae18d88b31977ee2ea436c833abb --new-revision 0b10ec0df32c919f95126b203c8f5962b6875896 --old-file orca_rlhf.jsonl --new-file data/train-00000-of-00001.parquet
```

Downloads happen only for remote inputs. Once files are local, comparisons need no network. Large datasets are indexed in memory; no claim of out-of-core operation is made.

## Evaluation

All three requested repositories were verified and pinned in [examples/manifest.json](examples/manifest.json). The two evaluation files also have SHA-256 checksums. The scanner maps Intel `question` and Argilla `input` as prompts and consumes only `chosen` and `rejected` alongside them. Parquet reads project these columns. Only `eval/` reads Argilla's original answers and swap markers, after scanning has completed.

Reproduce the full evaluation and benchmark:

```powershell
python -m eval.run --manifest examples/manifest.json --output eval --trials 5
```

The command downloads pinned files and verifies checksums. To reuse local files, add `--old path/to/intel.jsonl --new path/to/argilla.parquet`. Results include precision, recall, eligible-pair counts, unmatched and ambiguous rows, every disagreement, and raw repeated timings. See [eval/RESULTS.md](eval/RESULTS.md), [eval/metrics.json](eval/metrics.json), and [eval/disagreements.csv](eval/disagreements.csv).

The exact answer key has 1,966 swaps, not an assumed 2,000. Results on 12,859 rows in each pinned revision:

| Measure | Result |
| --- | ---: |
| Detected reversals | 1,925 |
| Precision | 100% |
| Recall across all swap markers | 97.9145% |
| Eligible pairs | 12,493 |
| Eligible precision / recall | 100% / 100% |
| Ambiguous rows per revision | 366 |
| Unmatched rows | 0 |

All 41 missed swaps have duplicate prompts. Their answer pairs are individually unique, but the conservative prompt policy abstains. The 366 ambiguous rows comprise 364 repeated-prompt rows and two pairs whose answers are identical after normalization. Eligible recall and all-marker recall are both reported so these misses remain visible. These metrics measure recovery of recorded label changes, not whether an answer is better or factually correct.

## SQL baseline

[baseline/reversals.sql](baseline/reversals.sql) independently implements normalization, keys, duplicate handling, and all five classes. Its small Python wrapper binds mapped local input files:

```powershell
python -m baseline.run path/to/intel.jsonl path/to/argilla.parquet --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json
```

DuckDB runs in process with temporary in-memory tables. Both implementations read the same local files, normalize their own text, and return identical classifications in the evaluation. The benchmark reports complete local scans and comparison with prepared identities separately, using warm-cache repeated trials. SQL is as good at detecting these exact swaps. The tool's useful additions are the loader, source coordinates, explicit ambiguity results, and CLI; this project does not claim better reversal detection than a correct SQL query.

Five-trial medians on the recorded Windows/Python 3.11.18 environment were **1.8534 s for prefdiff and 1.0138 s for SQL** from local files through classifications. Prepared comparison took 0.0788 s and 0.0432 s respectively. SQL was faster on this dataset. Python retains full row references; the baseline materializes keys, classes, and counts, so the outputs have different memory costs. Downloads and answer-key evaluation are excluded from both timings.

## Limits and next step

- Changes beyond whitespace or NFC, including punctuation and paraphrases, create different identities. An edited pair appears as old-only and new-only.
- Duplicate prompts are excluded even when their answer pairs could distinguish them. This costs recall and is a deliberate policy, not a labeling error.
- The example mapping excludes `system` text. It compares question/answer pairs, not complete training conversations. Changing only unmapped fields cannot be detected.
- Equal normalized answers have no orientation. Tie metadata is unavailable to the scanner, so preserved chosen/rejected order remains unchanged.
- Flat text columns are supported now. The pinned downstream mixture has chat-message arrays and requires explicit extraction rules before downstream support is added.
- No fuzzy matching or semantic judgment is performed. SHA-256 collisions are assumed negligible.

Decisions are recorded in [DECISIONS.md](DECISIONS.md). After this checkpoint, the remaining work is the optional downstream check and the JSON/CSV/static HTML report, with old and new rows side by side for reversed pairs.

## Layout

```text
src/prefdiff/   loader, identity, compare, CLI
eval/          answer-key audit, measured results, disagreement coordinates
baseline/      independent DuckDB SQL and runner
tests/         small fixtures and parity checks
examples/      sample rows, column mappings, pinned dataset manifest
```
