"""Evaluate exact reversals against Argilla's separate answer-key columns."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import statistics
import time

import pyarrow.parquet as pq

from baseline import run as sql_baseline
from prefdiff.compare import Comparison, DatasetIndex, compare_indexes, index_records
from prefdiff.identity import identify, normalize
from prefdiff.loader import ColumnMapping, Record, iter_records, load_mapping


def rate(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def audit_answer_key(
    old: DatasetIndex,
    new: DatasetIndex,
    comparison: Comparison,
    answer_rows: list[dict],
    mapping: ColumnMapping,
    source: str,
    old_source: str | None = None,
) -> tuple[dict, list[dict], list[dict]]:
    """Use status only here; the scanner has already finished its comparison."""
    predictions = comparison.reversed_keys
    findings = {finding.key: finding for finding in comparison.findings}
    truth: set[str] = set()
    eligible_keys: set[str] = set()
    eligible_truth: set[str] = set()
    exclusions: list[dict] = []
    disagreements: list[dict] = []
    statuses: Counter[str] = Counter()
    exclusion_reasons: Counter[str] = Counter()
    marker_inconsistencies = 0
    raw_marker_inconsistencies = 0
    eligible_rows = 0
    unmatched_original_rows = 0
    for row_index, row in enumerate(answer_rows):
        status = row["status"]
        if status not in {"swapped", "unchanged", "tie"}:
            raise ValueError(f"Unknown Argilla status at row {row_index}: {status!r}")
        statuses[status] += 1
        current = Record(row[mapping.prompt], row[mapping.chosen], row[mapping.rejected], source, row_index)
        original = Record(row[mapping.prompt], row["original_chosen"], row["original_rejected"], source, row_index)
        current_id, original_id = identify(current), identify(original)
        expected = status == "swapped"
        if expected:
            truth.add(original_id.key)
        predicted = current_id.key in predictions
        expected_answers = (original.rejected, original.chosen) if expected else (original.chosen, original.rejected)
        actual_answers = (current.chosen, current.rejected)
        raw_consistent = actual_answers == expected_answers
        marker_consistent = tuple(map(normalize, actual_answers)) == tuple(map(normalize, expected_answers))
        marker_inconsistencies += not marker_consistent
        raw_marker_inconsistencies += not raw_consistent
        finding = findings.get(current_id.key)
        old_matches = old.by_key.get(original_id.key, [])
        reasons = []
        if not old_matches:
            reasons.append("original_pair_not_in_old")
            unmatched_original_rows += 1
        if current_id.key != original_id.key:
            reasons.append("edited_pair_identity")
        if finding is None or not finding.new:
            reasons.append("cleaned_pair_not_scanned")
        elif finding.classification == "ambiguous":
            reasons.extend(finding.reasons)
        if len(old_matches) == 1 and old_matches[0].identity.orientation != original_id.orientation:
            reasons.append("original_orientation_disagrees_with_old")
        eligible = not reasons
        if eligible:
            eligible_rows += 1
            eligible_keys.add(current_id.key)
            if expected:
                eligible_truth.add(current_id.key)
        else:
            exclusion_reasons.update(reasons)
        details = {
            "new_source": source,
            "new_row_index": row_index,
            "old_source": old_source or ";".join(dict.fromkeys(item.record.source for item in old_matches)),
            "old_row_indexes": ";".join(str(item.record.row_index) for item in old_matches),
            "status": status,
            "original_key": original_id.key,
            "current_key": current_id.key,
            "eligible": eligible,
            "expected_reversed": expected,
            "detected_reversed": predicted,
            "marker_consistent": marker_consistent,
            "raw_marker_consistent": raw_consistent,
            "classification": finding.classification if finding else "missing",
            "reasons": ";".join(reasons),
        }
        if not eligible:
            exclusions.append(details)
        if expected != predicted or not marker_consistent:
            disagreements.append(details)
    if len(answer_rows) != new.row_count:
        raise ValueError("The answer key does not cover every scanned new row")
    true_positives = len(predictions & truth)
    eligible_predictions = predictions & eligible_keys
    eligible_tp = len(eligible_predictions & eligible_truth)
    metrics = {
        "answer_key_rows": len(answer_rows),
        "status_counts": dict(sorted(statuses.items())),
        "answer_key_swapped_keys": len(truth),
        "detected_reversals": len(predictions),
        "true_positives": true_positives,
        "false_positives": len(predictions - truth),
        "false_negatives": len(truth - predictions),
        "precision": rate(true_positives, len(predictions)),
        "recall": rate(true_positives, len(truth)),
        "eligible_pairs": len(eligible_keys),
        "eligible_rows": eligible_rows,
        "eligible_swapped_pairs": len(eligible_truth),
        "eligible_precision": rate(eligible_tp, len(eligible_predictions)),
        "eligible_recall": rate(eligible_tp, len(eligible_truth)),
        "predictions_outside_eligible_pairs": len(predictions - eligible_keys),
        "unmatched_original_rows": unmatched_original_rows,
        "unmatched_old_rows": sum(len(f.old) for f in comparison.findings if f.classification == "only_in_old"),
        "unmatched_new_rows": sum(len(f.new) for f in comparison.findings if f.classification == "only_in_new"),
        "ambiguous_old_rows": sum(len(f.old) for f in comparison.findings if f.classification == "ambiguous"),
        "ambiguous_new_rows": sum(len(f.new) for f in comparison.findings if f.classification == "ambiguous"),
        "excluded_rows": len(exclusions),
        "exclusion_reason_counts": dict(sorted(exclusion_reasons.items())),
        "informational_note_counts": dict(sorted(Counter(
            note for finding in comparison.findings for note in finding.notes
        ).items())),
        "marker_inconsistencies": marker_inconsistencies,
        "raw_marker_inconsistencies": raw_marker_inconsistencies,
        "disagreement_rows": len(disagreements),
    }
    return metrics, disagreements, exclusions


def scan(old_path: Path, new_path: Path, old_mapping: ColumnMapping, new_mapping: ColumnMapping):
    old = index_records(iter_records(old_path, old_mapping))
    new = index_records(iter_records(new_path, new_mapping))
    return old, new, compare_indexes(old, new)


def benchmark(old_path: Path, new_path: Path, old_mapping: ColumnMapping, new_mapping: ColumnMapping, trials: int) -> dict:
    """Time warm-cache runs; both paths perform their own text normalization."""
    expected_old, expected_new, expected = scan(old_path, new_path, old_mapping, new_mapping)
    expected_classes = {finding.key: finding.classification for finding in expected.findings}
    if sql_baseline.run(old_path, new_path, old_mapping, new_mapping) != expected_classes:
        raise AssertionError("SQL and Python disagree before benchmarking")
    timings: dict[str, list[float]] = {name: [] for name in (
        "python_end_to_end_seconds", "sql_end_to_end_seconds", "python_compare_only_seconds", "sql_compare_only_seconds"
    )}
    for trial in range(trials):
        order = ["python", "sql"] if trial % 2 == 0 else ["sql", "python"]
        for implementation in order:
            start = time.perf_counter()
            if implementation == "python":
                _, _, result = scan(old_path, new_path, old_mapping, new_mapping)
                elapsed = time.perf_counter() - start
                actual = {finding.key: finding.classification for finding in result.findings}
            else:
                actual = sql_baseline.run(old_path, new_path, old_mapping, new_mapping)
                elapsed = time.perf_counter() - start
            if actual != expected_classes:
                raise AssertionError(f"{implementation} changed results in benchmark trial {trial}")
            timings[f"{implementation}_end_to_end_seconds"].append(elapsed)
    with sql_baseline.connect_files(old_path, new_path, old_mapping, new_mapping) as connection:
        sql_baseline.prepare(connection)
        sql_baseline.compare(connection)
        for trial in range(trials):
            order = ["python", "sql"] if trial % 2 == 0 else ["sql", "python"]
            for implementation in order:
                start = time.perf_counter()
                if implementation == "python":
                    result = compare_indexes(expected_old, expected_new)
                    elapsed = time.perf_counter() - start
                    actual = {finding.key: finding.classification for finding in result.findings}
                else:
                    actual = sql_baseline.compare(connection)
                    elapsed = time.perf_counter() - start
                if actual != expected_classes:
                    raise AssertionError("Prepared comparison changed results")
                timings[f"{implementation}_compare_only_seconds"].append(elapsed)
    return {
        "trials": trials,
        "cache": "warm operating-system file cache; one untimed warmup per implementation",
        "order": "alternating Python/SQL and SQL/Python",
        "end_to_end_scope": "local file read, projection, NFC/whitespace normalization, hashes, ambiguity counts, comparison, result materialization; excludes downloads and answer-key evaluation",
        "compare_only_scope": "prebuilt Python indexes or SQL key table; includes final classification and materialization; excludes input reading and identity preparation",
        "all_classifications_equal": True,
        "sql_threads": "DuckDB default",
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "processor": platform.processor(),
            "packages": {name: importlib.metadata.version(name) for name in ("duckdb", "pyarrow", "typer")},
        },
        "seconds": timings,
        "median_seconds": {name: statistics.median(values) for name, values in timings.items()},
    }


def verify_file(path: Path, expected_sha256: str) -> None:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected_sha256:
        raise ValueError(f"Checksum mismatch: {path}")


def resolve_data(entry: dict, local: Path | None) -> Path:
    if not isinstance(entry.get("revision"), str) or not re.fullmatch(r"[0-9a-f]{40}", entry["revision"]):
        raise ValueError("Manifest revisions must be full lowercase 40-character commit hashes")
    if len(entry["files"]) != 1:
        raise ValueError("This evaluation expects one file per reference dataset")
    filename = entry["files"][0]
    if local is None:
        from huggingface_hub import hf_hub_download

        local = Path(hf_hub_download(entry["repo_id"], filename, repo_type="dataset", revision=entry["revision"]))
    verify_file(local, entry["sha256"][filename])
    return local.absolute()


AUDIT_FIELDS = ["new_source", "new_row_index", "old_source", "old_row_indexes", "status", "original_key", "current_key", "eligible", "expected_reversed", "detected_reversed", "marker_consistent", "raw_marker_consistent", "classification", "reasons"]


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=AUDIT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def percent(value: float | None) -> str:
    return "undefined (empty denominator)" if value is None else f"{value:.4%}"


def results_markdown(metrics: dict, timings: dict, manifest: dict, disagreements: list[dict]) -> str:
    medians = timings["median_seconds"]
    reasons = Counter(row["reasons"] or "marker_answer_disagreement" for row in disagreements)
    lines = [
        "# Evaluation results", "",
        f"Pinned inputs were verified on {manifest['verified_on']}; hashes and file checksums are in `examples/manifest.json`.", "",
        "| Dataset | Revision |", "| --- | --- |",
        *[f"| {entry['repo_id']} | `{entry['revision']}` |" for entry in manifest["datasets"].values()], "",
        "Only the mapped prompt, chosen and rejected columns enter the scanner. Evaluation reads `status`, `original_chosen` and `original_rejected` separately after scanning.", "",
        "## Accuracy", "", "| Measure | Value |", "| --- | ---: |",
        f"| Answer-key rows | {metrics['answer_key_rows']:,} |",
        f"| Swapped answer-key pairs | {metrics['answer_key_swapped_keys']:,} |",
        f"| Detected reversals | {metrics['detected_reversals']:,} |",
        f"| Precision, all answer-key swaps | {percent(metrics['precision'])} |",
        f"| Recall, all answer-key swaps | {percent(metrics['recall'])} |",
        f"| Eligible pairs | {metrics['eligible_pairs']:,} |",
        f"| Eligible swapped pairs | {metrics['eligible_swapped_pairs']:,} |",
        f"| Precision within eligible pairs | {percent(metrics['eligible_precision'])} |",
        f"| Recall within eligible pairs | {percent(metrics['eligible_recall'])} |",
        f"| False positives / false negatives | {metrics['false_positives']} / {metrics['false_negatives']} |",
        f"| Unmatched old / new rows | {metrics['unmatched_old_rows']} / {metrics['unmatched_new_rows']} |",
        f"| Ambiguous old / new rows | {metrics['ambiguous_old_rows']} / {metrics['ambiguous_new_rows']} |",
        f"| Raw / normalized marker inconsistencies | {metrics['raw_marker_inconsistencies']} / {metrics['marker_inconsistencies']} |", "",
        "Exact status counts: " + ", ".join(f"{name} = {count:,}" for name, count in metrics["status_counts"].items()) + ".", "",
        "Exclusion counts by reason (reasons can overlap): " + (", ".join(f"`{name}` = {count:,}" for name, count in metrics["exclusion_reason_counts"].items()) or "none") + ". Identical-answer exclusions are identical after normalization, not necessarily before it.", "",
        "Informational notes per finding: " + (", ".join(f"`{name}` = {count:,}" for name, count in metrics["informational_note_counts"].items()) or "none") + ". These notes do not change eligibility or classification.", "",
        "Eligible pairs have the same normalized prompt and unordered answers in both revisions, a unique pair key on each side, distinct answers, and original-answer orientation that agrees with Intel. A repeated prompt alone does not exclude a pair. All-marker recall keeps excluded swap markers in its denominator; eligible recall does not.", "",
        "## Policy change", "",
        "The earlier prompt-level ambiguity rule missed 41 swaps despite each having a unique pair key. The key already includes both answers, so a repeated prompt with different answer pairs has an unambiguous exact match. Repeated prompts are now informational notes. Only a repeated pair key within a revision or identical normalized answers makes a pair ambiguous. The SQL baseline uses the same policy.", "",
        "## Disagreements", "",
        "Every disagreement is listed with zero-based original row coordinates in `disagreements.csv`; every excluded row is in `excluded_rows.csv`. All rows were checked, not sampled.", "",
    ]
    for reason, count in sorted(reasons.items()):
        lines.append(f"- `{reason}`: {count} rows.")
    if not reasons:
        lines.append("No disagreements: every marked swap was recovered, with no false positives or marker inconsistencies.")
    lines += ["", "Duplicate pair keys cannot be matched confidently by row order or IDs, and identical normalized answers have no meaningful orientation. These remain exclusions. Repeated prompts with distinct answer pairs are matched normally.", "",
        "The prompt mapping uses Intel `question` and Argilla `input`. The separate `system` column is not part of this configured identity; neither are IDs, ratings, rationales, or status. Changing an answer or prompt beyond NFC/whitespace normalization prevents exact matching. Ties are retained as unchanged chosen/rejected orientation because the scanner cannot see tie metadata.", "",
        "## SQL baseline", "", f"Medians of {timings['trials']} warm-cache trials on Python {timings['environment']['python']}, {timings['environment']['platform']}. Runs alternate order after one untimed warmup per implementation. Downloads and answer-key auditing are excluded.", "",
        "| Scope | Python | DuckDB SQL |", "| --- | ---: | ---: |",
        f"| Local input through classified results | {medians['python_end_to_end_seconds']:.4f} s | {medians['sql_end_to_end_seconds']:.4f} s |",
        f"| Comparison with indexes/keys prepared | {medians['python_compare_only_seconds']:.4f} s | {medians['sql_compare_only_seconds']:.4f} s |", "",
        "The SQL baseline independently performs NFC/whitespace normalization, SHA-256 identities, duplicate detection and orientation comparison. It uses native DuckDB JSONL/Parquet readers, an in-memory temporary key table and the default thread count. Python uses its normal loader and in-memory indexes. Neither receives precomputed identities from the other. The comparison-only row excludes both implementations' preparation work and must not be read as total runtime.", "",
        "SQL produces exactly the same classification for every key, including every reversal and ambiguous pair. It is as good for detecting these exact swaps; prefdiff adds a reusable loader, source coordinates, explicit decisions and a CLI. Python retains records and coordinates in its findings; this SQL baseline materializes keys, classes and row counts. Their results agree but their memory use and returned data differ. This benchmark does not establish a general performance advantage. Raw timings, versions and scopes are in `metrics.json`.", "",
        "## Reproduce", "", "```powershell", "python -m pip install -e '.[dev,eval]'", "python -m eval.run --manifest examples/manifest.json --output eval --trials 5", "```", "",
        "The command downloads the pinned old/new files if local `--old` and `--new` paths are omitted, verifies SHA-256 checksums, runs the scanner, audits the separate answer key, checks all SQL classifications and writes these results. This evaluation measures recorded preference reversals; the downstream check is reported separately in `eval/DOWNSTREAM.md`.", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("examples/manifest.json"))
    parser.add_argument("--old", type=Path)
    parser.add_argument("--new", type=Path)
    parser.add_argument("--output", type=Path, default=Path("eval"))
    parser.add_argument("--trials", type=int, default=5)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    old_entry, new_entry = manifest["datasets"]["old"], manifest["datasets"]["new"]
    old_path, new_path = resolve_data(old_entry, args.old), resolve_data(new_entry, args.new)
    old_mapping = load_mapping(args.manifest.parent / old_entry["mapping"])
    new_mapping = load_mapping(args.manifest.parent / new_entry["mapping"])
    old, new, comparison = scan(old_path, new_path, old_mapping, new_mapping)
    columns = [new_mapping.prompt, new_mapping.chosen, new_mapping.rejected, "original_chosen", "original_rejected", "status"]
    answer_rows = pq.read_table(new_path, columns=columns).to_pylist()
    coordinate = f"hf://datasets/{new_entry['repo_id']}@{new_entry['revision']}/{new_entry['files'][0]}"
    old_coordinate = f"hf://datasets/{old_entry['repo_id']}@{old_entry['revision']}/{old_entry['files'][0]}"
    metrics, disagreements, exclusions = audit_answer_key(old, new, comparison, answer_rows, new_mapping, coordinate, old_coordinate)
    print(json.dumps(metrics, indent=2), flush=True)
    timings = benchmark(old_path, new_path, old_mapping, new_mapping, args.trials)
    result = {"evaluation": metrics, "comparison": comparison.summary(), "benchmark": timings, "manifest": manifest}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "metrics.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    write_csv(args.output / "disagreements.csv", disagreements)
    write_csv(args.output / "excluded_rows.csv", exclusions)
    (args.output / "RESULTS.md").write_text(results_markdown(metrics, timings, manifest, disagreements), encoding="utf-8")
    print(json.dumps({"median_seconds": timings["median_seconds"], "output": str(args.output.resolve())}, indent=2))


if __name__ == "__main__":
    main()
