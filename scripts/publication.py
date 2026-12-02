"""Shared checks for deliberate public actions."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time


def verify_results(root, paths):
    for path in paths:
        subprocess.run(["git", "ls-files", "--error-unmatch", path], cwd=root, check=True, capture_output=True)
        if subprocess.run(["git", "diff", "HEAD", "--exit-code", "--", path], cwd=root, capture_output=True).returncode:
            raise ValueError("Public numbers must come from committed results")
    subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=root, check=True)


def existing_report(api, repo):
    from eval.community import inspect_community
    result = inspect_community(repo, api)
    if not result["complete"]:
        if result.get("http_status") == 429:
            raise RateLimited("Community review rate-limited")
        raise ValueError("Community review incomplete")
    markers = ("prefdiff", "superseded", "reversal", "re-rated", "rerating", "re-rating", "argilla", "distilabel")
    return [d["url"] for d in result["discussions"] if any(term in d["content"].lower() for term in markers)]


class RateLimited(RuntimeError):
    pass


class PublicationGate:
    def __init__(self, root, *, now=time.time, sleep=time.sleep):
        self.root, self.now, self.sleep = Path(root), now, sleep
        self.path = self.root / "outputs/publication_state.json"

    def run(self, destination, action):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.path.with_suffix(".lock")
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        try:
            state = json.loads(self.path.read_text()) if self.path.exists() else {"places": {}, "last_action": 0}
            if state.get("halted") or (self.root / "outputs/publication_halt.json").exists():
                raise RateLimited("Posting stopped after a rate limit; inspect before restarting")
            if destination in state["places"]:
                raise ValueError("This destination was already submitted or has an uncertain submission")
            while self.now() < state["last_action"] + 120:
                self.sleep(min(30, state["last_action"] + 120 - self.now()))
            state["last_action"] = self.now()
            state["places"][destination] = {"status": "pending"}
            self.path.write_text(json.dumps(state, indent=2) + "\n")
            try:
                result = action()
            except Exception as error:
                state["last_action"] = self.now()
                if isinstance(error, RateLimited) or getattr(getattr(error, "response", None), "status_code", None) == 429:
                    state["halted"] = True
                state["places"][destination] = {"status": "needs_review", "error_type": type(error).__name__}
                self.path.write_text(json.dumps(state, indent=2) + "\n")
                raise
            state["places"][destination] = {"status": "submitted"}
            state["last_action"] = self.now()
            self.path.write_text(json.dumps(state, indent=2) + "\n")
            return result
        finally:
            os.close(descriptor)
            lock.unlink()
