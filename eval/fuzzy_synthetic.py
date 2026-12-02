"""Measure optional edited-pair matching, including near-replacement negatives."""

import argparse
from collections import defaultdict
from dataclasses import replace
import json
from pathlib import Path

from eval.synthetic import (
    SCENARIOS, Scenario, _tuple_key, eligible_pairs, generate_scenario,
    percent, pool_scores, records, score,
)
from prefdiff import compare
from prefdiff.fuzzy import compare_fuzzy, validate_threshold

CHALLENGES = ("short_edit_swaps", "both_answers_edited_swaps", "ambiguous_edit_swaps", "near_replacements")
METRICS = ("exact", "fuzzy_all", "edited_and_reversed", "edited_same")


def generate_challenge(name: str, *, seed: int, rows: int, rate: float) -> Scenario:
    if name not in CHALLENGES:
        raise ValueError(f"Unknown challenge: {name}")
    scenario = generate_scenario("swaps", seed=seed, rows=rows, rate=rate)
    new = [row.copy() for row in scenario.new]
    for old_index, new_index in sorted(scenario.truth):
        row = new[new_index]
        row["chosen"] = row["chosen"][:-1] + "!"
        if name == "both_answers_edited_swaps":
            row["rejected"] = row["rejected"][:-1] + "?"
        elif name == "ambiguous_edit_swaps":
            alternative = row.copy()
            alternative["chosen"] = alternative["chosen"][:-1] + "?"
            alternative["id"] = f"additional-{old_index}"
            new.append(alternative)
        elif name == "near_replacements":
            # The mutation oracle removes an old row and adds a distinct pair.
            # Its text is intentionally indistinguishable from an edited swap.
            row["id"] = f"replacement-{old_index}"
    truth = set() if name == "near_replacements" else scenario.truth
    return replace(scenario, name=name, new=new, truth=truth, eligible=eligible_pairs(scenario.old, new))


def edited_truth(scenario: Scenario) -> tuple[set, set]:
    reversed_pairs = {(old, new) for old, new in scenario.truth
                      if _tuple_key(scenario.old[old], True) != _tuple_key(scenario.new[new], True)}
    same_pairs = set()
    if scenario.name == "edited_answers":
        same_pairs = {(index, index) for index in range(len(scenario.old))
                      if _tuple_key(scenario.old[index], True) != _tuple_key(scenario.new[index], True)}
    return reversed_pairs, same_pairs


def evaluate(scenario: Scenario, threshold: float) -> tuple[dict, list[dict]]:
    exact = compare(records(scenario.old, "old.jsonl"), records(scenario.new, "new.jsonl"))
    result = compare_fuzzy(exact, threshold)
    predicted = defaultdict(set)
    for finding in result.findings:
        if finding.classification in {"reversed", "edited_and_reversed", "edited_same"}:
            predicted[finding.classification].add((finding.old[0].record.row_index, finding.new[0].record.row_index))
    exact_pairs = {(finding.old[0].record.row_index, finding.new[0].record.row_index)
                   for finding in exact.findings if finding.classification == "reversed"}
    if predicted["reversed"] != exact_pairs:
        raise AssertionError("Fuzzy matching changed exact reversals")
    actual = {finding.key: finding for finding in result.findings}
    for finding in exact.findings:
        if finding.classification not in {"only_in_old", "only_in_new"} and actual[finding.key] != finding:
            raise AssertionError("Fuzzy matching changed an exact match or ambiguity")
    reversed_truth, same_truth = edited_truth(scenario)
    metrics = {"scenario": scenario.name, "seed": scenario.seed, "rate": scenario.rate,
               "threshold": threshold, "suite": "challenge" if scenario.name in CHALLENGES else "original",
               "exact": score(exact_pairs, scenario.truth),
               "fuzzy_all": score(exact_pairs | predicted["edited_and_reversed"], scenario.truth),
               "edited_and_reversed": score(predicted["edited_and_reversed"], reversed_truth),
               "edited_same": score(predicted["edited_same"], same_truth),
               "ambiguous_candidate_findings": sum("fuzzy_ambiguous_candidates" in finding.notes for finding in result.findings),
               "exact_ambiguous_keys": exact.summary()["counts"]["ambiguous"]}
    examples = []
    for old_index, new_index in sorted(predicted["edited_and_reversed"] - reversed_truth)[:5]:
        examples.append({"scenario": scenario.name, "seed": scenario.seed, "rate": scenario.rate,
                         "threshold": threshold, "old_coordinate": {"source": "old.jsonl", "row_index": old_index},
                         "new_coordinate": {"source": "new.jsonl", "row_index": new_index},
                         "old": {key: scenario.old[old_index][key] for key in ("prompt", "chosen", "rejected")},
                         "new": {key: scenario.new[new_index][key] for key in ("prompt", "chosen", "rejected")}})
    return metrics, examples


