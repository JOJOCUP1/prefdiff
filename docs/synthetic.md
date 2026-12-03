# Synthetic evaluation

Measured 108 seeded trials with 500 base rows each, seeds [11, 29, 47] and mutation rates [0.01, 0.1, 0.3]. All inputs are generated locally; no model calls or downloads are used.

## Oracle and measurement

The generator tracks original/new physical row-coordinate pairs before giving only prompt/chosen/rejected text to the scanner. The oracle does not call scanner identities. Exact eligibility is computed separately with normalized text tuples: both sides must have one matching unordered pair, with distinct answers. All-swap recall keeps intended flips whose answers were edited or whose key was duplicated in its denominator. Eligible recall excludes those unmatchable cases. Empty prediction or truth denominators are `n/a`, not 100%.

Each ordinary pair has similar chosen/rejected answers that differ in the accept/reject decision. Repeated-prompt scenarios have two different answer pairs per prompt. Unselected rows and explicit no-flip scenarios provide negative controls. These are controlled examples, not evidence about real-world near-duplicate accuracy.

Rates select the fraction flipped or edited/removed. In `shuffled_swaps`, all new rows are shuffled; in `id_changed_swaps` and `normalized_swaps`, every new row receives the nuisance change while only the selected fraction flips. The three `_unchanged` controls apply the named transformation only to the selected fraction. Duplicates are appended alternately to old/new, with changed IDs; they deliberately remain ambiguous. Edited answers append a short sentence; edited-and-swapped rows first swap, then edit the new chosen answer. Removed rows are replaced with unrelated added rows.

The difflib baseline runs `SequenceMatcher(autojunk=False)` on the same serialized JSONL rows. It searches globally across deleted/inserted lines for raw prompt plus unordered-answer identities and opposite orientation, ignoring IDs when matching. It abstains on raw duplicate identities. Thus it can recover reordered and ID-changed exact swaps. It does not normalize Unicode/whitespace or infer semantic preferences. Deleted/inserted counts are line changes, not predictions of flips. This baseline is different from the stronger normalized DuckDB baseline, which remains equally accurate on exact identities.

## Overall results

| Detector / denominator | TP | FP | FN | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| prefdiff, all intended swaps | 3,075 | 0 | 1,230 | 100.0% | 71.4% |
| prefdiff, exact-eligible swaps | 3,075 | 0 | 0 | 100.0% | 100.0% |
| difflib raw reversal baseline, all intended swaps | 2,460 | 0 | 1,845 | 100.0% | 57.1% |

Totals pool 3 seeds at each rate; these scenarios are equally weighted by their generated swap counts, not by an estimated real-world prevalence.

## By change type and rate

Counts and metrics below pool the configured seeds. `Eligible` is the number of eligible swap events; `Ambig.` counts ambiguous pair keys, not rows. Line counts include moved unchanged rows.

