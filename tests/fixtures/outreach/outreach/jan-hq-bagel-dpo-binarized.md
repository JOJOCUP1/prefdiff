Hello, I checked `jan-hq/bagel_dpo_binarized@ff445c9e75e127d5867a54258cadfcfbd87a9da2` with [prefdiff](https://github.com/JOJOCUP1/prefdiff).

The [Tier 1 audit](https://github.com/JOJOCUP1/prefdiff/blob/main/eval/HUB_TIERS.md) finds **3,670 distinct old-version rows**: 2,136 reversals and 1,534 chosen-answer changes across Orca and UltraFeedback. This excludes nine Alpaca edits and all removals; 3,482 matches are in train and 188 in test. These are stored-row matches, not evidence of actual model training.

The registry contains 1,966 pairs changed between `Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb` and `argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896`. Matching uses NFC/whitespace-normalized prompts and unordered answers, excluding earlier conversation/system context.

The Orca-only breakdown checks all 1,966 keys separately in each split:

| Split | Parsed rows | Old | New | Absent | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: |
| test | 2,971 | 94 | 0 | 1,872 | 0 |
| train | 56,435 | 1,832 | 0 | 134 | 0 |

Intel lineage is inferred from exact content overlap; the card does not document a build recipe.

Reproduce from the repository checkout with evaluation dependencies installed:

```sh
python -m eval.audit_registry --dataset jan-hq/bagel_dpo_binarized --output outputs/audit_jan-hq-bagel-dpo-binarized.json
```

The cleaned orientation comes from Argilla's LLM-based re-rating. These are disagreements with that revision, not claims of objective error or actual model training. Please consider using `argilla/distilabel-intel-orca-dpo-pairs` for future builds, or noting the original-label agreement in the dataset card. Thanks.
