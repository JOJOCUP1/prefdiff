"""Read public dataset discussions before preparing outreach."""

import argparse
from datetime import datetime, timezone
import json
from hashlib import sha256
from pathlib import Path
import re

from huggingface_hub import HfApi


def inspect_community(repo_id, api=None):
    api = api or HfApi(token=False)
    result = {"repo_id": repo_id, "checked_at": datetime.now(timezone.utc).isoformat(),
              "url": f"https://huggingface.co/datasets/{repo_id}/discussions", "complete": False, "discussions": []}
    try:
        for discussion in api.get_repo_discussions(repo_id, repo_type="dataset"):
            details = api.get_discussion_details(repo_id, discussion.num, repo_type="dataset")
            texts = [getattr(event, "content", "") for event in details.events]
            content = "\n".join([discussion.title, *texts])
            terms = sorted(set(re.findall(r"(?i)prefdiff|distilabel|argilla|reversal|re.rating|swapp?ed|superseded|label", content)))
            result["discussions"].append({"number": discussion.num, "title": discussion.title,
                "status": discussion.status, "is_pr": discussion.is_pull_request,
                "url": f"{result['url']}/{discussion.num}", "review_terms": terms,
                "content": content})
        result["complete"] = True
    except Exception as error:
        result["error"] = type(error).__name__
        response = getattr(error, "response", None)
        result["http_status"] = getattr(response, "status_code", None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", action="append")
    parser.add_argument("--output", type=Path, default=Path("eval/community.json"))
    args = parser.parse_args()
    manifest = json.loads(Path("examples/manifest.json").read_text())
    repos = args.dataset or sorted({entry["repo_id"] for group in ("datasets", "original_downstreams", "wider_downstreams")
                                   for entry in manifest[group].values()})
    results = []
    for repo in repos:
        result = inspect_community(repo)
        raw_directory = Path("outputs/community")
        raw_directory.mkdir(parents=True, exist_ok=True)
        (raw_directory / (repo.replace("/", "--") + ".json")).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        for discussion in result["discussions"]:
            discussion["content_sha256"] = sha256(discussion.pop("content").encode()).hexdigest()
        result["same_issue_found"] = None
        result["review_note"] = "Review the captured full text before setting same_issue_found; keywords are only leads."
        results.append(result)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"datasets": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(repo, len(result["discussions"]), result["complete"], flush=True)
        if result.get("http_status") == 429:
            raise SystemExit("Rate limit observed; stop public actions and retain the incomplete review.")


if __name__ == "__main__":
    main()
