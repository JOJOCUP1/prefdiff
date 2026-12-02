"""Prepare two clear Orca copy updates without duplicating discussion targets."""

import argparse
import hashlib
import json
from pathlib import Path

from huggingface_hub import HfApi

from prefdiff.doctor import doctor
from prefdiff.formats import read_rows, resolve_inputs
from prefdiff.propose import propose
from scripts.publication import existing_report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path)
    args = parser.parse_args(argv)
    manifest = json.loads(Path("examples/manifest.json").read_text())
    rows = []
    for spec in (manifest["original_downstreams"]["intel_copy"], manifest["wider_downstreams"]["zangs_chatml"]):
        repo = spec["repo_id"]
        prior = existing_report(HfApi(token=False), repo)
        if prior:
            rows.append({"repo_id": repo, "status": "skipped", "earlier_reports": prior})
            continue
        folder = Path("outputs/proposals") / repo.replace("/", "--")
        inputs = resolve_inputs(repo, revision=spec["revision"], files=spec["files"], cache_dir=args.cache_dir)
        for path, _, name in inputs:
            with path.open("rb") as handle:
                if hashlib.file_digest(handle, "sha256").hexdigest() != spec["sha256"][name]:
                    raise ValueError("Proposal input checksum mismatch")
        if (folder / "proposal.json").exists():
            result = json.loads((folder / "proposal.json").read_text())
        else:
            result = propose(repo, revision=spec["revision"], files=spec["files"], cache_dir=args.cache_dir, output_dir=folder)
        checked = doctor(row for name in result["files"] for _, row in read_rows(folder / name))
        if checked.summary()["superseded_rows"] != 0:
            raise ValueError("Prepared proposal still has an unambiguous registered old match")
        checksums = {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in [*result["files"], "proposal.json", "PR.md"]}
        rows.append({"repo_id": repo, "revision": spec["revision"], "folder": folder.as_posix(), "files": result["files"],
                     "changed_rows": result["changed_rows"], "remaining_old_rows": 0, "sha256": checksums,
                     "prior_report_found": False, "status": "prepared_not_posted", "reason": "HF_TOKEN is not set"})
        print(repo, result["changed_rows"], "remaining old", 0, flush=True)
    Path("eval/proposals.json").write_text(json.dumps({"datasets": rows}, indent=2) + "\n")


if __name__ == "__main__":
    main()
