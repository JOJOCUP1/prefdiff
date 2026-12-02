"""Check pinned downstreams that retain original Intel preference pairs."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from eval.downstream import coordinates, load_entry
from prefdiff.compare import compare_records, index_records
from prefdiff.downstream import check_downstream


def summarize_candidate(comparison, original_index, records, issues, entry: dict) -> dict:
    result = check_downstream(comparison, records, unparseable=issues)
    index = index_records(records)
    shared = original_index.by_key.keys() & index.by_key.keys()
    original_rows = sum(len(index.by_key[key]) for key in shared)
    orientations = Counter()
    for key in shared:
        reference = original_index.by_key[key][0].identity.orientation
        for row in index.by_key[key]:
            if reference is None or row.identity.orientation is None:
                orientations["identical_answers"] += 1
            elif row.identity.orientation == reference:
                orientations["original_orientation"] += 1
            else:
                orientations["opposite_orientation"] += 1
    by_split = {}
    for split, files in entry["split_files"].items():
        sources = {f"hf://datasets/{entry['repo_id']}@{entry['revision']}/{filename}" for filename in files}
        selected = [record for record in records if record.source in sources]
        excluded = [issue for issue in issues if issue.source in sources]
        by_split[split] = check_downstream(comparison, selected, unparseable=excluded).summary()
    examples = []
    for finding in result.findings.values():
        if finding.status == "contains_old_orientation" and len(examples) < 5:
            examples.append({"key": finding.key, "status": finding.status, "coordinates": coordinates(finding.matches)})
    return {
        "repo_id": entry["repo_id"],
        "revision": entry["revision"],
        "scope": "All explicitly selected published splits; training-only counts are separate.",
        "total_source_rows": len(records) + len(issues),
        "summary": result.summary(),
        "matches_any_original_key": original_rows,
        "distinct_original_keys": len(shared),
        "matched_original_key_orientation_counts": dict(sorted(orientations.items())),
        "by_split": by_split,
        "old_orientation_examples": examples,
        "unparseable_reason_counts": dict(sorted(Counter(issue.reason for issue in issues).items())),
        "unparseable_examples": [vars(issue) for issue in issues[:5]],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("examples/manifest.json"))
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("eval/original_downstreams.json"))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    references = {}
    for side in ("old", "new"):
        issues = []
        references[side] = load_entry(manifest["datasets"][side], args.manifest.parent, args.cache_dir, issues)
        if issues:
            raise ValueError(f"Reference {side} has unparseable rows")
    comparison = compare_records(references["old"], references["new"])
    original_index = index_records(references["old"])
    results = []
    for entry in manifest["original_downstreams"].values():
        issues = []
        records = load_entry(entry, args.manifest.parent, args.cache_dir, issues)
        result = summarize_candidate(comparison, original_index, records, issues, entry)
        results.append(result)
        print(json.dumps({"repo_id": entry["repo_id"], **result["summary"]}), flush=True)
    output = {
        "reversed_reference_pairs": len(comparison.reversed_keys),
        "search": json.loads(Path(__file__).with_name("original_candidates.json").read_text(encoding="utf-8")),
        "datasets": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
