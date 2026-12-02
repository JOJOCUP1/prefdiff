import hashlib
import json
import zipfile

import pytest

from eval.transport import candidate_sources, load_candidate


@pytest.fixture
def archive_input(tmp_path, monkeypatch):
    archive = tmp_path / "rows.csv.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr("rows.csv", 'prompt,chosen,rejected\n"question\ncontinued",yes,no\nother,no,yes\nbroken,yes\n')
    mapping = tmp_path / "mapping.json"
    mapping.write_text(json.dumps({"prompt": "prompt", "chosen": "chosen", "rejected": "rejected"}))
    entry = {"repo_id": "owner/data", "revision": "a" * 40, "files": ["rows.csv.zip"],
             "sha256": {"rows.csv.zip": hashlib.sha256(archive.read_bytes()).hexdigest()},
             "mapping": "mapping.json", "transport": "zip_csv", "archive_members": {"rows.csv.zip": "rows.csv"}}
    monkeypatch.setattr("eval.transport.hf_hub_download", lambda *args, **kwargs: str(archive))
    return entry, tmp_path


def test_archive_coordinates_count_csv_records_not_physical_lines(archive_input):
    entry, directory = archive_input
    issues = []
    rows = load_candidate(entry, directory, None, issues)
    assert len(rows) == 2
    assert rows[0].prompt == "question\ncontinued"
    assert rows[1].row_index == 1
    assert issues[0].row_index == 2
    assert rows[0].source == "hf://datasets/owner/data@" + "a" * 40 + "/rows.csv.zip#member=rows.csv"
    assert candidate_sources(entry) == {rows[0].source}


def test_archive_checksum_checked_before_parsing(archive_input):
    entry, directory = archive_input
    entry["sha256"]["rows.csv.zip"] = "0" * 64
    with pytest.raises(ValueError, match="Checksum mismatch"):
        load_candidate(entry, directory, None, [])


def test_archive_requires_explicit_existing_member(archive_input):
    entry, directory = archive_input
    entry["archive_members"]["rows.csv.zip"] = "other.csv"
    with pytest.raises(ValueError, match="exactly one archive member"):
        load_candidate(entry, directory, None, [])


def test_archive_missing_columns_is_file_error(archive_input):
    entry, directory = archive_input
    (directory / "mapping.json").write_text('{"prompt":"missing","chosen":"chosen","rejected":"rejected"}')
    with pytest.raises(ValueError, match="missing columns"):
        load_candidate(entry, directory, None, [])


def test_standard_candidate_source_coordinates():
    entry = {"repo_id": "owner/data", "revision": "a" * 40, "files": ["train.parquet", "test.parquet"]}
    assert candidate_sources(entry, ["test.parquet"]) == {"hf://datasets/owner/data@" + "a" * 40 + "/test.parquet"}
