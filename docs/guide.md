# Usage guide

Use Python 3.11 or newer. [Install the package or set up a source checkout](installation.md) first. Commands below run from a source checkout when they use `examples/`, `eval/` or `experiments/`; these files are not installed with the CLI. Replace sample data paths with your own files. All command blocks show macOS/Linux (bash) first and Windows (PowerShell) second.

## Python API

The CLI uses the same public functions as Python callers:

```python
from pathlib import Path
from prefdiff import compare, check_downstream, check_registry
from prefdiff.report import write_reports

comparison = compare("examples/old.jsonl", "examples/new.jsonl",
                     old_mapping="examples/simple.mapping.json",
                     new_mapping="examples/simple.mapping.json")
mix = check_downstream(comparison, "mix.parquet", mapping="mix.mapping.json")
known = check_registry("mix.parquet", mapping="mix.mapping.json",
                       registry="registry/intel_orca_argilla.jsonl")
print(comparison.summary(), mix.summary(), known.summary())
write_reports(comparison, downstream=mix, html_path=Path("report.html"))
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

macOS/Linux (bash):

```bash
prefdiff compare Intel/orca_dpo_pairs argilla/distilabel-intel-orca-dpo-pairs --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json --old-revision 624952e3f420ae18d88b31977ee2ea436c833abb --new-revision 0b10ec0df32c919f95126b203c8f5962b6875896 --old-file orca_rlhf.jsonl --new-file data/train-00000-of-00001.parquet
```

Windows (PowerShell):

```powershell
prefdiff compare Intel/orca_dpo_pairs argilla/distilabel-intel-orca-dpo-pairs --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json --old-revision 624952e3f420ae18d88b31977ee2ea436c833abb --new-revision 0b10ec0df32c919f95126b203c8f5962b6875896 --old-file orca_rlhf.jsonl --new-file data/train-00000-of-00001.parquet
```

Downloads happen only for remote inputs. Once files are local, comparisons need no network. The default comparison indexes rows in memory; use the optional streaming mode below for disk-backed operation.


## Downstream mix

To check a dataset without downloading the reference revisions, use the [hash-only registry](../registry/README.md):

macOS/Linux (bash):

```bash
prefdiff check-registry data.parquet --mapping mapping.json --registry registry/intel_orca_argilla.jsonl --json summary.json --csv findings.csv --html report.html
```

Windows (PowerShell):

```powershell
prefdiff check-registry data.parquet --mapping mapping.json --registry registry/intel_orca_argilla.jsonl --json summary.json --csv findings.csv --html report.html
```

Hub inputs use `--revision` and repeatable `--file`. The same four downstream statuses and overwrite protections apply. Registry reports display observed text, expected old/new chosen hashes and coordinates; the registry itself contains no answer text. `--html-limit 50` limits matched cards only. [Registry validation](../eval/registry_validation.json) reproduces the three pinned checks below. "Reversed" means disagreement with Argilla's LLM-based re-rating, not objective error.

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

Of the **1,759 absent reversals**, **1,130** have chosen score below 9, **3** are GSM8K rows, and **626** pass the stated chosen-score/GSM8K filter. None are ties; the actual slice retains 3,406 ties. All remaining 626 have the other answer's rating below 9. Requiring **both ratings >=9 and no GSM8K** reconstructs the entire observed 3,961-key slice exactly. Thus **626 are unexplained by the documented filter; zero are unexplained by this stricter, inferred predicate**. Matching the data does not prove the unpublished construction process. [eval/DOWNSTREAM.md](downstream.md) includes complete counts and this distinction; [eval/mix_audit.json](../eval/mix_audit.json) contains the set checks and coordinate examples.

A duplicate matching key is ambiguous even if every copy has the same orientation. `not_present` refers to parsed exact identities; it does not rule out edited or differently contextualized versions. The compact [eval/downstream_metrics.json](../eval/downstream_metrics.json) retains count and coordinate examples. Full per-key results go to ignored outputs.

### Downstreams retaining original labels

A bounded Hub API/card search selected an explicit Intel reformat, a byte-identical copy control, and a mixture with measured original-content overlap. All files and split selections are pinned in the manifest.

| Dataset | Rows checked | Old orientation among the 1,966 reversals | New | Absent |
| --- | ---: | ---: | ---: | ---: |
| `mlabonne/chatml_dpo_pairs` | 12,859 | 1,966 | 0 | 0 |
| `jan-hq/bagel_dpo_binarized` | 59,406 | 1,926 | 0 | 40 |
| `GenRM/orca_dpo_pairs-Intel` | 12,859 | 1,966 | 0 | 0 |

All three checks have zero ambiguous or unparseable matches. Bagel's total includes train and test: **1,832** old-orientation pairs are in its 56,435-row training split and **94** in its 2,971-row test split. Its card lacks a source recipe; Intel lineage is inferred from 12,651 exact original pair keys and orientations, not asserted as documented provenance. Mlabonne's card explicitly names Intel and gives preprocessing code. GenRM's JSONL checksum is identical to Intel's, so its result is a copy control. These counts establish stored labels, not actual model training or independent answer quality.

See [eval/DOWNSTREAM.md](downstream.md) for all six candidates, pinned revisions, evidence, selection reasons, and results; [eval/original_downstreams.json](../eval/original_downstreams.json) stores compact measurements and coordinate examples.

Reproduce the downstream evaluation:

macOS/Linux (bash):

```bash
python -m eval.downstream --manifest examples/manifest.json --cache-dir .cache/huggingface --output outputs/downstream
python -m eval.audit_mix --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/mix_audit.json --details-directory outputs/mix_audit
python -m eval.original_downstreams --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/original_downstreams.json
```

Windows (PowerShell):

```powershell
python -m eval.downstream --manifest examples/manifest.json --cache-dir .cache/huggingface --output outputs/downstream
python -m eval.audit_mix --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/mix_audit.json --details-directory outputs/mix_audit
python -m eval.original_downstreams --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/original_downstreams.json
```

Generate all three full reports without adding them to Git:

macOS/Linux (bash):

```bash
prefdiff compare Intel/orca_dpo_pairs argilla/distilabel-intel-orca-dpo-pairs \
  --old-mapping examples/old.mapping.json --new-mapping examples/new.mapping.json \
  --old-revision 624952e3f420ae18d88b31977ee2ea436c833abb \
  --new-revision 0b10ec0df32c919f95126b203c8f5962b6875896 \
  --old-file orca_rlhf.jsonl --new-file data/train-00000-of-00001.parquet \
  --downstream llmat/dpo-orpo-mix-50k --downstream-mapping examples/downstream.mapping.json \
  --downstream-revision d1eec72c709d5b1cde9ca47aae6b39934f8dab01 \
  --downstream-file data/train-00000-of-00001.parquet --cache-dir .cache/huggingface \
  --json outputs/full/report.json --csv outputs/full/report.csv --html outputs/full/report.html
