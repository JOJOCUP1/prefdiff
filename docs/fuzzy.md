# Optional fuzzy matching evaluation

Measured 432 runs: 12 existing synthetic scenarios and 4 additional challenges, 500 base rows, seeds [11, 29, 47], rates [0.01, 0.1, 0.3], and thresholds [0.8, 0.9, 0.95]. The CLI default is 0.9. The original exact evaluation files were not replaced.

## Rule

Fuzzy matching runs only on exact old-only/new-only findings. The normalized prompt must be identical and exactly one normalized answer must be unchanged. The other answer must pass `1 - Levenshtein_distance / max_length`; lengths and distances count Unicode code points after NFC/whitespace normalization. The unchanged answer determines orientation. Candidates must be mutually unique: two acceptable choices cause abstention even if one has a better score. Existing exact matches, duplicates and equal-answer/tied-score ambiguities remain untouched.

Matches are separate `edited_and_reversed` or `edited_same` findings. The old key identifies the finding; the new identity and similarity remain visible. Neither fuzzy class enters `reversed_keys`, registry construction or downstream reversal checks. Multiple-candidate cases remain separate old-only/new-only rows with `fuzzy_ambiguous_candidates` notes; the counts below report those findings, not guessed pairs.

This is a lexical heuristic, not evidence that an edited answer means the same thing. Both-answer edits and prompt edits are unsupported. Matching uses bounded edit-distance calculations and an exact prompt/answer-anchor index, but many candidates sharing the same prompt and answer can still be expensive. Streaming mode does not imply fuzzy out-of-core support.

## Existing synthetic suite

This retains the original coordinate oracle, mutation rates and seeded inputs. Exact results must remain identical. All-swap recall includes duplicate-key and edited-swap misses. Longer appended-sentence edits can fall below the default threshold; the threshold sweep is reported without selecting the best score after the fact.

| Threshold | Exact TP / FP / FN | Exact P / R | Exact + fuzzy TP / FP / FN | Exact + fuzzy P / R |
| ---: | --- | --- | --- | --- |
| 0.8 | 3075 / 0 / 1230 | 100.0% / 71.4% | 3690 / 0 / 615 | 100.0% / 85.7% |
| 0.9 | 3075 / 0 / 1230 | 100.0% / 71.4% | 3075 / 0 / 1230 | 100.0% / 71.4% |
| 0.95 | 3075 / 0 / 1230 | 100.0% / 71.4% | 3075 / 0 / 1230 | 100.0% / 71.4% |

## Additional challenges

Short-edit swaps replace one final punctuation mark, preserving the other answer. Both-answer edits change punctuation in both answers, removing the required anchor. Ambiguous-edit swaps add a second equally plausible near pair with the same anchor. Near replacements deliberately remove an old row and add a distinct near pair with the same prompt and one answer, without an intended swap. The observed text in that last case is indistinguishable from an edited swap: the heuristic produces false positives against the generator's lineage oracle. These are an explicit limitation, not objective answer-quality labels.

| Threshold | Challenge edited-reversal TP / FP / FN | Edited-reversal precision / recall | Multiple-candidate findings |
| ---: | --- | --- | ---: |
| 0.8 | 615 / 615 / 1230 | 50.0% / 33.3% | 1845 |
| 0.9 | 615 / 615 / 1230 | 50.0% / 33.3% | 1845 |
| 0.95 | 615 / 615 / 1230 | 50.0% / 33.3% | 1845 |

The challenge prevalence is deliberately artificial. Do not interpret pooled precision as a real-world estimate. All three thresholds flag the one-character near replacements; increasing the threshold within this sweep cannot resolve their unknown lineage. Exact matching has zero false positives on both suites.

## Edited classes by type and rate

Counts pool all configured seeds. `n/a` means an empty denominator. The JSON also includes every unchanged/exact scenario and all-flip metrics.

