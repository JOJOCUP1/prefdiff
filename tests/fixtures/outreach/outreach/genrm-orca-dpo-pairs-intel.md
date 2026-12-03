Hello, I checked `GenRM/orca_dpo_pairs-Intel@9d93ece2a32381ab77221df98c24f3d474a03b75` with [prefdiff](https://github.com/JOJOCUP1/prefdiff).

The registry contains 1,966 pairs changed between `Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb` and `argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896`. Matching uses NFC/whitespace-normalized prompts and unordered answers, excluding earlier conversation/system context.

Counts check all 1,966 registry keys separately in each split. Absent means no exact match among parsed rows.

| Split | Parsed rows | Old | New | Absent | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 12,859 | 1,966 | 0 | 0 | 0 |

The source JSONL is byte-identical to Intel's reference file; this is a copy check.

Reproduce from the repository checkout with evaluation dependencies installed:

```sh
python -m eval.audit_registry --dataset GenRM/orca_dpo_pairs-Intel --output outputs/audit_genrm-orca-dpo-pairs-intel.json
```

The cleaned orientation comes from Argilla's LLM-based re-rating. These are disagreements with that revision, not claims of objective error or actual model training. Please consider using `argilla/distilabel-intel-orca-dpo-pairs` for future builds, or noting the original-label agreement in the dataset card. Thanks.