```

Windows (PowerShell):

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

To refresh the committed sample, use the same input options with `--html examples/report.html --html-limit 50` instead of the full-output flags. Earlier full reports remain in Git history; removal from the current checkout uses normal commits, without rewriting history.


## Scores and full chat context

Score columns are opt-in and must be mapped together:

```json
{"prompt":"prompt","chosen":"answer_a","rejected":"answer_b","chosen_score":"score_a","rejected_score":"score_b"}
```

The higher score determines preference, even if it is in the nominal rejected column. Loaded answers and scores are reordered together so reports show that preferred answer as chosen; source coordinates still refer to the original row. Equal scores are ambiguous with a `tied_scores` reason. Missing, nonnumeric or nonfinite mapped scores are unparseable. Unmapped scores remain ignored, including in the pinned Intel/Argilla evaluation. The short independent SQL baseline accepts unscored flat mappings only; it rejects unsupported mappings rather than silently dropping their meaning.

For message arrays, `"context":"full"` in a `chat_last_turn` mapping, or `compare --full-context`, hashes all role/content messages before the final assistant, including system messages. Roles and normalized content are serialized as a canonical JSON array, preserving message boundaries. Both answer histories must agree. Last-turn extraction remains the default. The known Orca registry uses question-only identities, so a full-context identity is not interchangeable with that registry.


## Optional fuzzy matching

`compare --fuzzy` adds `edited_and_reversed` and `edited_same` candidates after exact matching. The prompt and one answer must match exactly after normalization; the other answer must pass normalized Levenshtein similarity. Both directions must have a unique candidate. The default threshold is 0.9; set `--fuzzy-threshold 0.8` explicitly to loosen it. Prompt edits, two-answer edits and multiple plausible matches remain unmatched. A merged finding uses the old key and records its new key and similarity in notes; counts describe findings after those merges.

**Fuzzy matches can be false positives.** In [the measured benchmark](fuzzy.md), threshold 0.8 raises original-suite recall from 71.43% to 85.71% with zero false positives. Default 0.9 does not recover its longer appended edits. An additional artificial near-replacement challenge yields 615 true positives and 615 false positives for edited reversals (50% precision), illustrating that similar text does not prove common lineage. This artificial prevalence is not a real-world precision estimate. Exact matching retains zero false positives in both suites. Fuzzy candidates have a separate HTML section and never enter the exact registry or downstream reversal check.


## Streaming comparison

macOS/Linux (bash):

```bash
pip install 'prefdiff[stream]'
prefdiff compare old.parquet new.parquet --old-mapping mapping.json --new-mapping mapping.json --streaming --memory-limit 128MB --json outputs/summary.json --csv outputs/findings.csv --html outputs/report.html
```

Windows (PowerShell):

```powershell
pip install 'prefdiff[stream]'
prefdiff compare old.parquet new.parquet --old-mapping mapping.json --new-mapping mapping.json --streaming --memory-limit 128MB --json outputs/summary.json --csv outputs/findings.csv --html outputs/report.html
```

The loader feeds Arrow batches into temporary on-disk DuckDB tables. CSV and parse-failure output are streamed. HTML defaults to 50 reversed cards while retaining full counts and exception sections; use `--html-limit` to set the card count. `--temp-dir` selects the parent of the temporary database. The engine memory limit is not a total-process RSS limit: Arrow, Python and the largest duplicate-identity group also consume memory. Extremely large duplicate groups can still be expensive. Streaming cannot be combined with fuzzy matching, a downstream input or `--findings-json`; use CSV for all findings. Full data and temporary files remain outside Git. See [the scale measurement](scale.md) for the actual two-million-row run and its scope.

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

[action.yml](../action.yml) compares two full revisions of one Hub dataset, writes a job summary and can post the counts on the triggering PR. See [the action example](action.md) for mappings, file selections, permissions and report artifacts. Ordinary CI is offline; the manual workflow's network switch also runs an end-to-end action smoke test.


## Training experiment

[The DPO experiment](../experiments/dpo_effect/README.md) compares a pinned Qwen2.5 0.5B model with LoRA on all 12,859 original Intel rows against the same rows with only the 1,966 registry pairs flipped. System text, data order and hyperparameters are preserved within each of three paired seeds. It evaluates implicit DPO reward preference accuracy on a pinned external RewardBench split after exact prompt-overlap filtering, with a paired-seed confidence interval.

**Status: not run.** This machine has Intel integrated graphics and no usable CUDA training environment. The preflight stopped before downloading model weights or starting training. No accuracy or training-effect result is claimed. [RESULTS.md](../experiments/dpo_effect/RESULTS.md) records the limitation and the recipe documents installation, assumptions and expected resource costs.

After installing the separate experiment requirements on a CUDA machine, run:

macOS/Linux (bash):

```bash
python -m experiments.dpo_effect.run
```

Windows (PowerShell):

```powershell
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

