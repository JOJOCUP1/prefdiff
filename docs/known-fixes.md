# Known version changes

Reproduce with the commands below. Every file in
`examples/fixes.manifest.json` is pinned and checked against its SHA-256 before
matching. `registry/index.json` checksums the resulting hash-only catalogs.

| Registry | Recorded changes | Scope |
| --- | ---: | --- |
| Orca | 1,966 reversed | Intel to Argilla; existing evaluation unchanged |
| UltraFeedback | 247 reversed; 1,734 chosen_changed; 793 removed | Two pinned H4 revisions |
| Alpaca | 47,399 edited | Unique unchanged instruction/input, different output |
| GSM8K | 10 corrected; 110 removed | Original test set to Platinum test set |
| MMLU | 85 corrected | Explicit single-choice replacements in Redux 2.0 |

These are source-relative version changes, not independent quality judgments.
The 47,399 Alpaca edits include formatting and wording changes beyond the
normalization rule. No claim is made that every edit improves an answer.
For example, [all 15 TRL edit matches](trl-edits.md) are cross-registry Alpaca
overlaps, including quotation/punctuation changes, a preface, and wording or
content rewrites. TRL matches the newer H4 preference identities exactly and
has no old UltraFeedback registry matches. Edited outputs do not establish
superseded preference labels and are excluded from the strict headline tiers.
Unmatched or edited instructions have no reliable lineage: 2,722 old and 2,477
new rows remain unmatched; three old duplicate-prompt rows are excluded.

UltraFeedback removals require a unique old prompt, absence from every new row,
and literal membership in the pinned TruthfulQA generation questions. That
explains 793 of 831 old rows with absent prompts; no filter cause is assigned to
the other 38. Equal-answer rows still establish prompt presence. Reversal and
chosen-change groups are disjoint by prompt; 62 duplicate-prompt rows abstain.
The published builder explicitly filters TruthfulQA. This is stronger evidence
than inferring removal from a missing preference pair.

The 10 GSM8K answer changes exactly agree with Platinum's `revised` markers.
The full published test set is a subset of the original; 110 absent questions
are registered as removed. This says nothing about removal from training data.

MMLU has 14,042 source rows; nine have duplicate normalized choices and abstain.
Of 5,700 Redux annotations, 27 cannot be parsed unambiguously, 5,587 do not give
a `wrong_groundtruth` replacement, and one replacement equals the original.
All 85 retained replacements name one distinct existing choice and independently
agree with the original annotation before applying its correction. No removal
is inferred from Redux's partial coverage.

No entire requested registry was skipped. Unsupported subsets are excluded as
described above. All sources, coordinates, evidence links and licenses are in
the index. Alpaca's original/upstream cleaned project names CC BY-NC 4.0 while
the cleaned Hub card names CC BY 4.0; both are recorded, not resolved by this
tool. Platinum's card has MIT metadata and CC BY-SA 4.0 annotation terms. The
software's MIT license does not relicense source datasets.

## Commands

From a development checkout; [environment setup](installation.md).

macOS/Linux (bash):

```bash
python -m eval.build_fixes --cache-dir .cache/huggingface
```

Windows (PowerShell):

```powershell
python -m eval.build_fixes --cache-dir .cache/huggingface
```
