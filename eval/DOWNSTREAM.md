# Downstream check

Dataset: `llmat/dpo-orpo-mix-50k` at `d1eec72c709d5b1cde9ca47aae6b39934f8dab01`. File checksums and mappings are in `examples/manifest.json`.

Each chosen/rejected message array must end in an assistant message and contain an earlier user message. The prompt is the last user content before that final assistant; the answer is the final assistant content. Both prompts must agree after NFC/whitespace normalization. Earlier history, system messages and the mixture's scalar prompt column are excluded. Rows outside this rule are recorded as unparseable, with their original coordinates.

## Counts

| Measure | Count |
| --- | ---: |
| Reversed source pairs checked | 1,966 |
| Parsed downstream rows | 54,176 |
| Unparseable downstream rows | 0 |
| `contains_old_orientation` | 0 |
| `contains_new_orientation` | 207 |
| `not_present` | 1,759 |
| `ambiguous` | 0 |

`contains_old_orientation` means the mix retains the old choice for that exact pair; `contains_new_orientation` means it uses the cleaned choice. These labels describe revision agreement, not independent answer-quality judgments. A duplicated matching pair key is ambiguous even if both copies have the same orientation. `not_present` means the exact extracted identity was not found among parsed rows; edits, earlier context and any unparseable rows are outside that statement.

## Five examples

Examples are deterministic and include each nonempty class before repeating classes. Row indexes are zero-based. An absent pair has source coordinates but no downstream coordinate.

| Pair key | Status | Old coordinate | New coordinate | Downstream coordinate |
| --- | --- | --- | --- | --- |
| `00445fbd51d7d78fb67613f64c45f80951e8b2ff118147a7e543c660b3986442` | `contains_new_orientation` | `hf://datasets/Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb/orca_rlhf.jsonl#row=948` | `hf://datasets/argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896/data/train-00000-of-00001.parquet#row=948` | `hf://datasets/llmat/dpo-orpo-mix-50k@d1eec72c709d5b1cde9ca47aae6b39934f8dab01/data/train-00000-of-00001.parquet#row=5333` |
| `0009fa6aef48e064ff2e443ef29bd5eef126c137f523c989bbe839c5d1d885bf` | `not_present` | `hf://datasets/Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb/orca_rlhf.jsonl#row=7286` | `hf://datasets/argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896/data/train-00000-of-00001.parquet#row=7286` | No matching parsed row |
| `0224477c6f5becfa95f637ba1cccf7bb5a7e9060c9aed3e297c4b046a3a3245a` | `contains_new_orientation` | `hf://datasets/Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb/orca_rlhf.jsonl#row=1686` | `hf://datasets/argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896/data/train-00000-of-00001.parquet#row=1686` | `hf://datasets/llmat/dpo-orpo-mix-50k@d1eec72c709d5b1cde9ca47aae6b39934f8dab01/data/train-00000-of-00001.parquet#row=5535` |
| `004186cc3520e55cdc032887d5e6d5981ef05cc8584b690520ee3a2740102538` | `not_present` | `hf://datasets/Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb/orca_rlhf.jsonl#row=11595` | `hf://datasets/argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896/data/train-00000-of-00001.parquet#row=11595` | No matching parsed row |
| `0456d41c886dc0285690d7e11ed7418e57ce67a6ab8b70e3881230f8cbe2ed2d` | `contains_new_orientation` | `hf://datasets/Intel/orca_dpo_pairs@624952e3f420ae18d88b31977ee2ea436c833abb/orca_rlhf.jsonl#row=2873` | `hf://datasets/argilla/distilabel-intel-orca-dpo-pairs@0b10ec0df32c919f95126b203c8f5962b6875896/data/train-00000-of-00001.parquet#row=2873` | `hf://datasets/llmat/dpo-orpo-mix-50k@d1eec72c709d5b1cde9ca47aae6b39934f8dab01/data/train-00000-of-00001.parquet#row=5886` |

## Unparseable rows

No downstream rows were unparseable under this extraction rule.

## Reproduce

```powershell
python -m eval.downstream --manifest examples/manifest.json --cache-dir .cache/huggingface --output eval
```

The command verifies all three pinned files, runs the comparison without answer-key columns, checks every reversed key in the mix, and writes `DOWNSTREAM.md` and `downstream_metrics.json`. The JSON includes every reversed key's status and downstream coordinates, plus all parse failures.