Decisions are recorded in [DECISIONS.md](../DECISIONS.md). These are label-agreement and exact-identity checks, not independent judgments of answer quality.

The [longer write-up](blog_post.md) covers the method, audit results and limits. [Launch drafts](https://github.com/JOJOCUP1/prefdiff/tree/main/launch) are saved for manual posting; no launch posts have been submitted.


## Known changes, doctor and proposals

The bundled hash-only catalog has five source families: Orca (1,966 reversals),
UltraFeedback (247 reversals, 1,734 chosen-answer changes and 793 TruthfulQA-linked
removals), Alpaca (47,399 output edits), GSM8K (10 corrections and 110 removals),
and MMLU (85 explicit single-choice corrections). No whole requested registry
was skipped; unreliable subsets and source-license discrepancies are recorded
in [KNOWN_FIXES.md](known-fixes.md). Edits and removals are not all preference
flips, and a source-specific deletion is not a universal recommendation.

macOS/Linux (bash):

```bash
prefdiff doctor data.parquet --json outputs/doctor.json --csv outputs/doctor.csv --html outputs/doctor.html
prefdiff propose data.parquet --output-dir outputs/proposal
```

Windows (PowerShell):

```powershell
prefdiff doctor data.parquet --json outputs/doctor.json --csv outputs/doctor.csv --html outputs/doctor.html
prefdiff propose data.parquet --output-dir outputs/proposal
```

[Formats, coordinates and abstentions](doctor.md) include plain and zipped
CSV, chat messages and multiple-choice rows. Negative KTO labels never count as
positive answers. [The KTO extraction check](kto.md) records the
counterexamples caught during this audit and the corrected totals. Proposals
never upload data, require a new output directory, and need `--include-removals`
for source-specific deletions. The prepared GenRM and Zangs copies each update
1,966 rows and leave zero unambiguous old-version matches; their PRs are not posted.

`prefdiff.warn_if_superseded(train_dataset)` provides an advisory warning and
returns the doctor result. See the [TRL example](../examples/trl_check.py).
The optional [Space watcher](../bot/README.md) is separate from the CLI; free
CPU Spaces sleep and account eligibility must be checked. It does not provide
guaranteed continuous monitoring. No core CLI operation requires that service.

[Open the three-seed Colab notebook](https://colab.research.google.com/github/JOJOCUP1/prefdiff/blob/main/experiments/dpo_effect/colab.ipynb)
for the pinned T4 recipe. It supports retaining completed arms after interruption.
It has not been run on a GPU here; training effects and completion time remain
unmeasured. Publication status and exact remaining commands are in [RELEASE.md](releases.md).

