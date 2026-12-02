import json
from pathlib import Path

import huggingface_hub
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from prefdiff.loader import ColumnMapping, Record, UnparseableRow, iter_records, load_mapping


MAPPING = ColumnMapping("question", "winner", "loser")
ROW = {"question": "Why?", "winner": "Yes", "loser": "No"}
REVISION = "a" * 40


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    return path


def test_jsonl_keeps_coordinates_and_ignores_extra_fields(tmp_path):
    path = write_jsonl(tmp_path / "rows.jsonl", [dict(ROW, answer_key=True, id=900), ROW])
    records = list(iter_records(path, MAPPING))
    assert records == [
        Record("Why?", "Yes", "No", str(path.resolve()), 0),
        Record("Why?", "Yes", "No", str(path.resolve()), 1),
    ]


def test_jsonl_blank_lines_keep_physical_line_coordinates(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text("\n" + json.dumps(ROW) + "\n\n" + json.dumps(ROW), encoding="utf-8")
    assert [row.row_index for row in iter_records(path, MAPPING)] == [1, 3]


def test_parquet_projects_only_mapped_columns(tmp_path, monkeypatch):
    path = tmp_path / "rows.parquet"
    pq.write_table(pa.Table.from_pylist([dict(ROW, answer_key=True), ROW]), path)
    calls = []
    original = pq.ParquetFile.iter_batches

    def tracked(self, *args, **kwargs):
        calls.append(kwargs["columns"])
        return original(self, *args, **kwargs)

    monkeypatch.setattr(pq.ParquetFile, "iter_batches", tracked)
    records = list(iter_records(path, MAPPING))
    assert calls == [["question", "winner", "loser"]]
    assert records[1] == Record("Why?", "Yes", "No", str(path.resolve()), 1)


def test_mapping_loads_exactly_three_fields(tmp_path):
    path = tmp_path / "mapping.json"
    path.write_text(json.dumps({"prompt": "question", "chosen": "winner", "rejected": "loser"}))
    assert load_mapping(path) == MAPPING


@pytest.mark.parametrize("mapping", [
    {}, [], {"prompt": "p", "chosen": "c", "rejected": "r", "id": "id"},
    {"prompt": "p", "chosen": "c", "rejected": None},
    {"prompt": "p", "chosen": "c", "rejected": "c"},
    {"prompt": "", "chosen": "c", "rejected": "r"},
])
def test_invalid_mapping(tmp_path, mapping):
    path = tmp_path / "mapping.json"
    path.write_text(json.dumps(mapping))
    with pytest.raises(ValueError):
        load_mapping(path)


@pytest.mark.parametrize("value", [None, 42, ["message"], {"content": "answer"}])
def test_nonstring_field_has_source_and_row(tmp_path, value):
    path = write_jsonl(tmp_path / "rows.jsonl", [ROW, dict(ROW, winner=value)])
    with pytest.raises(ValueError, match=r"rows\.jsonl, row 1: column 'winner' must be a string"):
        list(iter_records(path, MAPPING))


def test_missing_jsonl_column(tmp_path):
    path = write_jsonl(tmp_path / "rows.jsonl", [{"question": "q", "winner": "a"}])
    with pytest.raises(ValueError, match="row 0: missing column 'loser'"):
        list(iter_records(path, MAPPING))


def test_missing_parquet_column(tmp_path):
    path = tmp_path / "rows.parquet"
    pq.write_table(pa.Table.from_pylist([{"question": "q", "winner": "a"}]), path)
    with pytest.raises(ValueError, match="missing columns.*loser"):
        list(iter_records(path, MAPPING))


def test_invalid_json_has_source_coordinate(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text(json.dumps(ROW) + "\n{bad")
    with pytest.raises(ValueError, match=r"rows\.jsonl, row 1: invalid JSON"):
        list(iter_records(path, MAPPING))


def test_jsonl_row_must_be_object(tmp_path):
    path = write_jsonl(tmp_path / "rows.jsonl", [["q", "a", "b"]])
    with pytest.raises(ValueError, match="row 0: expected an object"):
        list(iter_records(path, MAPPING))


@pytest.mark.parametrize("revision", [None, "main", "v1", "abc123", "g" * 40])
def test_hub_requires_commit_hash(revision):
    with pytest.raises(ValueError, match="40-character commit hash"):
        list(iter_records("owner/dataset", MAPPING, revision=revision, files=["train.parquet"]))


def test_hub_uses_pinned_files_and_original_coordinates(tmp_path, monkeypatch):
    cached = write_jsonl(tmp_path / "cached.jsonl", [ROW])
    calls = []

    def download(**kwargs):
        calls.append(kwargs)
        return str(cached)

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", download)
    records = list(iter_records(
        "owner/dataset", MAPPING, revision=REVISION,
        files=["train/part-0.jsonl", "train/part-1.jsonl"], cache_dir=tmp_path,
    ))
    assert [record.row_index for record in records] == [0, 0]
    assert records[1].source == f"hf://datasets/owner/dataset@{REVISION}/train/part-1.jsonl"
    assert all(call["revision"] == REVISION and call["repo_type"] == "dataset" for call in calls)
    assert calls[0]["filename"] == "train/part-0.jsonl"
    assert calls[0]["cache_dir"] == tmp_path


def test_hub_discovers_single_data_file(tmp_path, monkeypatch):
    path = write_jsonl(tmp_path / "train.jsonl", [ROW])
    calls = []

    class Api:
        def list_repo_files(self, repo, **kwargs):
            calls.append((repo, kwargs))
            return ["README.md", "train.jsonl"]

    monkeypatch.setattr(huggingface_hub, "HfApi", Api)
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda **kwargs: str(path))
    assert len(list(iter_records("owner/dataset", MAPPING, revision=REVISION))) == 1
    assert calls == [("owner/dataset", {"repo_type": "dataset", "revision": REVISION})]


@pytest.mark.parametrize("files", [[], ["train.parquet", "test.parquet"]])
def test_hub_does_not_guess_between_files(monkeypatch, files):
    class Api:
        def list_repo_files(self, *args, **kwargs):
            return files

    monkeypatch.setattr(huggingface_hub, "HfApi", Api)
    with pytest.raises(ValueError, match="pass files explicitly"):
        list(iter_records("owner/dataset", MAPPING, revision=REVISION))


@pytest.mark.parametrize("files", [[], ["../train.parquet"], ["/train.parquet"],
    ["train.parquet", "train.parquet"], ["data.csv"], ["C:\\train.parquet"]])
def test_hub_rejects_invalid_explicit_files(files):
    with pytest.raises(ValueError):
        list(iter_records("owner/dataset", MAPPING, revision=REVISION, files=files))


def test_missing_local_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        list(iter_records(tmp_path / "missing.jsonl", MAPPING))


CHAT_MAPPING = ColumnMapping(None, "chosen", "rejected", "chat_last_turn")


def messages(prompt="Latest question", answer="Answer"):
    return [{"role": "system", "content": "System"},
            {"role": "user", "content": "Earlier question"},
            {"role": "assistant", "content": "Earlier answer"},
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer}]


