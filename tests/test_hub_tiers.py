import pytest

from eval.hub_tiers import classify, coordinates, QUALIFYING


def findings(kind, count, status="old"):
    return [{"status": status, "change_type": kind, "old_coordinates": [{"source": "file", "row_index": i}]}
            for i in range(count)]


def record(repo="owner/mix", count=100, issues=0, control=False):
    return {"repo_id": repo, "control": control, "summary": {"superseded_rows": count, "unparseable_rows": issues}}


def test_tier_threshold_counts_distinct_coordinates_and_excludes_edited_and_ambiguous():
    values = findings("reversed", 99) + findings("chosen_changed", 99) + findings("edited", 300)
    values += [{"status": "ambiguous", "change_type": "corrected", "old_coordinates": [{"source": "file", "row_index": 99}]}]
    assert len(coordinates(values, QUALIFYING)) == 99
    assert classify(record(count=300), values) == "below_threshold"
    values[-1]["status"] = "old"
    assert classify(record(count=300), values) == "tier_1"


@pytest.mark.parametrize("repo,control,issues,group", [
    ("source/reference", True, 0, "reference_control"),
    ("GenRM/orca_dpo_pairs-Intel", False, 0, "copy_control"),
    ("HuggingFaceH4/testing_alpaca_small", False, 0, "fixture"),
    ("argilla/ultrafeedback-binarized-preferences-cleaned-kto", False, 0, "kto"),
    ("owner/partial", False, 1, "partial_coverage"),
])
def test_strict_headline_exclusions(repo, control, issues, group):
    assert classify(record(repo, control=control, issues=issues), findings("reversed", 100)) == group


def test_translation_correction_counts_do_not_include_removals():
    values = findings("corrected", 10) + findings("removed", 110)
    assert classify(record("meta-math/GSM8K_zh", count=120), values) == "tier_2"
    assert len(coordinates(values, {"corrected"})) == 10
    assert classify(record(count=110), findings("removed", 110)) == "removal_only"
    assert classify(record("meta-math/GSM8K_zh", count=110), findings("removed", 110)) == "removal_only"
