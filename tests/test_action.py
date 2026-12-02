import json
from pathlib import Path
from urllib.error import HTTPError

import pytest

from prefdiff import compare
from prefdiff.loader import Record
from scripts import run_action


def test_action_writes_summary_and_report_without_posting(tmp_path, monkeypatch):
    comparison = compare([Record("q", "a", "b", "old", 0)], [Record("q", "b", "a", "new", 0)])
    received = []

    def checked(*args, **kwargs):
        received.append((args, kwargs))
        return comparison

    monkeypatch.setattr(run_action, "compare", checked)
    variables = {"PREFDIFF_DATASET": "owner/data", "PREFDIFF_OLD_REVISION": "a" * 40,
                 "PREFDIFF_NEW_REVISION": "b" * 40, "PREFDIFF_COMMENT": "false",
                 "PREFDIFF_OLD_MAPPING": '{"prompt":"p","chosen":"c","rejected":"r"}',
                 "PREFDIFF_NEW_MAPPING": '{"prompt":"p","chosen":"c","rejected":"r"}',
                 "RUNNER_TEMP": str(tmp_path), "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.md"),
                 "GITHUB_OUTPUT": str(tmp_path / "outputs")}
    for key, value in variables.items():
        monkeypatch.setenv(key, value)
    run_action.main()
    assert received[0][0] == ("owner/data", "owner/data")
    assert "| reversed | 1 |" in (tmp_path / "summary.md").read_text()
    paths = dict(line.split("=", 1) for line in (tmp_path / "outputs").read_text().splitlines())
    assert json.loads(Path(paths["summary"]).read_text())["counts"]["reversed"] == 1
    assert "Reversed" in Path(paths["html"]).read_text()


def test_comment_permission_failure_preserves_comparison(monkeypatch, capsys):
    def denied(request, **kwargs):
        assert request.full_url == "https://api.github.com/repos/owner/repo/issues/12/comments"
        assert json.loads(request.data) == {"body": "summary"}
        raise HTTPError(request.full_url, 403, "Forbidden", {}, None)

    monkeypatch.setattr(run_action, "urlopen", denied)
    assert not run_action.post_comment("summary", {"pull_request": {"number": 12}}, "owner/repo", "test-token")
    assert "test-token" not in capsys.readouterr().out


def test_non_pr_does_not_send():
    assert not run_action.post_comment("summary", {}, "owner/repo", "test-token")


def test_invalid_action_mapping_rejected():
    with pytest.raises(ValueError):
        run_action.action_mapping('[]')
