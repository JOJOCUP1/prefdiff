import csv
from dataclasses import asdict, replace
from html import escape
from html.parser import HTMLParser
import json
import os

import huggingface_hub
import pytest
from typer.testing import CliRunner

from prefdiff import check_registry, compare
from prefdiff.cli import app
from prefdiff.loader import Record, UnparseableRow
from prefdiff.registry import SourceRevision, registry_from_comparison
from prefdiff.report import render_registry_html, write_registry_reports


@pytest.fixture
def registry_check():
    old = [Record(f"prompt {i}", "answer a", "answer b", "source.jsonl", i) for i in range(4)]
    new = [replace(row, chosen=row.rejected, rejected=row.chosen) for row in old]
    registry = registry_from_comparison(compare(old, new),
        old_source=SourceRevision("owner/old", "a" * 40), new_source=SourceRevision("owner/new", "b" * 40))
    observed = [old[0], new[1], old[3], new[3]]
    issue = UnparseableRow("mix.jsonl", 9, "bad row")
    return registry, check_registry(observed, registry=registry, unparseable=[issue]), observed


def test_registry_reports_keep_all_statuses_and_coordinates(tmp_path, registry_check):
    registry, result, _ = registry_check
    paths = {name: tmp_path / f"report.{name}" for name in ("json", "csv", "html")}
    summary = write_registry_reports(result, iter(registry), json_path=str(paths["json"]),
                                      csv_path=paths["csv"], html_path=paths["html"])
    assert summary["counts"] == dict.fromkeys(("contains_old_orientation", "contains_new_orientation", "not_present", "ambiguous"), 1)
    assert summary["registry_entries"] == 4
    assert summary["parsed_rows"] == 4
    assert summary["unparseable_rows"] == 1
    assert summary["unparseable"][0]["row_index"] == 9
    assert json.loads(paths["json"].read_text()) == summary
    with paths["csv"].open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 4
    assert {row["key"] for row in rows} == {entry.key for entry in registry}
    by_class = {row["class"]: row for row in rows}
    assert json.loads(by_class["not_present"]["coordinates"]) == []
    assert len(json.loads(by_class["ambiguous"]["coordinates"])) == 2
    assert by_class["ambiguous"]["reasons"] == "duplicate_identity_downstream"
    assert json.loads(rows[0]["old_source"])["revision"] == "a" * 40
    html = paths["html"].read_text(encoding="utf-8")
    assert html.count('class="pair"') == 2
    assert "Expected old chosen hash" in html and "Observed chosen answer" in html
    assert "registry contains hashes, not source text" in html
    assert "Old revision</h3>" not in html
    assert "bad row" in html and "row 9" in html
    assert "No absent keys" not in html
    assert "Show 1 keys not present" in html
    assert "Ambiguous pair" in html.split('<section id="ambiguous">')[1]


def test_registry_sample_limit_keeps_exceptions_counts_and_csv(tmp_path, registry_check):
    registry, result, _ = registry_check
    summary = write_registry_reports(result, registry, csv_path=tmp_path / "rows.csv",
                                     html_path=tmp_path / "sample.html", match_limit=0)
    html = (tmp_path / "sample.html").read_text(encoding="utf-8")
    assert html.count('class="pair"') == 0
    assert "first 0 of 2 matched pairs in pair-key order" in html
    assert "No unambiguous matched pairs" not in html
    assert 'class="exception"' in html and "bad row" in html
    assert sum(summary["counts"].values()) == 4
    with (tmp_path / "rows.csv").open(encoding="utf-8", newline="") as handle:
        assert len(list(csv.DictReader(handle))) == 4


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.attributes = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes.extend(attrs)


def test_registry_html_escapes_text_coordinates_and_issues():
    prompt = '<script>alert("prompt")</script>& café'
    old = Record(prompt, '<svg onload="bad()">' * 100, 'other', '<img src="https://bad.test">', 0)
    new = replace(old, chosen=old.rejected, rejected=old.chosen)
    registry = registry_from_comparison(compare([old], [new]),
        old_source=SourceRevision("owner/old", "a" * 40), new_source=SourceRevision("owner/new", "b" * 40))
    issue = UnparseableRow('<iframe src="https://bad.test">', 7, '<script>issue</script>')
    result = check_registry([old], registry=registry, unparseable=[issue])
    html = render_registry_html(result, registry)
    assert html.count(escape(prompt)) == 1
    assert escape(old.chosen) in html and escape(old.source) in html
    assert escape(issue.source) in html and escape(issue.reason) in html
    parsed = Elements()
    parsed.feed(html)
    assert not {"script", "img", "iframe", "svg", "link"} & set(parsed.tags)
    assert "style" in parsed.tags and "details" in parsed.tags
    assert all(value.startswith("#") for name, value in parsed.attributes if name in {"href", "src"})
    assert all(not name.startswith("on") for name, _ in parsed.attributes)
    assert "default-src 'none'" in html


def test_empty_registry_report():
    html = render_registry_html(check_registry([], registry=[]), [])
    for text in ("Empty registry.", "No unambiguous matched pairs.", "No absent keys.", "No ambiguous pairs.", "No unparseable rows."):
        assert text in html


