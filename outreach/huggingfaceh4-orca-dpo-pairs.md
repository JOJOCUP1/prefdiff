Hello, I checked `HuggingFaceH4/orca_dpo_pairs@31c9da6c8e51cf13a141ca1baa5f9f34470f0057` with [prefdiff](https://github.com/JOJOCUP1/prefdiff).

The registry contains 1,966 pairs changed between `Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb` and `argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896`. Matching uses NFC/whitespace-normalized prompts and unordered answers, excluding earlier conversation/system context.

Counts check all 1,966 registry keys separately in each split. Absent means no exact match among parsed rows.

| Split | Parsed rows | Old | New | Absent | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: |
| train_prefs | 12,359 | 1,890 | 0 | 76 | 0 |
| test_prefs | 500 | 76 | 0 | 1,890 | 0 |

Intel overlap is measured from the content; the card names OpenOrca rather than Intel.

Reproduce from the repository checkout with evaluation dependencies installed:

```sh
python -m eval.audit_registry --dataset HuggingFaceH4/orca_dpo_pairs --output outputs/audit_huggingfaceh4-orca-dpo-pairs.json
```

The cleaned orientation comes from Argilla's LLM-based re-rating. These are disagreements with that revision, not claims of objective error or actual model training. Please consider using `argilla/distilabel-intel-orca-dpo-pairs` for future builds, or noting the original-label agreement in the dataset card. Thanks.
