"""Publish the saved dataset discussions and record each successful URL."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from huggingface_hub import HfApi

from scripts.publication import PublicationGate, RateLimited, existing_report, verify_results


def write_status(directory: Path, state: dict) -> None:
    temporary = directory / "status.json.tmp"
    temporary.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    temporary.replace(directory / "status.json")
    lines = ["# Outreach status", "",
             "Saved drafts report exact old-version matches against published Orca and UltraFeedback changes, not objective answer errors or actual model training.", "",
             "No selected dataset qualifies for the byte-identical, explicitly declared Intel mirror exemption. "
             "GenRM's file is byte-identical, but its card names OpenOrca without declaring an Intel mirror.", "",
             "| Dataset | Status | Discussion | Note |", "| --- | --- | --- | --- |"]
    for repo_id, item in state["datasets"].items():
        link = f"[Discussion]({item['discussion_url']})" if item.get("discussion_url") else "Not posted"
        lines.append(f"| `{repo_id}` | {item['status']} | {link} | {item.get('reason', '')} |")
    lines += ["", "Run `python scripts/post_outreach.py` after setting `HF_TOKEN` in the environment. "
              "Tokens are used in memory only. Existing recorded URLs are skipped. A request interrupted after submission "
              "is marked for review and is not retried automatically; inspect the dataset's discussions before clearing that state.", ""]
    publications = directory / "publications.json"
    if publications.exists():
        lines += ["Published links:", ""] + [f"- {name}: {url}" for name, url in json.loads(publications.read_text()).items()]
    (directory / "STATUS.md").write_text("\n".join(lines), encoding="utf-8")


def validate_posts(root: Path) -> list[dict]:
    definitions = json.loads((root / "outreach/posts.json").read_text(encoding="utf-8"))
    manifest = json.loads((root / "examples/manifest.json").read_text(encoding="utf-8"))
    audit = json.loads((root / "eval/audit.json").read_text(encoding="utf-8"))
    references = (manifest["datasets"]["old"]["revision"], manifest["datasets"]["new"]["revision"])
    if references != (definitions["reference_old"], definitions["reference_new"]):
        raise ValueError("Outreach reference revisions differ from the manifest")
    positive = {item["repo_id"]: item for item in audit["datasets"]
                if item["summary"]["counts"]["contains_old_orientation"] > 0}
    pinned = {entry["repo_id"]: entry for group in ("original_downstreams", "wider_downstreams")
              for entry in manifest.get(group, {}).values()}
    posts = definitions["posts"]
    if len({item["repo_id"] for item in posts}) != len(posts):
        raise ValueError("Duplicate outreach target")
    if {item["repo_id"] for item in posts} != positive.keys():
        raise ValueError("Outreach targets must cover the positive audit datasets")
    for item in posts:
        repo_id = item["repo_id"]
        if item["revision"] != positive[repo_id]["revision"] or item["revision"] != pinned[repo_id]["revision"]:
            raise ValueError("Outreach target revision differs from the audit or manifest")
        path = root / "outreach" / item["draft"]
        if path.resolve().parent != (root / "outreach").resolve():
            raise ValueError("Discussion drafts must be directly inside outreach")
        body = path.read_text(encoding="utf-8")
        if len(body.split()) >= 250 or any(revision not in body for revision in (*references, item["revision"])):
            raise ValueError("Discussion draft must be under 250 words and include all pinned revisions")
        item["body"] = body
    return posts


def post_outreach(root: Path, *, api_factory=HfApi, gate_factory=PublicationGate, review=existing_report, verify=verify_results) -> dict:
    posts = validate_posts(root)
    directory = root / "outreach"
    status_path = directory / "status.json"
    state = json.loads(status_path.read_text(encoding="utf-8")) if status_path.exists() else {"datasets": {}}
    token = os.environ.get("HF_TOKEN")
    api = api_factory(token=token, endpoint="https://huggingface.co") if token else None
    gate = gate_factory(root)
    if api is not None:
        verify(root, ["eval/audit.json", "eval/hub_tiers.json", "examples/manifest.json", "outreach/posts.json",
                      *["outreach/" + post["draft"] for post in posts]])
    for post in posts:
        repo_id = post["repo_id"]
        previous = state["datasets"].get(repo_id, {})
        if previous.get("discussion_url"):
            continue
        if previous.get("status") in {"posting", "needs_review"}:
            previous.update(status="needs_review", reason="Inspect discussions before retrying an interrupted submission")
            write_status(directory, state)
            continue
        current = {"revision": post["revision"], "draft": post["draft"], "discussion_url": None}
        state["datasets"][repo_id] = current
        if post.get("selected_this_round") is False:
            current.update(status="skipped", reason="Not selected for this round by request")
        elif post.get("mirror_exempt"):
            current.update(status="skipped", reason="Declared byte-identical Intel mirror")
        elif api is None:
            current.update(status="skipped", reason="HF_TOKEN is not set")
        else:
            try:
                earlier = review(api, repo_id)
            except RateLimited:
                (root / "outputs").mkdir(exist_ok=True)
                (root / "outputs/publication_halt.json").write_text('{"reason":"Community rate limit"}')
                raise
            if earlier:
                current.update(status="skipped", reason="An earlier related report needs review: " + ", ".join(earlier))
                write_status(directory, state)
                continue
            current.update(status="posting", reason="Submission started; review if interrupted")
            write_status(directory, state)
            try:
                discussion = gate.run("hf:dataset:" + repo_id, lambda: api.create_discussion(repo_id=repo_id, repo_type="dataset",
                                                   title=post["title"], description=post["body"]))
                number = discussion.num
                if not isinstance(number, int) or number < 1:
                    raise ValueError("Missing discussion number")
            except Exception as error:
                current.update(status="needs_review", reason=f"Submission outcome needs review ({type(error).__name__})")
                if isinstance(error, RateLimited) or getattr(getattr(error, "response", None), "status_code", None) == 429:
                    write_status(directory, state)
                    break
            else:
                current.update(status="posted", reason="",
                               discussion_url=f"https://huggingface.co/datasets/{repo_id}/discussions/{number}")
        write_status(directory, state)
    write_status(directory, state)
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        state = post_outreach(args.root)
    except Exception as error:
        parser.exit(1, f"Outreach stopped ({type(error).__name__}); no credential details were logged.\n")
    for repo_id, item in state["datasets"].items():
        print(f"{repo_id}: {item['status']}" + (f" {item['discussion_url']}" if item.get("discussion_url") else ""))


if __name__ == "__main__":
    main()
