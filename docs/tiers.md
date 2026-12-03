# Strict audit tiers

Tier 1 contains five preference datasets with at least 100 distinct old-version rows from registered reversals, chosen-answer changes or answer corrections. Edited outputs and removals never contribute to that threshold. Exclude reference controls, the documented GenRM byte-identical copy control, test fixtures and KTO. Retain the earlier headline rule excluding incomplete parsing, which removes Sharath. Duplicate matches abstain.

Tier 2 separates three evaluation copies: Global-MMLU has 85 original English labels with MMLU-Redux corrections; each Chinese GSM8K copy has 10 original English answers with Platinum corrections. The 110 source removals in each GSM8K copy are excluded from Tier 2. A translation may keep the original English fields deliberately. These findings do not establish errors in the translations.

Counts cover all audited files and splits, not only training rows. Different copies overlap; do not sum them as independent corrected examples. These are source-relative versions, not an independent judgment of answer quality, actual training exposure or Hub-wide prevalence.

## Every positive dataset

Qualifying rows count only reversed/chosen_changed/corrected matches. Tier 2 uses the corrected subset. All-old counts retain every registered change type for the historical inventory.

| Dataset | Group | Qualifying old rows | Corrected subset | All-old rows |
| --- | --- | ---: | ---: | ---: |
| [jan-hq/bagel_dpo_binarized](https://huggingface.co/datasets/jan-hq/bagel_dpo_binarized/tree/ff445c9e75e127d5867a54258cadfcfbd87a9da2) | Tier 1 | 3670 | 0 | 3679 |
| [GenRM/orca_dpo_pairs-Intel](https://huggingface.co/datasets/GenRM/orca_dpo_pairs-Intel/tree/9d93ece2a32381ab77221df98c24f3d474a03b75) | Byte-identical copy control | 1966 | 0 | 1966 |
| [HuggingFaceH4/orca_dpo_pairs](https://huggingface.co/datasets/HuggingFaceH4/orca_dpo_pairs/tree/31c9da6c8e51cf13a141ca1baa5f9f34470f0057) | Tier 1 | 1966 | 0 | 1966 |
| [Zangs3011/intel_orca_dpo_pairs_ChatML_format](https://huggingface.co/datasets/Zangs3011/intel_orca_dpo_pairs_ChatML_format/tree/74d9b8be1f8bd6211518a8c96b033e27d35577d5) | Tier 1 | 1966 | 0 | 1966 |
| [mlabonne/chatml_dpo_pairs](https://huggingface.co/datasets/mlabonne/chatml_dpo_pairs/tree/83b4615b4141d3f1b3e68de21f62994d9cfd7e12) | Tier 1 | 1966 | 0 | 1966 |
| [bunkalab/topic_based_chatml_dpo_pairs](https://huggingface.co/datasets/bunkalab/topic_based_chatml_dpo_pairs/tree/32ba79ccef5ffbd4eac5c7302077a62f5e030638) | Tier 1 | 139 | 0 | 139 |
| [Sharathhebbar24/orca_dpo_pairs](https://huggingface.co/datasets/Sharathhebbar24/orca_dpo_pairs/tree/25647d49d7111b2b57393cf56ce18ceabf613f1c) | Incomplete parsing | 138 | 0 | 138 |
| [CohereLabs/Global-MMLU](https://huggingface.co/datasets/CohereLabs/Global-MMLU/tree/0e619dbeb34206cd48705a1a0ea7fb21cae09993) | Tier 2 | 85 | 85 | 85 |
| [argilla/ultrafeedback-binarized-preferences-cleaned-kto](https://huggingface.co/datasets/argilla/ultrafeedback-binarized-preferences-cleaned-kto/tree/809993879c4c389f965bb9e2b37968c3aceffe4f) | KTO completions | 70 | 0 | 105 |
| [ai2-adapt-dev/ultrafeedback-small](https://huggingface.co/datasets/ai2-adapt-dev/ultrafeedback-small/tree/c8adcf5326af483648a4bb65e404c752aa02fbda) | Fewer than 100 qualifying rows | 33 | 0 | 33 |
| [argilla/ultrafeedback-binarized-preferences-cleaned](https://huggingface.co/datasets/argilla/ultrafeedback-binarized-preferences-cleaned/tree/770076f077c4c5e298498fa32f804857f46d5134) | Fewer than 100 qualifying rows | 29 | 0 | 43 |
| [RLHFlow/UltraFeedback-preference-standard](https://huggingface.co/datasets/RLHFlow/UltraFeedback-preference-standard/tree/caad75bface3d66c59a14e1d40147a8608a383b0) | Fewer than 100 qualifying rows | 28 | 0 | 43 |
| [meta-math/GSM8K_zh](https://huggingface.co/datasets/meta-math/GSM8K_zh/tree/4a5009abc37cbb2d3fd1a745f80e5ea1405ba9aa) | Tier 2 | 10 | 10 | 120 |
| [swulling/gsm8k_chinese](https://huggingface.co/datasets/swulling/gsm8k_chinese/tree/961c39528fe28d424672b44e768d72d5bf089ca2) | Tier 2 | 10 | 10 | 120 |
| [TIGER-Lab/MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/tree/b189ec765aa7ed75c8acfea42df31fdae71f97be) | Fewer than 100 qualifying rows | 4 | 4 | 4 |
| [HuggingFaceH4/testing_alpaca_small](https://huggingface.co/datasets/HuggingFaceH4/testing_alpaca_small/tree/71a80d4ba17d70406a891b03e89f609ef0024b38) | Test fixture | 0 | 0 | 105 |
| [YYYYYYibo/ultrafeedback_binarized_imp_sam_1_minpi_1_part_2](https://huggingface.co/datasets/YYYYYYibo/ultrafeedback_binarized_imp_sam_1_minpi_1_part_2/tree/bea04704dd5067e8dd9498b12c9686d96bc07cc0) | Alpaca edits only | 0 | 0 | 4 |
| [YYYYYYibo/ultrafeedback_binarized_imp_sam_minpi_2_part_2](https://huggingface.co/datasets/YYYYYYibo/ultrafeedback_binarized_imp_sam_minpi_2_part_2/tree/3a00dfa98d520f2e97eb494cd13110afe659ccdf) | Alpaca edits only | 0 | 0 | 4 |
| [llmat/dpo-orpo-mix-50k](https://huggingface.co/datasets/llmat/dpo-orpo-mix-50k/tree/d1eec72c709d5b1cde9ca47aae6b39934f8dab01) | Alpaca edits only | 0 | 0 | 1 |
| [mlabonne/orpo-dpo-mix-40k](https://huggingface.co/datasets/mlabonne/orpo-dpo-mix-40k/tree/0f72511202b8f093e9be60e1683d84b046062e36) | Alpaca edits only | 0 | 0 | 1 |
| [trl-lib/ultrafeedback_binarized](https://huggingface.co/datasets/trl-lib/ultrafeedback_binarized/tree/47124cb5778f5d50de1c7676a412828f3ea7c555) | Alpaca edits only | 0 | 0 | 15 |
| [vicgalle/alpaca-gpt4](https://huggingface.co/datasets/vicgalle/alpaca-gpt4/tree/f7e3ded725cb81e8e564e32feb12860f376f2b51) | Removal overlap only | 0 | 0 | 1 |

## Loose inventory count

22 of 43 audited datasets have any unambiguous old-version match. This is retained for comparison with the earlier audit, not used as the strict headline. The historical denominator excludes seven reference repositories but includes GenRM; the stricter headline also excludes that previously documented copy control.

| Disjoint positive group | Datasets |
| --- | ---: |
| Alpaca edits only | 5 |
| Tier 1 | 5 |
| Byte-identical copy control | 1 |
| Incomplete parsing | 1 |
| Fewer than 100 qualifying rows | 4 |
| Tier 2 | 3 |
| Test fixture | 1 |
| Removal overlap only | 1 |
| KTO completions | 1 |

Six positives have just one to four old-version rows:

- `TIGER-Lab/MMLU-Pro`: 4.
- `YYYYYYibo/ultrafeedback_binarized_imp_sam_1_minpi_1_part_2`: 4.
- `YYYYYYibo/ultrafeedback_binarized_imp_sam_minpi_2_part_2`: 4.
- `llmat/dpo-orpo-mix-50k`: 1.
- `mlabonne/orpo-dpo-mix-40k`: 1.
- `vicgalle/alpaca-gpt4`: 1.

The five edited-only positives contain 25 row matches in total; these are Alpaca output differences, not established answer corrections. The fixture contributes another 105 Alpaca edits. KTO contributes 70 chosen-answer changes and 35 Alpaca edits, but these are positive completions rather than complete pair reversals. The removal-only positive is one TruthfulQA question overlap in vicgalle/alpaca-gpt4. The smaller qualifying groups are Argilla UltraFeedback (29 qualifying rows plus 14 edits), RLHFlow (28 plus 15 edits), ai2-adapt-dev (33), and MMLU-Pro (4).

[All 15 TRL edit matches were reviewed](trl-edits.md): six punctuation/quotation changes, one added preface, and eight wording/content rewrites. TRL matches the newer H4 preference identity multiset exactly and has zero old UltraFeedback matches.

Reproduce with the commands below after the pinned audit. The script checks cached finding summaries against committed audit results, deduplicates coordinates across qualifying types, and partitions all 22 positives. [Machine-readable counts and policy](../eval/hub_tiers.json); [full audit including zeros and exclusions](audit.md).

## Commands

From a development checkout; [environment setup](installation.md).

macOS/Linux (bash):

```bash
python -m eval.hub_tiers
```

Windows (PowerShell):

```powershell
python -m eval.hub_tiers
```
