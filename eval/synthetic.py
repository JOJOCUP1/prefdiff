"""Measure exact reversal detection against seeded mutation oracles."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import difflib
import json
from pathlib import Path
import random
import time
import unicodedata

from prefdiff import compare
from prefdiff.loader import Record

SCENARIOS = (
    "swaps", "shuffled_swaps", "id_changed_swaps", "normalized_swaps",
    "duplicate_key_swaps", "repeated_prompt_swaps", "edited_answers",
    "edited_and_swapped", "removed_added", "shuffled_unchanged",
    "id_changed_unchanged", "normalized_unchanged",
)
SWAP_SCENARIOS = {
    "swaps", "shuffled_swaps", "id_changed_swaps", "normalized_swaps",
    "duplicate_key_swaps", "repeated_prompt_swaps", "edited_and_swapped",
}
WORDS = ("cedar", "copper", "orchard", "harbor", "marble", "maple", "violet", "river",
         "amber", "meadow", "willow", "silver", "pebble", "garden", "sunset", "birch")
Pair = tuple[int, int]


@dataclass
class Scenario:
    name: str
    seed: int
    rate: float
    old: list[dict]
    new: list[dict]
    selected_rows: int
    truth: set[Pair]
    eligible: set[Pair]


def _normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def _tuple_key(row: dict, normalized: bool = False) -> tuple:
    values = (row["prompt"], row["chosen"], row["rejected"])
    if normalized:
        values = tuple(_normalize(value) for value in values)
    return values[0], *sorted(values[1:])


def eligible_pairs(old: list[dict], new: list[dict]) -> set[Pair]:
    """Use normalized text tuples, independently of the scanner's hashes."""
    sides = []
    for rows in (old, new):
        grouped = defaultdict(list)
        for index, row in enumerate(rows):
            grouped[_tuple_key(row, normalized=True)].append(index)
        sides.append(grouped)
    result = set()
    for key in sides[0].keys() & sides[1].keys():
        if key[1] != key[2] and len(sides[0][key]) == len(sides[1][key]) == 1:
            result.add((sides[0][key][0], sides[1][key][0]))
    return result


def _base_row(index: int, rng: random.Random, repeated: bool = False) -> dict:
    words = " ".join(rng.sample(WORDS, 8))
    group = index // 2 if repeated else index
    prompt = f"For café review {group}, should the reviewer accept this proposal?"
    common = f"Item {index} concerns {words}. The reviewer should "
    ending = ". This is the recorded decision for this specific proposal."
    return {"id": f"original-{index}", "prompt": prompt,
            "chosen": common + "accept" + ending,
            "rejected": common + "reject" + ending}


def _noise(row: dict) -> None:
    for field in ("prompt", "chosen", "rejected"):
        row[field] = "\t " + " \n\t ".join(unicodedata.normalize("NFD", row[field]).split()) + "\u00a0\n"


def generate_scenario(name: str, *, seed: int, rows: int = 500, rate: float = 0.1) -> Scenario:
    if name not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {name}")
    if rows < 10 or not 0 < rate <= 1:
        raise ValueError("Use at least 10 rows and a rate in (0, 1]")
    rng = random.Random(seed)
    old = [_base_row(index, rng, name == "repeated_prompt_swaps") for index in range(rows)]
    # Origin indexes belong to the oracle, never to the scanner's input.
    new = [(index, row.copy()) for index, row in enumerate(old)]
    selected = set(rng.sample(range(rows), max(1, round(rows * rate))))
    if name in SWAP_SCENARIOS:
        for index in selected:
            row = new[index][1]
            row["chosen"], row["rejected"] = row["rejected"], row["chosen"]
    if name in {"edited_answers", "edited_and_swapped"}:
        for index in selected:
            new[index][1]["chosen"] += " Additional context was supplied."
    if name == "duplicate_key_swaps":
        for ordinal, index in enumerate(sorted(selected)):
            if ordinal % 2:
                duplicate = new[index][1].copy()
                duplicate["id"] = f"duplicate-new-{index}"
                new.append((None, duplicate))
            else:
                duplicate = old[index].copy()
                duplicate["id"] = f"duplicate-old-{index}"
                old.append(duplicate)
    if name in {"id_changed_swaps", "id_changed_unchanged"}:
        affected = range(rows) if name == "id_changed_swaps" else sorted(selected)
        for index in affected:
            new[index][1]["id"] = f"new-{rng.getrandbits(64):016x}"
    if name in {"normalized_swaps", "normalized_unchanged"}:
        affected = range(rows) if name == "normalized_swaps" else sorted(selected)
        for index in affected:
            _noise(new[index][1])
    if name == "removed_added":
        new = [item for item in new if item[0] not in selected]
        for index in sorted(selected):
            new.append((None, _base_row(rows + index, rng)))
    if name == "shuffled_swaps":
        rng.shuffle(new)
    elif name == "shuffled_unchanged":
        positions = sorted(selected)
        items = [new[index] for index in positions]
        rng.shuffle(items)
        for index, item in zip(positions, items):
            new[index] = item
    truth = {(origin, index) for index, (origin, _) in enumerate(new)
             if name in SWAP_SCENARIOS and origin in selected}
    new_rows = [row for _, row in new]
    return Scenario(name, seed, rate, old, new_rows, len(selected), truth, eligible_pairs(old, new_rows))


