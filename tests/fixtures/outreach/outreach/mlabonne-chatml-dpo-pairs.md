Hello, I checked `mlabonne/chatml_dpo_pairs@83b4615b4141d3f1b3e68de21f62994d9cfd7e12` with [prefdiff](https://github.com/JOJOCUP1/prefdiff).

The registry contains 1,966 pairs changed between `Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb` and `argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896`. Matching uses NFC/whitespace-normalized prompts and unordered answers, excluding earlier conversation/system context.

Counts check all 1,966 registry keys separately in each split. Absent means no exact match among parsed rows.

| Split | Parsed rows | Old | New | Absent | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 12,859 | 1,966 | 0 | 0 | 0 |

No rows were unparseable or ambiguous under the explicit mapping.

Reproduce from the repository checkout with evaluation dependencies installed:

```sh
python -m eval.audit_registry --dataset mlabonne/chatml_dpo_pairs --output outputs/audit_mlabonne-chatml-dpo-pairs.json
```

The cleaned orientation comes from Argilla's LLM-based re-rating. These are disagreements with that revision, not claims of objective error or actual model training. Please consider using `argilla/distilabel-intel-orca-dpo-pairs` for future builds, or noting the original-label agreement in the dataset card. Thanks.
