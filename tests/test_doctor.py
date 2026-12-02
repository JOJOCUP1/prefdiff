import hashlib
import json

import pytest
from typer.testing import CliRunner

from prefdiff import doctor, warn_if_superseded
from prefdiff.cli import app
from prefdiff.doctor import write_doctor_reports
from prefdiff.fixes import make_fix
from prefdiff.formats import adapt


@pytest.fixture
def registry_index(tmp_path):
    before = adapt({"question": "q", "answer": "old"}).primary
    after = adapt({"question": "q", "answer": "fixed"}).primary
    entry = make_fix("corrected", before, after, {"source": "old", "file": "data.jsonl", "row_index": 0},
                     {"source": "fixed", "file": "data.jsonl", "row_index": 0})
    data = tmp_path / "fixes.jsonl"
    data.write_text(json.dumps(entry) + "\n")
    source = {"repo_id": "owner/data", "revision": "a" * 40, "files": ["data.jsonl"], "sha256": {"data.jsonl": "b" * 64}}
    index = tmp_path / "index.json"
    index.write_text(json.dumps({"schema_version": 1, "registries": [{"id": "example", "path": data.name,
        "sha256": hashlib.sha256(data.read_bytes()).hexdigest(), "entries": 1, "sources": {"old": source, "fixed": source}}]}))
    return index


@pytest.mark.parametrize("answers,status,old,fixed", [(["old"], "old", 1, 0), (["fixed"], "fixed", 0, 1),
    (["different"], "neither", 0, 0), (["old", "fixed"], "both", 1, 1), (["old", "old"], "ambiguous", 2, 0)])
def test_counts_preserve_versions_and_duplicate_abstention(registry_index, answers, status, old, fixed):
    result = doctor([{"question": "q", "answer": answer} for answer in answers], registry_index=registry_index)
    finding, = result.findings
    assert (finding["status"], finding["old_rows"], finding["fixed_rows"]) == (status, old, fixed)
    assert finding["neither_rows"] == len(answers) - old - fixed
    assert result.summary()["superseded_rows"] == (1 if status in {"old", "both"} else 0)


def test_unknown_format_errors_and_partial_parse_coordinates(registry_index):
    with pytest.raises(ValueError, match="No parseable rows"):
        doctor([{"text": "unknown"}], registry_index=registry_index)
    result = doctor([{"text": "unknown"}, {"question": "q", "answer": "old"}], registry_index=registry_index)
    assert result.unparseable[0]["row_index"] == 0
    assert result.findings[0]["old_coordinates"][0]["row_index"] == 1


def test_registry_and_input_overwrite_protection(registry_index, tmp_path):
    source = tmp_path / "rows.jsonl"
    source.write_text('{"question":"q","answer":"old"}\n')
    result = doctor(source, registry_index=registry_index)
    for path in (source, registry_index, tmp_path / "fixes.jsonl"):
        original = path.read_bytes()
        with pytest.raises(ValueError, match="overwrite"):
            write_doctor_reports(result, json_path=path)
        assert path.read_bytes() == original


def test_doctor_cli_reports_and_warning(registry_index, tmp_path):
    source = tmp_path / "rows.jsonl"
    source.write_text('{"question":"q","answer":"old"}\n')
    run = CliRunner().invoke(app, ["doctor", str(source), "--registry-index", str(registry_index),
        "--json", str(tmp_path / "report.json"), "--csv", str(tmp_path / "report.csv"), "--html", str(tmp_path / "report.html")])
    assert run.exit_code == 0, run.output
    assert json.loads(run.output)["superseded_rows"] == 1
    assert "<script" not in (tmp_path / "report.html").read_text()
    with pytest.warns(UserWarning, match="1 rows"):
        warn_if_superseded(source, registry_index=registry_index)
