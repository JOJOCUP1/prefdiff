"""Check public dataset revisions and maintain one repository issue."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.request

from huggingface_hub import HfApi

from prefdiff.doctor import doctor
from prefdiff.formats import resolve_inputs

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- prefdiff-watcher:start -->"
END = "<!-- prefdiff-watcher:end -->"
STATE = "<!-- prefdiff-watcher-state:"
MAX_BYTES = 256 * 1024**2
COUNT_KEYS = {"rows", "old", "fixed", "ambiguous", "unparseable"}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def snapshot(result, revision, context):
    summary = result.summary()
    versions = sorted((f["fix_id"], f["status"], f["old_rows"], f["fixed_rows"]) for f in result.findings)
    reasons = dict(Counter(row["reason"] for row in result.unparseable))
    return {"revision": revision, "context": context,
            "digest": digest({"summary": summary, "versions": versions, "parse_reasons": reasons}),
            "counts": {"rows": summary["rows"], "old": summary["superseded_rows"], "fixed": summary["fixed_rows"],
                       "ambiguous": sum(f["status"] == "ambiguous" for f in result.findings),
                       "unparseable": summary["unparseable_rows"]}}


def load_watchlist(path):
    entries = read_json(path)["datasets"]
    seen = set()
    for entry in entries:
        repo = entry["repo_id"]
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or repo in seen:
            raise ValueError("Watchlist requires distinct Hub repository IDs")
        seen.add(repo)
        if not re.fullmatch(r"[0-9a-f]{40}", entry["revision"]):
            raise ValueError("Watchlist baselines must be pinned")
        files = entry["files"]
        if not files or len(set(files)) != len(files) or set(files) != set(entry["sha256"]):
            raise ValueError("Every selected file needs a baseline checksum")
        if any(Path(f).is_absolute() or ".." in Path(f).parts for f in files):
            raise ValueError("Unsafe watched file path")
        if any(not re.fullmatch(r"[0-9a-f]{64}", h) for h in entry["sha256"].values()):
            raise ValueError("Invalid baseline checksum")
    return entries


def scan(api, entry, revision, context, cache_dir, registry_index, *, baseline=False):
    repo = entry["repo_id"]
    info = api.dataset_info(repo, revision=revision, files_metadata=True, timeout=30)
    if not re.fullmatch(r"[0-9a-f]{40}", info.sha):
        raise ValueError("Hub returned an unpinned revision")
    sizes = {f.rfilename: f.size for f in info.siblings if f.rfilename in entry["files"]}
    if set(sizes) != set(entry["files"]) or any(n is None for n in sizes.values()):
        raise ValueError("A watched file is missing or has unknown size")
    if sum(sizes.values()) > MAX_BYTES:
        raise ValueError("Selected files exceed the 256 MiB scan limit")
    inputs = resolve_inputs(repo, revision=info.sha, files=entry["files"], cache_dir=cache_dir)
    checksums = {}
    for path, _, name in inputs:
        with path.open("rb") as handle:
            checksums[name] = hashlib.file_digest(handle, "sha256").hexdigest()
    if baseline and checksums != entry["sha256"]:
        raise ValueError("Pinned baseline checksum mismatch")
    result = doctor(repo, revision=info.sha, files=entry["files"], cache_dir=cache_dir,
                    registry_index=registry_index, local_files_only=True)
    sample = [{k: f[k] for k in ("fix_id", "change_type", "status")} |
              {k: f[k][:3] for k in ("old_coordinates", "fixed_coordinates")}
              for f in result.findings if f["status"] != "neither"][:5]
    return snapshot(result, info.sha, context), {"summary": result.summary(), "sha256": checksums,
                                              "examples": sample, "parse_examples": result.unparseable[:5]}


def collect(entries, previous, *, api, cache_dir, registry_index, scanner_digest, scan_fn=scan):
    state, changes, results, errors = {}, [], {}, []
    rate_limited = False
    for entry in entries:
        repo = entry["repo_id"]
        context = digest({"files": entry["files"],
                          "revision": entry["revision"], "sha256": entry["sha256"]})
        old = previous.get(repo)
        if old is not None:
            state[repo] = old
        try:
            current, details = scan_fn(api, entry, None, context, cache_dir, registry_index)
            if old is None or old["context"] != context:
                if details["sha256"] == entry["sha256"]:
                    old = {**current, "revision": entry["revision"]}
                else:
                    old, _ = scan_fn(api, entry, entry["revision"], context, cache_dir, registry_index, baseline=True)
            state[repo] = current
            results[repo] = {"result": current, **details}
            if old["digest"] != current["digest"]:
                changes.append({"repo_id": repo, "before": old, "after": current})
            print(f"{repo}: checked {current['revision']} ({current['counts']['rows']} rows)", flush=True)
        except Exception as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            errors.append({"repo_id": repo, "error": type(error).__name__, "http_status": status})
            print(f"{repo}: scan failed ({type(error).__name__})", flush=True)
            if status == 429:
                rate_limited = True
                break
    return {"checked_at": datetime.now(timezone.utc).isoformat(), "scanner_digest": scanner_digest, "watched": len(entries),
            "checked": len(results), "changes": changes, "state": state, "results": results,
            "errors": errors, "rate_limited": rate_limited}


def parse_state(body):
    if body.count(START) != 1 or body.count(END) != 1 or body.count(STATE) != 1:
        raise ValueError("Watcher issue markers are missing or duplicated")
    match = re.search(re.escape(STATE) + r"(.*?) -->", body, re.S)
    if not match or not body.index(START) < match.start() < match.end() < body.index(END):
        raise ValueError("Watcher state is outside its managed section")
    state = json.loads(match.group(1))
    if not isinstance(state, dict):
        raise ValueError("Invalid watcher issue state")
    for repo, item in state.items():
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or set(item) != {"revision", "context", "digest", "counts"}:
            raise ValueError("Invalid watcher state entry")
        for key, length in (("revision", 40), ("context", 64), ("digest", 64)):
            if not isinstance(item[key], str) or not re.fullmatch(r"[0-9a-f]{" + str(length) + "}", item[key]):
                raise ValueError("Invalid watcher state fingerprint")
        if set(item["counts"]) != COUNT_KEYS or any(type(n) is not int or n < 0 for n in item["counts"].values()):
            raise ValueError("Invalid watcher counts")
    return state


class GitHubIssues:
    def __init__(self, repository, token=None):
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repository):
            raise ValueError("Invalid GitHub repository")
        self.repository, self.token = repository, token

    def request(self, method, path, data=None):
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "prefdiff-watcher",
                   "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request("https://api.github.com/repos/" + self.repository + path,
                  data=None if data is None else json.dumps(data).encode(), headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"GitHub request failed with HTTP {error.code}; inspect the issue before retrying") from None

    def find(self):
        found, page = [], 1
        while True:
            items = self.request("GET", f"/issues?state=all&per_page=100&page={page}")
            found.extend(i for i in items if "pull_request" not in i
                         and (START in (i.get("body") or "") or i.get("title") == "Dataset watch results")
                         and i.get("user", {}).get("login") == "github-actions[bot]")
            if len(items) < 100:
                break
            page += 1
        if len(found) > 1:
            raise ValueError("Multiple watcher issues found; resolve them before publishing")
        return found[0] if found else None

    def save(self, body, issue=None):
        data = {"title": "Dataset watch results", "body": body}
        if issue:
            data["state"] = "open"
        return self.request("PATCH" if issue else "POST", f"/issues/{issue['number']}" if issue else "/issues", data)


def render(report, run_url):
    lines = [START, "## Changed dataset results", "", f"Checked {report['checked']} of {report['watched']} watched datasets.",
             "", "Old/fixed refers to the bundled published revisions, not an answer-quality judgment.", "",
             "| Dataset | Old rows | Fixed rows | Ambiguous fixes | Unparseable rows |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for change in report["changes"]:
        repo, before, after = change["repo_id"], change["before"], change["after"]
        counts = [f"{before['counts'][key]:,} → {after['counts'][key]:,}" for key in ("old", "fixed", "ambiguous", "unparseable")]
        lines.append(f"| [{repo}](https://huggingface.co/datasets/{repo}/tree/{after['revision']}) | " + " | ".join(counts) + " |")
    lines += ["", "Equal counts can still mean different matched fix IDs or parse diagnostics. Changes can also follow scanner or registry updates. Revision-only changes and row reordering do not trigger an update."]
    if run_url:
        lines += ["", f"[Run and downloadable JSON report]({run_url})."]
    if report["errors"]:
        lines += ["", f"{len(report['errors'])} scans failed; their prior state was retained. See the run report."]
    lines += ["", "This one issue is updated on changes. Closing it does not disable the daily workflow; a later change reopens it.",
              "", STATE + json.dumps(report["state"], sort_keys=True, separators=(",", ":")) + " -->", END]
    return "\n".join(lines)


def publish(github, issue, report, run_url):
    if not report["changes"] or report["rate_limited"]:
        return None
    body = render(report, run_url)
    if issue:
        original = issue["body"]
        body = original[:original.index(START)] + body + original[original.index(END) + len(END):]
        current = github.request("GET", f"/issues/{issue['number']}")
        if current["body"] != original:
            raise ValueError("Watcher issue changed during the scan; rerun without overwriting it")
    else:
        if github.find() is not None:
            raise ValueError("Watcher issue appeared during the scan; rerun instead of duplicating it")
    if len(body) > 60000:
        raise ValueError("Watcher issue exceeds its size budget")
    return github.save(body, issue)["html_url"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watchlist", type=Path, default=ROOT / "bot/watchlist.json")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / ".cache/huggingface")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/watcher")
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", "JOJOCUP1/prefdiff"))
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args(argv)
    token = os.environ.get("GH_TOKEN")
    if args.publish and not token:
        raise SystemExit("Publishing requires GH_TOKEN for this repository")
    entries = load_watchlist(args.watchlist)
    github = GitHubIssues(args.repository, token)
    issue = github.find()
    previous = parse_state(issue["body"]) if issue else {}
    registry = ROOT / "registry/index.json"
    scanner_digest = digest({p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_text(encoding="utf-8").encode()).hexdigest()
                             for p in [registry, *sorted((ROOT / "src/prefdiff").glob("*.py"))]})
    report = collect(entries, previous, api=HfApi(endpoint="https://huggingface.co", token=False),
                     cache_dir=args.cache_dir, registry_index=registry, scanner_digest=scanner_digest)
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "report.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    run_url = f"https://github.com/{args.repository}/actions/runs/{run_id}" if run_id.isdigit() else None
    report["issue_url"] = publish(github, issue, report, run_url) if args.publish else None
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    summary = f"Checked {report['checked']}/{report['watched']} datasets; {len(report['changes'])} changed; {len(report['errors'])} failed."
    print(summary, flush=True)
    if report["issue_url"]:
        print(report["issue_url"], flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(summary + "\n\n" + (report["issue_url"] or "No issue was written.") + "\n")
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