def test_registry_report_rejects_mismatched_definition_before_writing(tmp_path, registry_check):
    registry, result, _ = registry_check
    path = tmp_path / "report.json"
    with pytest.raises(ValueError, match="must match"):
        write_registry_reports(result, registry[:-1], json_path=path)
    assert not path.exists()


@pytest.mark.parametrize("limit", [-1, 0.5])
def test_registry_report_rejects_invalid_limit_before_writing(tmp_path, registry_check, limit):
    registry, result, _ = registry_check
    path = tmp_path / "report.json"
    with pytest.raises(ValueError, match="nonnegative integer"):
        write_registry_reports(result, registry, json_path=path, match_limit=limit)
    assert not path.exists()


@pytest.fixture
def cli_inputs(tmp_path, registry_check):
    registry, _, rows = registry_check
    paths = {name: tmp_path / f"{name}.jsonl" for name in ("dataset", "registry")}
    paths["mapping"] = tmp_path / "mapping.json"
    paths["dataset"].write_text("\n".join(json.dumps(asdict(row)) for row in rows) + '\n{"bad":true}', encoding="utf-8")
    paths["registry"].write_text("\n".join(json.dumps(asdict(entry)) for entry in registry), encoding="utf-8")
    paths["mapping"].write_text('{"prompt":"prompt","chosen":"chosen","rejected":"rejected"}')
    return paths


def arguments(paths):
    return ["check-registry", str(paths["dataset"]), "--registry", str(paths["registry"]), "--mapping", str(paths["mapping"])]


def test_registry_cli_writes_all_reports(cli_inputs, tmp_path):
    paths = {name: tmp_path / f"report.{name}" for name in ("json", "csv", "html")}
    args = arguments(cli_inputs)
    for flag, path in paths.items():
        args += ["--" + flag, str(path)]
    result = CliRunner().invoke(app, args + ["--html-limit", "1"])
    assert result.exit_code == 0, result.output
    summary = json.loads(result.stdout)
    assert sum(summary["counts"].values()) == 4
    assert summary["unparseable_rows"] == 1
    assert json.loads(paths["json"].read_text()) == summary
    assert paths["html"].read_text(encoding="utf-8").count('class="pair"') == 1


@pytest.mark.parametrize("flag", ["--json", "--csv", "--html"])
@pytest.mark.parametrize("target", ["dataset", "mapping", "registry"])
def test_registry_cli_protects_all_inputs(cli_inputs, flag, target):
    path = cli_inputs[target]
    original = path.read_bytes()
    result = CliRunner().invoke(app, arguments(cli_inputs) + [flag, str(path)])
    assert result.exit_code == 1
    assert "must not overwrite" in result.output
    assert path.read_bytes() == original


@pytest.mark.parametrize("link", ["hard", "symbolic"])
def test_registry_cli_protects_registry_alias(cli_inputs, tmp_path, link):
    alias = tmp_path / "alias.html"
    try:
        if link == "hard":
            os.link(cli_inputs["registry"], alias)
        else:
            alias.symlink_to(cli_inputs["registry"])
    except OSError:
        pytest.skip(f"{link} links unavailable")
    original = cli_inputs["registry"].read_bytes()
    result = CliRunner().invoke(app, arguments(cli_inputs) + ["--html", str(alias)])
    assert result.exit_code == 1
    assert "must not overwrite" in result.output
    assert cli_inputs["registry"].read_bytes() == original


def test_registry_cli_protects_cache_file(cli_inputs, monkeypatch):
    cached = cli_inputs["dataset"]
    original = cached.read_bytes()
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda **kwargs: str(cached))
    args = arguments(cli_inputs)
    args[1] = "owner/mix"
    result = CliRunner().invoke(app, args + ["--revision", "c" * 40, "--file", "rows.jsonl", "--html", str(cached)])
    assert result.exit_code == 1
    assert "must not overwrite" in result.output
    assert cached.read_bytes() == original


def test_registry_cli_output_paths_must_differ(cli_inputs, tmp_path):
    output = tmp_path / "same.txt"
    result = CliRunner().invoke(app, arguments(cli_inputs) + ["--json", str(output), "--html", str(output)])
    assert result.exit_code == 1 and "must be distinct" in result.output
    assert not output.exists()


def test_registry_cli_requires_html_for_limit(cli_inputs):
    result = CliRunner().invoke(app, arguments(cli_inputs) + ["--html-limit", "1"])
    assert result.exit_code == 1 and "requires --html" in result.output


def test_registry_cli_uses_public_api(cli_inputs, monkeypatch):
    from prefdiff import cli

    calls = []

    def observed(*args, **kwargs):
        calls.append(args)
        return check_registry(*args, **kwargs)

    monkeypatch.setattr(cli, "check_registry", observed)
    result = CliRunner().invoke(app, arguments(cli_inputs))
    assert result.exit_code == 0, result.output
    assert calls == [(str(cli_inputs["dataset"]),)]