def records(rows: list[dict], source: str) -> list[Record]:
    return [Record(row["prompt"], row["chosen"], row["rejected"], source, index)
            for index, row in enumerate(rows)]


def exact_predictions(scenario: Scenario) -> tuple[set[Pair], dict]:
    comparison = compare(records(scenario.old, "old.jsonl"), records(scenario.new, "new.jsonl"))
    predictions = {(finding.old[0].record.row_index, finding.new[0].record.row_index)
                   for finding in comparison.findings if finding.classification == "reversed"}
    return predictions, comparison.summary()


def line_diff_predictions(old: list[dict], new: list[dict]) -> tuple[set[Pair], dict]:
    """Pair raw reversal candidates among lines that difflib deletes/inserts.

    This deliberately has no NFC/whitespace matching. It is a useful exact raw
    line baseline, not a claim that every changed line is a preference flip.
    """
    old_lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in old]
    new_lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in new]
    deleted, inserted = set(), set()
    for tag, start_old, end_old, start_new, end_new in difflib.SequenceMatcher(
        a=old_lines, b=new_lines, autojunk=False
    ).get_opcodes():
        if tag in {"replace", "delete"}:
            deleted.update(range(start_old, end_old))
        if tag in {"replace", "insert"}:
            inserted.update(range(start_new, end_new))
    old_counts = Counter(_tuple_key(row) for row in old)
    new_counts = Counter(_tuple_key(row) for row in new)
    candidates = {_tuple_key(new[index]): index for index in inserted}
    predictions = set()
    for old_index in deleted:
        row = old[old_index]
        key = _tuple_key(row)
        if old_counts[key] != 1 or new_counts[key] != 1 or key[1] == key[2]:
            continue
        new_index = candidates.get(key)
        if new_index is not None and (new[new_index]["chosen"], new[new_index]["rejected"]) == (row["rejected"], row["chosen"]):
            predictions.add((old_index, new_index))
    return predictions, {"deleted_lines": len(deleted), "inserted_lines": len(inserted)}


def score(predictions: set[Pair], truth: set[Pair]) -> dict:
    true_positives = len(predictions & truth)
    return {"true_positives": true_positives, "false_positives": len(predictions - truth),
            "false_negatives": len(truth - predictions), "predictions": len(predictions),
            "truth": len(truth), "precision": true_positives / len(predictions) if predictions else None,
            "recall": true_positives / len(truth) if truth else None}


def evaluate_scenario(scenario: Scenario) -> dict:
    started = time.perf_counter()
    exact, comparison = exact_predictions(scenario)
    exact_seconds = time.perf_counter() - started
    started = time.perf_counter()
    baseline, lines = line_diff_predictions(scenario.old, scenario.new)
    baseline_seconds = time.perf_counter() - started
    eligible_truth = scenario.truth & scenario.eligible
    return {"scenario": scenario.name, "seed": scenario.seed, "rate": scenario.rate,
            "old_rows": len(scenario.old), "new_rows": len(scenario.new),
            "selected_rows": scenario.selected_rows, "eligible_pairs": len(scenario.eligible),
            "exact": score(exact, scenario.truth),
            "exact_eligible": score(exact & scenario.eligible, eligible_truth),
            "exact_predictions_outside_eligible": len(exact - scenario.eligible),
            "line_diff": score(baseline, scenario.truth), "line_diff_changes": lines,
            "comparison": comparison, "seconds": {"exact": exact_seconds, "line_diff": baseline_seconds}}


