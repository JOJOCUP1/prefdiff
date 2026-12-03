# Hub audit

Use the [strict tiered summary](tiers.md) for the headline. This page preserves the broader inventory, including weak overlaps, controls and exclusions.

Snapshot: 2026-12-02. Exact hash matches, relative to the cited revisions; not an answer-quality judgment.

Candidates come from logged Hub name searches ranked by downloads and likes, plus a global download query and previously audited copies. This is a bounded convenience sample, not a random sample or an estimate of Hub prevalence. Up to 150 unique repositories are considered. Every selected physical file is read completely; no row sampling. Files prefer Parquet, JSONL, Arrow, CSV, JSON, then a ZIP containing one CSV. Alternate representations are excluded. All configs in the preferred representation are included, which can create duplicate matches that abstain. Per-dataset limit: 256 MiB and 100 files; total selected-byte limit: 4 GiB. Unknown file sizes, gated/private repositories, unrecognized formats and resource exclusions are listed, not counted as clean. Reference source repositories are controls and excluded from the headline.

Old/fixed are distinct row coordinates with unambiguous exact version matches. Change-type totals can overlap on the same row. Duplicates are retained in diagnostics but excluded from these totals. A zero means no registered exact old version found in parseable rows, not proof of quality, provenance or absence from unparseable rows. The unparseable/excluded count includes negatively labeled KTO completions: they do not represent positive answers. Per-fix counts, coordinates, pins and file SHA-256 values are saved in the audit manifest and ignored full-result folder.

Of the positive datasets, 21 have a non-removal old-version match and 1 have only source-specific removal overlaps. Removal overlap does not establish that the target dataset should delete that question. A cleaned source can match a different source's removal registry. Test fixtures and evaluation copies may intentionally retain an older version; the counts do not establish a need to change them. The meta-math/GSM8K_zh and swulling/gsm8k_chinese matches are in retained English question/answer fields, not their separate Chinese translations. KTO matches refer to positive completions and do not establish full pair reversals.

## Loose inventory count

22 of 43 audited datasets still carry at least one superseded version of a known fix

