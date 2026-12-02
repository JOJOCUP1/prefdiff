import json

import pytest

from prefdiff.formats import adapt, instruction_prompt, text_hash
from prefdiff.fixes import make_fix, validate_fix


def test_instruction_boundaries_are_not_ambiguous():
    assert instruction_prompt("ab", "c") != instruction_prompt("a", "bc")
    assert instruction_prompt(" a\n", " ") == " a\n"


def test_preferences_and_chat_arrays_share_last_turn_identity():
    def messages(answer):
        return [{"role": "system", "content": "s"}, {"role": "user", "content": "q"}, {"role": "assistant", "content": answer}]
    assert adapt({"question": "q", "chosen": "a", "rejected": "b"}).primary == adapt({"chosen": messages("a"), "rejected": messages("b")}).primary


def test_equal_answers_preserve_prompt_membership_for_removal_checks():
    result = adapt({"prompt": "present", "chosen": "a", "rejected": "a"})
    assert result.primary["chosen_hash"] == result.primary["rejected_hash"]
    assert {"kind": "prompt", "prompt_hash": text_hash("present")} in result.fingerprints()


def test_multiple_choice_labels_survive_choice_reordering():
    a = adapt({"question": "q", "choices": ["a", "b"], "answer": 1})
    b = adapt({"question": "q", "choices": ["b", "a"], "answer": "A"})
    assert a.primary == b.primary


def test_redux_explicit_correction_is_not_original_answer_column():
    result = adapt({"question": "q", "choices": ["a", "b"], "answer": 0,
                    "correct_answer": "1", "error_type": "wrong_groundtruth"})
    assert result.primary["answer_hash"] == text_hash("b")


@pytest.mark.parametrize("row", [{"text": "unknown"}, {"question": "q", "choices": ["a", "a"], "answer": 0},
    {"question": "q", "choices": ["a", "b"], "answer": True}, {"question": "q", "answer": None}])
def test_unknown_or_ambiguous_formats_raise(row):
    with pytest.raises(ValueError):
        adapt(row)


def test_fix_rejects_plaintext_and_inconsistent_removal():
    old = adapt({"question": "q", "answer": "a"}).primary
    coord = {"source": "old", "file": "data.jsonl", "row_index": 0}
    entry = make_fix("removed", old, None, coord, None)
    validate_fix(entry)
    entry["old"]["question"] = "q"
    with pytest.raises(ValueError, match="hashes"):
        validate_fix(entry)
def test_explicit_option_columns_match_choice_arrays():
    from prefdiff.formats import adapt
    columns = {"question": "q", "option_a": "a", "option_b": "b", "option_c": "c", "option_d": "d", "answer": "B"}
    array = {"question": "q", "choices": ["a", "b", "c", "d"], "answer": 1}
    assert adapt(columns).primary == adapt(array).primary

def test_kto_negative_completion_cannot_match_a_positive_answer():
    row = {"prompt": "q", "completion": "old chosen", "label": False}
    with pytest.raises(ValueError, match="Negative-only"):
        adapt(row)
    assert adapt({**row, "label": True}).primary == adapt({"question": "q", "answer": "old chosen"}).primary
    with pytest.raises(ValueError, match="Boolean"):
        adapt({**row, "label": "false"})

def test_archive_with_multiple_csv_members_abstains(tmp_path):
    import zipfile
    from prefdiff.formats import read_rows
    path = tmp_path / "rows.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("a.csv", "question,answer\nq,a\n")
        archive.writestr("b.csv", "question,answer\nq,b\n")
    with pytest.raises(ValueError, match="exactly one CSV"):
        list(read_rows(path))