def pool_scores(results: list[dict], name: str) -> dict:
    totals = {field: sum(result[name][field] for result in results)
              for field in ("true_positives", "false_positives", "false_negatives", "predictions", "truth")}
    totals["precision"] = totals["true_positives"] / totals["predictions"] if totals["predictions"] else None
    totals["recall"] = totals["true_positives"] / totals["truth"] if totals["truth"] else None
    return totals


def aggregate(results: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for result in results:
        groups[result["scenario"], result["rate"]].append(result)
    pooled = []
    for (name, rate), group in groups.items():
        pooled.append({"scenario": name, "rate": rate, "trials": len(group),
                       "exact": pool_scores(group, "exact"),
                       "exact_eligible": pool_scores(group, "exact_eligible"),
                       "line_diff": pool_scores(group, "line_diff"),
                       "ambiguous_keys": sum(row["comparison"]["counts"]["ambiguous"] for row in group),
                       "old_only_keys": sum(row["comparison"]["counts"]["only_in_old"] for row in group),
                       "new_only_keys": sum(row["comparison"]["counts"]["only_in_new"] for row in group),
                       "deleted_lines": sum(row["line_diff_changes"]["deleted_lines"] for row in group),
                       "inserted_lines": sum(row["line_diff_changes"]["inserted_lines"] for row in group)})
    return pooled


def percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1%}"


