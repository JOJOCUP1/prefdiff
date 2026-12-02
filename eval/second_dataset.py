"""Compare the published UltraFeedback revisions and reproduce a review sample."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import random
import unicodedata

from eval.downstream import load_entry
from prefdiff import compare


SEED = 20261202


def sample_reversals(comparison, size: int = 30, seed: int = SEED):
    if size < 0:
        raise ValueError("Sample size must be nonnegative")
    population = sorted((finding for finding in comparison.findings if finding.classification == "reversed"),
                        key=lambda finding: finding.key)
    return random.Random(seed).sample(population, min(size, len(population)))


def check_sample_text(finding) -> dict:
    """Check direct text equality without using pair hashes or orientation bits."""
    if len(finding.old) != 1 or len(finding.new) != 1:
        raise ValueError("A sampled reversal must have one row on each side")
    old, new = finding.old[0].record, finding.new[0].record

    def normalized(value):
        return " ".join(unicodedata.normalize("NFC", value).split())

    return {
        "prompt_equal": normalized(old.prompt) == normalized(new.prompt),
        "old_chosen_equals_new_rejected": normalized(old.chosen) == normalized(new.rejected),
        "old_rejected_equals_new_chosen": normalized(old.rejected) == normalized(new.chosen),
        "answers_distinct": normalized(old.chosen) != normalized(old.rejected),
        "raw_swap": (old.prompt, old.chosen, old.rejected) == (new.prompt, new.rejected, new.chosen),
    }


def coordinate(rows):
    return [{"source": item.record.source, "row_index": item.record.row_index} for item in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("examples/manifest.json"))
    parser.add_argument("--mapping-directory", type=Path)
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("eval/second_dataset.json"))
    parser.add_argument("--review", type=Path, default=Path("eval/second_dataset_review.json"))
    parser.add_argument("--details-directory", type=Path, default=Path("outputs/second_dataset"))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = manifest.get("second_dataset", manifest)
    directory = args.mapping_directory or args.manifest.parent
    issues = {"old": [], "new": []}
    records = {side: load_entry(entries[side], directory, args.cache_dir, issues[side]) for side in issues}
    comparison = compare(records["old"], records["new"])
    selected = sample_reversals(comparison)
    notes = json.loads(args.review.read_text(encoding="utf-8")) if args.review.exists() else {}
    notes_by_key = {row["key"]: row for row in notes.get("findings", [])}
    samples = []
    for finding in selected:
        checks = check_sample_text(finding)
        if not all(checks[name] for name in checks if name != "raw_swap"):
            raise AssertionError(f"Direct text verification failed: {finding.key}")
        samples.append({"key": finding.key, "classification": finding.classification,
                        "old_coordinates": coordinate(finding.old), "new_coordinates": coordinate(finding.new),
                        "text_checks": checks, "manual_review": notes_by_key.get(finding.key)})
    reviewed = sum(sample["manual_review"] is not None for sample in samples)
    by_transition = Counter()
    ambiguous_reasons = Counter(reason for finding in comparison.findings if finding.classification == "ambiguous" for reason in finding.reasons)
    prompt_sets = {side: {item.identity.prompt_hash for finding in comparison.findings for item in getattr(finding, side)} for side in issues}
    unmatched_overlap = {}
    for side, other in (("old", "new"), ("new", "old")):
        only = [finding for finding in comparison.findings if finding.classification == f"only_in_{side}"]
        present = sum(getattr(finding, side)[0].identity.prompt_hash in prompt_sets[other] for finding in only)
        unmatched_overlap[side] = {"keys_with_prompt_still_in_other_revision": present,
                                   "keys_with_prompt_absent_from_other_revision": len(only) - present}
    for finding in comparison.findings:
        if finding.classification == "reversed":
            old_file = finding.old[0].record.source.rsplit("/", 1)[-1].split("-00000")[0]
            new_file = finding.new[0].record.source.rsplit("/", 1)[-1].split("-00000")[0]
            by_transition[f"{old_file} -> {new_file}"] += 1
    result = {
        "dataset": "HuggingFaceH4/ultrafeedback_binarized", "inputs": entries,
        "scope": "train_prefs and test_prefs combined on each side; SFT and generation copies excluded",
        "comparison": comparison.summary(),
        "unparseable": {side: {"count": len(values), "examples": [asdict(row) for row in values[:5]]} for side, values in issues.items()},
        "reversal_split_transitions": dict(sorted(by_transition.items())),
        "ambiguity_reasons": dict(sorted(ambiguous_reasons.items())),
        "unmatched_prompt_overlap": unmatched_overlap,
        "review": {"seed": SEED, "population": "all reversed findings in sorted pair-key order",
                   "sample_size": len(samples), "sampling": "uniform random without replacement",
                   "manual_reviewed": reviewed,
                   "direct_text_checks_passed": len(samples),
                   "meaning": "Structural label-swap verification, not independent answer-quality assessment or an exhaustive recall estimate."},
        "sample": samples,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.details_directory.mkdir(parents=True, exist_ok=True)
    (args.details_directory / "review_sample.json").write_text(json.dumps([asdict(f) for f in selected], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.details_directory / "unparseable.json").write_text(json.dumps({side: [asdict(row) for row in values] for side, values in issues.items()}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"comparison": result["comparison"], "review": result["review"], "unparseable": result["unparseable"]}, indent=2))


if __name__ == "__main__":
    main()
