import json
from pathlib import Path

import huggingface_hub
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from prefdiff.loader import ColumnMapping, Record, iter_records, load_mapping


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
