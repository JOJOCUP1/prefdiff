"""Check the pinned training mixture and save counts with source examples."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import re

from huggingface_hub import hf_hub_download

from eval.run import verify_file
from prefdiff.compare import compare_records
from prefdiff.downstream import DownstreamResult, STATUSES, check_downstream
from prefdiff.loader import Record, UnparseableRow, iter_records, load_mapping


def load_entry(entry: dict, directory: Path, cache_dir: Path | None, issues: list[UnparseableRow]) -> list[Record]:
    if not re.fullmatch(r"[0-9a-fA-F]{40}", entry["revision"]):
        raise ValueError("Pinned datasets require a full 40-character commit hash")
    for filename in entry["files"]:
        path = Path(hf_hub_download(entry["repo_id"], filename, repo_type="dataset", revision=entry["revision"], cache_dir=cache_dir))
        verify_file(path, entry["sha256"][filename])
    mapping = load_mapping(directory / entry["mapping"])
    return list(iter_records(entry["repo_id"], mapping, revision=entry["revision"], files=entry["files"], cache_dir=cache_dir, unparseable=issues))


def coordinates(rows) -> list[dict]:
    return [{"source": row.record.source, "row_index": row.record.row_index} for row in rows]


def select_examples(comparison, downstream: DownstreamResult, limit: int = 5) -> list[dict]:
    by_key = {finding.key: finding for finding in comparison.findings}
    groups = {status: [item for item in downstream.findings.values() if item.status == status] for status in STATUSES}
    selected = []
    while len(selected) < limit and any(groups.values()):
        for status in STATUSES:
            if groups[status] and len(selected) < limit:
                result = groups[status].pop(0)
                original = by_key[result.key]
                selected.append({
                    "key": result.key,
                    "status": result.status,
                    "prompt_excerpt": original.old[0].record.prompt[:200],
                    "old_coordinates": coordinates(original.old),
                    "new_coordinates": coordinates(original.new),
                    "downstream_coordinates": coordinates(result.matches),
                })
    return selected


def format_coordinates(values: list[dict]) -> str:
    return "; ".join(f"`{value['source']}#row={value['row_index']}`" for value in values) or "No matching parsed row"


def markdown(result: dict) -> str:
    summary = result["downstream"]
    entry = result["manifest"]["datasets"]["downstream"]
    lines = [
        "# Downstream check", "",
        f"Dataset: `{entry['repo_id']}` at `{entry['revision']}`. File checksums and mappings are in `examples/manifest.json`.", "",
        "Each chosen/rejected message array must end in an assistant message and contain an earlier user message. The prompt is the last user content before that final assistant; the answer is the final assistant content. Both prompts must agree after NFC/whitespace normalization. Earlier history, system messages and the mixture's scalar prompt column are excluded. Rows outside this rule are recorded as unparseable, with their original coordinates.", "",
        "## Counts", "", "| Measure | Count |", "| --- | ---: |",
        f"| Reversed source pairs checked | {sum(summary['counts'].values()):,} |",
        f"| Parsed downstream rows | {summary['parsed_rows']:,} |",
        f"| Unparseable downstream rows | {summary['unparseable_rows']:,} |",
        *[f"| `{status}` | {summary['counts'][status]:,} |" for status in STATUSES], "",
        "`contains_old_orientation` means the mix retains the old choice for that exact pair; `contains_new_orientation` means it uses the cleaned choice. These labels describe revision agreement, not independent answer-quality judgments. A duplicated matching pair key is ambiguous even if both copies have the same orientation. `not_present` means the exact extracted identity was not found among parsed rows; edits, earlier context and any unparseable rows are outside that statement.", "",
        "## Five examples", "",
        "Examples are deterministic and include each nonempty class before repeating classes. Row indexes are zero-based. An absent pair has source coordinates but no downstream coordinate.", "",
        "| Pair key | Status | Old coordinate | New coordinate | Downstream coordinate |", "| --- | --- | --- | --- | --- |",
    ]
    for example in result["examples"]:
        lines.append(f"| `{example['key']}` | `{example['status']}` | {format_coordinates(example['old_coordinates'])} | {format_coordinates(example['new_coordinates'])} | {format_coordinates(example['downstream_coordinates'])} |")
    lines.extend(["", "## Unparseable rows", ""])
    issues = result["unparseable"]
    if issues:
        for reason, count in sorted(Counter(issue["reason"] for issue in issues).items()):
            lines.append(f"- {reason}: {count:,} rows.")
        lines.extend(["", "All coordinates are retained in `downstream_metrics.json`."])
    else:
        lines.append("No downstream rows were unparseable under this extraction rule.")
    lines.extend(["", "## Reproduce", "", "```powershell", "python -m eval.downstream --manifest examples/manifest.json --cache-dir .cache/huggingface --output outputs/downstream", "```", "",
                  "The command verifies all three pinned files, runs the comparison without answer-key columns, checks every reversed key in the mix, and writes `DOWNSTREAM.md` and `downstream_metrics.json`. The JSON includes every reversed key's status and downstream coordinates, plus all parse failures.", ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("examples/manifest.json"))
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("outputs/downstream"))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    issues = {name: [] for name in ("old", "new", "downstream")}
    datasets = {name: load_entry(manifest["datasets"][name], args.manifest.parent, args.cache_dir, issues[name]) for name in issues}
    if issues["old"] or issues["new"]:
        raise ValueError("Reference comparison contains unparseable rows; inspect it before evaluating the mixture")
    comparison = compare_records(datasets["old"], datasets["new"])
    downstream = check_downstream(comparison, datasets["downstream"], unparseable=issues["downstream"])
    result = {
        "comparison": comparison.summary(),
        "downstream": downstream.summary(),
        "manifest": manifest,
        "examples": select_examples(comparison, downstream),
        "findings": [{"key": item.key, "status": item.status, "reasons": list(item.reasons), "coordinates": coordinates(item.matches)} for item in downstream.findings.values()],
        "unparseable": [asdict(issue) for issue in downstream.unparseable],
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "downstream_metrics.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.output / "DOWNSTREAM.md").write_text(markdown(result), encoding="utf-8")
    print(json.dumps(downstream.summary(), indent=2))


if __name__ == "__main__":
    main()