This counts any registered change type. It is not the stricter headline; [the partition of all 22 positives](tiers.md#loose-inventory-count) explains edits, tiny overlaps, removals, fixtures and controls.

| Dataset | Status | Rows | Old | Fixed | Unparseable | Ambiguous fixes | Old change types |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [tatsu-lab/alpaca](https://huggingface.co/datasets/tatsu-lab/alpaca/tree/dce01c9b08f87459cf36a430d809084718273017) | audited (control) | 52002 | 47399 | 0 | 0 | 0 | edited: 47399, removed: 1 |
| [jan-hq/bagel_dpo_binarized](https://huggingface.co/datasets/jan-hq/bagel_dpo_binarized/tree/ff445c9e75e127d5867a54258cadfcfbd87a9da2) | audited | 59406 | 3679 | 3 | 0 | 0 | chosen_changed: 1534, edited: 9, reversed: 2136 |
| [GenRM/orca_dpo_pairs-Intel](https://huggingface.co/datasets/GenRM/orca_dpo_pairs-Intel/tree/9d93ece2a32381ab77221df98c24f3d474a03b75) | audited | 12859 | 1966 | 0 | 0 | 0 | reversed: 1966 |
| [HuggingFaceH4/orca_dpo_pairs](https://huggingface.co/datasets/HuggingFaceH4/orca_dpo_pairs/tree/31c9da6c8e51cf13a141ca1baa5f9f34470f0057) | audited | 12859 | 1966 | 0 | 0 | 0 | reversed: 1966 |
| [Intel/orca_dpo_pairs](https://huggingface.co/datasets/Intel/orca_dpo_pairs/tree/624952e3f420ae18d88b31977ee2ea436c833abb) | audited (control) | 12859 | 1966 | 0 | 0 | 0 | reversed: 1966 |
| [Zangs3011/intel_orca_dpo_pairs_ChatML_format](https://huggingface.co/datasets/Zangs3011/intel_orca_dpo_pairs_ChatML_format/tree/74d9b8be1f8bd6211518a8c96b033e27d35577d5) | audited | 12859 | 1966 | 0 | 0 | 0 | reversed: 1966 |
| [mlabonne/chatml_dpo_pairs](https://huggingface.co/datasets/mlabonne/chatml_dpo_pairs/tree/83b4615b4141d3f1b3e68de21f62994d9cfd7e12) | audited | 12859 | 1966 | 0 | 0 | 0 | reversed: 1966 |
| [bunkalab/topic_based_chatml_dpo_pairs](https://huggingface.co/datasets/bunkalab/topic_based_chatml_dpo_pairs/tree/32ba79ccef5ffbd4eac5c7302077a62f5e030638) | audited | 2084 | 139 | 0 | 0 | 34 | reversed: 139 |
| [Sharathhebbar24/orca_dpo_pairs](https://huggingface.co/datasets/Sharathhebbar24/orca_dpo_pairs/tree/25647d49d7111b2b57393cf56ce18ceabf613f1c) | audited | 12859 | 138 | 0 | 11859 | 0 | reversed: 138 |
| [meta-math/GSM8K_zh](https://huggingface.co/datasets/meta-math/GSM8K_zh/tree/4a5009abc37cbb2d3fd1a745f80e5ea1405ba9aa) | audited | 8792 | 120 | 0 | 0 | 0 | corrected: 10, removed: 110 |
| [openai/gsm8k](https://huggingface.co/datasets/openai/gsm8k/tree/740312add88f781978c0658806c59bc2815b9866) | audited (control) | 17584 | 120 | 0 | 0 | 0 | corrected: 10, removed: 110 |
| [swulling/gsm8k_chinese](https://huggingface.co/datasets/swulling/gsm8k_chinese/tree/961c39528fe28d424672b44e768d72d5bf089ca2) | audited | 8792 | 120 | 0 | 0 | 0 | corrected: 10, removed: 110 |
| [HuggingFaceH4/testing_alpaca_small](https://huggingface.co/datasets/HuggingFaceH4/testing_alpaca_small/tree/71a80d4ba17d70406a891b03e89f609ef0024b38) | audited | 200 | 105 | 0 | 0 | 0 | edited: 105 |
| [argilla/ultrafeedback-binarized-preferences-cleaned-kto](https://huggingface.co/datasets/argilla/ultrafeedback-binarized-preferences-cleaned-kto/tree/809993879c4c389f965bb9e2b37968c3aceffe4f) | audited | 230720 | 105 | 1423 | 37058 | 39 | chosen_changed: 70, edited: 35 |
| [CohereLabs/Global-MMLU](https://huggingface.co/datasets/CohereLabs/Global-MMLU/tree/0e619dbeb34206cd48705a1a0ea7fb21cae09993) | audited | 601734 | 85 | 0 | 3631 | 0 | corrected: 85 |
| [RLHFlow/UltraFeedback-preference-standard](https://huggingface.co/datasets/RLHFlow/UltraFeedback-preference-standard/tree/caad75bface3d66c59a14e1d40147a8608a383b0) | audited | 340025 | 43 | 424 | 0 | 2333 | chosen_changed: 18, edited: 15, reversed: 10 |
| [argilla/ultrafeedback-binarized-preferences-cleaned](https://huggingface.co/datasets/argilla/ultrafeedback-binarized-preferences-cleaned/tree/770076f077c4c5e298498fa32f804857f46d5134) | audited | 60917 | 43 | 1097 | 0 | 0 | chosen_changed: 27, edited: 14, reversed: 2 |
| [ai2-adapt-dev/ultrafeedback-small](https://huggingface.co/datasets/ai2-adapt-dev/ultrafeedback-small/tree/c8adcf5326af483648a4bb65e404c752aa02fbda) | audited | 1000 | 33 | 0 | 0 | 0 | chosen_changed: 28, reversed: 5 |
| [trl-lib/ultrafeedback_binarized](https://huggingface.co/datasets/trl-lib/ultrafeedback_binarized/tree/47124cb5778f5d50de1c7676a412828f3ea7c555) | audited | 63135 | 15 | 1984 | 0 | 0 | edited: 15 |
| [TIGER-Lab/MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/tree/b189ec765aa7ed75c8acfea42df31fdae71f97be) | audited | 12102 | 4 | 0 | 15 | 0 | corrected: 4 |
| [YYYYYYibo/ultrafeedback_binarized_imp_sam_1_minpi_1_part_2](https://huggingface.co/datasets/YYYYYYibo/ultrafeedback_binarized_imp_sam_1_minpi_1_part_2/tree/bea04704dd5067e8dd9498b12c9686d96bc07cc0) | audited | 19100 | 4 | 604 | 0 | 0 | edited: 4 |
| [YYYYYYibo/ultrafeedback_binarized_imp_sam_minpi_2_part_2](https://huggingface.co/datasets/YYYYYYibo/ultrafeedback_binarized_imp_sam_minpi_2_part_2/tree/3a00dfa98d520f2e97eb494cd13110afe659ccdf) | audited | 19100 | 4 | 604 | 0 | 0 | edited: 4 |
| [llmat/dpo-orpo-mix-50k](https://huggingface.co/datasets/llmat/dpo-orpo-mix-50k/tree/d1eec72c709d5b1cde9ca47aae6b39934f8dab01) | audited | 54176 | 1 | 481 | 0 | 0 | edited: 1 |
| [mlabonne/orpo-dpo-mix-40k](https://huggingface.co/datasets/mlabonne/orpo-dpo-mix-40k/tree/0f72511202b8f093e9be60e1683d84b046062e36) | audited | 44245 | 1 | 349 | 0 | 0 | edited: 1 |
| [vicgalle/alpaca-gpt4](https://huggingface.co/datasets/vicgalle/alpaca-gpt4/tree/f7e3ded725cb81e8e564e32feb12860f376f2b51) | audited | 52002 | 1 | 47395 | 0 | 0 | removed: 1 |
| [yahma/alpaca-cleaned](https://huggingface.co/datasets/yahma/alpaca-cleaned/tree/12567cabf869d7c92e573c7c783905fc160e9639) | audited (control) | 51760 | 1 | 47399 | 0 | 0 | removed: 1 |
| [3dcodeverse/3dcodeverse-2m](https://huggingface.co/datasets/3dcodeverse/3dcodeverse-2m) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [5CD-AI/Vietnamese-Intel-orca_dpo_pairs-gg-translated](https://huggingface.co/datasets/5CD-AI/Vietnamese-Intel-orca_dpo_pairs-gg-translated/tree/e49ea6f9f46370fac2188091392a6f4657bda3c9) | unreadable: ValueError: No parseable rows; hf://datasets/5CD-AI/Vietnamese-Intel-orca_dpo_pairs-gg-translated@e49ea6f9f46370fac2188091392a6f4657bda3c9/orca_rlhf_vi.json row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, me |  |  |  |  |  |  |
| [BAAI/Infinity-Instruct](https://huggingface.co/datasets/BAAI/Infinity-Instruct/tree/bddc39a8feadbd679c30623197f4e736b7e75b48) | excluded: Gated or private |  |  |  |  |  |  |
| [BramVanroy/orca_dpo_pairs_dutch_cleaned](https://huggingface.co/datasets/BramVanroy/orca_dpo_pairs_dutch_cleaned/tree/db8e908179049ae0c63fb7ff8d5f69303d75be21) | audited | 31557 | 0 | 0 | 10519 | 0 |  |
| [CohereLabs/Global-MMLU-Lite](https://huggingface.co/datasets/CohereLabs/Global-MMLU-Lite/tree/36c2fd756f19ccf13a9a96c8e53ccecc02192b8b) | audited | 14000 | 0 | 0 | 46 | 0 |  |
| [CyberNative/Code_Vulnerability_Security_DPO](https://huggingface.co/datasets/CyberNative/Code_Vulnerability_Security_DPO/tree/bb962a250ec4d1c84cf5440a21376aea839bef23) | unreadable: JSONDecodeError: Extra data: line 2 column 1 (char 1301) |  |  |  |  |  |  |
| [DAGroup-PKU/Open-HumanWAM-50K](https://huggingface.co/datasets/DAGroup-PKU/Open-HumanWAM-50K) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [Dagonulca/figofigofigofigo](https://huggingface.co/datasets/Dagonulca/figofigofigofigo) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [HennyPr/ps2_hf2](https://huggingface.co/datasets/HennyPr/ps2_hf2) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [HuggingFaceH4/ultrafeedback_binarized](https://huggingface.co/datasets/HuggingFaceH4/ultrafeedback_binarized/tree/3949bf5f8c17c394422ccfab0c31ea9c20bdeb85) | excluded (control): Per-dataset resource limit |  |  |  |  |  |  |
| [HumanLLMs/Human-Like-DPO-Dataset](https://huggingface.co/datasets/HumanLLMs/Human-Like-DPO-Dataset/tree/2d9ace4b067dee4a1a0370cefd495e2d486c00c9) | audited | 27282 | 0 | 0 | 0 | 0 |  |
| [IaLoverSpaghetti/LocaIAinHTML](https://huggingface.co/datasets/IaLoverSpaghetti/LocaIAinHTML) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [InnovatorLab/Innovator-VL-Instruct-46M](https://huggingface.co/datasets/InnovatorLab/Innovator-VL-Instruct-46M/tree/1e7bac4db314fcc99e43601632c6ad7de71b3a6c) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [Ja-ck/Orca-DPO-Pairs-KO](https://huggingface.co/datasets/Ja-ck/Orca-DPO-Pairs-KO/tree/700b5f5a8b63323878697e98013f3a5088afb518) | unreadable: JSONDecodeError: Extra data: line 2 column 1 (char 929) |  |  |  |  |  |  |
| [LazyAGI/GSM8K_Deepseek_R1_Distill-Data-7148](https://huggingface.co/datasets/LazyAGI/GSM8K_Deepseek_R1_Distill-Data-7148/tree/341a057943d30d240aa4155cd1969ad376f2ca79) | audited | 7148 | 0 | 0 | 0 | 0 |  |
| [Linzhan/Mixamo-Animations-Characters](https://huggingface.co/datasets/Linzhan/Mixamo-Animations-Characters/tree/7f134bc734557b1d9516cb476d25ea1f577e45c1) | unreadable: ValueError: No parseable rows; hf://datasets/Linzhan/Mixamo-Animations-Characters@7f134bc734557b1d9516cb476d25ea1f577e45c1/scripts/manifests/animation_manifest.jsonl row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, ch |  |  |  |  |  |  |
| [MAmmoTH-VL/MAmmoTH-VL-Instruct-12M](https://huggingface.co/datasets/MAmmoTH-VL/MAmmoTH-VL-Instruct-12M/tree/bac8f77cb8a8f9c4d0de407c6e3a589bd722562a) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [Mathoctopus/GSM8KInstruct_Parallel](https://huggingface.co/datasets/Mathoctopus/GSM8KInstruct_Parallel/tree/dd8076b83bacd7c6ade2829317e8a500c6ffbec4) | unreadable: JSONDecodeError: Extra data: line 2 column 1 (char 533) |  |  |  |  |  |  |
| [N8Programs/gsm8k-r1](https://huggingface.co/datasets/N8Programs/gsm8k-r1/tree/ee3db444a4ab582aa9b9cd78d358844e351ed032) | audited | 7473 | 0 | 0 | 423 | 0 |  |
| [OPR-Project/OxfordRobotCar_OpenPlaceRecognition](https://huggingface.co/datasets/OPR-Project/OxfordRobotCar_OpenPlaceRecognition) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [Osamap3/PSP_ph](https://huggingface.co/datasets/Osamap3/PSP_ph) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [QingyiSi/Alpaca-CoT](https://huggingface.co/datasets/QingyiSi/Alpaca-CoT/tree/18add89e3b884703ec869a5c6e2bcf1412ee7edc) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [Salesforce/wikitext](https://huggingface.co/datasets/Salesforce/wikitext) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [WizardLMTeam/WizardLM_evol_instruct_V2_196k](https://huggingface.co/datasets/WizardLMTeam/WizardLM_evol_instruct_V2_196k/tree/8a7d15a83028b5c93915677704f492839e2675f6) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [agibot-world/AgiBotWorld2026](https://huggingface.co/datasets/agibot-world/AgiBotWorld2026) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [alibayram/turkish_mmlu](https://huggingface.co/datasets/alibayram/turkish_mmlu/tree/30c94d45e29424a074dc754910fb44019284cc91) | excluded: Gated or private |  |  |  |  |  |  |
| [allenai/Dolci-DPO-Model-Response-Pool](https://huggingface.co/datasets/allenai/Dolci-DPO-Model-Response-Pool/tree/0337e3ae3fe55b47bf5aab317124c921b531fd54) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [allenai/MolmoAct-Midtraining-Mixture](https://huggingface.co/datasets/allenai/MolmoAct-Midtraining-Mixture/tree/086a73a34c654ef8880af59e56938562160b020b) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [allenai/c4](https://huggingface.co/datasets/allenai/c4) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [allenai/dolma3_mix-6T](https://huggingface.co/datasets/allenai/dolma3_mix-6T/tree/689a3ea2d8217e64d73a5058913fa43ad15e81aa) | unreadable: No supported physical data files |  |  |  |  |  |  |
| [allenai/dolma3_mix-6T-1025-7B](https://huggingface.co/datasets/allenai/dolma3_mix-6T-1025-7B/tree/2ca900fbe14e86c5c83d064d9f0882f1c0b8c05b) | unreadable: No supported physical data files |  |  |  |  |  |  |
| [allenai/objaverse](https://huggingface.co/datasets/allenai/objaverse) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [allenai/olmOCR-mix-0225](https://huggingface.co/datasets/allenai/olmOCR-mix-0225/tree/a602926844ed47c43439627fd16d3de45b39e494) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [allenai/olmo-mix-1124](https://huggingface.co/datasets/allenai/olmo-mix-1124/tree/99ee6aaace88779d1ef099d36251b91101c1679b) | unreadable: No supported physical data files |  |  |  |  |  |  |
| [allenai/tulu-3-sft-mixture](https://huggingface.co/datasets/allenai/tulu-3-sft-mixture/tree/b14afda60f1bbebe55d5d2fa1e4df5042f97f8be) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [allenai/ultrafeedback_binarized_cleaned](https://huggingface.co/datasets/allenai/ultrafeedback_binarized_cleaned/tree/f304ce59671d155273c861746581faa354d8a9af) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [arcee-ai/distilabel-intel-orca-dpo-pairs-binarized](https://huggingface.co/datasets/arcee-ai/distilabel-intel-orca-dpo-pairs-binarized/tree/97027b1fbe42f3f047fdb1c252d5fd1cf10e4f4a) | audited | 12859 | 0 | 1966 | 0 | 0 |  |
| [argilla/distilabel-capybara-dpo-7k-binarized](https://huggingface.co/datasets/argilla/distilabel-capybara-dpo-7k-binarized/tree/801d1307f5c886088678a2353dedfa7b3ce1cf94) | audited | 7563 | 0 | 0 | 0 | 0 |  |
| [argilla/distilabel-intel-orca-dpo-pairs](https://huggingface.co/datasets/argilla/distilabel-intel-orca-dpo-pairs/tree/0b10ec0df32c919f95126b203c8f5962b6875896) | audited (control) | 12859 | 0 | 1966 | 0 | 0 |  |
| [argilla/dpo-mix-7k](https://huggingface.co/datasets/argilla/dpo-mix-7k/tree/f8869fc91bde5c71a104667292addcbbfd15985d) | audited | 7500 | 0 | 543 | 0 | 0 |  |
| [argilla/ultrafeedback-binarized-preferences](https://huggingface.co/datasets/argilla/ultrafeedback-binarized-preferences/tree/737bab1bd42de611f3887e9d3e9866edf5df2780) | unreadable: ValueError: No parseable rows; hf://datasets/argilla/ultrafeedback-binarized-preferences@737bab1bd42de611f3887e9d3e9866edf5df2780/data/train-00000-of-00001-9dffc9d46d32c335.parquet row 0: Unknown row format; supported: preferences, instruction/input/output, ques |  |  |  |  |  |  |
| [axisrobotics/Franka-Datasets-v2](https://huggingface.co/datasets/axisrobotics/Franka-Datasets-v2) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [ayuo/hd_tmp](https://huggingface.co/datasets/ayuo/hd_tmp) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [banned-historical-archives/banned-historical-archives](https://huggingface.co/datasets/banned-historical-archives/banned-historical-archives) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [bigcode/self-oss-instruct-sc2-exec-filter-50k](https://huggingface.co/datasets/bigcode/self-oss-instruct-sc2-exec-filter-50k/tree/356bb069eee815daa6e23e9a282eeefe1490ad44) | audited | 50661 | 0 | 0 | 0 | 0 |  |
| [cais/mmlu](https://huggingface.co/datasets/cais/mmlu/tree/c30699e8356da336a370243923dbaf21066bb9fe) | excluded (control): Per-dataset resource limit |  |  |  |  |  |  |
| [challenge-2026/challenge_data](https://huggingface.co/datasets/challenge-2026/challenge_data) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [edinburgh-dawg/mmlu-redux-2.0](https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0/tree/372ea425445d51e1ba1188c56e5e893f8138621f) | audited (control) | 5700 | 0 | 85 | 27 | 0 |  |
| [ellamind/gsm8k-platinum-multilingual](https://huggingface.co/datasets/ellamind/gsm8k-platinum-multilingual/tree/5cc3c131feb98f4c61d45915666370f4f397ee0b) | unreadable: ValueError: No parseable rows; hf://datasets/ellamind/gsm8k-platinum-multilingual@5cc3c131feb98f4c61d45915666370f4f397ee0b/ces/test-00000-of-00001.parquet row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, mess |  |  |  |  |  |  |
| [filapro/cad-recode-v1.5](https://huggingface.co/datasets/filapro/cad-recode-v1.5) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [gijl/style-dpo](https://huggingface.co/datasets/gijl/style-dpo/tree/c026509b3d8ee199a0aa5ffcf77da03b1273c26e) | audited | 1752 | 0 | 0 | 1239 | 0 |  |
| [gililior/mmlu-prox-eval-predictions](https://huggingface.co/datasets/gililior/mmlu-prox-eval-predictions/tree/7ed529332cc75dfa3700ee35cbfb802d54f779a3) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [gretelai/gretel-math-gsm8k-v1](https://huggingface.co/datasets/gretelai/gretel-math-gsm8k-v1/tree/15e8c291e602ecc8b560652b986a1f654b8be540) | audited | 24878 | 0 | 0 | 0 | 0 |  |
| [hails/mmlu_no_train](https://huggingface.co/datasets/hails/mmlu_no_train/tree/b2e1ec9aa795adafe68e8e983248dbd4b52a1c60) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [harborframework/harbor-mix](https://huggingface.co/datasets/harborframework/harbor-mix/tree/c9696fd51d5b2ddf4a84ee24c41d40816f0f43af) | excluded: Gated or private |  |  |  |  |  |  |
| [hausmer/tg-channels-mixed-clean](https://huggingface.co/datasets/hausmer/tg-channels-mixed-clean/tree/d7013e183211d94e298eef7ac924ea644cb57b2c) | excluded: Gated or private |  |  |  |  |  |  |
| [horus-ai-labs/R1-Dstill-SFT-gsm8k](https://huggingface.co/datasets/horus-ai-labs/R1-Dstill-SFT-gsm8k/tree/3a3a8a694bdcccf13bb9d77180382efc700f380f) | unreadable: ValueError: No parseable rows; hf://datasets/horus-ai-labs/R1-Dstill-SFT-gsm8k@3a3a8a694bdcccf13bb9d77180382efc700f380f/data/train-00000-of-00001.parquet row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, messa |  |  |  |  |  |  |
| [huggingface/documentation-images](https://huggingface.co/datasets/huggingface/documentation-images) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [iamtarun/python_code_instructions_18k_alpaca](https://huggingface.co/datasets/iamtarun/python_code_instructions_18k_alpaca/tree/7cae181e29701a8663a07a3ea43c8e105b663ba1) | audited | 18612 | 0 | 0 | 0 | 0 |  |
| [ise-uiuc/Magicoder-Evol-Instruct-110K](https://huggingface.co/datasets/ise-uiuc/Magicoder-Evol-Instruct-110K/tree/b0079beaa0361d82412520b873715bee59cc7dd4) | audited | 111183 | 0 | 0 | 0 | 0 |  |
| [ise-uiuc/Magicoder-OSS-Instruct-75K](https://huggingface.co/datasets/ise-uiuc/Magicoder-OSS-Instruct-75K/tree/5f839b1f368a76b161028bb9edff055db34022b2) | unreadable: ValueError: No parseable rows; hf://datasets/ise-uiuc/Magicoder-OSS-Instruct-75K@5f839b1f368a76b161028bb9edff055db34022b2/data-oss_instruct-decontaminated.jsonl row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices |  |  |  |  |  |  |
| [k9cli/video-vec2wav2-tokenizer-2](https://huggingface.co/datasets/k9cli/video-vec2wav2-tokenizer-2) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [kuotient/orca-math-korean-dpo-pairs](https://huggingface.co/datasets/kuotient/orca-math-korean-dpo-pairs/tree/d2d04ff51a52c4aa74563982888279dfb4d5a317) | audited | 192848 | 0 | 0 | 0 | 0 |  |
| [laion/laion-voice-profiles-dpo](https://huggingface.co/datasets/laion/laion-voice-profiles-dpo/tree/13014e51a7c1944efbb8ee9349213213e79879bb) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [lavita/AlpaCare-MedInstruct-52k](https://huggingface.co/datasets/lavita/AlpaCare-MedInstruct-52k/tree/fad8593f748de481046e54f39400d5282f695280) | audited | 52002 | 0 | 0 | 0 | 0 |  |
| [li-lab/MMLU-ProX](https://huggingface.co/datasets/li-lab/MMLU-ProX/tree/8e6106a6c6ce1c5027e66cc338143cf997b2aa09) | audited | 343041 | 0 | 0 | 0 | 0 |  |
| [lighteval/mmlu](https://huggingface.co/datasets/lighteval/mmlu/tree/31d46ab06e6934bb0d95f6918668716d1db6f921) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [likaixin/InstructCoder](https://huggingface.co/datasets/likaixin/InstructCoder/tree/6a778a720284d6520b56bd03d5c3070930d41071) | audited | 115325 | 0 | 0 | 0 | 0 |  |
| [liuhaotian/LLaVA-Instruct-150K](https://huggingface.co/datasets/liuhaotian/LLaVA-Instruct-150K/tree/9d451dc7629cfe0469f6ae4432b765cd603d5fcb) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [lorn666/maxrl_smollm2_360m_gsm8k_rollouts_topk32](https://huggingface.co/datasets/lorn666/maxrl_smollm2_360m_gsm8k_rollouts_topk32/tree/dfd630936622c0dc673a4a30627e88b1cbdbebfe) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [lukaemon/mmlu](https://huggingface.co/datasets/lukaemon/mmlu/tree/3a1c98f4e1d967346d5f6e0024b8c416acbb2927) | unreadable: No supported physical data files |  |  |  |  |  |  |
| [m-a-p/CodeFeedback-Filtered-Instruction](https://huggingface.co/datasets/m-a-p/CodeFeedback-Filtered-Instruction/tree/a08c213a9748c66c15d0225814be80a2e77adf4a) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [madrylab/gsm8k-platinum](https://huggingface.co/datasets/madrylab/gsm8k-platinum/tree/e762492455a1cf7967de89f05b6bef72fc713b66) | audited (control) | 1209 | 0 | 10 | 0 | 0 |  |
| [mhenrichsen/alpaca_2k_test](https://huggingface.co/datasets/mhenrichsen/alpaca_2k_test/tree/d05c1cb585e462b16532a44314aa4859cb7450c6) | audited | 2000 | 0 | 1658 | 0 | 0 |  |
| [mixed-modality-search/MixBench25](https://huggingface.co/datasets/mixed-modality-search/MixBench25/tree/88e3916036ea0bdb205f4da885d6e947a565c1a0) | unreadable: ValueError: No parseable rows; hf://datasets/mixed-modality-search/MixBench25@88e3916036ea0bdb205f4da885d6e947a565c1a0/Google_WIT/corpus.jsonl row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, messages |  |  |  |  |  |  |
| [mlabonne/harmless_alpaca](https://huggingface.co/datasets/mlabonne/harmless_alpaca/tree/02c6a92cfcf11bb0c387334f8146d149d65b587f) | unreadable: ValueError: No parseable rows; hf://datasets/mlabonne/harmless_alpaca@02c6a92cfcf11bb0c387334f8146d149d65b587f/data/test-00000-of-00001.parquet row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, messages |  |  |  |  |  |  |
| [multilingual/orca_dpo_pairs](https://huggingface.co/datasets/multilingual/orca_dpo_pairs/tree/d55a8e47c4fef8d219401fa7d117407d889f953b) | audited | 64656 | 0 | 0 | 3 | 0 |  |
| [mvp-lab/LLaVA-OneVision-1.5-Instruct-Data](https://huggingface.co/datasets/mvp-lab/LLaVA-OneVision-1.5-Instruct-Data/tree/0efb7ad47f8ba36e1d262545cadec4cd8960dc5f) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [neashton/windsorml](https://huggingface.co/datasets/neashton/windsorml) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [nickrosh/Evol-Instruct-Code-80k-v1](https://huggingface.co/datasets/nickrosh/Evol-Instruct-Code-80k-v1/tree/3ae930c20d5496e2c8386872d5628c45f6957db4) | unreadable: ValueError: No parseable rows; hf://datasets/nickrosh/Evol-Instruct-Code-80k-v1@3ae930c20d5496e2c8386872d5628c45f6957db4/EvolInstruct-Code-80k.json row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, messages |  |  |  |  |  |  |
| [nicoboou/IDRCell100k](https://huggingface.co/datasets/nicoboou/IDRCell100k) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [nvidia/PhysicalAI-Robotics-GR00T-X-Embodiment-Sim](https://huggingface.co/datasets/nvidia/PhysicalAI-Robotics-GR00T-X-Embodiment-Sim) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [nvidia/simready-assets](https://huggingface.co/datasets/nvidia/simready-assets) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [open-llm-leaderboard-old/details_glenn2__gemma-7b-lora-distilabel-intel-orca-dpo-pairs](https://huggingface.co/datasets/open-llm-leaderboard-old/details_glenn2__gemma-7b-lora-distilabel-intel-orca-dpo-pairs/tree/3b2f2d54922f2924de2142f36068f98646f886d4) | unreadable: OSError |  |  |  |  |  |  |
| [open-r1/Mixture-of-Thoughts](https://huggingface.co/datasets/open-r1/Mixture-of-Thoughts/tree/e55fa28006c0d0ec60fb3547520f775dd42d02cd) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [openbmb/UltraFeedback](https://huggingface.co/datasets/openbmb/UltraFeedback/tree/40b436560ca83a8dba36114c22ab3c66e43f6d5e) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [roisincrtai/ptb-xl-1.0.3](https://huggingface.co/datasets/roisincrtai/ptb-xl-1.0.3) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [ryanmarten/OpenThoughts-1k-sample](https://huggingface.co/datasets/ryanmarten/OpenThoughts-1k-sample) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [spark-school/school-corpus](https://huggingface.co/datasets/spark-school/school-corpus) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [tasksource/mmlu](https://huggingface.co/datasets/tasksource/mmlu/tree/3631b9bdbf8709d1ec3292625cc839e5b5448018) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [tasl-lab/uniocc](https://huggingface.co/datasets/tasl-lab/uniocc) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [tatsu-lab/alpaca_eval](https://huggingface.co/datasets/tatsu-lab/alpaca_eval/tree/2edc6fad8be6b14ea7230aabfd08188da6b8b814) | unreadable: ValueError: No parseable rows; hf://datasets/tatsu-lab/alpaca_eval@2edc6fad8be6b14ea7230aabfd08188da6b8b814/df_gamed.csv row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, messages |  |  |  |  |  |  |
| [themohal/saraiki-dpo-sft-dataset](https://huggingface.co/datasets/themohal/saraiki-dpo-sft-dataset/tree/030d7bc264097aeeb71d93e14bf7b2f92d35da27) | excluded: Gated or private |  |  |  |  |  |  |
| [tropos-labs/eigen-face-dataset-256](https://huggingface.co/datasets/tropos-labs/eigen-face-dataset-256) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [verl-team/gsm8k-v0.4.1](https://huggingface.co/datasets/verl-team/gsm8k-v0.4.1/tree/fca80fd42d01c3bbc8787bc2b6de78051db48619) | unreadable: ValueError: No parseable rows; hf://datasets/verl-team/gsm8k-v0.4.1@fca80fd42d01c3bbc8787bc2b6de78051db48619/test.parquet row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, messages |  |  |  |  |  |  |
| [when2rl/distilabel-intel-orca-dpo-pairs_cleaned_reformatted](https://huggingface.co/datasets/when2rl/distilabel-intel-orca-dpo-pairs_cleaned_reformatted/tree/0235b7d25db40ab7393bd462ed1ac6df7e0e4d03) | audited | 12815 | 0 | 1966 | 0 | 0 |  |
| [whynlp/gsm8k-aug](https://huggingface.co/datasets/whynlp/gsm8k-aug/tree/62440e946e84a628b900b1777447cb06e31cad94) | audited | 387439 | 0 | 0 | 0 | 0 |  |
| [wyu1/Leopard-Instruct](https://huggingface.co/datasets/wyu1/Leopard-Instruct/tree/93317b272c5a9d9c0417fa6ea6e2be89ac9215ea) | excluded: Per-dataset resource limit |  |  |  |  |  |  |
| [xlangai/osworld_v2_assets](https://huggingface.co/datasets/xlangai/osworld_v2_assets) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [xlangai/ubuntu_osworld_file_cache](https://huggingface.co/datasets/xlangai/ubuntu_osworld_file_cache) | excluded: Global popularity hit outside the registered text-source families |  |  |  |  |  |  |
| [yyyzzzzyyy/MGM-DPO_VCIP](https://huggingface.co/datasets/yyyzzzzyyy/MGM-DPO_VCIP/tree/2b04bee20517b194758e7de7f7f575c16931e204) | unreadable: ValueError: No parseable rows; hf://datasets/yyyzzzzyyy/MGM-DPO_VCIP@2b04bee20517b194758e7de7f7f575c16931e204/LMM4LMM/data/sd3_5_eval_AGIQA-1K/ft_mos1.jsonl row 0: Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, me |  |  |  |  |  |  |

Reproduce with the commands below. Existing completed results resume by default; delete the ignored per-repository result files only to force re-reading. The committed search snapshot fixes the candidate list. Registry hashes are recorded; a changed catalog invalidates cached results. Byte limits apply to logical files, even if cached.

## Commands

From a development checkout; [environment setup](installation.md).

macOS/Linux (bash):

```bash
python -m eval.hub_audit --cache-dir .cache/huggingface
```

Windows (PowerShell):

```powershell
python -m eval.hub_audit --cache-dir .cache/huggingface
```
