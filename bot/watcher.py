"""Watch audited datasets; persist a single notification claim before posting."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from huggingface_hub import CommitOperationAdd, HfApi, hf_hub_download

from prefdiff.doctor import doctor
from scripts.publication import existing_report

ROOT = Path(__file__).resolve().parents[1]


def new_matches(baseline, findings):
    current = {f["fix_id"] for f in findings if f["status"] in {"old", "both"} and f.get("change_type") != "removed"}
    return current - set(baseline)


def eligible(entry, state, revision):
    return (entry["repo_id"] not in state.get("notified", {}) and entry["repo_id"] not in state.get("opt_out", [])
            and revision != state.get("seen", {}).get(entry["repo_id"], entry["revision"])
            and not state.get("pending") and not state.get("halted"))


def wait_after(timestamp):
    while time.time() < timestamp + 120:
        time.sleep(min(30, timestamp + 120 - time.time()))


class HubState:
    def __init__(self, api, repo):
        self.api, self.repo = api, repo

    def read(self):
        revision = self.api.dataset_info(self.repo).sha
        path = hf_hub_download(self.repo, "state.json", repo_type="dataset", revision=revision, token=self.api.token)
        return json.loads(Path(path).read_text()), revision

    def commit(self, state, parent, extra=None):
        wait_after(state.get("last_action", 0))
        state["last_action"] = time.time()
        files = {"state.json": state, **(extra or {})}
        operations = [CommitOperationAdd(path_in_repo=name, path_or_fileobj=(json.dumps(data, indent=2) + "\n").encode()) for name, data in files.items()]
        result = self.api.create_commit(self.repo, repo_type="dataset", parent_commit=parent,
                                       operations=operations, commit_message="Record dataset update check")
        return result.oid


class DryRunState:
    def read(self):
        return {"notified": {}, "seen": {}, "opt_out": []}, None


def poll(api, store, watchlist, *, cache_dir, post=False):
    state, parent = store.read()
    if state.get("pending") or state.get("halted"):
        return "Stopped: review persistent pending or halted state"
    audited = {r["repo_id"] for r in json.loads((ROOT / "eval/hub_audit.json").read_text())["datasets"] if r["status"] == "audited"}
    if any(entry["repo_id"] not in audited for entry in watchlist):
        raise ValueError("Watchlist may contain only successfully audited repositories")
    for entry in watchlist:
        repo = entry["repo_id"]
        info = api.dataset_info(repo, files_metadata=True)
        if not eligible(entry, state, info.sha):
            continue
        selected = {s.rfilename: s.size for s in info.siblings if s.rfilename in entry["files"]}
        if set(selected) != set(entry["files"]) or any(n is None for n in selected.values()) or sum(selected.values()) > 256 * 1024**2:
            continue
        result = doctor(repo, revision=info.sha, files=entry["files"], cache_dir=cache_dir)
        fresh = new_matches(entry["old_fix_ids"], result.findings)
        if not fresh:
            continue
        # Fail closed on any earlier related thread or an opt-out request.
        if existing_report(api, repo):
            continue
        for discussion in api.get_repo_discussions(repo, repo_type="dataset"):
            details = api.get_discussion_details(repo, discussion.num, repo_type="dataset")
            if any("prefdiff opt out" in getattr(event, "content", "").lower() for event in details.events):
                fresh = set()
                break
        if not fresh:
            continue
        payload = {"repo_id": repo, "revision": info.sha, "files": entry["files"], "sha256": {},
                   "summary": result.summary(), "new_superseded_fixes": len(fresh),
                   "findings": [r for r in result.findings if r["fix_id"] in fresh],
                   "registry_sha256": hashlib.sha256((ROOT / "registry/index.json").read_bytes()).hexdigest()}
        for name in entry["files"]:
            local = hf_hub_download(repo, name, repo_type="dataset", revision=info.sha, cache_dir=cache_dir, token=False)
            with open(local, "rb") as handle:
                payload["sha256"][name] = hashlib.file_digest(handle, "sha256").hexdigest()
        if not post:
            print(json.dumps({"repo_id": repo, "revision": info.sha, "new_superseded_fixes": len(fresh), "status": "dry_run"}), flush=True)
            continue
        subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, check=True)
        # A persisted global pending claim prevents restart/concurrent duplicates.
        state["pending"] = {"repo_id": repo, "revision": info.sha}
        result_name = f"results/{repo.replace('/', '--')}-{info.sha}.json"
        parent = store.commit(state, parent, {result_name: payload})
        wait_after(time.time())
        evidence = f"https://huggingface.co/datasets/{store.repo}/blob/{parent}/{result_name}"
        body = (f"At `{info.sha}`, an exact check found {len(fresh)} registered superseded versions newly present relative to the audited baseline. "
                f"[Committed counts, coordinates and checksums]({evidence}). This is agreement with a cited older version, not an independent answer-quality judgment. "
                "Only the previously audited file paths were checked; new shards require a new audit. No data was changed. "
                "This is the only automated message this watcher will send to this dataset. To opt out, reply `prefdiff opt out` or ask to remove this repository from the watchlist.")
        discussion = api.create_discussion(repo, repo_type="dataset", title="Known dataset version appeared in an update", description=body)
        state["last_action"] = time.time()
        state.setdefault("notified", {})[repo] = f"https://huggingface.co/datasets/{repo}/discussions/{discussion.num}"
        state.setdefault("seen", {})[repo] = info.sha
        state.pop("pending")
        store.commit(state, parent)
        return "Posted one notification; remaining repositories wait for the next poll"
    return "No new eligible superseded version"


def main():
    post = os.environ.get("PREFDIFF_POST") == "1"
    token = os.environ.get("HF_TOKEN") if post else False
    if post and (not token or not os.environ.get("PREFDIFF_STATE_REPO")):
        raise SystemExit("Posting requires HF_TOKEN and PREFDIFF_STATE_REPO")
    api = HfApi(endpoint="https://huggingface.co", token=token)
    watchlist = json.loads((ROOT / "bot/watchlist.json").read_text())["datasets"]
    store = HubState(api, os.environ["PREFDIFF_STATE_REPO"]) if post else DryRunState()
    print("Watcher mode: " + ("posting" if post else "dry-run; no remote writes"), flush=True)
    while True:
        try:
            message = poll(api, store, watchlist, cache_dir=ROOT / ".cache/huggingface", post=post)
            print(message, flush=True)
            if message.startswith("Stopped"):
                return
        except Exception as error:
            # Do not log request details or retry uncertain public actions.
            print("Watcher stopped:", type(error).__name__, flush=True)
            return
        for _ in range(720):
            time.sleep(30)


if __name__ == "__main__":
    main()
