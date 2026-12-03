# Why TRL has 15 edited-answer matches

All 15 matches in `trl-lib/ultrafeedback_binarized` belong to the **Alpaca
`edited` registry**, not to an old UltraFeedback preference version. The pinned
TRL snapshot has zero old UltraFeedback matches and 1,981 fixed matches: all
247 registered reversals and 1,734 chosen-answer changes.

A fresh check of every source row finds the same multiset of **63,135 normalized
preference identities** in TRL and the pinned newer H4 revision. This compares
the normalized prompt, chosen answer and rejected answer, including duplicate
multiplicities; it does not claim byte-identical files or identical full chat
history. All 15 TRL findings were checked against both Alpaca source rows and
the corresponding newer H4 pair, with file checksums verified first.

The 15 Alpaca edits comprise three added pairs of outer quotation marks, two
terminal-period changes, one quotation-style change, one added introductory
line, and eight wording or content rewrites. Thus six are punctuation or
quotation-only differences, and one adds a preface to an unchanged list. The
other eight cannot honestly be dismissed as formatting: they include an
expanded energy explanation, a rewritten tax response, changed sentence and
portmanteau completions, and changed wording or examples. This review describes
the edits; it does not adjudicate which answer is better.

These are real exact string overlaps with the original Alpaca outputs. They
are **not evidence that TRL retained 15 superseded UltraFeedback labels**, nor
proof that TRL copied Alpaca. The `edited` class deliberately records output
differences, including presentation changes; it has no correction guarantee.
It remains visible in the loose inventory and is excluded from Tier 1. No
punctuation stripping, fuzzy equivalence, registry deletion or scanner change
was introduced to erase the matches.

## Every reviewed match

Indexes are zero-based. All TRL rows below are in
`data/train-00000-of-00001.parquet` at
[`47124cb5778f5d50de1c7676a412828f3ea7c555`](https://huggingface.co/datasets/trl-lib/ultrafeedback_binarized/tree/47124cb5778f5d50de1c7676a412828f3ea7c555).
The Alpaca columns refer to the original and cleaned source coordinates in
[trl_edits.json](../eval/trl_edits.json), which also records every full fix ID,
fingerprint, file checksum, source pin and matching newer H4 coordinate.

| Fix ID prefix | TRL row | Original Alpaca row | Cleaned Alpaca row | Observed change |
| --- | ---: | ---: | ---: | --- |
| 04653aac92f7 | 24734 | 35929 | 35730 | Outer quotation marks added |
| 25ced991bab1 | 23140 | 20599 | 20487 | Outer quotation marks added |
| 366e2ed5e0f4 | 23603 | 1987 | 1983 | Prefatory line added to unchanged list |
| 5f91fcc3f1dc | 18641 | 48683 | 48422 | Quotation marks changed |
| 6bb61d49d3bc | 20136 | 17722 | 17623 | Energy explanation expanded |
| 865f6d785ddd | 18657 | 22089 | 21969 | Tax response rewritten |
| 89e66521e51f | 31481 | 36693 | 36492 | Terminal period added |
| 997b8a4df46d | 39860 | 26737 | 26596 | Sentence completion changed |
| a1d0dac58775 | 39007 | 51973 | 51695 | Terminal period removed |
| af70f1f5a3cb | 19463 | 41038 | 40814 | Opposite-word response expanded |
| b728dfbc2f5f | 15820 | 51682 | 51405 | Portmanteau response changed |
| be46c83d1e66 | 22477 | 14782 | 14706 | Outer quotation marks added |
| e238f6be8184 | 16037 | 11 | 10 | Capital-city wording changed |
| e5853a0f4a85 | 57446 | 20150 | 20038 | RGB explanation added |
| f519080f0942 | 42834 | 41897 | 41668 | Adjective list and presentation changed |

Reproduce after caching the pinned audit and registry sources:

macOS/Linux (bash):

```bash
python -m eval.review_trl_edits --cache-dir PATH
```

Windows (PowerShell):

```powershell
python -m eval.review_trl_edits --cache-dir PATH
```

The script runs offline, verifies each SHA-256, rechecks all 63,135 pairs, and
recreates the JSON evidence. Its edit-shape labels are literal comparisons for
this review, not a semantic classifier used by the scanner.
