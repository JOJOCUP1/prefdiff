import pytest
import hashlib
import json

from scripts.release_tasks import main


@pytest.mark.parametrize("task,token", [("pypi", "PYPI_TOKEN"), ("github-release", "GITHUB_TOKEN"), ("issues", "GITHUB_TOKEN"),
                                      ("registry", "HF_TOKEN"), ("proposals", "HF_TOKEN"), ("space", "HF_TOKEN")])
def test_missing_token_stops_before_credentials_fallback(task, token, monkeypatch):
    monkeypatch.delenv(token, raising=False)
    monkeypatch.setattr("scripts.release_tasks.verify_results", lambda *a: pytest.fail("No publication preflight without the named token"))
    with pytest.raises(SystemExit, match=token + " is not set"):
        main([task])


def test_changed_release_artifact_is_not_uploaded(tmp_path, monkeypatch):
    from scripts.release_tasks import checked_artifacts
    monkeypatch.setattr("scripts.release_tasks.ROOT", tmp_path)
    folder = tmp_path / "outputs/releases/0.3.0"
    folder.mkdir(parents=True)
    wheel = folder / "prefdiff-0.3.0-py3-none-any.whl"
    wheel.write_bytes(b"checked wheel")
    (tmp_path / "eval").mkdir()
    (tmp_path / "eval/package_checks.json").write_text(json.dumps({"versions": {"0.3.0": {
        "artifacts": {wheel.name: {"sha256": hashlib.sha256(wheel.read_bytes()).hexdigest()}}
    }}}))
    assert checked_artifacts("0.3.0") == [wheel]
    wheel.write_bytes(b"changed wheel")
    with pytest.raises(ValueError, match="changed after package checks"):
        checked_artifacts("0.3.0")
