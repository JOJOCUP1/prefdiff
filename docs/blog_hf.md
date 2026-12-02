# Tracking preference reversals through dataset copies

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

[Tier rules, every positive dataset and the loose-count breakdown](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_TIERS.md). [Full audit, zeros, exclusions, source pins and checksums](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_AUDIT.md).

A preference dataset usually gives a prompt, a chosen answer and a rejected answer. When a curator swaps the answers to revise a label, a line diff shows a changed row. Reordering rows, changing IDs or converting answers into chat messages makes the relationship harder to follow.

I built [prefdiff](https://github.com/JOJOCUP1/prefdiff) to recover that relationship and make it reviewable. It is a local Python CLI with JSON, CSV and self-contained HTML reports. Each finding keeps source coordinates, so someone can inspect the original row. Comparisons make no model calls and require no server.

The default method is deliberately narrow. It normalizes Unicode NFC and whitespace, hashes the prompt and both answers, then combines the prompt hash with the unordered answer hashes. The chosen answer determines orientation separately. A swapped pair keeps its identity. Repeated prompts are allowed when their answer pairs differ; duplicate identities and equal normalized answers remain ambiguous. Column mappings explicitly define what counts as the prompt, including whether chat history belongs in the identity.

On pinned Intel/orca_dpo_pairs and Argilla's cleaned revision, prefdiff recovers all **1,966 recorded swaps**, with 100% precision and recall against Argilla's separate answer-key columns. Those columns never enter the scanner. Two equal-answer pairs remain ambiguous. This measures recorded label changes: disagreement with Argilla's LLM-based re-rating does not establish independent answer quality. [The evaluation](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/RESULTS.md) includes the pins, exclusions and reproducible checks.

I also wrote an independent DuckDB SQL baseline. It produces identical classifications and was faster in the recorded five-trial comparison: 1.2029 seconds versus 1.9438 seconds through local-file classification. SQL is equally good at finding these exact swaps. The additional work in prefdiff is extraction, coordinates, downstream checks and reports that a maintainer can read.

The hash-only registry lets a downstream check run without downloading either reference dataset. The earlier Orca-only audit included these selected datasets; Sharath is excluded from this headline table because most rows change column semantics:

| Dataset | Old-orientation registry keys | Qualification |
| --- | ---: | --- |
| `mlabonne/chatml_dpo_pairs` | 1,966 | Explicit Intel reformat |
| `jan-hq/bagel_dpo_binarized` | 1,926 | 1,832 train; 94 test |
| `GenRM/orca_dpo_pairs-Intel` | 1,966 | Byte-identical copy control |
| `HuggingFaceH4/orca_dpo_pairs` | 1,966 | 1,890 train; 76 test |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | 1,966 | Exact content overlap |
| `bunkalab/topic_based_chatml_dpo_pairs` | 139 | Another 34 keys are ambiguous |

Every selected file and split is pinned with a checksum. The [full audit](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/DOWNSTREAM.md#audit) distinguishes documented provenance from content-based inference. Sharath's 11,859 malformed rows have reassigned fields; absence claims cover its parsed rows only. Bunkalab's repeated identities trigger abstention. These are stored-label counts, not evidence that a particular model trained on them.

The cleaned-source llmat mix was a useful control. All 3,961 Orca-origin rows match Argilla keys and orientation. Its zero old-orientation matches are expected from its declared source. Among 1,759 absent reversals, 1,130 fail the chosen-score threshold and three are GSM8K rows; 626 pass the documented filter. Requiring both answer ratings to reach nine reconstructs the observed slice exactly, including retained ties. That is an empirical reconstruction, not proof of an unpublished build process.

A second real comparison uses two documented revisions of HuggingFaceH4/ultrafeedback_binarized. It finds **247 exact reversals**. I inspected a seeded sample of 30 findings; all 30 exchange the same raw answer strings. Many other prompts receive different answer pairs, so 247 is not a count of every corrected label. There is no complete answer key for claiming overall recall. [The review notes](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/SECOND_DATASET.md) preserve coordinates and what was checked.

The [synthetic benchmark](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/SYNTHETIC.md) makes the misses visible. Across 108 seeded trials, exact matching has 100% precision and 71.43% recall over all intended swaps. Eligible recall is 100%; the remaining events are duplicate-key abstentions or edited-and-swapped answers. A raw reversal baseline built on difflib reaches 57.14% recall, additionally missing normalized text variants.

Optional fuzzy matching has separate edited-pair classes. It requires the same normalized prompt, one unchanged answer and a unique sufficiently similar counterpart. At threshold 0.8 it recovers the longer synthetic edits; default 0.9 misses them. The additional challenge suite produces **615 true positives and 615 false positives** for edited reversals at every tested threshold. All false positives are near replacements: similar text cannot establish common lineage. These controlled cases are not a real-world precision estimate. [Those examples](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/FUZZY.md) are published, and fuzzy findings never enter the exact registry or downstream reversal checks.

The streaming capacity check completed with two million rows per revision: **406.372 seconds**, **682.88 MiB** process peak memory, and a **512MB** DuckDB limit. It includes classification and cleanup, but excludes input generation and report export. An earlier 128MB attempt did not complete and its cause was not retained. This single generated-text run is not a general throughput claim; [the scale report](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/SCALE.md) records its scope and limits.

The training question remains open. A [three-seed LoRA/DPO recipe](https://github.com/JOJOCUP1/prefdiff/blob/main/experiments/dpo_effect/README.md) compares the original Intel labels against exactly the registry flips on a pinned 0.5B model, with external preference evaluation and paired confidence intervals. It is **not run**: this machine has no usable CUDA GPU. There is no measured beneficial, harmful or null training effect to report.

[Version 0.2.0 is available on GitHub](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0), including source and a verified wheel. PyPI upload, Hugging Face registry publication and dataset discussions were skipped because the required environment tokens were absent. The local registry, [sample report](https://github.com/JOJOCUP1/prefdiff/blob/main/examples/report.html), evaluation scripts and outreach drafts are available in the repository. I want a maintainer to be able to reproduce a finding, inspect its coordinates and decide what the disagreement means for their dataset.

The [Colab notebook](https://colab.research.google.com/github/JOJOCUP1/prefdiff/blob/main/experiments/dpo_effect/colab.ipynb) makes the three-seed recipe available on a free T4 when Colab allocates one; no training-effect result is claimed. The bot, registry uploads, discussions, PRs and article publication remain pending credentials.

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

Six of the positives have only **1–4 old-version rows**: llmat and Mlabonne's ORPO/DPO mix (one each), the two YYYYYYibo UltraFeedback copies (four each), MMLU-Pro (four), and vicgalle (one). These small overlaps, formatting/wording edits, removals and the fixture are reasons to keep the loose count out of the headline. [Exact dataset names and disjoint accounting](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_TIERS.md#loose-inventory-count).

**TRL has 15 cross-registry Alpaca `edited` overlaps:** six punctuation/quotation changes, one added preface, and eight wording/content rewrites. TRL has **zero old UltraFeedback matches**, all **1,981 fixed non-removal matches**, and the same **63,135 normalized preference identities** as the pinned newer H4 revision. Those 15 output overlaps do not establish retained superseded UltraFeedback labels. The scanner and registry are unchanged; all 15 remain visible in the loose inventory. [Review of every match, with coordinates](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/TRL_EDITS.md).
