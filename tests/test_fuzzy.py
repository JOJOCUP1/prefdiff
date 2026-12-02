from dataclasses import replace
import math
import random

import pytest

from prefdiff import compare
from prefdiff.fuzzy import compare_fuzzy, edit_similarity
from prefdiff.loader import Record


def pair(chosen="anchor", rejected="0123456789", prompt="question", index=0, source="old"):
    return Record(prompt, chosen, rejected, source, index)


def full_distance(left, right):
    previous = list(range(len(right) + 1))
    for row, character in enumerate(left, 1):
        current = [row]
        for column, other in enumerate(right, 1):
            current.append(min(current[-1] + 1, previous[column] + 1,
                               previous[column - 1] + (character != other)))
        previous = current
    return previous[-1]


def test_banded_distance_agrees_with_independent_full_matrix():
    rng = random.Random(1729)
    for _ in range(120):
        left = "".join(rng.choices("abcd", k=rng.randrange(18)))
        right = "".join(rng.choices("abcd", k=rng.randrange(18)))
        length = max(len(left), len(right))
        expected = 1 - full_distance(left, right) / length if length else 1
        for threshold in (0.1, 0.5, 0.9, 1):
            actual = edit_similarity(left, right, threshold=threshold)
            if expected >= threshold:
                assert actual == pytest.approx(expected)
            else:
                assert actual is None


def test_similarity_normalization_boundary_and_shared_ends():
    assert edit_similarity(" café\t", "cafe\u0301") == 1
    assert edit_similarity("0123456789", "012345678X") == 0.9
    assert edit_similarity("prefix 0123456789 suffix", "prefix 012345678X suffix", threshold=0.95) is not None
    assert edit_similarity("kitten", "sitting", threshold=0.5) == pytest.approx(4 / 7)
    assert edit_similarity("kitten", "sitting", threshold=0.6) is None


@pytest.mark.parametrize("threshold", [0, -0.5, 1.01, math.nan, math.inf, True, "0.9"])
def test_invalid_thresholds_fail(threshold):
    with pytest.raises(ValueError, match="finite number"):
        compare_fuzzy(compare([], []), threshold)


@pytest.mark.parametrize("reverse", [False, True])
def test_one_exact_answer_anchor_determines_orientation(reverse):
    old = pair()
    new = pair(rejected="012345678X", source="new")
    if reverse:
        new = replace(new, chosen=new.rejected, rejected=new.chosen)
    exact = compare([old], [new])
    assert {finding.classification for finding in exact.findings} == {"only_in_old", "only_in_new"}
    fuzzy = compare_fuzzy(exact)
    finding, = fuzzy.findings
    assert finding.classification == ("edited_and_reversed" if reverse else "edited_same")
    assert finding.key == next(f.key for f in exact.findings if f.old)
    assert finding.new[0].identity.key != finding.key
    assert f"fuzzy_new_key:{finding.new[0].identity.key}" in finding.notes
    assert "fuzzy_similarity:0.900000" in finding.notes
    assert finding.old[0].record == old and finding.new[0].record == new
    assert fuzzy.reversed_keys == set()
    assert fuzzy.old_rows == fuzzy.new_rows == 1
    assert compare_fuzzy(exact, threshold=0.95) == exact


def test_exact_matches_and_existing_ambiguities_are_unchanged():
    old = [pair(index=0), pair(prompt="another", index=1), pair(prompt="dup", index=2), pair(prompt="dup", index=3)]
    new = [replace(old[0], chosen=old[0].rejected, rejected=old[0].chosen), *old[1:]]
    exact = compare(old, new)
    fuzzy = compare_fuzzy(exact)
    assert fuzzy == exact
    assert fuzzy.reversed_keys == exact.reversed_keys
    assert all(left is right for left, right in zip(exact.findings, fuzzy.findings))
    assert compare(old, new).summary() == exact.summary()


