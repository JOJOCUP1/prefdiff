import pytest

from scripts.release_tasks import main


@pytest.mark.parametrize("task,token", [("pypi", "PYPI_TOKEN"), ("github-release", "GITHUB_TOKEN"), ("issues", "GITHUB_TOKEN"),
                                      ("registry", "HF_TOKEN"), ("proposals", "HF_TOKEN"), ("space", "HF_TOKEN")])
def test_missing_token_stops_before_credentials_fallback(task, token, monkeypatch):
    monkeypatch.delenv(token, raising=False)
    monkeypatch.setattr("scripts.release_tasks.verify_results", lambda *a: pytest.fail("No publication preflight without the named token"))
    with pytest.raises(SystemExit, match=token + " is not set"):
        main([task])
