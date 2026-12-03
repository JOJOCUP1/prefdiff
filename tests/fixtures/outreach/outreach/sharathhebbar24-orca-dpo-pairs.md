Hello, I checked `Sharathhebbar24/orca_dpo_pairs@25647d49d7111b2b57393cf56ce18ceabf613f1c` with [prefdiff](https://github.com/JOJOCUP1/prefdiff).

The registry contains 1,966 pairs changed between `Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb` and `argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896`. Matching uses NFC/whitespace-normalized prompts and unordered answers, excluding earlier conversation/system context.

Counts check all 1,966 registry keys separately in each split. Absent means no exact match among parsed rows.

| Split | Parsed rows | Old | New | Absent | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 1,000 | 138 | 0 | 1,828 | 0 |

Only 1,000 of 12,859 rows parse under the explicit mapping. The other 11,859 have inconsistent field/terminator placement and are excluded; absence is not a full-dataset claim.

Reproduce from the repository checkout with evaluation dependencies installed:

```sh
python -m eval.audit_registry --dataset Sharathhebbar24/orca_dpo_pairs --output outputs/audit_sharathhebbar24-orca-dpo-pairs.json
```

The cleaned orientation comes from Argilla's LLM-based re-rating. These are disagreements with that revision, not claims of objective error or actual model training. Please consider using `argilla/distilabel-intel-orca-dpo-pairs` for future builds, or noting the original-label agreement in the dataset card. Thanks.
