# Downstream validation

The reference comparison finds 1,966 pairs whose labels changed between the pinned Intel and Argilla revisions. The llmat mixture is a cleaned-source control: its zero old-orientation count is expected from its documented source, not a discovery of corrected labels spreading downstream. Separate original-data copies and a mixture below retain the original orientation.

## Cleaned-source mixture: llmat

The pinned `llmat/dpo-orpo-mix-50k` has 54,176 parsed rows and zero unparseable rows. The reversed-key results remain:

| Status | Count |
| --- | ---: |
| `contains_old_orientation` | 0 |
| `contains_new_orientation` | 207 |
| `not_present` | 1,759 |
| `ambiguous` | 0 |

Extraction takes the last user content before the final assistant message from each chosen/rejected array. Both user texts must agree after NFC/whitespace normalization. Earlier history and system text are outside this identity. The same rule is checked against every Orca-origin pair below, not just the 207 retained reversals.

## Extraction sanity check and filtering

The [pinned mix card](https://huggingface.co/datasets/llmat/dpo-orpo-mix-50k/blob/d1eec72c709d5b1cde9ca47aae6b39934f8dab01/README.md) names the cleaned Argilla dataset as its Orca source and describes a chosen-score threshold of 9 with GSM8K removed. Zero old-orientation matches are therefore expected by construction; this mix is an extraction sanity check, not evidence that the tool found old labels surviving downstream.

Selecting the actual `origin == "intel_orca"` rows gives **3,961 rows**. All **3,961 (100%)** match an Argilla pair key and agree with its orientation. The check covers every Argilla class, not only reversed pairs: 3,752 unchanged-orientation keys, 207 reversed keys, and two equal-answer ambiguous keys. There are zero unmatched or unparseable Orca rows, so no extraction change or unmatched-example investigation is needed.

The slice contains 3,406 Argilla `tie` rows, 348 `unchanged` rows and 207 `swapped` rows. Ties were retained; excluding them does not reconstruct this mix.

### Why 1,759 reversals are absent

The literal card predicate, `chosen_score >= 9 and not in_gsm8k_train`, explains **1,133** of the 1,759 absent reversed pairs. Its non-overlapping breakdown is:

| Reason | Absent reversed pairs |
| --- | ---: |
| Chosen score below 9 | 1,130 |
| GSM8K, after applying the score condition | 3 |
| Tie | 0 |
| Missing chosen score | 0 |
| Passes the stated conditions; unexplained by that predicate | 626 |
| Total | 1,759 |

All 626 remaining pairs have a chosen score of at least 9 but the other answer's rating below 9. A stricter predicate, **both entries in `rating` at least 9 and not in GSM8K**, reconstructs the entire Orca-origin key set exactly: 3,961 expected, 3,961 observed, zero missing or extra keys, with every orientation agreeing. Under that empirically reconstructed predicate the absent-pair partition is 1,130 low chosen scores, three GSM8K rows, and 626 additional low other-answer ratings, leaving **zero unexplained**.

This is an inference from the pinned data, not proof of the unpublished construction process. The card describes only the chosen-score threshold. The distinction matters: **626 are unexplained by the documented filter; zero are unexplained by the stricter predicate that exactly matches the data.**

For completeness, the independently counted conditions overlap: 1,130 absent pairs have chosen scores below 9, three are GSM8K, zero are ties, and 629 have chosen score at least 9 but another rating below 9. Those last 629 include all three GSM8K pairs; the table uses score, then GSM8K, then other rating to avoid double counting.

| Predicate on the pinned Argilla data | Retained keys | Matching Orca-origin keys | Missing from mix | Unexpected mix keys |
| --- | ---: | ---: | ---: | ---: |
| Chosen score >= 9, no GSM8K | 7,466 | 3,961 | 3,505 | 0 |
| Same predicate, also exclude ties | 4,060 | 555 | 3,505 | 3,406 |
| Both ratings >= 9, no GSM8K | 3,961 | 3,961 | 0 | 0 |

The audit uses `origin`, `rating`, `chosen_score`, `status`, and `in_gsm8k_train` only in evaluation. None of these fields enters the scanner's identity or downstream classification.

Reproduce the compact audit and optionally save every absent pair's explanation outside Git:

macOS/Linux (bash):

```bash
python -m eval.audit_mix --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/mix_audit.json --details-directory outputs/mix_audit
```

Windows (PowerShell):

```powershell
python -m eval.audit_mix --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/mix_audit.json --details-directory outputs/mix_audit
```

`eval/mix_audit.json` includes the counts, exact set checks, input pins/checksums, and five coordinate examples that pass the card's stated filter. `outputs/mix_audit/absent_pairs.json` contains the per-pair conditions for all 1,759 absences.

## Downstreams retaining original Intel preferences

Public Hub name searches used `orca_dpo_pairs`, `orca-dpo`, `dpo-mix`, `bagel`, and `chatml_dpo_pairs`, each capped at 100 results. Pinned cards and file metadata were inspected before selecting datasets. This is a bounded search, not an exhaustive lineage graph. Search URLs, returned counts, and selection evidence are recorded in `eval/original_candidates.json` and `eval/original_downstreams.json`.

### Candidates

| Dataset | Pinned revision | Rows | Evidence and selection |
| --- | --- | ---: | --- |
| [mlabonne/chatml_dpo_pairs](https://huggingface.co/datasets/mlabonne/chatml_dpo_pairs/blob/83b4615b4141d3f1b3e68de21f62994d9cfd7e12/README.md) | `83b4615b4141d3f1b3e68de21f62994d9cfd7e12` | 12,859 | Selected. Explicit source card and preprocessing code load Intel/orca_dpo_pairs. |
| [jan-hq/bagel_dpo_binarized](https://huggingface.co/datasets/jan-hq/bagel_dpo_binarized/blob/ff445c9e75e127d5867a54258cadfcfbd87a9da2/README.md) | `ff445c9e75e127d5867a54258cadfcfbd87a9da2` | 59,406 | Selected. Schema-only card; original Intel content is inferred from exact pair and orientation overlap, not proven by a source recipe. |
| [GenRM/orca_dpo_pairs-Intel](https://huggingface.co/datasets/GenRM/orca_dpo_pairs-Intel/blob/9d93ece2a32381ab77221df98c24f3d474a03b75/README.md) | `9d93ece2a32381ab77221df98c24f3d474a03b75` | 12,859 | Selected. The downloaded JSONL SHA-256 is byte-identical to the pinned Intel source. This is a copy control, not an independent mixture. |
| [HuggingFaceH4/orca_dpo_pairs](https://huggingface.co/datasets/HuggingFaceH4/orca_dpo_pairs/blob/31c9da6c8e51cf13a141ca1baa5f9f34470f0057/README.md) | `31c9da6c8e51cf13a141ca1baa5f9f34470f0057` | 12,859 | Not selected. Candidate reformat; card names OpenOrca but does not state an Intel source. Not selected over candidates with explicit source code or stronger content evidence. |
| [Sharathhebbar24/orca_dpo_pairs](https://huggingface.co/datasets/Sharathhebbar24/orca_dpo_pairs/blob/25647d49d7111b2b57393cf56ce18ceabf613f1c/README.md) | `25647d49d7111b2b57393cf56ce18ceabf613f1c` | 12,859 | Not selected. Card explicitly names Intel, but prompt strings carry an endoftext suffix and answers carry ChatML endings. Not selected because the explicit mlabonne reformat and mixture cover distinct use cases without another extraction rule. |
| [CorticalStack/tak-stack-dpo](https://huggingface.co/datasets/CorticalStack/tak-stack-dpo/blob/969104800a9b107d24b6d6a74a93d75b2ea0b09c/README.md) | `969104800a9b107d24b6d6a74a93d75b2ea0b09c` | 10,856 | Not selected. Excluded: its card names the cleaned Argilla source, not direct Intel; another cleaned-source control would not address the question. |

The mlabonne card explicitly loads Intel and documents its ChatML transformation. GenRM is a byte-identical copy of the pinned Intel JSONL, so it is a useful copy control, not an independent training mixture. The jan-hq Bagel card supplies schema and split counts but no source recipe. Its Intel overlap and retained original orientations are measured content evidence; the precise republication history is not established by that card. The upstream Bagel builder [once loaded Intel directly](https://github.com/jondurbin/bagel/blob/864866b544299c59f140bde6eee18558ba461833/bagel/data_sources/orca_dpo_pairs.py), but later switched to Argilla, so current builder code is not provenance proof for this pinned copy.

### Measured results

All 1,966 reversed source keys were checked against each selected dataset. The main table combines all explicitly selected published splits; training-only counts follow separately. Every downloaded file has a pinned revision and checksum in `examples/manifest.json`.

| Dataset | Parsed rows | Old orientation | New orientation | Not present | Ambiguous | Unparseable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `mlabonne/chatml_dpo_pairs` | 12,859 | 1,966 | 0 | 0 | 0 | 0 |
| `jan-hq/bagel_dpo_binarized` | 59,406 | 1,926 | 0 | 40 | 0 | 0 |
| `GenRM/orca_dpo_pairs-Intel` | 12,859 | 1,966 | 0 | 0 | 0 | 0 |

| Dataset / split | Rows | Old-orientation reversed keys |
| --- | ---: | ---: |
| `mlabonne/chatml_dpo_pairs` / `train` | 12,859 | 1,966 |
| `jan-hq/bagel_dpo_binarized` / `test` | 2,971 | 94 |
| `jan-hq/bagel_dpo_binarized` / `train` | 56,435 | 1,832 |
| `GenRM/orca_dpo_pairs-Intel` / `train` | 12,859 | 1,966 |

- `mlabonne/chatml_dpo_pairs` matches 12,859 rows / 12,859 distinct keys from the complete Intel reference, including unchanged pairs. These overlap checks do not use the Argilla swap markers.
- `jan-hq/bagel_dpo_binarized` matches 12,651 rows / 12,651 distinct keys from the complete Intel reference, including unchanged pairs. These overlap checks do not use the Argilla swap markers.
- `GenRM/orca_dpo_pairs-Intel` matches 12,859 rows / 12,859 distinct keys from the complete Intel reference, including unchanged pairs. These overlap checks do not use the Argilla swap markers.

The ChatML extraction rule is explicit and strict: optional system block, one user block, and a final assistant generation prefix in the prompt; each answer must end in the documented `<|im_end|>\n` terminator. Only those wrappers are removed, then the existing NFC/whitespace normalization is applied. Malformed or ambiguous framing is unparseable. No text is reconstructed or matched fuzzily. The Bagel candidate uses the existing chat-array rule; the copy uses the existing flat mapping.

Old orientation means agreement with the original Intel label on a pair that the pinned Argilla revision reversed. It does not independently establish answer quality. The 40 absent Bagel keys are simply absent under exact matching; this audit does not attribute their removal to a particular builder filter.

Reproduce these measurements:

macOS/Linux (bash):

```bash
python -m eval.original_downstreams --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/original_downstreams.json
```

Windows (PowerShell):

```powershell
python -m eval.original_downstreams --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval/original_downstreams.json
```

## Coordinates and report files

All row indexes are zero-based and per file. [mix_audit.json](../eval/mix_audit.json) contains five absent-pair examples that pass the card's stated filter. No unmatched extraction examples exist: all 3,961 Orca-origin rows match. [downstream_metrics.json](../eval/downstream_metrics.json) retains five present/absent examples from the llmat check; [original_downstreams.json](../eval/original_downstreams.json) has five old-orientation coordinate examples per selected dataset.

Only compact summaries and [the first 50 reversed pairs](../examples/report.html) are committed. The HTML sample retains full comparison/downstream summary counts. Full HTML/CSV and per-key audits go under ignored `outputs/`; see [README.md](../README.md) for generation commands. The previous large files were removed from the current tree by a normal commit, without rewriting history.

Neither a positive exact match nor source-card provenance proves a model was trained on a row. Old orientation means a label that disagrees with the pinned Argilla revision; no independent quality judgment is made. The absence of an exact key does not establish semantic absence, and this work does not use fuzzy matching.

## Audit

The registry check now covers seven selected public downstreams. The additional bounded queries were `orca_dpo_pairs` (30 results, sorted by downloads), `chatml_dpo_pairs` (up to 20 results), and `dpo-mix` (up to 20). Search hits are leads, not verified provenance. Four additional candidates were selected for inspection and all four were scanned. Query results, inspected cards, exclusions, evidence and coordinate examples are in [wider_audit_a.json](../eval/wider_audit_a.json) and [wider_audit_b.json](../eval/wider_audit_b.json). All selected data files have full revision pins and SHA-256 checksums in the manifest.

| Dataset | Split | Rows | Old | New | Not present | Ambiguous | Unparseable |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `mlabonne/chatml_dpo_pairs` | `train` | 12,859 | 1,966 | 0 | 0 | 0 | 0 |
| `jan-hq/bagel_dpo_binarized` | `test` | 2,971 | 94 | 0 | 1,872 | 0 | 0 |
| `jan-hq/bagel_dpo_binarized` | `train` | 56,435 | 1,832 | 0 | 134 | 0 | 0 |
| `GenRM/orca_dpo_pairs-Intel` | `train` | 12,859 | 1,966 | 0 | 0 | 0 | 0 |
| `HuggingFaceH4/orca_dpo_pairs` | `train_prefs` | 12,359 | 1,890 | 0 | 76 | 0 | 0 |
| `HuggingFaceH4/orca_dpo_pairs` | `test_prefs` | 500 | 76 | 0 | 1,890 | 0 | 0 |
| `Sharathhebbar24/orca_dpo_pairs` | `train` | 12,859 | 138 | 0 | 1,828 | 0 | 11,859 |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | `train` | 12,859 | 1,966 | 0 | 0 | 0 | 0 |
| `bunkalab/topic_based_chatml_dpo_pairs` | `train` | 2,084 | 139 | 0 | 1,793 | 34 | 0 |

Rows include unparseable rows. The status columns count the same 1,966 registry keys separately for each split; split absences must not be added together. These labels mean agreement with original Intel or Argilla's LLM-based re-rating, not objective error or actual model exposure.

H4 and Zangs each contain all 12,859 original keys and retain the original orientation (two equal-answer pairs have no orientation). Their cards lack an explicit Intel build recipe, so this is measured content overlap. Zangs serializes an optional system block and one user message in the prompt, plus complete assistant messages in its answer fields; the strict `chatml_messages` mode removes only that framing.

Sharath's card names Intel, but its stored columns change meaning after zero-based row 999. The first 1,000 rows parse under the explicit `text_end_tokens` rule and contain 138 old-orientation registry keys. All remaining 11,859 rows are unparseable: their `chosen` field contains the question/system, `rejected` contains the original chosen answer, and `prompt` contains the original rejected answer. A separate diagnostic confirms that reassignment against source content; the scanner does not rotate fields or infer labels. Its 1,828 absent keys are absent only among 1,000 parsed rows. Five original coordinates are in `wider_audit_a.json`; all exclusions are in ignored `outputs/wider_a/sharath_unparseable.json`.

Bunkalab's card explicitly derives from Mlabonne and selects topics. Its 2,084 CSV records match 1,558 distinct Intel keys. There are 139 unique old-orientation registry matches and 34 ambiguous registry keys due to duplicates, including duplicates with agreeing labels. The evaluation reads a checksum-verified, explicitly named ZIP member without extracting it to disk, retaining archive/member and zero-based CSV record coordinates. This transport is evaluation-only; the CLI's direct inputs remain JSONL, Parquet and pinned Hub files.

Reproduce all selected checks, or add `--dataset owner/name` for one candidate:

macOS/Linux (bash):

```bash
python -m eval.audit_registry --manifest examples/manifest.json --registry registry/intel_orca_argilla.jsonl --cache-dir .cache/huggingface
```

Windows (PowerShell):

```powershell
python -m eval.audit_registry --manifest examples/manifest.json --registry registry/intel_orca_argilla.jsonl --cache-dir .cache/huggingface
```

[The compact audit](../eval/audit.json) keeps full counts and five coordinate examples; report generation can save all rows under ignored outputs.

## Community review before outreach

Checked open and closed discussions and PR comment bodies on 2026-12-02 via the public Hub API. No earlier report of the same Orca reversal issue was found in the accessible threads. This is a snapshot, not proof that no report exists elsewhere. Recheck immediately before posting. The compact evidence and content hashes are in [community.json](../eval/community.json); full fetched text stays in ignored outputs.

| Dataset | Threads reviewed | Same issue found | Community |
| --- | ---: | --- | --- |
| `GenRM/orca_dpo_pairs-Intel` | 0 | No | [Threads](https://huggingface.co/datasets/GenRM/orca_dpo_pairs-Intel/discussions) |
| `HuggingFaceH4/orca_dpo_pairs` | 4 | No | [Threads](https://huggingface.co/datasets/HuggingFaceH4/orca_dpo_pairs/discussions) |
| `Intel/orca_dpo_pairs` | 5 | No | [Threads](https://huggingface.co/datasets/Intel/orca_dpo_pairs/discussions) |
| `Sharathhebbar24/orca_dpo_pairs` | 1 | No | [Threads](https://huggingface.co/datasets/Sharathhebbar24/orca_dpo_pairs/discussions) |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | 2 | No | [Threads](https://huggingface.co/datasets/Zangs3011/intel_orca_dpo_pairs_ChatML_format/discussions) |
| `argilla/distilabel-intel-orca-dpo-pairs` | 3 | No | [Threads](https://huggingface.co/datasets/argilla/distilabel-intel-orca-dpo-pairs/discussions) |
| `bunkalab/topic_based_chatml_dpo_pairs` | 1 | No | [Threads](https://huggingface.co/datasets/bunkalab/topic_based_chatml_dpo_pairs/discussions) |
| `jan-hq/bagel_dpo_binarized` | 1 | No | [Threads](https://huggingface.co/datasets/jan-hq/bagel_dpo_binarized/discussions) |
| `llmat/dpo-orpo-mix-50k` | 1 | No | [Threads](https://huggingface.co/datasets/llmat/dpo-orpo-mix-50k/discussions) |
| `mlabonne/chatml_dpo_pairs` | 2 | No | [Threads](https://huggingface.co/datasets/mlabonne/chatml_dpo_pairs/discussions) |

Sharath is excluded from new headline comparisons because 11,859 rows change column semantics; the strict extraction rule is not broadened to rotate those fields. The historical table above is retained unchanged.
