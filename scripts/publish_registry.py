"""Publish the reviewed registry using HF_TOKEN without storing credentials."""

import os
from pathlib import Path

from huggingface_hub import HfApi


def main():
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise SystemExit("Skipped: HF_TOKEN is not set.")
    api = HfApi(token=token)
    try:
        account = api.whoami()["name"]
        repo_id = f"{account}/prefdiff-known-reversals"
        api.create_repo(repo_id, repo_type="dataset", private=False, exist_ok=True)
        api.upload_folder(repo_id=repo_id, repo_type="dataset", folder_path=Path(__file__).parents[1] / "registry",
                          allow_patterns=["README.md", "intel_orca_argilla.jsonl"],
                          commit_message="Publish known preference reversals")
        info = api.dataset_info(repo_id)
        print(f"https://huggingface.co/datasets/{repo_id}/tree/{info.sha}")
    except Exception as error:
        raise SystemExit(f"Registry publication failed: {type(error).__name__}. Check account permissions.") from None


if __name__ == "__main__":
    main()
