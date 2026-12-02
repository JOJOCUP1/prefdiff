from types import SimpleNamespace

import pytest

from scripts.publication import PublicationGate, RateLimited


def test_global_cooldown_dedup_and_uncertain_submission(tmp_path):
    clock = [1000]
    waits = []
    def sleep(seconds):
        waits.append(seconds)
        clock[0] += seconds
    gate = PublicationGate(tmp_path, now=lambda: clock[0], sleep=sleep)
    assert gate.run("first", lambda: 1) == 1
    assert gate.run("second", lambda: 2) == 2
    assert sum(waits) == 120 and max(waits) <= 30
    with pytest.raises(ValueError, match="already submitted"):
        gate.run("first", lambda: 3)
    with pytest.raises(RuntimeError):
        gate.run("uncertain", lambda: (_ for _ in ()).throw(RuntimeError("private detail")))
    assert "private detail" not in gate.path.read_text()
    with pytest.raises(ValueError):
        gate.run("uncertain", lambda: 4)


def test_rate_limit_stops_other_destinations(tmp_path):
    gate = PublicationGate(tmp_path, now=lambda: 1000, sleep=lambda _: None)
    error = RuntimeError("network detail")
    error.response = SimpleNamespace(status_code=429)
    with pytest.raises(RuntimeError):
        gate.run("one", lambda: (_ for _ in ()).throw(error))
    with pytest.raises(RateLimited):
        gate.run("two", lambda: 2)
