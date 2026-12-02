"""Audit the cleaned Orca slice and its filtering separately from scanning."""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
from typing import Iterable

from huggingface_hub import hf_hub_download
import pyarrow.parquet as pq

from eval.downstream import load_entry
from prefdiff.compare import compare_records, index_records
from prefdiff.identity import identify
from prefdiff.loader import Record, UnparseableRow


def filter_flags(row: dict) -> dict[str, bool]:
    score = row["chosen_score"]
    rating = row["rating"]
    valid_score = isinstance(score, (int, float)) and math.isfinite(score)
    valid_ratings = (
        isinstance(rating, list) and len(rating) == 2
        and all(isinstance(value, (int, float)) and math.isfinite(value) for value in rating)
    )
    return {
        "chosen_score_below_9": valid_score and score < 9,
        "chosen_score_missing": not valid_score,
        "tie": row["status"] == "tie",
        "gsm8k": bool(row["in_gsm8k_train"]),
        "other_rating_below_9_with_high_chosen": valid_score and score >= 9 and valid_ratings and min(rating) < 9,
        "ratings_missing": not valid_ratings,
    }


def passes_documented_filter(row: dict) -> bool:
    flags = filter_flags(row)
    return not any(flags[name] for name in ("chosen_score_below_9", "chosen_score_missing", "gsm8k"))


def passes_both_ratings_filter(row: dict) -> bool:
    flags = filter_flags(row)
    return not flags["ratings_missing"] and min(row["rating"]) >= 9 and not flags["gsm8k"]


def absence_reason(row: dict, *, both_ratings: bool = False) -> str:
    """Use explicit precedence so the reported categories add to the total."""
    flags = filter_flags(row)
    for name in ("chosen_score_missing", "chosen_score_below_9", "gsm8k"):
        if flags[name]:
            return name
    if both_ratings:
        if flags["ratings_missing"]:
            return "ratings_missing"
        if flags["other_rating_below_9_with_high_chosen"]:
            return "other_rating_below_9"
    return "unexplained"


def _set_check(expected: set[str], observed: set[str]) -> dict:
    return {
        "retained_keys": len(expected),
        "matching_keys": len(expected & observed),
        "missing_from_orca_slice": len(expected - observed),
        "unexpected_in_orca_slice": len(observed - expected),
        "exact_key_set": expected == observed,
    }


