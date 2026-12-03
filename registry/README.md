---
license: apache-2.0
task_categories:
  - text-classification
tags:
  - preference-data
  - dataset-audit
  - dpo
configs:
  - config_name: default
    data_files:
      - split: train
        path: intel_orca_argilla.jsonl
---

# Known preference reversals

This registry contains 1,966 exact pair identities whose chosen and rejected answers swapped between pinned Intel/orca_dpo_pairs and argilla/distilabel-intel-orca-dpo-pairs revisions. It contains hashes and source revision identifiers only, with no prompts or answers. The implementation and evaluation are in [prefdiff](https://github.com/JOJOCUP1/prefdiff).

"Reversed" means disagreement with Argilla's LLM-based re-rating, not objective error. The registry does not establish answer quality, which models trained on a row, or semantic absence when an exact identity is missing.

## Construction

The scanner reads only mapped prompt, chosen and rejected text. It normalizes Unicode NFC and collapses whitespace, hashes each field with SHA-256, then hashes `prompt_hash:smaller_answer_hash:larger_answer_hash` as ASCII. A unique identity on both sides with opposite chosen hashes is included. Duplicate identities and identical normalized answers are excluded. The Argilla answer-key columns are used separately to evaluate recorded changes, never to construct keys.

Each JSONL object has `key`, `prompt_hash`, sorted `answer_hashes`, `old_chosen_hash`, `new_chosen_hash`, and `old_source` / `new_source` objects with `repo_id` and full revision hash. Keys are sorted. Source files and their SHA-256 checksums are pinned in [examples/manifest.json](https://github.com/JOJOCUP1/prefdiff/blob/main/examples/manifest.json).

- Intel revision: `624952e3f420ae18d88b31977ee2ea436c833abb`
- Argilla revision: `0b10ec0df32c919f95126b203c8f5962b6875896`

From a checkout with the evaluation extra installed:

macOS/Linux (bash):

```bash
python -m eval.build_registry --manifest examples/manifest.json --cache-dir .cache/huggingface
prefdiff check-registry data.parquet --mapping mapping.json --registry registry/intel_orca_argilla.jsonl --json summary.json --csv findings.csv --html report.html
```

Windows (PowerShell):

```powershell
python -m eval.build_registry --manifest examples/manifest.json --cache-dir .cache/huggingface
prefdiff check-registry data.parquet --mapping mapping.json --registry registry/intel_orca_argilla.jsonl --json summary.json --csv findings.csv --html report.html
```

The build command also checks the three pinned original-data downstreams against the prior audit. Registry checking needs only this hash file and the candidate dataset. It reports old orientation, new orientation, not present or ambiguous, with coordinates. Duplicate matching keys abstain even if their orientations agree. Missing keys mean absent among parsed exact identities only. Last-turn mappings omit earlier context; the registry uses the source question, without the separate system field.

Hashes are fingerprints, not a privacy guarantee: public source text can be hashed to recover membership. Source datasets retain their own licenses. This registry is distributed under Apache-2.0, matching the reference datasets' license declaration; the prefdiff software is MIT.