| Change | Rate | Intended swaps | Eligible | Exact P / R | Eligible R | Line baseline P / R | Ambig. | Old-only / new-only | Deleted / inserted lines |
| --- | ---: | ---: | ---: | --- | ---: | --- | ---: | ---: | ---: |
| `swaps` | 1% | 15 | 15 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 15 / 15 |
| `swaps` | 10% | 150 | 150 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 150 / 150 |
| `swaps` | 30% | 450 | 450 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 450 / 450 |
| `shuffled_swaps` | 1% | 15 | 15 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 1460 / 1460 |
| `shuffled_swaps` | 10% | 150 | 150 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 1475 / 1475 |
| `shuffled_swaps` | 30% | 450 | 450 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 1475 / 1475 |
| `id_changed_swaps` | 1% | 15 | 15 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 1500 / 1500 |
| `id_changed_swaps` | 10% | 150 | 150 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 1500 / 1500 |
| `id_changed_swaps` | 30% | 450 | 450 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 1500 / 1500 |
| `normalized_swaps` | 1% | 15 | 15 | 100.0% / 100.0% | 100.0% | n/a / 0.0% | 0 | 0 / 0 | 1500 / 1500 |
| `normalized_swaps` | 10% | 150 | 150 | 100.0% / 100.0% | 100.0% | n/a / 0.0% | 0 | 0 / 0 | 1500 / 1500 |
| `normalized_swaps` | 30% | 450 | 450 | 100.0% / 100.0% | 100.0% | n/a / 0.0% | 0 | 0 / 0 | 1500 / 1500 |
| `duplicate_key_swaps` | 1% | 15 | 0 | n/a / 0.0% | n/a | n/a / 0.0% | 15 | 0 / 0 | 24 / 21 |
| `duplicate_key_swaps` | 10% | 150 | 0 | n/a / 0.0% | n/a | n/a / 0.0% | 150 | 0 / 0 | 225 / 225 |
| `duplicate_key_swaps` | 30% | 450 | 0 | n/a / 0.0% | n/a | n/a / 0.0% | 450 | 0 / 0 | 675 / 675 |
| `repeated_prompt_swaps` | 1% | 15 | 15 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 15 / 15 |
| `repeated_prompt_swaps` | 10% | 150 | 150 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 150 / 150 |
| `repeated_prompt_swaps` | 30% | 450 | 450 | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% | 0 | 0 / 0 | 450 / 450 |
| `edited_answers` | 1% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 15 / 15 | 15 / 15 |
| `edited_answers` | 10% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 150 / 150 | 150 / 150 |
| `edited_answers` | 30% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 450 / 450 | 450 / 450 |
| `edited_and_swapped` | 1% | 15 | 0 | n/a / 0.0% | n/a | n/a / 0.0% | 0 | 15 / 15 | 15 / 15 |
| `edited_and_swapped` | 10% | 150 | 0 | n/a / 0.0% | n/a | n/a / 0.0% | 0 | 150 / 150 | 150 / 150 |
| `edited_and_swapped` | 30% | 450 | 0 | n/a / 0.0% | n/a | n/a / 0.0% | 0 | 450 / 450 | 450 / 450 |
| `removed_added` | 1% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 15 / 15 | 15 / 15 |
| `removed_added` | 10% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 150 / 150 | 150 / 150 |
| `removed_added` | 30% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 450 / 450 | 450 / 450 |
| `shuffled_unchanged` | 1% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 13 / 13 |
| `shuffled_unchanged` | 10% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 146 / 146 |
| `shuffled_unchanged` | 30% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 445 / 445 |
| `id_changed_unchanged` | 1% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 15 / 15 |
| `id_changed_unchanged` | 10% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 150 / 150 |
| `id_changed_unchanged` | 30% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 450 / 450 |
| `normalized_unchanged` | 1% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 15 / 15 |
| `normalized_unchanged` | 10% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 150 / 150 |
| `normalized_unchanged` | 30% | 0 | 0 | n/a / n/a | n/a | n/a / n/a | 0 | 0 / 0 | 450 / 450 |

## Misses and limits

Exact matching intentionally misses every edited-and-swapped event because the unordered answer identity changed. Duplicate-key swaps are ambiguous, never guessed; their misses remain visible in all-swap recall. Edited-only and removed/added rows produce old-only/new-only identities, without reversal predictions. The raw line baseline also misses NFC/whitespace variants. Neither detector calls edits or moves reversals merely because lines changed.

The benchmark measures generated label changes, not whether accept or reject is correct. Its short templated text, mutation distribution and edit style do not model all natural datasets. Timing samples in the JSON are single per-trial wall-clock measurements, without claims of general performance superiority. Optional fuzzy matching will be evaluated separately; it must not change this exact benchmark.

## Reproduce

macOS/Linux (bash):

```bash
python -m eval.synthetic --rows 500 --seeds 11 29 47 --rates 0.01 0.1 0.3 --output eval
python -m pytest -q tests/test_synthetic.py
```

Windows (PowerShell):

```powershell
python -m eval.synthetic --rows 500 --seeds 11 29 47 --rates 0.01 0.1 0.3 --output eval
python -m pytest -q tests/test_synthetic.py
```

`synthetic_metrics.json` preserves every seed/rate trial and the pooled counts. Repeating the command regenerates identical rows and classifications; runtime samples naturally vary.
