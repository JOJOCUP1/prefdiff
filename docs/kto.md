# KTO extraction check

Dataset: `argilla/ultrafeedback-binarized-preferences-cleaned-kto` at `809993879c4c389f965bb9e2b37968c3aceffe4f`.

The generic response adapter initially ignored Boolean negative labels and reported 1,014 unambiguous old-version rows. This was an extraction error caught before publication, not a result to use in the Hub headline.

After excluding negative unary preferences, the check reports **105 old-version rows** and **1,423 fixed-version rows**. All 193,662 eligible rows have label=true. The 37,058 label=false rows are retained as exclusion diagnostics with coordinates. An independent pass over every old-match coordinate found zero negative labels.

These are positive-completion matches, not pair reversals. KTO can label both versions positive; a single completion cannot establish an unordered answer pair. Automatic proposal rewrites abstain because changing one completion can conflict with another labeled row.

| File | Zero-based row | Label |
| --- | ---: | --- |
| `data/train-00000-of-00002.parquet` | 62543 | false |
| `data/train-00000-of-00002.parquet` | 72037 | false |
| `data/train-00000-of-00002.parquet` | 105856 | false |
| `data/train-00000-of-00002.parquet` | 111493 | false |
| `data/train-00001-of-00002.parquet` | 39173 | false |

Pins, byte checksums and machine-readable before/after counts are in `kto_correction.json`. The full Hub cohort is rerun with the corrected adapter before finalizing its headline. The Intel/Argilla comparison and its 100% precision/recall result are unchanged.