def audit_mixture(
    old: Iterable[Record],
    new: list[Record],
    mix: list[Record],
    argilla_metadata: dict[int, dict],
    origins: dict[int, str],
    *,
    origin_value: str = "intel_orca",
    unparseable: Iterable[UnparseableRow] = (),
) -> tuple[dict, list[dict]]:
    reference = index_records(new)
    comparison = compare_records(old, new)
    mix_index = index_records(mix)
    selected_indexes = {index for index, value in origins.items() if value == origin_value}
    selected = [record for record in mix if record.row_index in selected_indexes]
    selected_keys = {identify(record).key for record in selected}
    unmatched = [record for record in selected if identify(record).key not in reference.by_key]
    matched = [record for record in selected if identify(record).key in reference.by_key]
    same_orientation = sum(
        any(item.identity.orientation == identify(record).orientation for item in reference.by_key[identify(record).key])
        for record in matched
    )
    issues = [row for row in unparseable if row.row_index in selected_indexes]
    metadata_by_key = {}
    records_by_key = {}
    for record in new:
        key = identify(record).key
        if key in metadata_by_key:
            raise ValueError("The filter audit requires unique Argilla pair keys")
        metadata_by_key[key] = argilla_metadata[record.row_index]
        records_by_key[key] = record
    literal = {key for key, row in metadata_by_key.items() if passes_documented_filter(row)}
    without_ties = {key for key in literal if metadata_by_key[key]["status"] != "tie"}
    both_ratings = {key for key, row in metadata_by_key.items() if passes_both_ratings_filter(row)}
    absent_keys = comparison.reversed_keys - mix_index.by_key.keys()
    details = []
    for key in sorted(absent_keys):
        record, row = records_by_key[key], metadata_by_key[key]
        details.append({
            "key": key, "argilla_source": record.source, "argilla_row_index": record.row_index,
            "chosen_score": row["chosen_score"], "rating": row["rating"],
            "status": row["status"], "in_gsm8k_train": row["in_gsm8k_train"],
            "flags": filter_flags(row),
            "documented_filter_reason": absence_reason(row),
            "inferred_filter_reason": absence_reason(row, both_ratings=True),
        })
    reason_names = ("chosen_score_below_9", "chosen_score_missing", "tie", "gsm8k", "other_rating_below_9_with_high_chosen", "ratings_missing")
    overlapping = Counter(name for item in details for name, value in item["flags"].items() if value)
    literal_reasons = Counter(item["documented_filter_reason"] for item in details)
    inferred_reasons = Counter(item["inferred_filter_reason"] for item in details)
    class_by_key = {finding.key: finding.classification for finding in comparison.findings}
    summary = {
        "origin_sanity": {
            "column": "origin", "value": origin_value, "rows": len(selected_indexes),
            "parsed_rows": len(selected), "unparseable_rows": len(issues),
            "unique_keys": len(selected_keys), "matches_any_argilla_key": len(matched),
            "match_rate": len(matched) / len(selected_indexes) if selected_indexes else None,
            "unmatched_parsed_rows": len(unmatched), "same_argilla_orientation": same_orientation,
            "argilla_status_counts": dict(sorted(Counter(metadata_by_key[identify(record).key]["status"] for record in matched).items())),
            "comparison_class_counts": dict(sorted(Counter(class_by_key[identify(record).key] for record in matched).items())),
            "unmatched_examples": [
                {"source": record.source, "row_index": record.row_index, "prompt_excerpt": record.prompt[:200]}
                for record in unmatched[:5]
            ],
        },
        "filter_reconstruction": {
            "documented": {"predicate": "chosen_score >= 9 and not in_gsm8k_train", **_set_check(literal, selected_keys)},
            "documented_without_ties": {"predicate": "chosen_score >= 9 and not in_gsm8k_train and status != 'tie'", **_set_check(without_ties, selected_keys)},
            "inferred_both_ratings": {"predicate": "both rating values >= 9 and not in_gsm8k_train", **_set_check(both_ratings, selected_keys)},
        },
        "absent_reversed_pairs": {
            "total": len(absent_keys),
            "overlapping_conditions": {name: overlapping[name] for name in reason_names},
            "documented_filter_partition": {name: literal_reasons[name] for name in ("chosen_score_below_9", "chosen_score_missing", "gsm8k", "unexplained")},
            "inferred_filter_partition": {name: inferred_reasons[name] for name in ("chosen_score_below_9", "chosen_score_missing", "gsm8k", "other_rating_below_9", "ratings_missing", "unexplained")},
            "partition_precedence": "missing chosen score, chosen score below 9, GSM8K, then (inferred only) missing ratings or other rating below 9",
            "unexplained_by_documented_filter_examples": [item for item in details if item["documented_filter_reason"] == "unexplained"][:5],
        },
        "interpretation": "The mix card names cleaned Argilla as its source. Zero old-orientation matches are expected by construction. Exact agreement with a stricter filter is an inference from the stored rows, not proof of the unpublished build process.",
    }
    return summary, details


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("examples/manifest.json"))
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("eval/mix_audit.json"))
    parser.add_argument("--details-directory", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = {name: manifest["datasets"][name] for name in ("old", "new", "downstream")}
    if any(len(entry["files"]) != 1 for entry in entries.values()):
        raise ValueError("This reference audit expects one file per pinned input")
    issues = {name: [] for name in entries}
    datasets = {name: load_entry(entry, args.manifest.parent, args.cache_dir, issues[name]) for name, entry in entries.items()}
    if issues["old"] or issues["new"]:
        raise ValueError("The reference revisions must be parseable before auditing filtering")
    paths = {
        name: Path(hf_hub_download(entry["repo_id"], entry["files"][0], repo_type="dataset", revision=entry["revision"], cache_dir=args.cache_dir, local_files_only=True))
        for name, entry in entries.items() if name != "old"
    }
    metadata = dict(enumerate(pq.read_table(paths["new"], columns=["chosen_score", "rating", "status", "in_gsm8k_train"]).to_pylist()))
    origins = {index: row["origin"] for index, row in enumerate(pq.read_table(paths["downstream"], columns=["origin"]).to_pylist())}
    summary, details = audit_mixture(datasets["old"], datasets["new"], datasets["downstream"], metadata, origins, unparseable=issues["downstream"])
    summary["inputs"] = {name: {field: entry[field] for field in ("repo_id", "revision", "files", "sha256")} for name, entry in entries.items()}
    summary["sources"] = {"mix_card": entries["downstream"]["card_url"], "argilla_card": entries["new"]["card_url"]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.details_directory is not None:
        args.details_directory.mkdir(parents=True, exist_ok=True)
        (args.details_directory / "absent_pairs.json").write_text(json.dumps(details, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: summary[key] for key in ("origin_sanity", "filter_reconstruction", "absent_reversed_pairs")}, indent=2))


if __name__ == "__main__":
    main()