| Scenario | Rate | Threshold | Edited-reversal TP / FP / FN | P / R | Edited-same TP / FP / FN | P / R |
| --- | ---: | ---: | --- | --- | --- | --- |
| `edited_answers` | 1% | 0.8 | 0 / 0 / 0 | n/a / n/a | 15 / 0 / 0 | 100.0% / 100.0% |
| `edited_answers` | 1% | 0.9 | 0 / 0 / 0 | n/a / n/a | 0 / 0 / 15 | n/a / 0.0% |
| `edited_answers` | 1% | 0.95 | 0 / 0 / 0 | n/a / n/a | 0 / 0 / 15 | n/a / 0.0% |
| `edited_answers` | 10% | 0.8 | 0 / 0 / 0 | n/a / n/a | 150 / 0 / 0 | 100.0% / 100.0% |
| `edited_answers` | 10% | 0.9 | 0 / 0 / 0 | n/a / n/a | 0 / 0 / 150 | n/a / 0.0% |
| `edited_answers` | 10% | 0.95 | 0 / 0 / 0 | n/a / n/a | 0 / 0 / 150 | n/a / 0.0% |
| `edited_answers` | 30% | 0.8 | 0 / 0 / 0 | n/a / n/a | 450 / 0 / 0 | 100.0% / 100.0% |
| `edited_answers` | 30% | 0.9 | 0 / 0 / 0 | n/a / n/a | 0 / 0 / 450 | n/a / 0.0% |
| `edited_answers` | 30% | 0.95 | 0 / 0 / 0 | n/a / n/a | 0 / 0 / 450 | n/a / 0.0% |
| `edited_and_swapped` | 1% | 0.8 | 15 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `edited_and_swapped` | 1% | 0.9 | 0 / 0 / 15 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `edited_and_swapped` | 1% | 0.95 | 0 / 0 / 15 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `edited_and_swapped` | 10% | 0.8 | 150 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `edited_and_swapped` | 10% | 0.9 | 0 / 0 / 150 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `edited_and_swapped` | 10% | 0.95 | 0 / 0 / 150 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `edited_and_swapped` | 30% | 0.8 | 450 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `edited_and_swapped` | 30% | 0.9 | 0 / 0 / 450 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `edited_and_swapped` | 30% | 0.95 | 0 / 0 / 450 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 1% | 0.8 | 15 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 1% | 0.9 | 15 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 1% | 0.95 | 15 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 10% | 0.8 | 150 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 10% | 0.9 | 150 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 10% | 0.95 | 150 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 30% | 0.8 | 450 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 30% | 0.9 | 450 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `short_edit_swaps` | 30% | 0.95 | 450 / 0 / 0 | 100.0% / 100.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 1% | 0.8 | 0 / 0 / 15 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 1% | 0.9 | 0 / 0 / 15 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 1% | 0.95 | 0 / 0 / 15 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 10% | 0.8 | 0 / 0 / 150 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 10% | 0.9 | 0 / 0 / 150 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 10% | 0.95 | 0 / 0 / 150 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 30% | 0.8 | 0 / 0 / 450 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 30% | 0.9 | 0 / 0 / 450 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `both_answers_edited_swaps` | 30% | 0.95 | 0 / 0 / 450 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 1% | 0.8 | 0 / 0 / 15 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 1% | 0.9 | 0 / 0 / 15 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 1% | 0.95 | 0 / 0 / 15 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 10% | 0.8 | 0 / 0 / 150 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 10% | 0.9 | 0 / 0 / 150 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 10% | 0.95 | 0 / 0 / 150 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 30% | 0.8 | 0 / 0 / 450 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 30% | 0.9 | 0 / 0 / 450 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `ambiguous_edit_swaps` | 30% | 0.95 | 0 / 0 / 450 | n/a / 0.0% | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 1% | 0.8 | 0 / 15 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 1% | 0.9 | 0 / 15 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 1% | 0.95 | 0 / 15 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 10% | 0.8 | 0 / 150 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 10% | 0.9 | 0 / 150 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 10% | 0.95 | 0 / 150 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 30% | 0.8 | 0 / 450 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 30% | 0.9 | 0 / 450 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |
| `near_replacements` | 30% | 0.95 | 0 / 450 / 0 | 0.0% / n/a | 0 / 0 / 0 | n/a / n/a |

## False-positive examples at the default threshold

These synthetic rows are public fixture text. The oracle marks removal/addition, while the heuristic sees a possible edited reversal. Coordinates are zero-based in the generated trial, identified by seed and rate.

### Example 1: seed 11, rate 0.01

Old: `old.jsonl#row=92`; new: `new.jsonl#row=92`.

Prompt: For café review 92, should the reviewer accept this proposal?

Old chosen: Item 92 concerns copper violet orchard sunset river garden silver amber. The reviewer should accept. This is the recorded decision for this specific proposal.

