---
license: other
license_name: source-specific
license_link: https://github.com/JOJOCUP1/prefdiff/blob/092f9d012efd0f94ed7c078c982c2b83df3c55db/registry/index.json
tags:
  - dataset-audit
  - dataset-versions
configs:
  - config_name: orca
    data_files: orca.jsonl
  - config_name: ultrafeedback
    data_files: ultrafeedback.jsonl
  - config_name: alpaca
    data_files: alpaca.jsonl
  - config_name: gsm8k
    data_files: gsm8k.jsonl
  - config_name: mmlu
    data_files: mmlu.jsonl
---

# Known dataset changes

Hash-only source-relative versions, with full revision pins, source file
checksums, coordinates and evidence in `index.json`. No prompts or answers are
included. The software is MIT; this catalog does not relicense source data.
Source license notes are listed separately for each registry.

| Source family | Change types and counts |
| --- | --- |
| Orca | 1,966 reversed |
| UltraFeedback | 247 reversed; 1,734 chosen_changed; 793 removed |
| Alpaca | 47,399 edited |
| GSM8K | 10 corrected; 110 removed |
| MMLU | 85 corrected |

“Superseded” means an exact match to the cited older version. It is not an
independent quality judgment. Edited Alpaca outputs are not all claimed to be
corrections. Re-rating is not objective preference ground truth. Removal is
source-specific and absence alone does not demonstrate that a fix was applied.

Construction, excluded subsets and license discrepancies:
https://github.com/JOJOCUP1/prefdiff/blob/main/eval/KNOWN_FIXES.md.
Use `prefdiff doctor` with the index; the old reversal-only export is separate.
