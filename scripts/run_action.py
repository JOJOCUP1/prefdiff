"""Compare pinned Hub revisions inside the reusable GitHub Action."""

import json
import os
from pathlib import Path
import re
import tempfile
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from prefdiff import compare
from prefdiff.loader import ColumnMapping
from prefdiff.report import write_reports


def action_mapping(raw):
    values = json.loads(raw)
    if not isinstance(values, dict):
        raise ValueError("Mappings must be JSON objects")
    values.setdefault("prompt", None)
    return ColumnMapping(**values)


def summary_markdown(dataset, old, new, summary):
    lines = ["## prefdiff", "", f"Dataset: `{dataset}`", f"Old: `{old}`", f"New: `{new}`", "",
             "| Class | Pair keys |", "| --- | ---: |"]
    lines += [f"| {name} | {count:,} |" for name, count in summary["counts"].items()]
    lines += ["", f"Rows: {summary['old_rows']:,} old / {summary['new_rows']:,} new.",
              f"Unparseable: {summary['unparseable_rows']['old']:,} old / {summary['unparseable_rows']['new']:,} new.",
              "Preference changes describe dataset labels, not independent answer-quality judgments.", ""]
    return "\n".join(lines)


def post_comment(body, event, repository, token):
    pull = event.get("pull_request")
    if not pull or not token:
        return False
    number = pull.get("number", event.get("number"))
    if type(number) is not int or number < 1 or not re.fullmatch(r"[\w.-]+/[\w.-]+", repository):
        raise ValueError("Invalid pull request coordinate")
    request = Request(f"https://api.github.com/repos/{repository}/issues/{number}/comments",
                      data=json.dumps({"body": body}).encode(), method="POST",
                      headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                               "Content-Type": "application/json", "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urlopen(request, timeout=30) as response:
            response.read()
    except HTTPError as error:
        if error.code in {401, 403}:
            print("PR comment unavailable with this token; the job summary and report are still available.")
            return False
        raise RuntimeError(f"GitHub comment failed with HTTP {error.code}") from None
    return True


def main():
    dataset = os.environ["PREFDIFF_DATASET"]
    old, new = os.environ["PREFDIFF_OLD_REVISION"], os.environ["PREFDIFF_NEW_REVISION"]
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", dataset):
        raise ValueError("Use a Hugging Face owner/dataset ID")
    if any(not re.fullmatch(r"[0-9a-fA-F]{40}", revision) for revision in (old, new)):
        raise ValueError("Both revisions must be full commit hashes")
    issues = {"old": [], "new": []}
    result = compare(dataset, dataset,
                     old_mapping=action_mapping(os.environ["PREFDIFF_OLD_MAPPING"]),
                     new_mapping=action_mapping(os.environ["PREFDIFF_NEW_MAPPING"]),
                     old_revision=old, new_revision=new,
                     old_files=os.environ.get("PREFDIFF_OLD_FILES", "").splitlines() or None,
                     new_files=os.environ.get("PREFDIFF_NEW_FILES", "").splitlines() or None,
                     old_unparseable=issues["old"], new_unparseable=issues["new"])
    folder = Path(tempfile.mkdtemp(prefix="prefdiff-", dir=os.environ["RUNNER_TEMP"]))
    summary = write_reports(result, json_path=folder / "summary.json", html_path=folder / "report.html",
                            reversed_limit=50, unparseable=issues)
    body = summary_markdown(dataset, old, new, summary)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as handle:
        handle.write(body)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as handle:
        handle.write(f"summary={folder / 'summary.json'}\nhtml={folder / 'report.html'}\n")
    if os.environ.get("PREFDIFF_COMMENT", "true").lower() == "true":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        post_comment(body, event, os.environ["GITHUB_REPOSITORY"], os.environ.get("PREFDIFF_GITHUB_TOKEN"))


if __name__ == "__main__":
    main()
