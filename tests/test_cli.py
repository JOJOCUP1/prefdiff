import json

from typer.testing import CliRunner

from prefdiff.cli import app


def test_cli_ignores_changed_ids_and_writes_coordinates(tmp_path):
    old = tmp_path / "old.jsonl"
    new = tmp_path / "new.jsonl"
    mapping = tmp_path / "mapping.json"
    output = tmp_path / "findings.json"
    mapping.write_text(json.dumps({"prompt": "prompt", "chosen": "chosen", "rejected": "rejected"}))
    old.write_text(json.dumps({"id": "first", "prompt": "p", "chosen": "a", "rejected": "b"}))
    new.write_text(json.dumps({"id": "changed", "prompt": "p", "chosen": "b", "rejected": "a"}))
    result = CliRunner().invoke(app, ["compare", str(old), str(new), "--old-mapping", str(mapping), "--new-mapping", str(mapping), "--findings-json", str(output)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["counts"]["reversed"] == 1
    finding, = json.loads(output.read_text())["findings"]
    assert finding["old"][0]["record"]["source"] == str(old.resolve())
    assert finding["new"][0]["record"]["row_index"] == 0


def test_cli_invalid_input_has_nonzero_exit(tmp_path):
    mapping = tmp_path / "mapping.json"
    mapping.write_text('{"prompt":"p","chosen":"c","rejected":"r"}')
    result = CliRunner().invoke(app, ["compare", "missing.jsonl", "also-missing.jsonl", "--old-mapping", str(mapping), "--new-mapping", str(mapping)])
    assert result.exit_code == 1
    assert "Dataset file not found" in result.output


def test_cli_refuses_to_overwrite_input(tmp_path):
    source = tmp_path / "rows.jsonl"
    mapping = tmp_path / "mapping.json"
    source.write_text('{"p":"q","c":"a","r":"b"}')
    mapping.write_text('{"prompt":"p","chosen":"c","rejected":"r"}')
    original = source.read_bytes()
    result = CliRunner().invoke(app, ["compare", str(source), str(source), "--old-mapping", str(mapping), "--new-mapping", str(mapping), "--findings-json", str(source)])
    assert result.exit_code == 1
    assert "must not overwrite" in result.output
    assert source.read_bytes() == original

