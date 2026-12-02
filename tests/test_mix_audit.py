from dataclasses import replace

import pytest

pytest.importorskip("duckdb")

from eval.audit_mix import audit_mixture, absence_reason, filter_flags, passes_both_ratings_filter, passes_documented_filter
from prefdiff.loader import Record


def metadata(score=9, rating=None, status="swapped", gsm=False):
    return {"chosen_score": score, "rating": [score, score] if rating is None else rating, "status": status, "in_gsm8k_train": gsm}


def test_documented_filter_does_not_remove_ties_or_require_other_score():
    assert passes_documented_filter(metadata(status="tie"))
    assert passes_documented_filter(metadata(rating=[9, 8]))
    assert not passes_both_ratings_filter(metadata(rating=[9, 8]))
    assert passes_both_ratings_filter(metadata(status="tie"))


def test_filter_partitions_overlap_without_double_counting():
    row = metadata(score=8, gsm=True)
    assert filter_flags(row)["chosen_score_below_9"]
    assert filter_flags(row)["gsm8k"]
    assert absence_reason(row) == "chosen_score_below_9"
    assert absence_reason(metadata(rating=[9, 8])) == "unexplained"
    assert absence_reason(metadata(rating=[9, 8]), both_ratings=True) == "other_rating_below_9"


def test_missing_scores_do_not_pass_filters():
    row = {"chosen_score": None, "rating": None, "status": "tie", "in_gsm8k_train": False}
    assert not passes_documented_filter(row)
    assert not passes_both_ratings_filter(row)
    assert absence_reason(row) == "chosen_score_missing"


def test_extra_low_rating_flag_is_conditional_on_high_chosen_score():
    assert filter_flags(metadata(score=9, rating=[9, 8]))["other_rating_below_9_with_high_chosen"]
    assert not filter_flags(metadata(score=8, rating=[8, 7]))["other_rating_below_9_with_high_chosen"]


def test_origin_sanity_matches_all_classes_and_preserves_coordinates():
    old = [Record(str(index), "old", "new", "old", index) for index in range(5)]
    new = [replace(record, source="new", chosen="new", rejected="old") for record in old]
    new[0] = replace(old[0], source="new")
    mix = [replace(new[0], source="mix", row_index=10), replace(new[1], source="mix", row_index=11), replace(new[2], prompt="edited", source="mix", row_index=12), replace(new[3], source="mix", row_index=13)]
    data = {0: metadata(status="tie"), 1: metadata(), 2: metadata(score=8, gsm=True), 3: metadata(rating=[9, 8]), 4: metadata(gsm=True)}
    summary, details = audit_mixture(old, new, mix, data, {10: "intel_orca", 11: "intel_orca", 12: "intel_orca", 13: "another"})
    origin = summary["origin_sanity"]
    assert origin["rows"] == 3
    assert origin["matches_any_argilla_key"] == 2
    assert origin["comparison_class_counts"] == {"reversed": 1, "same_orientation": 1}
    assert origin["unmatched_examples"][0]["row_index"] == 12
    absent = summary["absent_reversed_pairs"]
    assert absent["total"] == 2
    assert absent["overlapping_conditions"]["gsm8k"] == 2
    assert absent["documented_filter_partition"]["chosen_score_below_9"] == 1
    assert absent["documented_filter_partition"]["gsm8k"] == 1
    assert len(details) == 2
    assert not summary["filter_reconstruction"]["documented"]["exact_key_set"]
