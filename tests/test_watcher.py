from copy import deepcopy
from types import SimpleNamespace

import pytest

from bot import watcher


def result(fix="a", status="old", count=1):
    return SimpleNamespace(findings=[{"fix_id": fix, "status": status, "old_rows": count, "fixed_rows": 0}],
                           unparseable=[], summary=lambda: {"rows": 5, "superseded_rows": count,
                           "fixed_rows": 0, "unparseable_rows": 0})


def saved(fix="a", revision="a" * 40, context="c" * 64):
    return watcher.snapshot(result(fix), revision, context)


def entry(repo="owner/data"):
    return {"repo_id": repo, "revision": "a" * 40, "files": ["rows.jsonl"], "sha256": {"rows.jsonl": "b" * 64}}


def report():
    before, after = saved(), saved("b", "b" * 40)
    return {"checked": 1, "watched": 1, "changes": [{"repo_id": "owner/data", "before": before, "after": after}],
            "state": {"owner/data": after}, "errors": [], "rate_limited": False}


def test_fingerprint_detects_different_fix_with_equal_counts_but_ignores_revision_and_order():
    first = result()
    first.findings += result("b", "fixed", 0).findings
    second = deepcopy(first)
    second.findings.reverse()
    assert watcher.snapshot(first, "a" * 40, "c" * 64)["digest"] == watcher.snapshot(second, "b" * 40, "c" * 64)["digest"]
    assert saved()["digest"] != saved("b")["digest"]
    second.unparseable.append({"reason": "unsupported format"})
    assert watcher.snapshot(first, "a" * 40, "c" * 64)["digest"] != watcher.snapshot(second, "a" * 40, "c" * 64)["digest"]


def collect(entries, previous, scan):
    return watcher.collect(entries, previous, api=object(), cache_dir=None, registry_index=None,
                           scanner_digest="scanner", scan_fn=scan)


def test_first_run_reuses_identical_pinned_bytes_without_an_issue():
    calls = []
    def scan(api, item, revision, context, *args, **kwargs):
        calls.append(revision)
        return saved(revision="b" * 40, context=context), {"sha256": item["sha256"]}
    output = collect([entry()], {}, scan)
    assert calls == [None] and output["changes"] == []


def test_first_changed_result_compares_pinned_baseline_then_becomes_idempotent():
    calls = []
    def scan(api, item, revision, context, *args, **kwargs):
        calls.append((revision, kwargs.get("baseline", False)))
        value = saved("a" if revision else "b", revision=revision or "b" * 40, context=context)
        return value, {"sha256": {"rows.jsonl": "d" * 64}}
    first = collect([entry()], {}, scan)
    assert len(first["changes"]) == 1 and calls == [(None, False), ("a" * 40, True)]
    calls.clear()
    second = collect([entry()], first["state"], scan)
    assert second["changes"] == [] and calls == [(None, False)]


def test_scan_failure_keeps_prior_result_and_rate_limit_stops_following_requests():
    old = {"owner/data": saved()}
    calls = []
    def scan(api, item, *args, **kwargs):
        calls.append(item["repo_id"])
        error = RuntimeError("Private request details must not be logged")
        error.response = SimpleNamespace(status_code=429)
        raise error
    output = collect([entry(), entry("owner/next")], old, scan)
    assert output["state"] == old and output["rate_limited"]
    assert output["changes"] == [] and calls == ["owner/data"]
    assert output["errors"] == [{"repo_id": "owner/data", "error": "RuntimeError", "http_status": 429}]


def test_failed_baseline_does_not_replace_previous_state():
    old = {"owner/data": saved()}
    def scan(api, item, revision, context, *args, **kwargs):
        if revision:
            raise ValueError("Pinned baseline checksum mismatch")
        return saved("b", context=context), {"sha256": {"rows.jsonl": "d" * 64}}
    output = collect([entry()], old, scan)
    assert output["state"] == old and not output["changes"] and output["errors"]


