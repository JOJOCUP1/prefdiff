import json

import pytest

from prefdiff.loader import ColumnMapping, iter_records


def encoded(prompt="question", chosen="answer a", rejected="answer b"):
    return {"prompt": f"<|im_start|>user\n{prompt}<|im_end|>\n",
            "chosen": f"<|im_start|>assistant\n{chosen}<|im_end|>\n",
            "rejected": f"<|im_start|>assistant\n{rejected}<|im_end|>\n"}


def test_chatml_complete_messages_strip_only_exact_wrappers(tmp_path):
    source = tmp_path / "rows.jsonl"
    source.write_text(json.dumps(encoded("question\n", " answer\n", "other\n")), encoding="utf-8")
    rows = list(iter_records(source, ColumnMapping("prompt", "chosen", "rejected", "chatml_messages")))
    row, = rows
    assert (row.prompt, row.chosen, row.rejected) == ("question\n", " answer\n", "other\n")
    assert row.row_index == 0


def test_chatml_complete_messages_allow_one_explicit_system_before_user(tmp_path):
    row = encoded()
    row["prompt"] = "<|im_start|>system\nSystem text\n<|im_end|>\n" + row["prompt"]
    source = tmp_path / "rows.jsonl"
    source.write_text(json.dumps(row), encoding="utf-8")
    parsed, = iter_records(source, ColumnMapping("prompt", "chosen", "rejected", "chatml_messages"))
    assert parsed.prompt == "question"


@pytest.mark.parametrize("column, value", [
    ("prompt", "question"),
    ("prompt", "<|im_start|>user\nquestion<|im_end|>\n<|im_start|>assistant\n"),
    ("prompt", "<|im_start|>user\nquestion<|im_end|>\n<|im_start|>user\nnext<|im_end|>\n"),
    ("chosen", "answer<|im_end|>\n"),
    ("chosen", "<|im_start|>assistant\nanswer<|im_end|>"),
    ("rejected", "<|im_start|>user\nanswer<|im_end|>\n"),
    ("rejected", "<|im_start|>assistant\nanswer<|im_start|>user\nextra<|im_end|>\n"),
])
def test_chatml_complete_messages_reject_unsupported_framing(tmp_path, column, value):
    row = encoded()
    row[column] = value
    source = tmp_path / "rows.jsonl"
    source.write_text(json.dumps(row), encoding="utf-8")
    issues = []
    assert list(iter_records(source, ColumnMapping("prompt", "chosen", "rejected", "chatml_messages"), unparseable=issues)) == []
    assert len(issues) == 1 and issues[0].row_index == 0