def markdown(result: dict) -> str:
    config = result["configuration"]
    overall = result["overall"]
    lines = ["# Synthetic evaluation", "",
             f"Measured {len(result['trials'])} seeded trials with {config['rows']} base rows each, "
             f"seeds {config['seeds']} and mutation rates {config['rates']}. All inputs are generated locally; no model calls or downloads are used.", "",
             "## Oracle and measurement", "",
             "The generator tracks original/new physical row-coordinate pairs before giving only prompt/chosen/rejected text to the scanner. The oracle does not call scanner identities. Exact eligibility is computed separately with normalized text tuples: both sides must have one matching unordered pair, with distinct answers. All-swap recall keeps intended flips whose answers were edited or whose key was duplicated in its denominator. Eligible recall excludes those unmatchable cases. Empty prediction or truth denominators are `n/a`, not 100%.", "",
             "Each ordinary pair has similar chosen/rejected answers that differ in the accept/reject decision. Repeated-prompt scenarios have two different answer pairs per prompt. Unselected rows and explicit no-flip scenarios provide negative controls. These are controlled examples, not evidence about real-world near-duplicate accuracy.", "",
             "Rates select the fraction flipped or edited/removed. In `shuffled_swaps`, all new rows are shuffled; in `id_changed_swaps` and `normalized_swaps`, every new row receives the nuisance change while only the selected fraction flips. The three `_unchanged` controls apply the named transformation only to the selected fraction. Duplicates are appended alternately to old/new, with changed IDs; they deliberately remain ambiguous. Edited answers append a short sentence; edited-and-swapped rows first swap, then edit the new chosen answer. Removed rows are replaced with unrelated added rows.", "",
             "The difflib baseline runs `SequenceMatcher(autojunk=False)` on the same serialized JSONL rows. It searches globally across deleted/inserted lines for raw prompt plus unordered-answer identities and opposite orientation, ignoring IDs when matching. It abstains on raw duplicate identities. Thus it can recover reordered and ID-changed exact swaps. It does not normalize Unicode/whitespace or infer semantic preferences. Deleted/inserted counts are line changes, not predictions of flips. This baseline is different from the stronger normalized DuckDB baseline, which remains equally accurate on exact identities.", "",
             "## Overall results", "", "| Detector / denominator | TP | FP | FN | Precision | Recall |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for key, label in (("exact", "prefdiff, all intended swaps"), ("exact_eligible", "prefdiff, exact-eligible swaps"), ("line_diff", "difflib raw reversal baseline, all intended swaps")):
        row = overall[key]
        lines.append(f"| {label} | {row['true_positives']:,} | {row['false_positives']:,} | {row['false_negatives']:,} | {percent(row['precision'])} | {percent(row['recall'])} |")
    lines += ["", f"Totals pool {len(config['seeds'])} seeds at each rate; these scenarios are equally weighted by their generated swap counts, not by an estimated real-world prevalence.", "",
              "## By change type and rate", "",
              "Counts and metrics below pool the configured seeds. `Eligible` is the number of eligible swap events; `Ambig.` counts ambiguous pair keys, not rows. Line counts include moved unchanged rows.", "",
              "| Change | Rate | Intended swaps | Eligible | Exact P / R | Eligible R | Line baseline P / R | Ambig. | Old-only / new-only | Deleted / inserted lines |",
              "| --- | ---: | ---: | ---: | --- | ---: | --- | ---: | ---: | ---: |"]
    for row in result["by_scenario_rate"]:
        exact, eligible, baseline = row["exact"], row["exact_eligible"], row["line_diff"]
        lines.append(f"| `{row['scenario']}` | {row['rate']:.0%} | {exact['truth']} | {eligible['truth']} | "
                     f"{percent(exact['precision'])} / {percent(exact['recall'])} | {percent(eligible['recall'])} | "
                     f"{percent(baseline['precision'])} / {percent(baseline['recall'])} | {row['ambiguous_keys']} | "
                     f"{row['old_only_keys']} / {row['new_only_keys']} | {row['deleted_lines']} / {row['inserted_lines']} |")
    lines += ["", "## Misses and limits", "",
              "Exact matching intentionally misses every edited-and-swapped event because the unordered answer identity changed. Duplicate-key swaps are ambiguous, never guessed; their misses remain visible in all-swap recall. Edited-only and removed/added rows produce old-only/new-only identities, without reversal predictions. The raw line baseline also misses NFC/whitespace variants. Neither detector calls edits or moves reversals merely because lines changed.", "",
              "The benchmark measures generated label changes, not whether accept or reject is correct. Its short templated text, mutation distribution and edit style do not model all natural datasets. Timing samples in the JSON are single per-trial wall-clock measurements, without claims of general performance superiority. Optional fuzzy matching will be evaluated separately; it must not change this exact benchmark.", "",
              "## Reproduce", "", "```sh",
              f"python -m eval.synthetic --rows {config['rows']} --seeds {' '.join(map(str, config['seeds']))} --rates {' '.join(map(str, config['rates']))} --output eval",
              "python -m pytest -q tests/test_synthetic.py", "```", "",
              "`synthetic_metrics.json` preserves every seed/rate trial and the pooled counts. Repeating the command regenerates identical rows and classifications; runtime samples naturally vary.", ""]
    return "\n".join(lines)


def run(rows: int, seeds: list[int], rates: list[float]) -> dict:
    if not seeds or not rates or len(set(seeds)) != len(seeds) or len(set(rates)) != len(rates):
        raise ValueError("Seeds and rates must be nonempty without duplicates")
    trials = [evaluate_scenario(generate_scenario(name, seed=seed, rows=rows, rate=rate))
              for name in SCENARIOS for rate in rates for seed in seeds]
    return {"configuration": {"rows": rows, "seeds": seeds, "rates": rates, "scenarios": list(SCENARIOS)},
            "overall": {name: pool_scores(trials, name) for name in ("exact", "exact_eligible", "line_diff")},
            "by_scenario_rate": aggregate(trials), "trials": trials}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 29, 47])
    parser.add_argument("--rates", type=float, nargs="+", default=[0.01, 0.1, 0.3])
    parser.add_argument("--output", type=Path, default=Path("eval"))
    args = parser.parse_args()
    result = run(args.rows, args.seeds, args.rates)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "synthetic_metrics.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (args.output / "SYNTHETIC.md").write_text(markdown(result), encoding="utf-8")
    print(json.dumps(result["overall"], indent=2))


if __name__ == "__main__":
    main()