Old rejected: Item 92 concerns copper violet orchard sunset river garden silver amber. The reviewer should reject. This is the recorded decision for this specific proposal.

New chosen: Item 92 concerns copper violet orchard sunset river garden silver amber. The reviewer should reject. This is the recorded decision for this specific proposal!

New rejected: Item 92 concerns copper violet orchard sunset river garden silver amber. The reviewer should accept. This is the recorded decision for this specific proposal.

### Example 2: seed 11, rate 0.01

Old: `old.jsonl#row=97`; new: `new.jsonl#row=97`.

Prompt: For café review 97, should the reviewer accept this proposal?

Old chosen: Item 97 concerns willow copper pebble harbor violet river marble garden. The reviewer should accept. This is the recorded decision for this specific proposal.

Old rejected: Item 97 concerns willow copper pebble harbor violet river marble garden. The reviewer should reject. This is the recorded decision for this specific proposal.

New chosen: Item 97 concerns willow copper pebble harbor violet river marble garden. The reviewer should reject. This is the recorded decision for this specific proposal!

New rejected: Item 97 concerns willow copper pebble harbor violet river marble garden. The reviewer should accept. This is the recorded decision for this specific proposal.

### Example 3: seed 11, rate 0.01

Old: `old.jsonl#row=117`; new: `new.jsonl#row=117`.

Prompt: For café review 117, should the reviewer accept this proposal?

Old chosen: Item 117 concerns silver garden maple cedar sunset willow violet meadow. The reviewer should accept. This is the recorded decision for this specific proposal.

Old rejected: Item 117 concerns silver garden maple cedar sunset willow violet meadow. The reviewer should reject. This is the recorded decision for this specific proposal.

New chosen: Item 117 concerns silver garden maple cedar sunset willow violet meadow. The reviewer should reject. This is the recorded decision for this specific proposal!

New rejected: Item 117 concerns silver garden maple cedar sunset willow violet meadow. The reviewer should accept. This is the recorded decision for this specific proposal.

### Example 4: seed 11, rate 0.01

Old: `old.jsonl#row=146`; new: `new.jsonl#row=146`.

Prompt: For café review 146, should the reviewer accept this proposal?

Old chosen: Item 146 concerns cedar garden violet silver pebble river harbor marble. The reviewer should accept. This is the recorded decision for this specific proposal.

Old rejected: Item 146 concerns cedar garden violet silver pebble river harbor marble. The reviewer should reject. This is the recorded decision for this specific proposal.

New chosen: Item 146 concerns cedar garden violet silver pebble river harbor marble. The reviewer should reject. This is the recorded decision for this specific proposal!

New rejected: Item 146 concerns cedar garden violet silver pebble river harbor marble. The reviewer should accept. This is the recorded decision for this specific proposal.

### Example 5: seed 11, rate 0.01

Old: `old.jsonl#row=230`; new: `new.jsonl#row=230`.

Prompt: For café review 230, should the reviewer accept this proposal?

Old chosen: Item 230 concerns amber harbor orchard violet sunset river garden maple. The reviewer should accept. This is the recorded decision for this specific proposal.

Old rejected: Item 230 concerns amber harbor orchard violet sunset river garden maple. The reviewer should reject. This is the recorded decision for this specific proposal.

New chosen: Item 230 concerns amber harbor orchard violet sunset river garden maple. The reviewer should reject. This is the recorded decision for this specific proposal!

New rejected: Item 230 concerns amber harbor orchard violet sunset river garden maple. The reviewer should accept. This is the recorded decision for this specific proposal.

## Reproduce

macOS/Linux (bash):

```bash
python -m eval.fuzzy_synthetic --rows 500 --seeds 11 29 47 --rates 0.01 0.1 0.3 --thresholds 0.8 0.9 0.95 --output eval
python -m pytest -q tests/test_fuzzy.py
```

Windows (PowerShell):

```powershell
python -m eval.fuzzy_synthetic --rows 500 --seeds 11 29 47 --rates 0.01 0.1 0.3 --thresholds 0.8 0.9 0.95 --output eval
python -m pytest -q tests/test_fuzzy.py
```

Compact pooled measurements are in `fuzzy_metrics.json`. Per-seed metrics go to ignored `outputs/fuzzy/trials.json`. No source dataset content or model calls are used.
