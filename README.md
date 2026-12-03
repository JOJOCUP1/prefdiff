# prefdiff

Compare preference dataset revisions and check whether your data still contains an older version of a published change.

Python 3.11+. [Environment setup](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/installation.md).

macOS/Linux (bash):

```bash
pip install prefdiff
```

Windows (PowerShell):

```powershell
pip install prefdiff
```

Check your own dataset against the five bundled registries. Replace `data.parquet` with a local Parquet, JSONL or CSV file; no reference download is needed.

macOS/Linux (bash):

```bash
prefdiff doctor data.parquet \
  --json summary.json --csv findings.csv \
  --html report.html
```

Windows (PowerShell):

```powershell
prefdiff doctor data.parquet `
  --json summary.json --csv findings.csv `
  --html report.html
```

Open `report.html` to inspect matches and source coordinates. Existing input files are never overwritten. [Formats and reports](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/doctor.md).

## What the pinned audit found

These counts describe stored rows at the linked revisions, not which data a model trained on. All audited splits are included; overlapping copies are not independent corrections.

**Tier 1: five preference datasets with at least 100 distinct old-version rows** from reversals, chosen-answer changes or answer corrections. Exclude controls, fixtures, KTO, Alpaca edits, removals and incomplete parsing.

| Dataset | Qualifying old-version rows | Change types |
| --- | ---: | --- |
| [jan-hq/bagel_dpo_binarized](https://huggingface.co/datasets/jan-hq/bagel_dpo_binarized/tree/ff445c9e75e127d5867a54258cadfcfbd87a9da2) | 3,670 | chosen_changed: 1,534, reversed: 2,136 |
| [HuggingFaceH4/orca_dpo_pairs](https://huggingface.co/datasets/HuggingFaceH4/orca_dpo_pairs/tree/31c9da6c8e51cf13a141ca1baa5f9f34470f0057) | 1,966 | reversed: 1,966 |
| [Zangs3011/intel_orca_dpo_pairs_ChatML_format](https://huggingface.co/datasets/Zangs3011/intel_orca_dpo_pairs_ChatML_format/tree/74d9b8be1f8bd6211518a8c96b033e27d35577d5) | 1,966 | reversed: 1,966 |
| [mlabonne/chatml_dpo_pairs](https://huggingface.co/datasets/mlabonne/chatml_dpo_pairs/tree/83b4615b4141d3f1b3e68de21f62994d9cfd7e12) | 1,966 | reversed: 1,966 |
| [bunkalab/topic_based_chatml_dpo_pairs](https://huggingface.co/datasets/bunkalab/topic_based_chatml_dpo_pairs/tree/32ba79ccef5ffbd4eac5c7302077a62f5e030638) | 139 | reversed: 139 |

**Tier 2: three evaluation copies with published answer corrections.**

| Dataset | Old answers with a published correction | Scope |
| --- | ---: | --- |
| [CohereLabs/Global-MMLU](https://huggingface.co/datasets/CohereLabs/Global-MMLU/tree/0e619dbeb34206cd48705a1a0ea7fb21cae09993) | 85 | 85 MMLU-Redux label corrections in `en/test` |
| [meta-math/GSM8K_zh](https://huggingface.co/datasets/meta-math/GSM8K_zh/tree/4a5009abc37cbb2d3fd1a745f80e5ea1405ba9aa) | 10 | 10 GSM8K-Platinum corrections in retained English fields |
| [swulling/gsm8k_chinese](https://huggingface.co/datasets/swulling/gsm8k_chinese/tree/961c39528fe28d424672b44e768d72d5bf089ca2) | 10 | 10 GSM8K-Platinum corrections in retained English fields |

A translation may retain the original English fields on purpose. These matches do not establish an error in translated text. GSM8K removal overlaps are excluded.

[Full audit, strict rules and the loose 22-of-43 breakdown](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/tiers.md).

## What prefdiff does not do

- It does not judge which label or answer is correct.
- It does not rescore answers with a reward model or perform noisy-label detection.
- Exact matching misses text edits and unsupported formats; duplicate identities abstain.
- Fuzzy mode is optional and has [documented false positives](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/fuzzy.md). It is a lexical heuristic, not a quality judgment.
- No training effect has been measured yet.

The Orca check recovers all 1,966 recorded swaps. A correct DuckDB SQL baseline finds the same classifications and was faster; prefdiff adds reusable registries, coordinates, downstream checks and readable reports.

## More

- [Compare revisions, mappings and the Python API](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/guide.md)
- [Complete audit and exclusions](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/audit.md)
- [Benchmarks and SQL comparison](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/benchmarks.md), [synthetic tests](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/synthetic.md), [scale results](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/scale.md)
- [Release notes and verification](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/releases.md)
- [Daily GitHub watcher](https://github.com/JOJOCUP1/prefdiff/blob/main/bot/README.md), [development setup](https://github.com/JOJOCUP1/prefdiff/blob/main/docs/installation.md#development)
