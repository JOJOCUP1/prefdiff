# prefdiff

Find preference labels that flipped between dataset revisions and check which downstream datasets retain them.

**Five preference datasets retain at least 100 old-version rows from published preference changes. Three evaluation copies separately retain answers with published corrections.**

These are exact matches at pinned revisions in a bounded audit. They describe stored rows, not independent answer-quality judgments, actual model training or Hub-wide prevalence.

## Tier 1: substantial preference changes

Count only distinct, unambiguous old-version rows from **reversals, chosen-answer changes or answer corrections**. The threshold is 100 rows per dataset. Exclude controls, test fixtures, KTO, all Alpaca `edited` matches and all removals. Keep the existing headline exclusion for incomplete parsing.

| Dataset | Qualifying old-version rows | Change types |
| --- | ---: | --- |
| [jan-hq/bagel_dpo_binarized](https://huggingface.co/datasets/jan-hq/bagel_dpo_binarized/tree/ff445c9e75e127d5867a54258cadfcfbd87a9da2) | 3,670 | chosen_changed: 1,534, reversed: 2,136 |
| [HuggingFaceH4/orca_dpo_pairs](https://huggingface.co/datasets/HuggingFaceH4/orca_dpo_pairs/tree/31c9da6c8e51cf13a141ca1baa5f9f34470f0057) | 1,966 | reversed: 1,966 |
| [Zangs3011/intel_orca_dpo_pairs_ChatML_format](https://huggingface.co/datasets/Zangs3011/intel_orca_dpo_pairs_ChatML_format/tree/74d9b8be1f8bd6211518a8c96b033e27d35577d5) | 1,966 | reversed: 1,966 |
| [mlabonne/chatml_dpo_pairs](https://huggingface.co/datasets/mlabonne/chatml_dpo_pairs/tree/83b4615b4141d3f1b3e68de21f62994d9cfd7e12) | 1,966 | reversed: 1,966 |
| [bunkalab/topic_based_chatml_dpo_pairs](https://huggingface.co/datasets/bunkalab/topic_based_chatml_dpo_pairs/tree/32ba79ccef5ffbd4eac5c7302077a62f5e030638) | 139 | reversed: 139 |

Bagel's nine Alpaca edits are excluded, reducing its count from 3,679 to **3,670**. GenRM is excluded as the documented byte-identical Intel copy control; Sharath is excluded because 11,859 rows cannot be parsed. Bunkalab's 34 duplicate keys still abstain. Counts include all audited splits, including test rows; overlapping copies are not independent sets of corrections.

## Tier 2: evaluation copies with published answer corrections

| Dataset | Old answers with a published correction | Scope |
| --- | ---: | --- |
| [CohereLabs/Global-MMLU](https://huggingface.co/datasets/CohereLabs/Global-MMLU/tree/0e619dbeb34206cd48705a1a0ea7fb21cae09993) | 85 | 85 MMLU-Redux label corrections in `en/test` |
| [meta-math/GSM8K_zh](https://huggingface.co/datasets/meta-math/GSM8K_zh/tree/4a5009abc37cbb2d3fd1a745f80e5ea1405ba9aa) | 10 | 10 GSM8K-Platinum corrections in retained English fields |
| [swulling/gsm8k_chinese](https://huggingface.co/datasets/swulling/gsm8k_chinese/tree/961c39528fe28d424672b44e768d72d5bf089ca2) | 10 | 10 GSM8K-Platinum corrections in retained English fields |

A translation may keep the original English fields on purpose. These matches do not establish an error in translated text or a need to remove evaluation questions. The 110 Platinum removals present in each GSM8K copy are excluded from this tier.

[Tier rules, every positive dataset and the loose-count breakdown](eval/HUB_TIERS.md). [Full audit, zeros, exclusions, source pins and checksums](eval/HUB_AUDIT.md).

PyPI publication is pending (the package endpoint returned 404 on 2026-12-02). From a checkout:

```sh
python -m pip install .
```

After cloning this repository for the example files:

```sh
prefdiff compare examples/old.jsonl examples/new.jsonl \
  --old-mapping examples/simple.mapping.json --new-mapping examples/simple.mapping.json \
  --json summary.json --csv findings.csv --html report.html
```

The package publication status is tracked in [RELEASE.md](RELEASE.md); until publication, install from this checkout with `pip install .`.

| Reference comparison | Measured value |
| --- | ---: |
| Intel to Argilla recorded flips recovered | 1,966 / 1,966 |
| Precision / recall against recorded changes | 100% / 100% |
| Mlabonne reformat retaining original labels | 1,966 |
| Bagel train / test retaining original labels | 1,832 / 94 |
| H4 Orca train / test retaining original labels | 1,890 / 76 |
| H4 UltraFeedback exact reversals between published revisions | 247 |
| SQL classification agreement | 100%; SQL was faster |

Each positive Orca downstream still carries the original labels although a re-rated version exists. These are agreements with dataset revisions, not independent judgments of answer quality. Runs locally with Python 3.11+. No model calls, server, or database service.

The [sample HTML report](https://github.com/JOJOCUP1/prefdiff/blob/main/examples/report.html) shows the first 50 reversed pairs from the pinned Intel/Argilla comparison, with the full comparison and llmat summary counts. The small [JSON summary](examples/report.json) is also committed. Full HTML, CSV, and row-level audit files belong under the ignored `outputs/` directory. Download the sample HTML and open it locally; all text and styling are included in the file.

## Install and try it

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev,eval]'
prefdiff compare examples/old.jsonl examples/new.jsonl --old-mapping examples/simple.mapping.json --new-mapping examples/simple.mapping.json --json summary.json --csv findings.csv --html report.html
python -m pytest -q
```

On macOS/Linux, activate with `source .venv/bin/activate`. For the measured dependency versions, install `requirements.lock` before installing the project: `python -m pip install -r requirements.lock`, then `python -m pip install -e . --no-deps`. The package needs only its base dependencies for in-memory comparisons; DuckDB is available through the evaluation and streaming extras, and pytest through the development extra.

The small example prints one reversal and one unchanged pair. `prefdiff compare --help` lists all options. `--json` writes the summary and unparseable coordinates; `--csv` writes one row per finding with reasons, informational notes, old/new coordinates, and downstream status/coordinates; `--html` writes the self-contained report. The HTML shows each reversed prompt once and the old/new chosen and rejected answers side by side, with downstream badges and a separate ambiguity/unparseable section. Long texts use plain `<details>` elements without truncating the content. No JavaScript or external resources are used.

The existing `--findings-json findings.json` option still saves all classifications and original source text. Output paths must be distinct and cannot overwrite any input or mapping, including symlink/hardlink aliases and downloaded cache files. Existing unrelated output files are replaced. Malformed rows are reported with coordinates and excluded from matching; file-level failures, such as a missing mapped Parquet column, stop the command.

`--html-limit 50` displays the first 50 reversed pairs in deterministic key order while retaining the full summary and exception sections. It requires `--html` and does not limit CSV, JSON, or detection. Omit it for a full HTML report.

## Python API

The CLI uses the same public functions as Python callers:

```python
from prefdiff import compare, check_downstream, check_registry
from prefdiff.report import write_reports

comparison = compare("examples/old.jsonl", "examples/new.jsonl",
                     old_mapping="examples/simple.mapping.json",
                     new_mapping="examples/simple.mapping.json")
mix = check_downstream(comparison, "mix.parquet", mapping="mix.mapping.json")
known = check_registry("mix.parquet", mapping="mix.mapping.json",
                       registry="registry/intel_orca_argilla.jsonl")
print(comparison.summary(), mix.summary(), known.summary())
write_reports(comparison, downstream=mix, html_path="report.html")
```

Each input can also be an iterable of `prefdiff.loader.Record` objects, without a mapping. Hub sources require `revision` and optionally `files`; `compare` uses `old_revision`, `new_revision`, `old_files`, and `new_files`. In-memory calls raise on malformed rows unless given a list as `unparseable` (or `old_unparseable` / `new_unparseable`) to collect their coordinates. Streaming stores parse failures on disk by default. API calls return results and never write reports implicitly. Use `Path` objects for report output paths.

The test matrix covers Ubuntu, Windows and macOS with Python 3.11 and 3.12. Normal tests block network access. Set `PREFDIFF_NETWORK_TESTS=1` to enable tests marked `network`, or enable the network input in the manual GitHub workflow.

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

Downloads happen only for remote inputs. Once files are local, comparisons need no network. The default comparison indexes rows in memory; use the optional streaming mode below for disk-backed operation.

## Evaluation

The reference repositories and tested downstreams are verified and pinned with SHA-256 file checksums in [examples/manifest.json](examples/manifest.json). The scanner maps Intel `question` and Argilla `input` as prompts and consumes only `chosen` and `rejected` alongside them. Parquet reads project these columns. In this pinned comparison, only `eval/` reads Argilla's original answers, swap markers, scores, and the mix's origin field for evaluation; they never enter the scanner's identities.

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

## Additional evaluation

[The synthetic benchmark](eval/SYNTHETIC.md) runs 108 seeded trials across 12 change types, three rates and three seeds, with 500 base rows per trial. Exact matching has **100% precision and 100% recall on eligible exact swaps**. Across all intended swaps, including edited answers and duplicated identities, recall is **71.43%** (3,075 true positives, zero false positives, 1,230 misses). The misses are 615 duplicate-key abstentions and 615 edited-and-swapped events. A difflib baseline that detects raw answer swaps among deleted/inserted lines reaches 57.14% recall with zero false positives; it additionally misses NFC/whitespace variants. This does not change the normalized SQL baseline's equality with exact detection.

[A second real comparison](eval/SECOND_DATASET.md) uses the documented old and corrected revisions of `HuggingFaceH4/ultrafeedback_binarized`, combining only its train/test preference splits. It finds **247 exact reversals**, alongside substantial pair replacement and filtering. A seeded sample of 30 reversals is checked against source text and coordinates. This is a structural swap check, not an independent answer-quality assessment or an exhaustive recall estimate.

```sh
python -m eval.synthetic --rows 500 --seeds 11 29 47 --rates 0.01 0.1 0.3 --output eval
python -m eval.second_dataset --manifest examples/manifest.json --cache-dir .cache/huggingface
```

## SQL baseline

[baseline/reversals.sql](baseline/reversals.sql) independently implements normalization, keys, duplicate handling, and all five classes. Its small Python wrapper binds mapped local input files:

```powershell
python -m baseline.run path/to/intel.jsonl path/to/argilla.parquet --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json
```

DuckDB runs in process with temporary in-memory tables. Both implementations read the same local files, normalize their own text, and return identical classifications in the evaluation. The benchmark reports complete local scans and comparison with prepared identities separately, using warm-cache repeated trials. SQL is as good at detecting these exact swaps. The tool's useful additions are the loader, source coordinates, explicit ambiguity results, and CLI; this project does not claim better reversal detection than a correct SQL query.

Five-trial medians on the recorded Windows/Python 3.11.18 environment were **1.9438 s for prefdiff and 1.2029 s for SQL** from local files through classifications. Prepared comparison took 0.0688 s and 0.0354 s respectively. SQL was faster on this dataset. Python retains full row references; the baseline materializes keys, classes, and counts, so the outputs have different memory costs. Downloads, answer-key evaluation, downstream checks, and report writing are outside this comparison benchmark. The report and downstream workflow are the additions beyond that baseline query.

## Downstream mix

To check a dataset without downloading the reference revisions, use the [hash-only registry](registry/README.md):

```sh
prefdiff check-registry data.parquet --mapping mapping.json --registry registry/intel_orca_argilla.jsonl --json summary.json --csv findings.csv --html report.html
```

Hub inputs use `--revision` and repeatable `--file`. The same four downstream statuses and overwrite protections apply. Registry reports display observed text, expected old/new chosen hashes and coordinates; the registry itself contains no answer text. `--html-limit 50` limits matched cards only. [Registry validation](eval/registry_validation.json) reproduces the three pinned checks below. "Reversed" means disagreement with Argilla's LLM-based re-rating, not objective error.

Add `--downstream`, `--downstream-mapping`, and a full `--downstream-revision` for a Hub input. Local JSONL/Parquet inputs do not need a revision. `--downstream-file` selects repository files just like the old/new options.

For message arrays, use this explicit mapping:

```json
{"chosen": "chosen", "rejected": "rejected", "extraction": "chat_last_turn"}
```

Both arrays must contain objects with string `role` and `content` fields, end with an assistant message, and contain a preceding user message. The prompt is the last user content before the final assistant; the answer is the final assistant content. Both extracted prompts must agree after NFC/whitespace normalization. The prompt column is omitted because it is derived. Earlier history, system messages, and the mix's scalar prompt column are excluded. Rows outside this rule are unparseable and retain their original file and row index; they are never repaired or guessed.

The explicit `chatml_prompt` mode handles the documented `mlabonne/chatml_dpo_pairs` text serialization:

```json
{"prompt":"prompt","chosen":"chosen","rejected":"rejected","extraction":"chatml_prompt"}
```

It requires one optional system block, one user block, and a final assistant prefix in the prompt column. Each answer must end in the exact `<|im_end|>\n` suffix. Only these wrappers are removed; malformed framing, extra turns, and embedded reserved delimiters are unparseable. No arbitrary string cleanup or fuzzy extraction is attempted.

On all 54,176 rows of the pinned `llmat/dpo-orpo-mix-50k`:

| Reversed-pair status | Count |
| --- | ---: |
| `contains_old_orientation` | 0 |
| `contains_new_orientation` | 207 |
| `not_present` | 1,759 |
| `ambiguous` | 0 |

There were zero unparseable mix rows. This mix explicitly uses cleaned Argilla data, so its zero old-orientation count is expected by construction. It is an extraction control, not evidence that old labels were found or eliminated downstream. Selecting `origin == "intel_orca"` gives **3,961 rows, all 3,961 matching Argilla keys and orientation**, including unchanged and equal-answer pairs. No extraction correction was needed.

Of the **1,759 absent reversals**, **1,130** have chosen score below 9, **3** are GSM8K rows, and **626** pass the stated chosen-score/GSM8K filter. None are ties; the actual slice retains 3,406 ties. All remaining 626 have the other answer's rating below 9. Requiring **both ratings >=9 and no GSM8K** reconstructs the entire observed 3,961-key slice exactly. Thus **626 are unexplained by the documented filter; zero are unexplained by this stricter, inferred predicate**. Matching the data does not prove the unpublished construction process. [eval/DOWNSTREAM.md](eval/DOWNSTREAM.md) includes complete counts and this distinction; [eval/mix_audit.json](eval/mix_audit.json) contains the set checks and coordinate examples.

A duplicate matching key is ambiguous even if every copy has the same orientation. `not_present` refers to parsed exact identities; it does not rule out edited or differently contextualized versions. The compact [eval/downstream_metrics.json](eval/downstream_metrics.json) retains count and coordinate examples. Full per-key results go to ignored outputs.

### Downstreams retaining original labels

A bounded Hub API/card search selected an explicit Intel reformat, a byte-identical copy control, and a mixture with measured original-content overlap. All files and split selections are pinned in the manifest.

| Dataset | Rows checked | Old orientation among the 1,966 reversals | New | Absent |
| --- | ---: | ---: | ---: | ---: |
| `mlabonne/chatml_dpo_pairs` | 12,859 | 1,966 | 0 | 0 |
| `jan-hq/bagel_dpo_binarized` | 59,406 | 1,926 | 0 | 40 |
| `GenRM/orca_dpo_pairs-Intel` | 12,859 | 1,966 | 0 | 0 |

All three checks have zero ambiguous or unparseable matches. Bagel's total includes train and test: **1,832** old-orientation pairs are in its 56,435-row training split and **94** in its 2,971-row test split. Its card lacks a source recipe; Intel lineage is inferred from 12,651 exact original pair keys and orientations, not asserted as documented provenance. Mlabonne's card explicitly names Intel and gives preprocessing code. GenRM's JSONL checksum is identical to Intel's, so its result is a copy control. These counts establish stored labels, not actual model training or independent answer quality.

See [eval/DOWNSTREAM.md](eval/DOWNSTREAM.md) for all six candidates, pinned revisions, evidence, selection reasons, and results; [eval/original_downstreams.json](eval/original_downstreams.json) stores compact measurements and coordinate examples.

Reproduce the downstream evaluation:

```powershell
python -m eval.downstream --manifest examples/manifest.json --cache-dir .cache/huggingface --output outputs/downstream
python -m eval.audit_mix --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/mix_audit.json --details-directory outputs/mix_audit
python -m eval.original_downstreams --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/original_downstreams.json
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

## Audit

The expanded registry audit covers seven selected downstreams. Every file and split is pinned with a checksum. The same 1,966 registry keys are checked independently for each split.

| Dataset | Split | Rows | Old | New | Not present | Ambiguous | Unparseable |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `mlabonne/chatml_dpo_pairs` | `train` | 12,859 | 1,966 | 0 | 0 | 0 | 0 |
| `jan-hq/bagel_dpo_binarized` | `test` | 2,971 | 94 | 0 | 1,872 | 0 | 0 |
| `jan-hq/bagel_dpo_binarized` | `train` | 56,435 | 1,832 | 0 | 134 | 0 | 0 |
| `GenRM/orca_dpo_pairs-Intel` | `train` | 12,859 | 1,966 | 0 | 0 | 0 | 0 |
| `HuggingFaceH4/orca_dpo_pairs` | `train_prefs` | 12,359 | 1,890 | 0 | 76 | 0 | 0 |
| `HuggingFaceH4/orca_dpo_pairs` | `test_prefs` | 500 | 76 | 0 | 1,890 | 0 | 0 |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | `train` | 12,859 | 1,966 | 0 | 0 | 0 | 0 |
| `bunkalab/topic_based_chatml_dpo_pairs` | `train` | 2,084 | 139 | 0 | 1,793 | 34 | 0 |

Sharath is excluded from the headline comparison because column meanings change after row 999: 11,859 rows cannot be parsed reliably. Its historical partial-coverage counts remain in eval/DOWNSTREAM.md; no column rotation is guessed. Bunkalab has repeated identities, so 34 registry keys abstain as ambiguous. H4 and Zangs have exact content overlap, without a source recipe in their cards. GenRM is a byte-identical copy control. These counts describe disagreement with Argilla's LLM-based re-rating, not objective errors. See [the full audit](eval/DOWNSTREAM.md#audit) for search bounds, provenance, format diagnostics and reproduction commands.

Explicit mappings for additional formats are [end_tokens.mapping.json](examples/end_tokens.mapping.json) (an optional system prefix, a question ending in `<|endoftext|>`, and answer end tokens) and [zangs.mapping.json](examples/zangs.mapping.json) (complete ChatML messages). Malformed framing is unparseable. Bunkalab's zipped CSV is read by the evaluation transport, not by implicit CLI format guessing.

## Scores and full chat context

Score columns are opt-in and must be mapped together:

```json
{"prompt":"prompt","chosen":"answer_a","rejected":"answer_b","chosen_score":"score_a","rejected_score":"score_b"}
```

The higher score determines preference, even if it is in the nominal rejected column. Loaded answers and scores are reordered together so reports show that preferred answer as chosen; source coordinates still refer to the original row. Equal scores are ambiguous with a `tied_scores` reason. Missing, nonnumeric or nonfinite mapped scores are unparseable. Unmapped scores remain ignored, including in the pinned Intel/Argilla evaluation. The short independent SQL baseline accepts unscored flat mappings only; it rejects unsupported mappings rather than silently dropping their meaning.

For message arrays, `"context":"full"` in a `chat_last_turn` mapping, or `compare --full-context`, hashes all role/content messages before the final assistant, including system messages. Roles and normalized content are serialized as a canonical JSON array, preserving message boundaries. Both answer histories must agree. Last-turn extraction remains the default. The known Orca registry uses question-only identities, so a full-context identity is not interchangeable with that registry.

## Optional fuzzy matching

`compare --fuzzy` adds `edited_and_reversed` and `edited_same` candidates after exact matching. The prompt and one answer must match exactly after normalization; the other answer must pass normalized Levenshtein similarity. Both directions must have a unique candidate. The default threshold is 0.9; set `--fuzzy-threshold 0.8` explicitly to loosen it. Prompt edits, two-answer edits and multiple plausible matches remain unmatched. A merged finding uses the old key and records its new key and similarity in notes; counts describe findings after those merges.

**Fuzzy matches can be false positives.** In [the measured benchmark](eval/FUZZY.md), threshold 0.8 raises original-suite recall from 71.43% to 85.71% with zero false positives. Default 0.9 does not recover its longer appended edits. An additional artificial near-replacement challenge yields 615 true positives and 615 false positives for edited reversals (50% precision), illustrating that similar text does not prove common lineage. This artificial prevalence is not a real-world precision estimate. Exact matching retains zero false positives in both suites. Fuzzy candidates have a separate HTML section and never enter the exact registry or downstream reversal check.

## Streaming comparison

```sh
pip install 'prefdiff[stream]'
prefdiff compare old.parquet new.parquet --old-mapping mapping.json --new-mapping mapping.json --streaming --memory-limit 128MB --json outputs/summary.json --csv outputs/findings.csv --html outputs/report.html
```

The loader feeds Arrow batches into temporary on-disk DuckDB tables. CSV and parse-failure output are streamed. HTML defaults to 50 reversed cards while retaining full counts and exception sections; use `--html-limit` to set the card count. `--temp-dir` selects the parent of the temporary database. The engine memory limit is not a total-process RSS limit: Arrow, Python and the largest duplicate-identity group also consume memory. Extremely large duplicate groups can still be expensive. Streaming cannot be combined with fuzzy matching, a downstream input or `--findings-json`; use CSV for all findings. Full data and temporary files remain outside Git. See [the scale measurement](eval/SCALE.md) for the actual two-million-row run and its scope.

The Python API returns a context manager in streaming mode:

```python
from prefdiff import compare
with compare("old.parquet", "new.parquet", old_mapping="mapping.json",
             new_mapping="mapping.json", streaming=True) as result:
    print(result.summary())
    for finding in result.iter_findings(classification="reversed", limit=50):
        print(finding.key)
```

Omit Python unparseable collectors for disk-only issue storage; supplying a list deliberately retains those issues in caller memory.

## GitHub Action

[action.yml](action.yml) compares two full revisions of one Hub dataset, writes a job summary and can post the counts on the triggering PR. See [the action example](docs/action.md) for mappings, file selections, permissions and report artifacts. Ordinary CI is offline; the manual workflow's network switch also runs an end-to-end action smoke test.

## Training experiment

[The DPO experiment](experiments/dpo_effect/README.md) compares a pinned Qwen2.5 0.5B model with LoRA on all 12,859 original Intel rows against the same rows with only the 1,966 registry pairs flipped. System text, data order and hyperparameters are preserved within each of three paired seeds. It evaluates implicit DPO reward preference accuracy on a pinned external RewardBench split after exact prompt-overlap filtering, with a paired-seed confidence interval.

**Status: not run.** This machine has Intel integrated graphics and no usable CUDA training environment. The preflight stopped before downloading model weights or starting training. No accuracy or training-effect result is claimed. [RESULTS.md](experiments/dpo_effect/RESULTS.md) records the limitation and the recipe documents installation, assumptions and expected resource costs.

After installing the separate experiment requirements on a CUDA machine, run:

```sh
python -m experiments.dpo_effect.run
```

Training is separate from the CLI; ordinary comparisons never load a model.

## Limits

- In default exact mode, changes beyond whitespace or NFC create different identities. An edited pair appears as old-only and new-only. Optional fuzzy results are heuristic and can confuse replacements with edits.
- Duplicate pair keys are excluded even when all duplicate rows agree on orientation. Repeated prompts with different pairs remain eligible.
- The example mapping excludes `system` text. It compares question/answer pairs, not complete training conversations. Changing only unmapped fields cannot be detected.
- Equal normalized answers have no orientation. Explicit mapped equal scores also abstain. Without score mappings, tie metadata is ignored and preserved chosen/rejected order remains unchanged.
- Default chat-array extraction compares the last user/assistant turn. Use full context when earlier history matters. The strict serialized ChatML rules still support one user turn only.
- Unparseable rows never produce keys. If any occur, absence claims apply only to parsed rows; the JSON and HTML list each excluded coordinate.
- No semantic or answer-quality judgment is performed. SHA-256 collisions are assumed negligible. Registry hits establish revision agreement, not whether a model used the row.

Decisions are recorded in [DECISIONS.md](DECISIONS.md). These are label-agreement and exact-identity checks, not independent judgments of answer quality.

The [longer write-up](docs/blog_post.md) covers the method, audit results and limits. [Launch drafts](https://github.com/JOJOCUP1/prefdiff/tree/main/launch) are saved for manual posting; no launch posts have been submitted.

## Layout

```text
src/prefdiff/   loading, comparison, registry/downstream checks, reports, API and CLI
eval/          answer-key audit, downstream evaluation, timings and coordinates
baseline/      independent DuckDB SQL and runner
tests/         small fixtures and parity checks
examples/      sample rows, column mappings, pinned manifest and 50-pair report
registry/      hash-only known reversals and dataset card
experiments/   paired DPO recipe and unrun experiment status
docs/          action usage and longer write-up
launch/        unposted launch drafts
outputs/       ignored full reports and detailed audit outputs
```

## Loose inventory count

**22 of 43 audited datasets have at least one old-version match when every registered change type is included.** This historical inventory count is deliberately broader than the two tiers above. Of 127 candidates, 50 were audited (including seven reference controls), 20 were unreadable and 57 were excluded. The denominator of 43 excludes the seven reference controls but includes GenRM; Tier 1 also excludes that documented copy control.

The 22 positives partition as follows; these groups do not overlap:

| Group | Datasets | What contributes |
| --- | ---: | --- |
| Tier 1 | 5 | At least 100 qualifying rows with complete parsing |
| Tier 2 | 3 | Published answer corrections in evaluation copies; GSM8K also retains source removals |
| Copy control | 1 | GenRM's 1,966 reversals in a byte-identical Intel file |
| Incomplete parsing | 1 | Sharath's 138 parsed reversals; 11,859 unparseable rows |
| Test fixture | 1 | `HuggingFaceH4/testing_alpaca_small`: 105 Alpaca edits |
| KTO | 1 | 70 chosen-answer changes and 35 Alpaca edits in positive completions |
| Below the 100-row threshold | 4 | 4, 28, 29 and 33 qualifying rows |
| Alpaca edits only | 5 | 25 matches total, including TRL's 15; output changes are not established corrections |
| Removal overlap only | 1 | One TruthfulQA question in `vicgalle/alpaca-gpt4` |

Six of the positives have only **1–4 old-version rows**: llmat and Mlabonne's ORPO/DPO mix (one each), the two YYYYYYibo UltraFeedback copies (four each), MMLU-Pro (four), and vicgalle (one). These small overlaps, formatting/wording edits, removals and the fixture are reasons to keep the loose count out of the headline. [Exact dataset names and disjoint accounting](eval/HUB_TIERS.md#loose-inventory-count).

**TRL has 15 cross-registry Alpaca `edited` overlaps:** six punctuation/quotation changes, one added preface, and eight wording/content rewrites. TRL has **zero old UltraFeedback matches**, all **1,981 fixed non-removal matches**, and the same **63,135 normalized preference identities** as the pinned newer H4 revision. Those 15 output overlaps do not establish retained superseded UltraFeedback labels. The scanner and registry are unchanged; all 15 remain visible in the loose inventory. [Review of every match, with coordinates](eval/TRL_EDITS.md).

## Known changes, doctor and proposals

The bundled hash-only catalog has five source families: Orca (1,966 reversals),
UltraFeedback (247 reversals, 1,734 chosen-answer changes and 793 TruthfulQA-linked
removals), Alpaca (47,399 output edits), GSM8K (10 corrections and 110 removals),
and MMLU (85 explicit single-choice corrections). No whole requested registry
was skipped; unreliable subsets and source-license discrepancies are recorded
in [KNOWN_FIXES.md](eval/KNOWN_FIXES.md). Edits and removals are not all preference
flips, and a source-specific deletion is not a universal recommendation.

```sh
prefdiff doctor data.parquet --json outputs/doctor.json --csv outputs/doctor.csv --html outputs/doctor.html
prefdiff propose data.parquet --output-dir outputs/proposal
```

[Formats, coordinates and abstentions](docs/doctor.md) include plain and zipped
CSV, chat messages and multiple-choice rows. Negative KTO labels never count as
positive answers. [The KTO extraction check](eval/KTO_CHECK.md) records the
counterexamples caught during this audit and the corrected totals. Proposals
never upload data, require a new output directory, and need `--include-removals`
for source-specific deletions. The prepared GenRM and Zangs copies each update
1,966 rows and leave zero unambiguous old-version matches; their PRs are not posted.

`prefdiff.warn_if_superseded(train_dataset)` provides an advisory warning and
returns the doctor result. See the [TRL example](examples/trl_check.py).
The optional [Space watcher](bot/README.md) is prepared but not deployed; free
CPU Spaces sleep and account eligibility must be checked. It does not provide
guaranteed continuous monitoring. No core CLI operation requires that service.

[Open the three-seed Colab notebook](https://colab.research.google.com/github/JOJOCUP1/prefdiff/blob/main/experiments/dpo_effect/colab.ipynb)
for the pinned T4 recipe. It supports retaining completed arms after interruption.
It has not been run on a GPU here; training effects and completion time remain
unmeasured. Publication status and exact remaining commands are in [RELEASE.md](RELEASE.md).
