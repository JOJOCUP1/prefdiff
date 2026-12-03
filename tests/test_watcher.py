from bot.watcher import eligible, new_matches


def test_watch_updates_only_and_one_message_per_dataset():
    entry = {"repo_id": "a/b", "revision": "old"}
    assert not eligible(entry, {}, "old")
    assert eligible(entry, {}, "new")
    for state in ({"notified": {"a/b": "url"}}, {"opt_out": ["a/b"]}, {"pending": {"repo_id": "other"}}, {"halted": True}):
        assert not eligible(entry, state, "new")


def test_only_new_unambiguous_versions_trigger():
    findings = [{"fix_id": "a", "status": "old"}, {"fix_id": "b", "status": "old"},
                {"fix_id": "c", "status": "ambiguous"}, {"fix_id": "d", "status": "fixed"},
                {"fix_id": "e", "status": "old", "change_type": "removed"}]
    assert new_matches(["a"], findings) == {"b"}


def test_uncertain_message_stays_claimed_across_restart(tmp_path, monkeypatch):
    from copy import deepcopy
    import json
    from types import SimpleNamespace
    import pytest
    from bot import watcher

    (tmp_path / "eval").mkdir()
    (tmp_path / "registry").mkdir()
    (tmp_path / "eval/hub_audit.json").write_text(json.dumps({"datasets": [{"repo_id": "a/b", "status": "audited"}]}))
    (tmp_path / "registry/index.json").write_text("{}")
    source = tmp_path / "source.jsonl"
    source.write_text("{}")
    events = []
    class Store:
        repo = "owner/state"
        saved = {}
        def read(self):
            return deepcopy(self.saved), "parent"
        def commit(self, state, parent, extra=None):
            assert events == ["tests"]
            assert extra and state["pending"]["repo_id"] == "a/b"
            state["last_action"] = 1000
            events.append("commit")
            self.saved = deepcopy(state)
            return "committed"
    class Api:
        def dataset_info(self, *a, **k):
            return SimpleNamespace(sha="new", siblings=[SimpleNamespace(rfilename="rows.jsonl", size=2)])
        def get_repo_discussions(self, *a, **k):
            return []
        def create_discussion(self, *a, **k):
            assert events == ["tests", "commit"]
            events.append("post")
            raise RuntimeError("Connection lost after request")
    monkeypatch.setattr(watcher, "ROOT", tmp_path)
    monkeypatch.setattr(watcher, "doctor", lambda *a, **k: SimpleNamespace(findings=[{"fix_id": "fix", "status": "old"}], summary=lambda: {"superseded_rows": 1}))
    monkeypatch.setattr(watcher, "existing_report", lambda *a: [])
    monkeypatch.setattr(watcher, "hf_hub_download", lambda *a, **k: str(source))
    monkeypatch.setattr(watcher.subprocess, "run", lambda *a, **k: events.append("tests"))
    monkeypatch.setattr(watcher, "wait_after", lambda *a: None)
    store = Store()
    watchlist = [{"repo_id": "a/b", "revision": "old", "files": ["rows.jsonl"], "old_fix_ids": []}]
    with pytest.raises(RuntimeError):
        watcher.poll(Api(), store, watchlist, cache_dir=tmp_path, post=True)
    assert watcher.poll(Api(), store, watchlist, cache_dir=tmp_path, post=True).startswith("Stopped")
    assert events.count("post") == 1


def test_dry_run_reports_candidates_without_remote_writes(tmp_path, monkeypatch, capsys):
    import json
    from types import SimpleNamespace
    from bot import watcher

    (tmp_path / "eval").mkdir()
    (tmp_path / "registry").mkdir()
    (tmp_path / "eval/hub_audit.json").write_text(json.dumps({"datasets": [{"repo_id": "a/b", "status": "audited"}]}))
    (tmp_path / "registry/index.json").write_text("{}")
    source = tmp_path / "rows.jsonl"
    source.write_text("{}")
    api = SimpleNamespace(dataset_info=lambda *a, **k: SimpleNamespace(sha="new", siblings=[SimpleNamespace(rfilename="rows.jsonl", size=2)]),
                          get_repo_discussions=lambda *a, **k: [])
    monkeypatch.setattr(watcher, "ROOT", tmp_path)
    monkeypatch.setattr(watcher, "doctor", lambda *a, **k: SimpleNamespace(findings=[{"fix_id": "fix", "status": "old"}], summary=lambda: {"superseded_rows": 1}))
    monkeypatch.setattr(watcher, "existing_report", lambda *a: [])
    monkeypatch.setattr(watcher, "hf_hub_download", lambda *a, **k: str(source))
    watchlist = [{"repo_id": "a/b", "revision": "old", "files": ["rows.jsonl"], "old_fix_ids": []}]
    watcher.poll(api, watcher.DryRunState(), watchlist, cache_dir=tmp_path, post=False)
    assert json.loads(capsys.readouterr().out)["status"] == "dry_run"


def test_dry_run_starts_without_credentials_or_state_repo(tmp_path, monkeypatch):
    import json
    from bot import watcher

    (tmp_path / "bot").mkdir()
    (tmp_path / "bot/watchlist.json").write_text(json.dumps({"datasets": []}))
    monkeypatch.setattr(watcher, "ROOT", tmp_path)
    monkeypatch.setenv("PREFDIFF_POST", "0")
    monkeypatch.setenv("HF_TOKEN", "must-not-be-used")
    monkeypatch.delenv("PREFDIFF_STATE_REPO", raising=False)
    calls = []
    monkeypatch.setattr(watcher, "HfApi", lambda **kwargs: calls.append(kwargs))
    def poll(api, store, watchlist, **kwargs):
        assert isinstance(store, watcher.DryRunState())
        assert kwargs["post"] is False
        return "Stopped: test completed"
    monkeypatch.setattr(watcher, "poll", poll)
    watcher.main()
    assert calls == [{"endpoint": "https://huggingface.co", "token": False}]
