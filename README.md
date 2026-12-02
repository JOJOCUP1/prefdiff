# prefdiff

Find examples whose chosen and rejected answers swapped between two preference dataset revisions, even when row order or IDs changed. Check whether a downstream mix contains those pairs, then share a readable report with exact source coordinates. Runs locally with Python 3.11. No model calls, server, or database service.

The [sample HTML report](examples/report.html) shows the first 50 reversed pairs from the pinned Intel/Argilla comparison, with the full comparison and llmat summary counts. The small [JSON summary](examples/report.json) is also committed. Full HTML, CSV, and row-level audit files belong under the ignored `outputs/` directory. Download the sample HTML and open it locally; all text and styling are included in the file.

## Install and try it

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev,eval]'
prefdiff compare examples/old.jsonl examples/new.jsonl --old-mapping examples/simple.mapping.json --new-mapping examples/simple.mapping.json --json summary.json --csv findings.csv --html report.html
python -m pytest -q
```

On macOS/Linux, activate with `source .venv/bin/activate`. For the measured dependency versions, install `requirements.lock` before installing the project: `python -m pip install -r requirements.lock`, then `python -m pip install -e . --no-deps`. The package needs only its base dependencies for comparisons; DuckDB and pytest are evaluation/development extras.

The small example prints one reversal and one unchanged pair. `prefdiff compare --help` lists all options. `--json` writes the summary and unparseable coordinates; `--csv` writes one row per finding with reasons, informational notes, old/new coordinates, and downstream status/coordinates; `--html` writes the self-contained report. The HTML shows each reversed prompt once and the old/new chosen and rejected answers side by side, with downstream badges and a separate ambiguity/unparseable section. Long texts use plain `<details>` elements without truncating the content. No JavaScript or external resources are used.

The existing `--findings-json findings.json` option still saves all classifications and original source text. Output paths must be distinct and cannot overwrite any input or mapping, including symlink/hardlink aliases and downloaded cache files. Existing unrelated output files are replaced. Malformed rows are reported with coordinates and excluded from matching; file-level failures, such as a missing mapped Parquet column, stop the command.

`--html-limit 50` displays the first 50 reversed pairs in deterministic key order while retaining the full summary and exception sections. It requires `--html` and does not limit CSV, JSON, or detection. Omit it for a full HTML report.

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
| `ambiguous` | Repeated pair key within a revision, or answers equal after normalization |

A repeated normalized prompt is an informational note, not an ambiguity reason. The key already includes both answers, so different answer pairs for one prompt can be matched exactly. Repeated pair keys within a revision remain ambiguous and are never paired by row order or ID. Counts describe pair keys; row counts are reported separately because duplicate identities may contain multiple rows. Every row retains its file and zero-based row index. JSONL indexes count physical lines, including blank lines; Parquet indexes count rows.

Hugging Face input requires a full 40-character revision hash. Use `--old-file` and `--new-file` for explicit repository paths; repeat them for shards. Without a file selection, discovery succeeds only when the pinned repository has exactly one supported data file. This avoids silently mixing train and test splits.

```powershell
prefdiff compare Intel/orca_dpo_pairs argilla/distilabel-intel-orca-dpo-pairs --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json --old-revision 624952e3f420ae18d88b31977ee2ea436c833abb --new-revision 0b10ec0df32c919f95126b203c8f5962b6875896 --old-file orca_rlhf.jsonl --new-file data/train-00000-of-00001.parquet
```

Downloads happen only for remote inputs. Once files are local, comparisons need no network. Large datasets are indexed in memory; no claim of out-of-core operation is made.

## Evaluation

All three requested repositories were verified and pinned with SHA-256 file checksums in [examples/manifest.json](examples/manifest.json). The scanner maps Intel `question` and Argilla `input` as prompts and consumes only `chosen` and `rejected` alongside them. Parquet reads project these columns. Only `eval/` reads Argilla's original answers and swap markers, after scanning has completed.

Reproduce the full evaluation and benchmark:

```powershell
python -m eval.run --manifest examples/manifest.json --output eval --trials 5
```

The command downloads pinned files and verifies checksums. To reuse local files, add `--old path/to/intel.jsonl --new path/to/argilla.parquet`. Results include precision, recall, eligible-pair counts, unmatched and ambiguous rows, every disagreement, and raw repeated timings. See [eval/RESULTS.md](eval/RESULTS.md), [eval/metrics.json](eval/metrics.json), and [eval/disagreements.csv](eval/disagreements.csv).

The exact answer key has 1,966 swaps, not an assumed 2,000. Results on 12,859 rows in each pinned revision:

| Measure | Result |
| --- | ---: |
| Detected reversals | 1,966 |
| Precision | 100% |
| Recall across all swap markers | 100% |
| Eligible pairs | 12,857 |
| Eligible precision / recall | 100% / 100% |
| Ambiguous rows per revision | 2 |
| Unmatched rows | 0 |

The earlier prompt-level rule missed 41 swaps despite their individually unique pair keys. Treating repeated prompts as notes recovers all 41 without a false positive. The two remaining ambiguous rows have answers identical after normalization. Both eligible and all-marker precision/recall are 100%, with zero disagreements. These metrics measure recovery of recorded label changes, not whether an answer is better or factually correct.

## SQL baseline

[baseline/reversals.sql](baseline/reversals.sql) independently implements normalization, keys, duplicate handling, and all five classes. Its small Python wrapper binds mapped local input files:

```powershell
python -m baseline.run path/to/intel.jsonl path/to/argilla.parquet --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json
```

DuckDB runs in process with temporary in-memory tables. Both implementations read the same local files, normalize their own text, and return identical classifications in the evaluation. The benchmark reports complete local scans and comparison with prepared identities separately, using warm-cache repeated trials. SQL is as good at detecting these exact swaps. The tool's useful additions are the loader, source coordinates, explicit ambiguity results, and CLI; this project does not claim better reversal detection than a correct SQL query.

Five-trial medians on the recorded Windows/Python 3.11.18 environment were **1.9438 s for prefdiff and 1.2029 s for SQL** from local files through classifications. Prepared comparison took 0.0688 s and 0.0354 s respectively. SQL was faster on this dataset. Python retains full row references; the baseline materializes keys, classes, and counts, so the outputs have different memory costs. Downloads, answer-key evaluation, downstream checks, and report writing are outside this comparison benchmark. The report and downstream workflow are the additions beyond that baseline query.

## Downstream mix

Add `--downstream`, `--downstream-mapping`, and a full `--downstream-revision` for a Hub input. Local JSONL/Parquet inputs do not need a revision. `--downstream-file` selects repository files just like the old/new options.

For message arrays, use this explicit mapping:

```json
{"chosen": "chosen", "rejected": "rejected", "extraction": "chat_last_turn"}
```

Both arrays must contain objects with string `role` and `content` fields, end with an assistant message, and contain a preceding user message. The prompt is the last user content before the final assistant; the answer is the final assistant content. Both extracted prompts must agree after NFC/whitespace normalization. The prompt column is omitted because it is derived. Earlier history, system messages, and the mix's scalar prompt column are excluded. Rows outside this rule are unparseable and retain their original file and row index; they are never repaired or guessed.

On all 54,176 rows of the pinned `llmat/dpo-orpo-mix-50k`:

| Reversed-pair status | Count |
| --- | ---: |
| `contains_old_orientation` | 0 |
| `contains_new_orientation` | 207 |
| `not_present` | 1,759 |
| `ambiguous` | 0 |

There were zero unparseable mix rows. All 207 exact matches use the cleaned orientation. A duplicate matching key is ambiguous even if every copy has the same orientation. `not_present` means the extracted identity was not found among parsed rows; it does not rule out edited or differently contextualized versions. See [eval/DOWNSTREAM.md](eval/DOWNSTREAM.md) and the compact [eval/downstream_metrics.json](eval/downstream_metrics.json) for counts and coordinate examples. Full per-key results are written to the ignored output directory.

Reproduce the downstream evaluation:

```powershell
python -m eval.downstream --manifest examples/manifest.json --cache-dir .cache/huggingface --output outputs/downstream
```

Generate all three full reports without adding them to Git:

```powershell
prefdiff compare Intel/orca_dpo_pairs argilla/distilabel-intel-orca-dpo-pairs `
  --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json `
  --old-revision 624952e3f420ae18d88b31977ee2ea436c833abb `
  --new-revision 0b10ec0df32c919f95126b203c8f5962b6875896 `
  --old-file orca_rlhf.jsonl --new-file data/train-00000-of-00001.parquet `
  --downstream llmat/dpo-orpo-mix-50k --downstream-mapping examples/downstream.mapping.json `
  --downstream-revision d1eec72c709d5b1cde9ca47aae6b39934f8dab01 `
  --downstream-file data/train-00000-of-00001.parquet --cache-dir .cache/huggingface `
  --json outputs/full/report.json --csv outputs/full/report.csv --html outputs/full/report.html
