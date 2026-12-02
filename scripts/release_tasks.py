"""Run explicit publication steps after credentials become available."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from huggingface_hub import HfApi

from scripts.publication import PublicationGate, RateLimited, existing_report, verify_results

ROOT = Path(__file__).resolve().parents[1]


def command(args, env=None):
    result = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True)
    if result.returncode:
        if "429" in result.stderr or "rate limit" in result.stderr.lower():
            raise RateLimited("Service rate-limited the action")
        raise RuntimeError("Publication command returned a nonzero status; credential details withheld")
    return result.stdout.strip()


def record(kind, url):
    path = ROOT / "outreach/publications.json"
    values = json.loads(path.read_text()) if path.exists() else {}
    values[kind] = url
    path.write_text(json.dumps(values, indent=2) + "\n")
    for name in ("RELEASE.md", "outreach/STATUS.md"):
        document = ROOT / name
        content = document.read_text(encoding="utf-8")
        if url not in content:
            document.write_text(content + f"\nPublished {kind}: {url}\n", encoding="utf-8")
    print(url)


def checked_artifacts(version):
    checks = json.loads((ROOT / "eval/package_checks.json").read_text())["versions"][version]
    folder = ROOT / "outputs/releases" / version
    artifacts = sorted(folder.glob("*"))
    if {path.name for path in artifacts} != set(checks["artifacts"]):
        raise ValueError("Release artifacts do not match the checked wheel and sdist")
    for path in artifacts:
        if hashlib.sha256(path.read_bytes()).hexdigest() != checks["artifacts"][path.name]["sha256"]:
            raise ValueError("Release artifact changed after package checks")
    return artifacts


def registry(api, gate, legacy=False):
    account = api.whoami()["name"]
    repo = f"{account}/prefdiff-known-{'reversals' if legacy else 'fixes'}"
    gate.run("create:" + repo, lambda: api.create_repo(repo, repo_type="dataset", private=False, exist_ok=True))
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        if legacy:
            shutil.copyfile(ROOT / "registry/README.md", folder / "README.md")
            names = ["intel_orca_argilla.jsonl"]
        else:
            shutil.copyfile(ROOT / "registry/CATALOG.md", folder / "README.md")
            index = json.loads((ROOT / "registry/index.json").read_text())
            names = ["index.json", *[r["path"] for r in index["registries"]]]
        for name in names:
            shutil.copyfile(ROOT / "registry" / name, folder / name)
        gate.run("registry:" + repo, lambda: api.upload_folder(repo_id=repo, repo_type="dataset", folder_path=folder,
                 commit_message="Publish pinned known dataset changes"))
    record(repo, f"https://huggingface.co/datasets/{repo}/tree/{api.dataset_info(repo).sha}")


def proposals(api, gate):
    specs = json.loads((ROOT / "eval/proposals.json").read_text())["datasets"]
    for spec in specs[:5]:
        repo = spec["repo_id"]
        if spec["status"] != "prepared_not_posted":
            continue
        if existing_report(api, repo):
            print(repo + ": skipped because a related report already exists")
            continue
        folder = ROOT / spec["folder"]
        for name, digest in spec["sha256"].items():
            if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
                raise ValueError("Prepared proposal changed; regenerate and commit its measured manifest")
        body = (folder / "PR.md").read_text(encoding="utf-8")
        result = gate.run("hf:dataset:" + repo, lambda: api.upload_folder(repo_id=repo, repo_type="dataset", folder_path=folder,
            allow_patterns=spec["files"], revision=spec["revision"], create_pr=True,
            commit_message=f"Update {spec['changed_rows']} exact registered row versions", commit_description=body))
        record("pr:" + repo, result.pr_url)


def integration_issues(gate):
    env = {**os.environ, "GH_TOKEN": os.environ["GITHUB_TOKEN"]}
    for repo, draft in (("huggingface/trl", "trl_issue.md"), ("axolotl-ai-cloud/axolotl", "axolotl_issue.md")):
        found = command(["gh", "search", "issues", "prefdiff OR \"known dataset revisions\" OR \"superseded dataset\"", "--repo", repo, "--json", "url,title", "--limit", "100"], env)
        if json.loads(found):
            print(repo + ": skipped; inspect existing related issues")
            continue
        path = ROOT / "outreach" / draft
        title = path.read_text().splitlines()[0]
        url = gate.run("github:issues:" + repo, lambda: command(["gh", "issue", "create", "--repo", repo, "--title", title, "--body-file", str(path)], env))
        record("issue:" + repo, url)


def space(api, gate):
    account = api.whoami()["name"]
    state_repo, space_repo = f"{account}/prefdiff-watch-state", f"{account}/prefdiff-watcher"
    gate.run("create:" + state_repo, lambda: api.create_repo(state_repo, repo_type="dataset", private=False, exist_ok=True))
    if "state.json" not in api.list_repo_files(state_repo, repo_type="dataset"):
        initial = {"notified": {}, "seen": {}, "opt_out": [], "last_action": 0}
        gate.run("initialize:" + state_repo, lambda: api.upload_file(repo_id=state_repo, repo_type="dataset", path_in_repo="state.json",
                 path_or_fileobj=json.dumps(initial).encode(), commit_message="Initialize watcher state"))
    gate.run("create:" + space_repo, lambda: api.create_repo(space_repo, repo_type="space", space_sdk="docker", space_hardware="cpu-basic", private=False, exist_ok=True))
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        archive = subprocess.check_output(["git", "archive", "--format=zip", "HEAD"], cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
            bundle.extractall(folder)
        shutil.copyfile(folder / "bot/Dockerfile", folder / "Dockerfile")
        shutil.copyfile(folder / "bot/README.md", folder / "README.md")
        gate.run("upload:" + space_repo, lambda: api.upload_folder(repo_id=space_repo, repo_type="space", folder_path=folder,
                 commit_message="Deploy audited dataset watcher"))
    gate.run("state-variable:" + space_repo, lambda: api.add_space_variable(space_repo, key="PREFDIFF_STATE_REPO", value=state_repo))
    # Explicitly keep dry-run mode until all other publication actions finish.
    gate.run("mode-variable:" + space_repo, lambda: api.add_space_variable(space_repo, key="PREFDIFF_POST", value="0"))
    record("space", f"https://huggingface.co/spaces/{space_repo}")
    print("Dry-run deployed. Configure a restricted HF_TOKEN secret in the Space settings yourself; this script never saves the local token. Enable PREFDIFF_POST=1 only after other publishers finish and review the logs.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["registry", "orca-registry", "proposals", "issues", "space", "pypi", "github-release"])
    parser.add_argument("--version", default="0.3.0")
    args = parser.parse_args(argv)
    required = "PYPI_TOKEN" if args.task == "pypi" else "GITHUB_TOKEN" if args.task in {"issues", "github-release"} else "HF_TOKEN"
    if not os.environ.get(required):
        raise SystemExit(f"Skipped: {required} is not set")
    result_paths = ["eval/known_fixes.json", "eval/hub_audit.json", "eval/proposals.json", "registry/index.json"]
    if args.task in {"pypi", "github-release"}:
        result_paths.append("eval/package_checks.json")
    verify_results(ROOT, result_paths)
    if not json.loads((ROOT / "eval/hub_audit.json").read_text()).get("complete"):
        raise SystemExit("Complete and commit the corrected audit before publication")
    if args.task in {"pypi", "github-release"}:
        artifacts = checked_artifacts(args.version)
    gate = PublicationGate(ROOT)
    try:
        if args.task in {"registry", "orca-registry", "proposals", "space"}:
            api = HfApi(token=os.environ["HF_TOKEN"])
            if args.task.endswith("registry"):
                registry(api, gate, args.task == "orca-registry")
            elif args.task == "proposals":
                proposals(api, gate)
            else:
                space(api, gate)
        elif args.task == "issues":
            integration_issues(gate)
        elif args.task == "pypi":
            env = {**os.environ, "TWINE_USERNAME": "__token__", "TWINE_PASSWORD": os.environ["PYPI_TOKEN"], "TWINE_NON_INTERACTIVE": "1"}
            gate.run("pypi:" + args.version, lambda: command([sys.executable, "-m", "twine", "upload", *map(str, artifacts)], env))
            record("pypi:" + args.version, f"https://pypi.org/project/prefdiff/{args.version}/")
        else:
            env = {**os.environ, "GH_TOKEN": os.environ["GITHUB_TOKEN"]}
            sha = command(["git", "rev-parse", "HEAD"])
            url = gate.run("github:release:" + args.version, lambda: command(["gh", "release", "create", "v" + args.version,
                "--repo", "JOJOCUP1/prefdiff", "--target", sha, "--title", "prefdiff " + args.version,
                "--notes-file", "outreach/release030.md" if args.version == "0.3.0" else "CHANGELOG.md", *map(str, artifacts)], env))
            record("release:" + args.version, url)
    except Exception as error:
        if isinstance(error, RateLimited) or getattr(getattr(error, "response", None), "status_code", None) == 429:
            (ROOT / "outputs").mkdir(parents=True, exist_ok=True)
            (ROOT / "outputs/publication_halt.json").write_text('{"reason":"Service rate limit"}')
        raise SystemExit(f"Publication stopped: {type(error).__name__}; inspect state before retrying") from None


if __name__ == "__main__":
    main()
