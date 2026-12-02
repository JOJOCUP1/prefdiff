"""Bounded, resumable Hub audit with explicit file coverage and checksums."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import time

from huggingface_hub import HfApi, hf_hub_download

from prefdiff.doctor import doctor
from prefdiff.formats import EXTENSIONS

FAMILIES = ("alpaca", "gsm8k", "mmlu", "orca_dpo_pairs", "ultrafeedback", "dpo", "instruct", "mix")
CONTROLS = {"Intel/orca_dpo_pairs", "argilla/distilabel-intel-orca-dpo-pairs", "tatsu-lab/alpaca",
            "yahma/alpaca-cleaned", "openai/gsm8k", "madrylab/gsm8k-platinum", "cais/mmlu", "edinburgh-dawg/mmlu-redux-2.0",
            "HuggingFaceH4/ultrafeedback_binarized"}


def select_files(info):
    candidates = [s for s in info.siblings if Path(s.rfilename).suffix.lower() in EXTENSIONS
                  and Path(s.rfilename).name not in {"dataset_info.json", "state.json", "dataset_infos.json"}
                  and not s.rfilename.startswith(".git")]
    # Prefer one physical representation; every shard/split in it is retained.
    for suffix in (".parquet", ".jsonl", ".arrow", ".csv", ".json", ".zip"):
        selected = [s for s in candidates if Path(s.rfilename).suffix.lower() == suffix]
        if selected:
            return selected, "All repository files with preferred extension " + suffix + "; other representations excluded"
    return [], "No supported physical data files"


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def describe_matches(record, findings):
    by_type, by_registry = {}, {}
    for finding in findings:
        if finding["status"] not in {"old", "both"}:
            continue
        coordinates = {(c["source"], c["row_index"]) for c in finding["old_coordinates"]}
        by_type.setdefault(finding["change_type"], set()).update(coordinates)
        by_registry.setdefault(finding["registry"], set()).update(coordinates)
    record["old_by_change_type"] = {key: len(value) for key, value in by_type.items()}
    record["old_by_registry"] = {key: len(value) for key, value in by_registry.items()}
    record["removal_only"] = set(by_type) == {"removed"}


def render(rows, *, complete=False):
    audited = [r for r in rows if r["status"] == "audited" and not r["control"]]
    positive = sum(r["summary"]["superseded_rows"] > 0 for r in audited)
    removal_only = sum(r.get("removal_only", False) for r in audited)
    headline = f"{positive} of {len(audited)} audited datasets still carry at least one superseded version of a known fix"
    lines = ["# Hub audit", "", "Use the [strict tiered summary](HUB_TIERS.md) for the headline. This page preserves the broader inventory, including weak overlaps, controls and exclusions.", "", "Snapshot: 2026-12-02. Exact hash matches, relative to the cited revisions; not an answer-quality judgment.", "",
        "Candidates come from logged Hub name searches ranked by downloads and likes, plus a global download query and previously audited copies. "
        "This is a bounded convenience sample, not a random sample or an estimate of Hub prevalence. "
        "Up to 150 unique repositories are considered. Every selected physical file is read completely; no row sampling. "
        "Files prefer Parquet, JSONL, Arrow, CSV, JSON, then a ZIP containing one CSV. Alternate representations are excluded. "
        "All configs in the preferred representation are included, which can create duplicate matches that abstain. "
        "Per-dataset limit: 256 MiB and 100 files; total selected-byte limit: 4 GiB. Unknown file sizes, gated/private repositories, "
        "unrecognized formats and resource exclusions are listed, not counted as clean. Reference source repositories are controls and excluded from the headline.", "",
        "Old/fixed are distinct row coordinates with unambiguous exact version matches. Change-type totals can overlap on the same row. Duplicates are retained in diagnostics but excluded from these totals. "
        "A zero means no registered exact old version found in parseable rows, not proof of quality, provenance or absence from unparseable rows. "
        "The unparseable/excluded count includes negatively labeled KTO completions: they do not represent positive answers. "
        "Per-fix counts, coordinates, pins and file SHA-256 values are saved in the audit manifest and ignored full-result folder.", "",
        f"Of the positive datasets, {positive - removal_only} have a non-removal old-version match and {removal_only} have only source-specific removal overlaps. "
        "Removal overlap does not establish that the target dataset should delete that question. A cleaned source can match a different source's removal registry. "
        "Test fixtures and evaluation copies may intentionally retain an older version; the counts do not establish a need to change them. "
        "The meta-math/GSM8K_zh and swulling/gsm8k_chinese matches are in retained English question/answer fields, not their separate Chinese translations. "
        "KTO matches refer to positive completions and do not establish full pair reversals.", "",
        "## Loose inventory count", "", headline, "", "This counts any registered change type. It is not the stricter headline; [the partition of all 22 positives](HUB_TIERS.md#loose-inventory-count) explains edits, tiny overlaps, removals, fixtures and controls.", "",
        "| Dataset | Status | Rows | Old | Fixed | Unparseable | Ambiguous fixes | Old change types |", "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in sorted(rows, key=lambda x: (-x.get("summary", {}).get("superseded_rows", 0), x["repo_id"])):
        s = r.get("summary", {})
        label = r["status"] + (" (control)" if r["control"] else "")
        if r.get("reason"):
            label += ": " + r["reason"].replace("|", "/")
        link = f"https://huggingface.co/datasets/{r['repo_id']}/tree/{r['revision']}" if r.get("revision") else f"https://huggingface.co/datasets/{r['repo_id']}"
        amb = sum(v["statuses"].get("ambiguous", 0) for v in s.get("by_registry", {}).values())
        kinds = ", ".join(f"{kind}: {count}" for kind, count in sorted(r.get("old_by_change_type", {}).items()))
        lines.append(f"| [{r['repo_id']}]({link}) | {label} | {s.get('rows', '')} | {s.get('superseded_rows', '')} | {s.get('fixed_rows', '')} | {s.get('unparseable_rows', '')} | {amb if s else ''} | {kinds} |")
    lines += ["", "Reproduce: `python -m eval.hub_audit --cache-dir PATH`. Existing completed results resume by default; "
              "delete the ignored per-repository result files only to force re-reading. The committed search snapshot fixes the candidate list. "
              "Registry hashes are recorded; a changed catalog invalidates cached results. Byte limits apply to logical files, even if cached.", ""]
    Path("eval/HUB_AUDIT.md").write_text("\n".join(lines), encoding="utf-8")
    save(Path("eval/hub_audit.json"), {"complete": complete, "headline": headline, "audited": len(audited), "positive": positive, "datasets": rows})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--limit", type=int, default=150)
    parser.add_argument("--manifest", type=Path, default=Path("examples/hub_audit.manifest.json"))
    args = parser.parse_args(argv)
    api = HfApi(token=False)
    previous = json.loads(args.manifest.read_text())["datasets"] if args.manifest.exists() else []
    pins = {r["repo_id"]: r for r in previous if r.get("revision")}
    query_path = Path("eval/hub_queries.json")
    if query_path.exists():
        queries = json.loads(query_path.read_text())
    else:
        queries = []
        for search, sort, limit in [(f, sort, 10 if sort == "downloads" else 5) for f in FAMILIES for sort in ("downloads", "likes")] + [(None, "downloads", 30)]:
            values = list(api.list_datasets(search=search, sort=sort, limit=limit))
            queries.append({"search": search, "sort": sort, "direction": -1, "limit": limit,
                            "results": [{"repo_id": v.id, "downloads": v.downloads, "likes": v.likes} for v in values]})
            print("query", search, sort, len(values), flush=True)
        save(query_path, queries)
    candidates = {}
    for q in queries:
        for rank, value in enumerate(q["results"], 1):
            item = candidates.setdefault(value["repo_id"], {**value, "discovery": []})
            item["discovery"].append({"search": q["search"], "sort": q["sort"], "rank": rank})
    manifest = json.loads(Path("examples/manifest.json").read_text())
    for group in ("datasets", "original_downstreams", "wider_downstreams"):
        for value in manifest.get(group, {}).values():
            candidates.setdefault(value["repo_id"], {"repo_id": value["repo_id"], "downloads": None, "likes": None, "discovery": [{"previous_audit": True}]})
    ordered = sorted(candidates.values(), key=lambda r: (not any("previous_audit" in q for q in r["discovery"]), -(r["downloads"] or 0), -(r["likes"] or 0)))
    index_hash = hashlib.sha256(Path("registry/index.json").read_bytes()).hexdigest()
    scanner_hash = hashlib.sha256(b"".join(Path("src/prefdiff", name).read_bytes() for name in ("formats.py", "fixes.py", "doctor.py"))).hexdigest()
    rows, selected_bytes = [], 0
    output = Path("outputs/hub_audit")
    for position, candidate in enumerate(ordered):
        repo = candidate["repo_id"]
        record = {**candidate, "control": repo in CONTROLS, "status": "excluded"}
        result_path = output / (repo.replace("/", "--") + ".json")
        # A global popularity hit alone is not evidence that an image/robotics
        # repository could contain these text sources.
        if all(q.get("search") is None and not q.get("previous_audit") for q in candidate["discovery"]) and not any(term in repo.lower() for term in ("alpaca", "gsm", "mmlu", "orca", "ultrafeedback", "dpo", "instruct", "mix", "chat", "tulu", "preference")):
            record["reason"] = "Global popularity hit outside the registered text-source families"
            rows.append(record)
            continue
        if position >= min(args.limit, 150):
            record["reason"] = "Candidate limit"
            rows.append(record)
            continue
        if result_path.exists():
            cached = json.loads(result_path.read_text())
            if cached.get("registry_sha256") == index_hash and cached.get("scanner_sha256") == scanner_hash:
                if cached["status"] == "audited" and "old_by_change_type" not in cached:
                    matches = json.loads((output / (repo.replace("/", "--") + ".matches.json")).read_text())
                    describe_matches(cached, matches["findings"])
                    save(result_path, cached)
                rows.append(cached)
                selected_bytes += cached.get("bytes", 0)
                print(position + 1, repo, "cached", flush=True)
                continue
        record["registry_sha256"] = index_hash
        record["scanner_sha256"] = scanner_hash
        try:
            info = api.dataset_info(repo, revision=pins.get(repo, {}).get("revision"), files_metadata=True, timeout=30)
            record.update(revision=info.sha, downloads=info.downloads, likes=info.likes)
            if info.gated or info.private:
                record["reason"] = "Gated or private"
            else:
                files, scope = select_files(info)
                record.update(scope=scope, files=[s.rfilename for s in files])
                sizes = [s.size for s in files]
                if not files:
                    record.update(status="unreadable", reason=scope)
                elif any(s is None for s in sizes):
                    record["reason"] = "Unknown file size"
                elif len(files) > 100 or sum(sizes) > 256 * 1024**2:
                    record["reason"] = "Per-dataset resource limit"
                elif selected_bytes + sum(sizes) > 4 * 1024**3:
                    record["reason"] = "Total byte limit"
                else:
                    print(position + 1, repo, "reading", len(files), "files", sum(sizes), "bytes", flush=True)
                    checksums = {}
                    def download(f):
                        from huggingface_hub.errors import LocalEntryNotFoundError
                        try:
                            local = hf_hub_download(repo, f.rfilename, repo_type="dataset", revision=info.sha, cache_dir=args.cache_dir, token=False, local_files_only=True)
                        except LocalEntryNotFoundError:
                            local = hf_hub_download(repo, f.rfilename, repo_type="dataset", revision=info.sha, cache_dir=args.cache_dir, token=False)
                        with open(local, "rb") as handle:
                            return f.rfilename, hashlib.file_digest(handle, "sha256").hexdigest()
                    with ThreadPoolExecutor(max_workers=4) as pool:
                        checksums.update(pool.map(download, files))
                    expected = pins.get(repo, {}).get("sha256")
                    if expected and checksums != expected:
                        raise ValueError("Pinned audit input checksum mismatch")
                    record.update(sha256=checksums, bytes=sum(sizes))
                    selected_bytes += sum(sizes)
                    result = doctor(repo, revision=info.sha, files=record["files"], cache_dir=args.cache_dir, local_files_only=True)
                    record.update(status="audited", summary=result.summary())
                    describe_matches(record, result.findings)
                    save(output / (repo.replace("/", "--") + ".matches.json"), {"summary": result.summary(),
                         "findings": [r for r in result.findings if r["status"] != "neither"], "unparseable": result.unparseable})
        except Exception as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            record.update(status="unreadable", reason=type(error).__name__ + (f" HTTP {status}" if status else ""))
            # Public data parsing messages only; never retain network exception details.
            if isinstance(error, (ValueError, TypeError)):
                record["reason"] += ": " + str(error)[:250]
            if status == 429:
                save(Path("outputs/publication_halt.json"), {"reason": "Hub audit received HTTP 429"})
                save(result_path, record)
                rows.append(record)
                render(rows)
                raise SystemExit("Hub rate limit; stopped requests and public actions")
        save(result_path, record)
        rows.append(record)
        render(rows)
        save(Path("examples/hub_audit.manifest.json"), {"registry_sha256": index_hash, "datasets": rows})
        print(position + 1, repo, record["status"], record.get("summary", {}).get("superseded_rows", record.get("reason", "")), flush=True)
    render(rows, complete=True)
    save(Path("examples/hub_audit.manifest.json"), {"registry_sha256": index_hash, "datasets": rows})


if __name__ == "__main__":
    main()
