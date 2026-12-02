import csv
import json
import os

import huggingface_hub
import pytest

from typer.testing import CliRunner

from prefdiff.cli import app


@pytest.fixture
def inputs(tmp_path):
    paths = {name: tmp_path / (name + ".jsonl") for name in ("old", "new", "downstream")}
    paths.update({name: tmp_path / (name + ".json") for name in ("old_mapping", "new_mapping", "downstream_mapping")})
    paths["old"].write_text('{"prompt":"p","chosen":"a","rejected":"b"}\n')
    paths["new"].write_text('{"prompt":"p","chosen":"b","rejected":"a"}\n')
    messages = lambda answer: [{"role": "user", "content": "p"}, {"role": "assistant", "content": answer}]
    mix = [{"chosen": messages("a"), "rejected": messages("b")}, {"chosen": [], "rejected": []}]
    paths["downstream"].write_text("\n".join(json.dumps(row) for row in mix))
    for name in ("old_mapping", "new_mapping"):
        paths[name].write_text('{"prompt":"prompt","chosen":"chosen","rejected":"rejected"}')
    paths["downstream_mapping"].write_text('{"chosen":"chosen","rejected":"rejected","extraction":"chat_last_turn"}')
    return paths


def arguments(paths):
    return ["compare", str(paths["old"]), str(paths["new"]), "--old-mapping", str(paths["old_mapping"]), "--new-mapping", str(paths["new_mapping"]), "--downstream", str(paths["downstream"]), "--downstream-mapping", str(paths["downstream_mapping"])]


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


def test_cli_writes_all_reports_and_downstream_issues(inputs, tmp_path):
    outputs = {flag: tmp_path / ("report." + flag) for flag in ("json", "csv", "html")}
    args = arguments(inputs)
    for flag, path in outputs.items():
        args += ["--" + flag, str(path)]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    summary = json.loads(result.stdout)
    assert json.loads(outputs["json"].read_text()) == summary
    assert summary["counts"]["reversed"] == 1
    assert summary["downstream"]["counts"]["contains_old_orientation"] == 1
    assert summary["downstream"]["unparseable_rows"] == 1
    with outputs["csv"].open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert rows[0]["downstream_status"] == "contains_old_orientation"
    html = outputs["html"].read_text(encoding="utf-8")
    assert "contains_old_orientation" in html
    assert "Unparseable" in html


@pytest.mark.parametrize("flag", ["--json", "--csv", "--html", "--findings-json"])
@pytest.mark.parametrize("target", ["old", "new", "old_mapping", "new_mapping", "downstream", "downstream_mapping"])
def test_every_output_protects_every_input(inputs, flag, target):
    path = inputs[target]
    original = path.read_bytes()
    result = CliRunner().invoke(app, arguments(inputs) + [flag, str(path)])
    assert result.exit_code == 1
    assert "must not overwrite" in result.output
    assert path.read_bytes() == original


def test_output_paths_must_be_distinct(inputs, tmp_path):
    path = tmp_path / "existing.txt"
    path.write_text("keep")
    result = CliRunner().invoke(app, arguments(inputs) + ["--json", str(path), "--html", str(path)])
    assert result.exit_code == 1
    assert "must be distinct" in result.output
    assert path.read_text() == "keep"


def test_output_cannot_alias_input_via_hard_link(inputs, tmp_path):
    alias = tmp_path / "alias.html"
    try:
        os.link(inputs["old"], alias)
    except OSError:
        pytest.skip("Hard links are unavailable")
    original = inputs["old"].read_bytes()
    result = CliRunner().invoke(app, arguments(inputs) + ["--html", str(alias)])
    assert result.exit_code == 1
    assert "must not overwrite" in result.output
    assert inputs["old"].read_bytes() == original


def test_output_cannot_overwrite_hub_cache_file(inputs, monkeypatch):
    cached = inputs["old"]
    original = cached.read_bytes()
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda **kwargs: str(cached))
    args = ["compare", "owner/data", str(inputs["new"]), "--old-revision", "a" * 40, "--old-file", "old.jsonl", "--old-mapping", str(inputs["old_mapping"]), "--new-mapping", str(inputs["new_mapping"]), "--html", str(cached)]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1
    assert "must not overwrite" in result.output
    assert cached.read_bytes() == original


def test_downstream_requires_mapping(inputs):
    args = arguments(inputs)[:-2]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1
    assert "requires --downstream-mapping" in result.output


def test_downstream_options_require_source(inputs):
    args = arguments(inputs)
    del args[7:9]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1
    assert "require --downstream" in result.output


def test_html_limit_keeps_full_summary(inputs, tmp_path):
    with inputs["old"].open("a") as handle:
        handle.write('{"prompt":"second","chosen":"c","rejected":"d"}\n')
    with inputs["new"].open("a") as handle:
        handle.write('{"prompt":"second","chosen":"d","rejected":"c"}\n')
    output = tmp_path / "sample.html"
    result = CliRunner().invoke(app, arguments(inputs) + ["--html", str(output), "--html-limit", "1"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["counts"]["reversed"] == 2
    assert output.read_text(encoding="utf-8").count('<article class="pair"') == 1


def test_html_limit_requires_report_path(inputs):
    result = CliRunner().invoke(app, arguments(inputs) + ["--html-limit", "50"])
    assert result.exit_code == 1
    assert "requires --html" in result.output


def test_html_limit_cannot_be_negative(inputs, tmp_path):
    result = CliRunner().invoke(app, arguments(inputs) + ["--html", str(tmp_path / "sample.html"), "--html-limit", "-1"])
    assert result.exit_code == 2

