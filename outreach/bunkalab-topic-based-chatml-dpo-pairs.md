Hello, I checked `bunkalab/topic_based_chatml_dpo_pairs@32ba79ccef5ffbd4eac5c7302077a62f5e030638` with [prefdiff](https://github.com/JOJOCUP1/prefdiff).

The registry contains 1,966 pairs changed between `Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb` and `argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896`. Matching uses NFC/whitespace-normalized prompts and unordered answers, excluding earlier conversation/system context.

Counts check all 1,966 registry keys separately in each split. Absent means no exact match among parsed rows.

| Split | Parsed rows | Old | New | Absent | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 2,084 | 139 | 0 | 1,793 | 34 |

The 34 ambiguous keys span 76 duplicate rows. Every copy has the original orientation, but duplicated identities are excluded from confident Old counts.

Reproduce from the repository checkout with evaluation dependencies installed:

```sh
python -m eval.audit_registry --dataset bunkalab/topic_based_chatml_dpo_pairs --output outputs/audit_bunkalab-topic-based-chatml-dpo-pairs.json
```

The cleaned orientation comes from Argilla's LLM-based re-rating. These are disagreements with that revision, not claims of objective error or actual model training. Please consider using `argilla/distilabel-intel-orca-dpo-pairs` for future builds, or noting the original-label agreement in the dataset card. Thanks.
