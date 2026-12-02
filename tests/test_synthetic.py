from copy import deepcopy

import pytest

from eval.synthetic import (
    SCENARIOS, SWAP_SCENARIOS, eligible_pairs, evaluate_scenario,
    generate_scenario, line_diff_predictions, records, run, score,
)
from prefdiff import compare


def test_generator_is_seeded_and_does_not_expose_oracle_fields():
    first = generate_scenario("shuffled_swaps", seed=11, rows=40, rate=0.1)
    assert first == generate_scenario("shuffled_swaps", seed=11, rows=40, rate=0.1)
    assert first.old != generate_scenario("shuffled_swaps", seed=29, rows=40, rate=0.1).old
    assert all(set(row) == {"id", "prompt", "chosen", "rejected"} for row in first.old + first.new)
    assert all((row.source, row.row_index) == ("fixture", index)
               for index, row in enumerate(records(first.old, "fixture")))
    for old_index, new_index in first.truth:
        assert first.old[old_index]["chosen"] == first.new[new_index]["rejected"]
        assert first.old[old_index]["rejected"] == first.new[new_index]["chosen"]


@pytest.mark.parametrize("name", SCENARIOS)
def test_mutation_oracle_and_false_positive_controls(name):
    scenario = generate_scenario(name, seed=7, rows=20, rate=0.2)
    result = evaluate_scenario(scenario)
    assert scenario.selected_rows == 4
    assert result["exact"]["truth"] == (4 if name in SWAP_SCENARIOS else 0)
    assert result["exact"]["false_positives"] == result["line_diff"]["false_positives"] == 0
    expected = 4 if name in SWAP_SCENARIOS - {"duplicate_key_swaps", "edited_and_swapped"} else 0
    assert result["exact"]["true_positives"] == expected
    assert result["exact_predictions_outside_eligible"] == 0
    if expected:
        assert result["exact_eligible"]["recall"] == 1
    else:
        assert result["exact_eligible"]["recall"] is None


def test_duplicate_swaps_are_misses_in_full_recall_and_abstentions_in_eligible_recall():
    result = evaluate_scenario(generate_scenario("duplicate_key_swaps", seed=1, rows=20, rate=0.2))
    assert result["exact"]["false_negatives"] == 4
    assert result["exact"]["recall"] == 0
    assert result["exact"]["precision"] is None
    assert result["exact_eligible"]["truth"] == 0
    assert result["comparison"]["counts"]["ambiguous"] == 4
    assert result["comparison"]["ambiguous_old_rows"] == 6
    assert result["comparison"]["ambiguous_new_rows"] == 6


def test_edits_do_not_become_exact_flips_even_when_the_oracle_marks_a_swap():
    edited = evaluate_scenario(generate_scenario("edited_answers", seed=1, rows=20, rate=0.2))
    swapped = evaluate_scenario(generate_scenario("edited_and_swapped", seed=1, rows=20, rate=0.2))
    assert edited["exact"]["truth"] == 0
    assert swapped["exact"]["truth"] == swapped["exact"]["false_negatives"] == 4
    assert edited["comparison"]["counts"] == swapped["comparison"]["counts"]
    assert swapped["comparison"]["counts"]["only_in_old"] == 4
    assert swapped["comparison"]["counts"]["only_in_new"] == 4


def test_normalized_noise_is_real_and_the_raw_baseline_misses_it():
    scenario = generate_scenario("normalized_swaps", seed=1, rows=20, rate=0.2)
    assert "café" in scenario.old[0]["prompt"]
    assert "cafe\u0301" in scenario.new[0]["prompt"]
    assert "\t" in scenario.new[0]["chosen"]
    result = evaluate_scenario(scenario)
    assert result["exact"]["true_positives"] == 4
    assert result["line_diff"]["false_negatives"] == 4
    assert result["line_diff_changes"] == {"deleted_lines": 20, "inserted_lines": 20}


def test_repeated_prompts_have_distinct_similar_answer_pairs():
    scenario = generate_scenario("repeated_prompt_swaps", seed=7, rows=20, rate=0.2)
    assert scenario.old[0]["prompt"] == scenario.old[1]["prompt"]
    assert scenario.old[0]["chosen"] != scenario.old[1]["chosen"]
    comparison = compare(records(scenario.old, "old"), records(scenario.new, "new"))
    assert comparison.summary()["counts"]["ambiguous"] == 0
    assert comparison.summary()["counts"]["reversed"] == 4
    assert all("duplicate_prompt_old" in finding.notes for finding in comparison.findings)


def test_line_baseline_recovers_id_changes_and_shuffles_without_counting_moves_as_flips():
    for name in ("shuffled_swaps", "id_changed_swaps"):
        scenario = generate_scenario(name, seed=11, rows=100, rate=0.1)
        predicted, changes = line_diff_predictions(scenario.old, scenario.new)
        assert predicted == scenario.truth
        assert changes["deleted_lines"] > len(predicted)
        assert changes["inserted_lines"] > len(predicted)


def test_line_baseline_abstains_when_duplicate_is_outside_changed_lines():
    old = [{"id": 1, "prompt": "p", "chosen": "a", "rejected": "b"},
           {"id": 2, "prompt": "p", "chosen": "a", "rejected": "b"}]
    new = deepcopy(old)
    new[0]["chosen"], new[0]["rejected"] = "b", "a"
    predicted, changes = line_diff_predictions(old, new)
    assert predicted == set()
    assert changes == {"deleted_lines": 1, "inserted_lines": 1}
    assert eligible_pairs(old, new) == set()


def test_scores_require_the_right_coordinate_pair_and_report_empty_denominators():
    result = score({(1, 4)}, {(1, 5)})
    assert result["false_positives"] == result["false_negatives"] == 1
    assert result["precision"] == result["recall"] == 0
    assert score(set(), set())["precision"] is None
    assert score(set(), set())["recall"] is None


@pytest.mark.parametrize("kwargs", [{"name": "unknown"}, {"name": "swaps", "rows": 9}, {"name": "swaps", "rate": 0}, {"name": "swaps", "rate": 1.1}])
def test_invalid_generator_arguments_fail(kwargs):
    with pytest.raises(ValueError):
        generate_scenario(seed=1, **kwargs)


def test_repeated_seeds_cannot_inflate_trial_counts():
    with pytest.raises(ValueError, match="without duplicates"):
        run(20, [1, 1], [0.1])
