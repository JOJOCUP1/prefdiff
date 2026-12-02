import json

import pytest

from prefdiff.identity import identify
from prefdiff.loader import ColumnMapping, Record, iter_records, load_mapping


MAPPING = ColumnMapping("prompt", "chosen", "rejected", "text_end_tokens")


def row():
    return {"prompt": "  Question\n<|endoftext|>", "chosen": " Answer A\n<|im_end|>\n", "rejected": "Answer B<|im_end|>\n"}


def test_end_tokens_preserve_content_and_identity(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text(json.dumps(row()), encoding="utf-8")
    record, = iter_records(path, MAPPING)
    reference = Record("  Question\n", " Answer A\n", "Answer B", str(path.resolve()), 0)
    assert record == reference
    assert identify(record) == identify(reference)


def test_end_tokens_mapping_requires_all_three_columns(tmp_path):
    path = tmp_path / "mapping.json"
    path.write_text(json.dumps({"prompt": "prompt", "chosen": "chosen", "rejected": "rejected", "extraction": "text_end_tokens"}), encoding="utf-8")
    assert load_mapping(path) == MAPPING
    assert MAPPING.columns == ["prompt", "chosen", "rejected"]


def test_end_token_prompt_omits_explicit_system_prefix(tmp_path):
    sample = row()
    sample["prompt"] = "System instruction<|endoftext|>  Question\n<|endoftext|>"
    path = tmp_path / "rows.jsonl"
    path.write_text(json.dumps(sample), encoding="utf-8")
    record, = iter_records(path, MAPPING)
    assert record.prompt == "  Question\n"


def test_rotated_columns_are_not_repaired(tmp_path):
    original = row()
    rotated = {"prompt": original["rejected"], "chosen": original["prompt"], "rejected": original["chosen"]}
    path = tmp_path / "rotated.jsonl"
    path.write_text(json.dumps(rotated), encoding="utf-8")
    issues = []
    assert list(iter_records(path, MAPPING, unparseable=issues)) == []
    assert len(issues) == 1 and issues[0].row_index == 0


@pytest.mark.parametrize("field,value", [
    ("prompt", "Question"),
    ("prompt", "Question<|endoftext|>\n"),
    ("prompt", "System<|endoftext|>Question<|endoftext|>Extra<|endoftext|>"),
    ("prompt", "<|im_start|>user\nQuestion<|endoftext|>"),
    ("chosen", "Answer<|im_end|>"),
    ("chosen", "Answer<|im_end|>\r\n"),
    ("rejected", "Answer<|endoftext|><|im_end|>\n"),
    ("rejected", None),
])
def test_malformed_end_tokens_are_unparseable(tmp_path, field, value):
    invalid = row()
    invalid[field] = value
    path = tmp_path / "rows.jsonl"
    path.write_text(json.dumps(invalid) + "\n" + json.dumps(row()), encoding="utf-8")
    issues = []
    records = list(iter_records(path, MAPPING, unparseable=issues))
    assert len(records) == 1 and records[0].row_index == 1
    assert len(issues) == 1 and issues[0].row_index == 0
    assert issues[0].source == str(path.resolve())
    assert issues[0].reason
