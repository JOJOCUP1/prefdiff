import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.post_outreach import post_outreach as checked_outreach, validate_posts


def post_outreach(root, **kwargs):
    gate = SimpleNamespace(run=lambda destination, action: action())
    return checked_outreach(root, gate_factory=lambda root: gate, review=lambda api, repo: [],
                            verify=lambda root, paths: None, **kwargs)


ROOT = Path(__file__).resolve().parents[1]


def test_saved_drafts_match_audited_pins_and_every_split_count():
    root = ROOT if (ROOT / "eval/audit.json").exists() else ROOT / "tests/fixtures/outreach"
    audit = json.loads((root / "eval/audit.json").read_text(encoding="utf-8"))
    measured = {item["repo_id"]: item for item in audit["datasets"]
                if item["summary"]["counts"]["contains_old_orientation"] > 0}
    posts = validate_posts(root)
    assert {post["repo_id"] for post in posts} == measured.keys()
    for post in posts:
        body = post["body"]
        assert len(body.split()) < 250
        assert "Argilla's LLM-based re-rating" in body
        assert "not claims of objective error" in body
        assert "https://github.com/JOJOCUP1/prefdiff" in body
        assert body.count("python -m eval.audit_registry --dataset ") == 1
        for split, result in measured[post["repo_id"]]["by_split"].items():
            counts = result["counts"]
            expected = (f"| {split} | {result['parsed_rows']:,} | {counts['contains_old_orientation']:,} | "
                        f"{counts['contains_new_orientation']:,} | {counts['not_present']:,} | {counts['ambiguous']:,} |")
            assert expected in body
    by_repo = {post["repo_id"]: post["body"] for post in posts}
    assert "11,859" in by_repo["Sharathhebbar24/orca_dpo_pairs"]
    assert "not a full-dataset claim" in by_repo["Sharathhebbar24/orca_dpo_pairs"]
    assert "34 ambiguous keys span 76 duplicate rows" in by_repo["bunkalab/topic_based_chatml_dpo_pairs"]
    tiers = json.loads((root / "eval/hub_tiers.json").read_text())
    bagel = next(item for item in tiers["datasets"] if item["repo_id"] == "jan-hq/bagel_dpo_binarized")
    body = by_repo[bagel["repo_id"]]
    assert f"**{bagel['qualifying_old_rows']:,} distinct old-version rows**" in body
    assert f"{bagel['old_by_change_type']['reversed']:,} reversals" in body
    assert f"{bagel['old_by_change_type']['chosen_changed']:,} chosen-answer changes" in body


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    (tmp_path / "outreach").mkdir()
    posts = [{"repo_id": "owner/first", "revision": "a" * 40, "draft": "first.md", "title": "First", "body": "First body"},
             {"repo_id": "owner/second", "revision": "b" * 40, "draft": "second.md", "title": "Second", "body": "Second body"}]
    monkeypatch.setattr("scripts.post_outreach.validate_posts", lambda root: posts)
    return tmp_path


def test_missing_token_skips_without_instantiating_authenticated_client(prepared, monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)

    def forbidden(**kwargs):
        pytest.fail("Missing token must not fall back to saved credentials")

    state = post_outreach(prepared, api_factory=forbidden)
    assert all(item["status"] == "skipped" and item["discussion_url"] is None for item in state["datasets"].values())
    assert "HF_TOKEN is not set" in (prepared / "outreach/STATUS.md").read_text()


def test_successes_persist_immediately_and_repeated_runs_do_not_post_again(prepared, monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "test-token")
    calls = []

    class Client:
        def create_discussion(self, **kwargs):
            state = json.loads((prepared / "outreach/status.json").read_text())
            if calls:
                assert state["datasets"]["owner/first"]["status"] == "posted"
            assert state["datasets"][kwargs["repo_id"]]["status"] == "posting"
            calls.append(kwargs)
            return SimpleNamespace(num=len(calls))

    def client(**kwargs):
        assert kwargs["token"] == "test-token"
        assert kwargs["endpoint"] == "https://huggingface.co"
        return Client()

    first = post_outreach(prepared, api_factory=client)
    second = post_outreach(prepared, api_factory=client)
    assert len(calls) == 2
    assert first == second
    assert all(call["repo_type"] == "dataset" for call in calls)
    assert second["datasets"]["owner/first"]["discussion_url"] == "https://huggingface.co/datasets/owner/first/discussions/1"
    assert "test-token" not in (prepared / "outreach/status.json").read_text()
    assert "test-token" not in (prepared / "outreach/STATUS.md").read_text()


def test_uncertain_submission_is_not_retried_and_exception_details_are_not_saved(prepared, monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "test-token")
    calls = []

    class Client:
        def create_discussion(self, **kwargs):
            calls.append(kwargs)
            raise RuntimeError("network response containing test-token must never be logged")

    state = post_outreach(prepared, api_factory=lambda **kwargs: Client())
    assert all(item["status"] == "needs_review" for item in state["datasets"].values())
    post_outreach(prepared, api_factory=lambda **kwargs: Client())
    assert len(calls) == 2
    assert "test-token" not in (prepared / "outreach/status.json").read_text()
    assert "test-token" not in (prepared / "outreach/STATUS.md").read_text()