```

The line continuations above are PowerShell syntax. Join the lines or use your shell's continuation syntax elsewhere. To refresh the committed sample, use the same input options with `--html examples/report.html --html-limit 50` instead of the full-output flags. Earlier full reports remain in Git history; removal from the current checkout uses normal commits, without rewriting history.

## Limits

- Changes beyond whitespace or NFC, including punctuation and paraphrases, create different identities. An edited pair appears as old-only and new-only.
- Duplicate pair keys are excluded even when all duplicate rows agree on orientation. Repeated prompts with different pairs remain eligible.
- The example mapping excludes `system` text. It compares question/answer pairs, not complete training conversations. Changing only unmapped fields cannot be detected.
- Equal normalized answers have no orientation. Tie metadata is unavailable to the scanner, so preserved chosen/rejected order remains unchanged.
- Chat extraction compares the last user/assistant turn, not the full conversation. Earlier context changes can therefore be invisible to this identity.
- Unparseable rows never produce keys. If any occur, absence claims apply only to parsed rows; the JSON and HTML list each excluded coordinate.
- No fuzzy matching or semantic judgment is performed. SHA-256 collisions are assumed negligible.

Decisions are recorded in [DECISIONS.md](DECISIONS.md). These are label-agreement and exact-identity checks, not independent judgments of answer quality.

## Layout

```text
src/prefdiff/   loader, identity, compare, downstream, report, CLI
eval/          answer-key audit, downstream evaluation, timings and coordinates
baseline/      independent DuckDB SQL and runner
tests/         small fixtures and parity checks
examples/      sample rows, column mappings, pinned manifest and 50-pair report
outputs/       ignored full reports and detailed audit outputs
```