def chat_row():
    return {"prompt": "Ignored scalar prompt", "chosen": messages(answer="Good"), "rejected": messages(answer="Bad")}


def test_chat_mapping_derives_prompt_without_selecting_scalar_column(tmp_path):
    path = tmp_path / "mapping.json"
    path.write_text('{"chosen":"chosen","rejected":"rejected","extraction":"chat_last_turn"}')
    assert load_mapping(path) == CHAT_MAPPING
    assert CHAT_MAPPING.columns == ["chosen", "rejected"]


@pytest.mark.parametrize("mapping", [
    {"prompt": "prompt", "chosen": "chosen", "rejected": "rejected", "extraction": "chat_last_turn"},
    {"chosen": "chosen", "rejected": "rejected", "extraction": "guess"},
    {"chosen": "chosen", "rejected": "chosen", "extraction": "chat_last_turn"},
])
def test_bad_extraction_mapping_rejected(tmp_path, mapping):
    path = tmp_path / "mapping.json"
    path.write_text(json.dumps(mapping))
    with pytest.raises(ValueError):
        load_mapping(path)


def test_chat_extracts_last_user_and_final_assistant(tmp_path):
    path = write_jsonl(tmp_path / "chat.jsonl", [chat_row()])
    record, = iter_records(path, CHAT_MAPPING)
    assert record == Record("Latest question", "Good", "Bad", str(path.resolve()), 0)


def test_chat_prompts_must_agree_after_normalization(tmp_path):
    row = {"chosen": messages("Cafe\u0301\nquestion", "Good"), "rejected": messages("Caf\u00e9 question", "Bad")}
    path = write_jsonl(tmp_path / "chat.jsonl", [row])
    record, = iter_records(path, CHAT_MAPPING)
    assert record.prompt == "Cafe\u0301\nquestion"


@pytest.mark.parametrize("bad", [
    None, [], "answer", [{"role": "assistant", "content": "No user"}],
    [{"role": "user", "content": "No assistant"}],
    [{"role": "user", "content": "q"}, {"role": "assistant", "content": None}],
    [{"role": "user", "content": "q"}, {"role": 2, "content": "a"}],
    ["not a message"],
])
def test_invalid_chat_rows_are_reported_with_coordinates(tmp_path, bad):
    invalid = chat_row()
    invalid["chosen"] = bad
    path = write_jsonl(tmp_path / "chat.jsonl", [invalid, chat_row()])
    issues = []
    records = list(iter_records(path, CHAT_MAPPING, unparseable=issues))
    assert [record.row_index for record in records] == [1]
    assert len(issues) == 1
    assert issues[0].source == str(path.resolve())
    assert issues[0].row_index == 0
    assert issues[0].reason


