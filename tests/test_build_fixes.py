from eval.build_fixes import response_changes, reversals
from prefdiff.formats import adapt


def rows(values, side):
    return [(adapt(row), {"source": side, "file": "data.jsonl", "row_index": i}, row) for i, row in enumerate(values)]


def test_edits_require_unique_prompt_and_do_not_infer_removal():
    old = rows([{"question": "q", "answer": "a"}, {"question": "gone", "answer": "b"}], "old")
    new = rows([{"question": "q", "answer": "c"}], "fixed")
    entries, counts = response_changes(old, new, "edited")
    assert len(entries) == 1 and entries[0]["change_type"] == "edited"
    assert counts["old_prompt_absent_no_lineage_claim"] == 1
    entries, counts = response_changes(old + old[:1], new, "edited")
    assert entries == [] and counts["duplicate_prompt_rows_excluded"] == 2


def test_equal_answers_still_preserve_prompt_membership():
    old = rows([{"prompt": "q", "chosen": "a", "rejected": "b"}], "old")
    new = rows([{"prompt": "q", "chosen": "a", "rejected": "a"}], "fixed")
    assert reversals(old, new) == []
    entries, counts = response_changes(old, new, "chosen_changed")
    assert entries == [] and counts["same_chosen_answer"] == 1
