"""Recheck every selected manifest downstream against the hash registry."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from eval.transport import load_candidate, candidate_sources
from prefdiff import check_registry
from prefdiff.registry import load_registry


def summarize(records, issues, registry, entry):
    result = check_registry(records, registry=registry, unparseable=issues)
    splits = {}
    for split, files in entry["split_files"].items():
        sources = candidate_sources(entry, files)
        selected = [row for row in records if row.source in sources]
        excluded = [row for row in issues if row.source in sources]
        splits[split] = check_registry(selected, registry=registry, unparseable=excluded).summary()
    examples = [{"key": item.key, "status": item.status,
                 "coordinates": [{"source": match.record.source, "row_index": match.record.row_index}
                                 for match in item.matches]}
                for item in result.findings.values() if item.matches][:5]
    return {"repo_id": entry["repo_id"], "revision": entry["revision"],
            "summary": result.summary(), "by_split": splits, "examples": examples,
            "unparseable_examples": [asdict(issue) for issue in issues[:5]]}


def markdown_table(datasets):
    lines = ["| Dataset | Split | Rows | Old | New | Not present | Ambiguous | Unparseable |", "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for dataset in datasets:
        for split, summary in dataset["by_split"].items():
            counts = summary["counts"]
            lines.append(f"| `{dataset['repo_id']}` | `{split}` | {summary['parsed_rows'] + summary['unparseable_rows']:,} | "
                         f"{counts['contains_old_orientation']:,} | {counts['contains_new_orientation']:,} | "
                         f"{counts['not_present']:,} | {counts['ambiguous']:,} | {summary['unparseable_rows']:,} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("examples/manifest.json"))
    parser.add_argument("--registry", type=Path, default=Path("registry/intel_orca_argilla.jsonl"))
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--dataset", action="append", help="Select a repo ID; repeat to select several.")
    parser.add_argument("--output", type=Path, default=Path("eval/audit.json"))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    registry = load_registry(args.registry)
    results = []
    selected = set(args.dataset or ())
    available = {entry["repo_id"] for group in ("original_downstreams", "wider_downstreams")
                 for entry in manifest.get(group, {}).values()}
    if selected - available:
        parser.error("Requested dataset is not pinned in the manifest")
    for group in ("original_downstreams", "wider_downstreams"):
        for entry in manifest.get(group, {}).values():
            if selected and entry["repo_id"] not in selected:
                continue
            issues = []
            records = load_candidate(entry, args.manifest.parent, args.cache_dir, issues)
            result = summarize(records, issues, registry, entry)
            results.append(result)
            print(json.dumps({"repo_id": entry["repo_id"], **result["summary"]}), flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"registry_entries": len(registry), "datasets": results}, indent=2) + "\n", encoding="utf-8")
    args.output.with_suffix(".md").write_text(markdown_table(results) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