def test_chat_mismatched_prompts_are_not_guessed(tmp_path):
    row = chat_row()
    row["rejected"] = messages("Different question", "Bad")
    path = write_jsonl(tmp_path / "chat.jsonl", [row])
    issues = []
    assert list(iter_records(path, CHAT_MAPPING, unparseable=issues)) == []
    assert "prompts differ" in issues[0].reason


def test_unparseable_json_lines_and_flat_rows_keep_offsets(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text("\n{bad\n" + json.dumps(dict(ROW, winner=None)) + "\n" + json.dumps(ROW))
    issues = []
    records = list(iter_records(path, MAPPING, unparseable=issues))
    assert [row.row_index for row in records] == [3]
    assert [issue.row_index for issue in issues] == [1, 2]


def test_chat_parquet_projection_and_unparseable_offsets(tmp_path, monkeypatch):
    path = tmp_path / "chat.parquet"
    invalid = chat_row()
    invalid["chosen"] = None
    pq.write_table(pa.Table.from_pylist([invalid, chat_row()]), path)
    calls = []
    original = pq.ParquetFile.iter_batches

    def tracked(self, *args, **kwargs):
        calls.append(kwargs["columns"])
        return original(self, *args, **kwargs)

    monkeypatch.setattr(pq.ParquetFile, "iter_batches", tracked)
    issues = []
    record, = iter_records(path, CHAT_MAPPING, unparseable=issues)
    assert calls == [["chosen", "rejected"]]
    assert record.row_index == 1
    assert issues[0].row_index == 0


def test_input_paths_collect_actual_local_and_hub_cache_files(tmp_path, monkeypatch):
    path = write_jsonl(tmp_path / "train.jsonl", [ROW])
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda **kwargs: str(path))
    inputs = []
    list(iter_records(path, MAPPING, input_paths=inputs))
    list(iter_records("owner/dataset", MAPPING, revision=REVISION, files=["train.jsonl"], input_paths=inputs))
    assert inputs == [path.resolve(), path.resolve()]


CHATML_MAPPING = ColumnMapping("prompt", "chosen", "rejected", "chatml_prompt")


def chatml_row(system=None, prompt="Question\nwith detail", chosen=" Good answer\n", rejected="Bad answer"):
    prefix = f"<|im_start|>system\n{system}<|im_end|>\n" if system is not None else ""
    return {
        "prompt": prefix + f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n",
        "chosen": chosen + "<|im_end|>\n",
        "rejected": rejected + "<|im_end|>\n",
    }


@pytest.mark.parametrize("system", [None, "Follow the instructions.", ""])
def test_chatml_strips_only_explicit_template_wrappers(tmp_path, system):
    from prefdiff.identity import identify

    path = write_jsonl(tmp_path / "chatml.jsonl", [chatml_row(system)])
    record, = iter_records(path, CHATML_MAPPING)
    reference = Record("Question\nwith detail", " Good answer\n", "Bad answer", str(path.resolve()), 0)
    assert record == reference
    assert identify(record) == identify(reference)


def test_chatml_mapping_selects_three_text_columns(tmp_path):
    path = tmp_path / "mapping.json"
    path.write_text('{"prompt":"prompt","chosen":"chosen","rejected":"rejected","extraction":"chatml_prompt"}')
    assert load_mapping(path) == CHATML_MAPPING
    assert CHATML_MAPPING.columns == ["prompt", "chosen", "rejected"]


@pytest.mark.parametrize("field,value", [
    ("prompt", "Question"),
    ("prompt", "<|im_start|>system\nUnterminated"),
    ("prompt", "<|im_start|>user\nQuestion<|im_end|>\n"),
    ("prompt", "<|im_start|>user\nFirst<|im_end|>\n<|im_start|>user\nSecond<|im_end|>\n<|im_start|>assistant\n"),
    ("prompt", "<|im_start|>user\nA literal <|im_start|> delimiter<|im_end|>\n<|im_start|>assistant\n"),
    ("chosen", "Answer without terminator"),
    ("chosen", "<|im_start|>assistant\nAnswer<|im_end|>\n"),
    ("rejected", "A literal <|im_end|> delimiter<|im_end|>\n"),
])
def test_malformed_chatml_is_unparseable_without_guessing(tmp_path, field, value):
    row = chatml_row()
    row[field] = value
    path = write_jsonl(tmp_path / "chatml.jsonl", [row, chatml_row()])
    issues = []
    records = list(iter_records(path, CHATML_MAPPING, unparseable=issues))
    assert [record.row_index for record in records] == [1]
    assert len(issues) == 1
    assert issues[0].row_index == 0
    assert issues[0].source == str(path.resolve())
    assert issues[0].reason