def test_issue_state_round_trip_and_corruption():
    body = watcher.render(report(), "https://github.com/owner/repo/actions/runs/1")
    assert watcher.parse_state(body) == report()["state"]
    for bad in (body + watcher.START, body.replace(watcher.END, ""), body.replace('"rows":5', '"rows":-1')):
        with pytest.raises(ValueError):
            watcher.parse_state(bad)


class Issues:
    def __init__(self, issue=None):
        self.issue, self.calls = issue, []
    def request(self, *args):
        return self.issue
    def find(self):
        return self.issue
    def save(self, body, issue):
        self.calls.append((body, issue))
        return {"html_url": "https://github.com/owner/repo/issues/1"}


def test_only_changes_create_issue_and_later_changes_update_same_issue():
    client = Issues()
    first = report()
    assert watcher.publish(client, None, first, None).endswith("/1")
    body = client.calls[0][0]
    issue = {"number": 1, "body": "User note\n" + body + "\nKeep this too", "state": "closed"}
    client = Issues(issue)
    assert watcher.publish(client, issue, first, None).endswith("/1")
    assert client.calls[0][1] is issue
    assert client.calls[0][0].startswith("User note\n") and client.calls[0][0].endswith("\nKeep this too")
    for output in ({**first, "changes": []}, {**first, "rate_limited": True}):
        watcher.publish(client, issue, output, None)
    assert len(client.calls) == 1


def test_concurrent_issue_creation_or_edit_is_not_overwritten():
    issue = {"number": 1, "body": watcher.render(report(), None)}
    client = Issues({**issue, "body": "changed"})
    with pytest.raises(ValueError, match="changed during"):
        watcher.publish(client, issue, report(), None)
    with pytest.raises(ValueError, match="appeared during"):
        watcher.publish(client, None, report(), None)
    assert client.calls == []


def test_issue_discovery_paginates_and_ignores_pull_requests_and_unrelated_authors(monkeypatch):
    client = watcher.GitHubIssues("owner/repo")
    bot = {"number": 5, "body": watcher.START, "user": {"login": "github-actions[bot]"}}
    pages = [[{"body": "other"}] * 98 + [{**bot, "pull_request": {}}, {**bot, "user": {"login": "other"}}], [bot]]
    monkeypatch.setattr(client, "request", lambda *a: pages.pop(0))
    assert client.find() == bot and pages == []
    monkeypatch.setattr(client, "request", lambda *a: [bot, bot])
    with pytest.raises(ValueError, match="Multiple"):
        client.find()


def test_scan_rejects_missing_or_oversized_inputs_before_download(monkeypatch):
    monkeypatch.setattr(watcher, "resolve_inputs", lambda *a, **k: pytest.fail("No download"))
    for siblings in ([], [SimpleNamespace(rfilename="rows.jsonl", size=watcher.MAX_BYTES + 1)]):
        api = SimpleNamespace(dataset_info=lambda *a, **k: SimpleNamespace(sha="a" * 40, siblings=siblings))
        with pytest.raises(ValueError):
            watcher.scan(api, entry(), None, "context", None, None)


def test_main_keeps_hugging_face_anonymous_and_dry_run_does_not_write(tmp_path, monkeypatch):
    import json
    monkeypatch.setenv("HF_TOKEN", "must-not-be-used")
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr(watcher, "GitHubIssues", lambda *a: Issues())
    monkeypatch.setattr(watcher, "load_watchlist", lambda *a: [entry()])
    calls = []
    monkeypatch.setattr(watcher, "HfApi", lambda **kwargs: calls.append(kwargs))
    monkeypatch.setattr(watcher, "collect", lambda *a, **k: {**report(), "results": {}, "checked_at": "now"})
    assert watcher.main(["--output", str(tmp_path)]) == 0
    assert calls == [{"endpoint": "https://huggingface.co", "token": False}]
    assert json.loads((tmp_path / "report.json").read_text())["issue_url"] is None