def test_prompt_edits_and_both_answer_edits_remain_unmatched():
    old = pair()
    for new in (pair(prompt="other question", rejected="012345678X"),
                pair(chosen="anchox", rejected="012345678X")):
        exact = compare([old], [new])
        assert compare_fuzzy(exact, 0.5) == exact


@pytest.mark.parametrize("many_side", ["old", "new"])
def test_multiple_candidates_abstain_without_best_score_guess(many_side):
    first = pair(rejected="0123456789" * 2)
    second = pair(rejected="0123456789" * 2 + "x", index=1)
    changed = pair(chosen="0123456789" * 2 + "y", rejected="anchor", source="new")
    old, new = ([first, second], [changed]) if many_side == "old" else ([changed], [first, second])
    result = compare_fuzzy(compare(old, new))
    assert len(result.findings) == 3
    assert {finding.classification for finding in result.findings} == {"only_in_old", "only_in_new"}
    assert all("fuzzy_ambiguous_candidates" in finding.notes for finding in result.findings)


def test_normalized_prompt_and_anchor_match_with_changed_ids_and_positions():
    old = pair(prompt="café question", index=4)
    new = pair(chosen="012345678X", rejected=" anchor\n", prompt=" cafe\u0301\tquestion ", index=9, source="new")
    finding, = compare_fuzzy(compare([old], [new])).findings
    assert finding.classification == "edited_and_reversed"
    assert finding.old[0].record.row_index == 4
    assert finding.new[0].record.row_index == 9


def test_fuzzy_classes_do_not_enter_registry_or_downstream_checks():
    from prefdiff import check_downstream
    from prefdiff.registry import SourceRevision, registry_from_comparison

    old = pair()
    new = pair(chosen="012345678X", rejected="anchor", source="new")
    fuzzy = compare_fuzzy(compare([old], [new]))
    assert fuzzy.summary()["counts"]["edited_and_reversed"] == 1
    assert check_downstream(fuzzy, [old]).findings == {}
    assert registry_from_comparison(fuzzy, old_source=SourceRevision("owner/old", "a" * 40),
                                    new_source=SourceRevision("owner/new", "b" * 40)) == ()


def test_tied_scores_are_not_fuzzy_candidates():
    old = replace(pair(), chosen_score=1, rejected_score=1)
    new = pair(chosen="012345678X", rejected="anchor", source="new")
    exact = compare([old], [new])
    assert compare_fuzzy(exact) == exact


def test_fuzzy_challenge_oracles_keep_false_positives_visible():
    from eval.fuzzy_synthetic import evaluate, generate_challenge

    expected = {
        "short_edit_swaps": (4, 0, 0),
        "both_answers_edited_swaps": (0, 0, 4),
        "ambiguous_edit_swaps": (0, 0, 4),
        "near_replacements": (0, 4, 0),
    }
    for name, counts in expected.items():
        scenario = generate_challenge(name, seed=7, rows=20, rate=0.2)
        result, examples = evaluate(scenario, threshold=0.9)
        assert tuple(result["edited_and_reversed"][field]
                     for field in ("true_positives", "false_positives", "false_negatives")) == counts
        assert result["exact"]["false_positives"] == 0
        if name == "near_replacements":
            assert len(examples) == 4
            assert examples[0]["old_coordinate"]["source"] == "old.jsonl"
        if name == "ambiguous_edit_swaps":
            assert result["ambiguous_candidate_findings"] == 12


def test_threshold_sweep_reports_long_edit_misses_and_recovery():
    from eval.fuzzy_synthetic import evaluate
    from eval.synthetic import generate_scenario

    for name, metric in (("edited_answers", "edited_same"), ("edited_and_swapped", "edited_and_reversed")):
        scenario = generate_scenario(name, seed=7, rows=20, rate=0.2)
        conservative, _ = evaluate(scenario, threshold=0.9)
        broader, _ = evaluate(scenario, threshold=0.8)
        assert conservative[metric]["false_negatives"] == 4
        assert broader[metric]["true_positives"] == 4
        assert conservative["exact"] == broader["exact"]