def pool(group: list[dict]) -> dict:
    return {**{metric: pool_scores(group, metric) for metric in METRICS},
            "ambiguous_candidate_findings": sum(row["ambiguous_candidate_findings"] for row in group),
            "exact_ambiguous_keys": sum(row["exact_ambiguous_keys"] for row in group)}


def run(rows=500, seeds=(11, 29, 47), rates=(0.01, 0.1, 0.3), thresholds=(0.8, 0.9, 0.95)) -> tuple[dict, list[dict]]:
    if any(not values or len(set(values)) != len(values) for values in (seeds, rates, thresholds)):
        raise ValueError("Seeds, rates and thresholds must be nonempty without duplicates")
    for threshold in thresholds:
        validate_threshold(threshold)
    trials, examples = [], []
    for name in (*SCENARIOS, *CHALLENGES):
        for rate in rates:
            for seed in seeds:
                generator = generate_challenge if name in CHALLENGES else generate_scenario
                scenario = generator(name, seed=seed, rows=rows, rate=rate)
                for threshold in thresholds:
                    result, false_positives = evaluate(scenario, threshold)
                    trials.append(result)
                    if threshold == 0.9 and len(examples) < 5:
                        examples.extend(false_positives[:5 - len(examples)])
    groups = defaultdict(list)
    for trial in trials:
        groups[trial["scenario"], trial["rate"], trial["threshold"]].append(trial)
    aggregated = [{"scenario": name, "rate": rate, "threshold": threshold, "trials": len(group), **pool(group)}
                  for (name, rate, threshold), group in groups.items()]
    summaries = []
    for threshold in thresholds:
        group = [trial for trial in trials if trial["threshold"] == threshold]
        summaries.append({"threshold": threshold, "combined": pool(group),
                          "original": pool([trial for trial in group if trial["suite"] == "original"]),
                          "challenge": pool([trial for trial in group if trial["suite"] == "challenge"])})
    result = {"configuration": {"rows": rows, "seeds": list(seeds), "rates": list(rates),
                                 "thresholds": list(thresholds), "default_threshold": 0.9,
                                 "scenarios": list(SCENARIOS), "challenges": list(CHALLENGES)},
              "trials": len(trials), "by_threshold": summaries, "by_scenario_rate": aggregated,
              "false_positive_examples_at_default": examples}
    return result, trials


def markdown(result: dict) -> str:
    config = result["configuration"]
    lines = ["# Optional fuzzy matching evaluation", "",
             f"Measured {result['trials']} runs: {len(config['scenarios'])} existing synthetic scenarios and "
             f"{len(config['challenges'])} additional challenges, {config['rows']} base rows, seeds {config['seeds']}, "
             f"rates {config['rates']}, and thresholds {config['thresholds']}. The CLI default is 0.9. "
             "The original exact evaluation files were not replaced.", "",
             "## Rule", "",
             "Fuzzy matching runs only on exact old-only/new-only findings. The normalized prompt must be identical and exactly one normalized answer must be unchanged. The other answer must pass `1 - Levenshtein_distance / max_length`; lengths and distances count Unicode code points after NFC/whitespace normalization. The unchanged answer determines orientation. Candidates must be mutually unique: two acceptable choices cause abstention even if one has a better score. Existing exact matches, duplicates and equal-answer/tied-score ambiguities remain untouched.", "",
             "Matches are separate `edited_and_reversed` or `edited_same` findings. The old key identifies the finding; the new identity and similarity remain visible. Neither fuzzy class enters `reversed_keys`, registry construction or downstream reversal checks. Multiple-candidate cases remain separate old-only/new-only rows with `fuzzy_ambiguous_candidates` notes; the counts below report those findings, not guessed pairs.", "",
             "This is a lexical heuristic, not evidence that an edited answer means the same thing. Both-answer edits and prompt edits are unsupported. Matching uses bounded edit-distance calculations and an exact prompt/answer-anchor index, but many candidates sharing the same prompt and answer can still be expensive. Streaming mode does not imply fuzzy out-of-core support.", "",
             "## Existing synthetic suite", "",
             "This retains the original coordinate oracle, mutation rates and seeded inputs. Exact results must remain identical. All-swap recall includes duplicate-key and edited-swap misses. Longer appended-sentence edits can fall below the default threshold; the threshold sweep is reported without selecting the best score after the fact.", "",
             "| Threshold | Exact TP / FP / FN | Exact P / R | Exact + fuzzy TP / FP / FN | Exact + fuzzy P / R |",
             "| ---: | --- | --- | --- | --- |"]
    for row in result["by_threshold"]:
        exact, fuzzy = row["original"]["exact"], row["original"]["fuzzy_all"]
        lines.append(f"| {row['threshold']} | {exact['true_positives']} / {exact['false_positives']} / {exact['false_negatives']} | "
                     f"{percent(exact['precision'])} / {percent(exact['recall'])} | "
                     f"{fuzzy['true_positives']} / {fuzzy['false_positives']} / {fuzzy['false_negatives']} | "
                     f"{percent(fuzzy['precision'])} / {percent(fuzzy['recall'])} |")
    lines += ["", "## Additional challenges", "",
              "Short-edit swaps replace one final punctuation mark, preserving the other answer. Both-answer edits change punctuation in both answers, removing the required anchor. Ambiguous-edit swaps add a second equally plausible near pair with the same anchor. Near replacements deliberately remove an old row and add a distinct near pair with the same prompt and one answer, without an intended swap. The observed text in that last case is indistinguishable from an edited swap: the heuristic produces false positives against the generator's lineage oracle. These are an explicit limitation, not objective answer-quality labels.", "",
              "| Threshold | Challenge edited-reversal TP / FP / FN | Edited-reversal precision / recall | Multiple-candidate findings |",
              "| ---: | --- | --- | ---: |"]
    for row in result["by_threshold"]:
        counts = row["challenge"]["edited_and_reversed"]
        lines.append(f"| {row['threshold']} | {counts['true_positives']} / {counts['false_positives']} / {counts['false_negatives']} | "
                     f"{percent(counts['precision'])} / {percent(counts['recall'])} | {row['challenge']['ambiguous_candidate_findings']} |")
    lines += ["", "The challenge prevalence is deliberately artificial. Do not interpret pooled precision as a real-world estimate. All three thresholds flag the one-character near replacements; increasing the threshold within this sweep cannot resolve their unknown lineage. Exact matching has zero false positives on both suites.", "",
              "## Edited classes by type and rate", "",
              "Counts pool all configured seeds. `n/a` means an empty denominator. The JSON also includes every unchanged/exact scenario and all-flip metrics.", "",
              "| Scenario | Rate | Threshold | Edited-reversal TP / FP / FN | P / R | Edited-same TP / FP / FN | P / R |",
              "| --- | ---: | ---: | --- | --- | --- | --- |"]
    for row in result["by_scenario_rate"]:
        if row["scenario"] not in {"edited_answers", "edited_and_swapped", *CHALLENGES}:
            continue
        reverse, same = row["edited_and_reversed"], row["edited_same"]
        lines.append(f"| `{row['scenario']}` | {row['rate']:.0%} | {row['threshold']} | "
                     f"{reverse['true_positives']} / {reverse['false_positives']} / {reverse['false_negatives']} | "
                     f"{percent(reverse['precision'])} / {percent(reverse['recall'])} | "
                     f"{same['true_positives']} / {same['false_positives']} / {same['false_negatives']} | "
                     f"{percent(same['precision'])} / {percent(same['recall'])} |")
    lines += ["", "## False-positive examples at the default threshold", "",
              "These synthetic rows are public fixture text. The oracle marks removal/addition, while the heuristic sees a possible edited reversal. Coordinates are zero-based in the generated trial, identified by seed and rate."]
    for number, example in enumerate(result["false_positive_examples_at_default"], 1):
        lines += ["", f"### Example {number}: seed {example['seed']}, rate {example['rate']}", "",
                  f"Old: `{example['old_coordinate']['source']}#row={example['old_coordinate']['row_index']}`; "
                  f"new: `{example['new_coordinate']['source']}#row={example['new_coordinate']['row_index']}`.", "",
                  f"Prompt: {example['old']['prompt']}", "",
                  f"Old chosen: {example['old']['chosen']}", "", f"Old rejected: {example['old']['rejected']}", "",
                  f"New chosen: {example['new']['chosen']}", "", f"New rejected: {example['new']['rejected']}"]
    lines += ["", "## Reproduce", "", "```sh",
              f"python -m eval.fuzzy_synthetic --rows {config['rows']} --seeds {' '.join(map(str, config['seeds']))} "
              f"--rates {' '.join(map(str, config['rates']))} --thresholds {' '.join(map(str, config['thresholds']))} --output eval",
              "python -m pytest -q tests/test_fuzzy.py", "```", "",
              "Compact pooled measurements are in `fuzzy_metrics.json`. Per-seed metrics go to ignored `outputs/fuzzy/trials.json`. No source dataset content or model calls are used.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 29, 47])
    parser.add_argument("--rates", type=float, nargs="+", default=[0.01, 0.1, 0.3])
    parser.add_argument("--thresholds", type=float, nargs="+", default=[0.8, 0.9, 0.95])
    parser.add_argument("--output", type=Path, default=Path("eval"))
    parser.add_argument("--trials-output", type=Path, default=Path("outputs/fuzzy/trials.json"))
    args = parser.parse_args()
    result, trials = run(args.rows, args.seeds, args.rates, args.thresholds)
    args.output.mkdir(parents=True, exist_ok=True)
    args.trials_output.parent.mkdir(parents=True, exist_ok=True)
    args.trials_output.write_text(json.dumps(trials, indent=2) + "\n", encoding="utf-8")
    (args.output / "fuzzy_metrics.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (args.output / "FUZZY.md").write_text(markdown(result), encoding="utf-8")
    print(json.dumps(result["by_threshold"], indent=2))


if __name__ == "__main__":
    main()
