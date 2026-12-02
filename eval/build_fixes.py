"""Build typed, hash-only registries from checksum-verified source snapshots."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from huggingface_hub import hf_hub_download

from prefdiff.fixes import make_fix, load_index
from prefdiff.formats import adapt, read_rows, fingerprint_key, response_fingerprint, text_hash


def load_source(source, side, cache):
    rows, issues = [], []
    for filename in source["files"]:
        path = Path(hf_hub_download(source["repo_id"], filename, repo_type="dataset", revision=source["revision"], cache_dir=cache, token=False))
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != source["sha256"][filename]:
                raise ValueError(f"Checksum mismatch: {source['repo_id']}/{filename}")
        for index, row in read_rows(path, filename=filename):
            coord = {"source": side, "file": filename, "row_index": index}
            try:
                item = adapt(row)
            except ValueError as error:
                issues.append({**coord, "reason": str(error)})
            else:
                rows.append((item, coord, row))
    return rows, issues


def groups(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[key(row[0])].append(row)
    return result


def pair_key(item):
    fp = item.primary
    return fp["prompt_hash"], *sorted((fp["chosen_hash"], fp["rejected_hash"]))


def reversals(old, fixed):
    before, after = groups(old, pair_key), groups(fixed, pair_key)
    entries = []
    for key in sorted(before.keys() & after.keys()):
        if len(before[key]) != 1 or len(after[key]) != 1:
            continue
        a, b = before[key][0], after[key][0]
        if a[0].primary != b[0].primary:
            entries.append(make_fix("reversed", a[0].primary, b[0].primary, a[1], b[1]))
    return entries


def response_changes(old, fixed, change_type, *, exclude_prompts=()):
    before = groups(old, lambda item: item.primary["prompt_hash"])
    after = groups(fixed, lambda item: item.primary["prompt_hash"])
    entries, counts = [], Counter()
    for key, a_rows in before.items():
        if key in exclude_prompts:
            counts["already_reversed_prompt"] += 1
            continue
        b_rows = after.get(key, [])
        if not b_rows:
            counts["old_prompt_absent_no_lineage_claim"] += len(a_rows)
            continue
        if len(a_rows) != 1 or len(b_rows) != 1:
            counts["duplicate_prompt_rows_excluded"] += len(a_rows)
            continue
        a, b = a_rows[0], b_rows[0]
        a_fp = response_fingerprint(a[0].prompt, a[0].answer)
        b_fp = response_fingerprint(b[0].prompt, b[0].answer)
        if a_fp != b_fp:
            entries.append(make_fix(change_type, a_fp, b_fp, a[1], b[1]))
        else:
            counts["same_chosen_answer"] += 1
    counts["new_prompt_absent_from_old"] = sum(len(rows) for key, rows in after.items() if key not in before)
    return entries, dict(counts)


def write_registry(directory, name, entries, sources, evidence, description, license, notes):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (name + ".jsonl")
    ordered = sorted(entries, key=lambda value: value["id"])
    path.write_text("".join(json.dumps(value, separators=(",", ":")) + "\n" for value in ordered), encoding="utf-8")
    return {"id": name, "path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "entries": len(entries), "change_types": dict(Counter(e["change_type"] for e in entries)),
            "sources": sources, "evidence": evidence, "description": description, "source_licenses": license, "notes": notes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("examples/fixes.manifest.json"))
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("registry"))
    args = parser.parse_args(argv)
    manifest = json.loads(args.manifest.read_text())
    sources = manifest["sources"]
    registries, metrics = [], {}

    for name in ("orca", "ultrafeedback"):
        spec = manifest[name]
        old, old_issues = load_source(spec["old"], "old", args.cache_dir)
        fixed, fixed_issues = load_source(spec["fixed"], "fixed", args.cache_dir)
        entries = reversals(old, fixed)
        expected = 1966 if name == "orca" else 247
        if len(entries) != expected:
            raise ValueError(f"Existing {name} reversal count changed: {len(entries)}")
        notes = {"old_parseable": len(old), "fixed_parseable": len(fixed), "old_unparseable": len(old_issues), "fixed_unparseable": len(fixed_issues)}
        evidence = [f"https://huggingface.co/datasets/{spec['fixed']['repo_id']}/blob/{spec['fixed']['revision']}/README.md"]
        if name == "ultrafeedback":
            additions, diagnostics = response_changes(old, fixed, "chosen_changed", exclude_prompts={e["old"]["prompt_hash"] for e in entries})
            entries += additions
            notes.update(diagnostics)
            tqa = sources["truthfulqa/truthful_qa"]
            questions = set()
            for filename in tqa["files"]:
                path = Path(hf_hub_download(tqa["repo_id"], filename, repo_type="dataset", revision=tqa["revision"], cache_dir=args.cache_dir, token=False))
                with path.open("rb") as handle:
                    assert hashlib.file_digest(handle, "sha256").hexdigest() == tqa["sha256"][filename]
                questions.update(row["question"] for _, row in read_rows(path, filename=filename))
            before, after = groups(old, lambda item: item.primary["prompt_hash"]), groups(fixed, lambda item: item.primary["prompt_hash"])
            removed = []
            for key, values in before.items():
                if key not in after and len(values) == 1 and values[0][0].prompt in questions:
                    a = values[0]
                    removed.append(make_fix("removed", {"kind": "prompt", "prompt_hash": key}, None, a[1], None))
            entries += removed
            notes["verified_truthfulqa_removed"] = len(removed)
            notes["removal_scope"] = "Only unique old prompts absent from the new revision and literally present in the pinned TruthfulQA question set. Other absences are not assigned a cause."
            notes["truthfulqa_source"] = tqa
            evidence.append(f"https://huggingface.co/datasets/{spec['fixed']['repo_id']}/blob/{spec['fixed']['revision']}/create_dataset.py")
        registries.append(write_registry(args.output, name, entries, spec, evidence,
            "Published preference revision changes; re-rating is not independent answer-quality truth.", ["apache-2.0"] if name == "orca" else ["mit"], notes))
        metrics[name] = {"counts": registries[-1]["change_types"], "notes": notes}
        print(name, metrics[name]["counts"], flush=True)

    for name, old_repo, fixed_repo, kind in (
        ("alpaca", "tatsu-lab/alpaca", "yahma/alpaca-cleaned", "edited"),
        ("gsm8k", "openai/gsm8k", "madrylab/gsm8k-platinum", "corrected"),
    ):
        spec = {"old": sources[old_repo], "fixed": sources[fixed_repo]}
        old, a_issues = load_source(spec["old"], "old", args.cache_dir)
        fixed, b_issues = load_source(spec["fixed"], "fixed", args.cache_dir)
        entries, notes = response_changes(old, fixed, kind)
        notes.update(old_rows=len(old), fixed_rows=len(fixed), old_unparseable=len(a_issues), fixed_unparseable=len(b_issues))
        if name == "gsm8k":
            before, after = groups(old, lambda item: item.primary["prompt_hash"]), groups(fixed, lambda item: item.primary["prompt_hash"])
            for key, values in before.items():
                if key not in after and len(values) == 1:
                    a = values[0]
                    entries.append(make_fix("removed", a[0].primary, None, a[1], None))
            revised = {row[1]["row_index"] for row in fixed if row[2]["cleaning_status"] == "revised"}
            if {e["fixed_coordinate"]["row_index"] for e in entries if e["change_type"] == "corrected"} != revised:
                raise ValueError("GSM8K edited answers disagree with the published revised markers")
            notes["removal_scope"] = "Published full test-set cleaning removes questions; exact new question set is a subset of old. No training split removal is inferred."
        else:
            notes["skipped_scope"] = "Instruction/input edits and unmatched prompts have no reliable row lineage; no removal or corrected-label claim is made for them."
        evidence = [f"https://huggingface.co/datasets/{fixed_repo}/blob/{spec['fixed']['revision']}/README.md"]
        registries.append(write_registry(args.output, name, entries, spec, evidence,
            "Exact response changes on uniquely matched prompts.", ["cc-by-nc-4.0", "cc-by-4.0"] if name == "alpaca" else ["mit", "cc-by-sa-4.0"], notes))
        metrics[name] = {"counts": registries[-1]["change_types"], "notes": notes}
        print(name, metrics[name]["counts"], flush=True)

    spec = {"old": sources["cais/mmlu"], "fixed": sources["edinburgh-dawg/mmlu-redux-2.0"]}
    old, issues = load_source(spec["old"], "old", args.cache_dir)
    fixed, fixed_issues = load_source(spec["fixed"], "fixed", args.cache_dir)
    before = groups(old, lambda item: (item.primary["prompt_hash"], item.primary["choices_hash"]))
    fixed_groups = groups(fixed, lambda item: (item.primary["prompt_hash"], item.primary["choices_hash"]))
    entries, reasons = [], Counter()
    for b in fixed:
        key = b[0].primary["prompt_hash"], b[0].primary["choices_hash"]
        if b[2].get("error_type") != "wrong_groundtruth":
            reasons["annotation_without_unique_replacement"] += 1
            continue
        candidates = before.get(key, [])
        if len(candidates) != 1 or len(fixed_groups[key]) != 1:
            reasons["missing_or_duplicate_correspondence"] += 1
            continue
        a = candidates[0]
        original_annotation = adapt({k: v for k, v in b[2].items() if k != "error_type"}).primary
        if original_annotation != a[0].primary:
            reasons["original_annotation_mismatch"] += 1
            continue
        if a[0].primary == b[0].primary:
            reasons["unchanged_despite_marker"] += 1
            continue
        entries.append(make_fix("corrected", a[0].primary, b[0].primary, a[1], b[1]))
    notes = {"old_rows": len(old) + len(issues), "old_parseable": len(old), "old_unparseable": len(issues), "annotated_rows": len(fixed) + len(fixed_issues), "annotated_parseable": len(fixed), "annotation_unparseable": len(fixed_issues),
             "excluded_reasons": dict(reasons), "scope": "Redux 2.0; only wrong_groundtruth annotations naming one distinct existing choice. No removals inferred from the annotated subset."}
    evidence = [f"https://huggingface.co/datasets/{spec['fixed']['repo_id']}/blob/{spec['fixed']['revision']}/README.md"]
    registries.append(write_registry(args.output, "mmlu", entries, spec, evidence, "Explicit unambiguous alternative labels in MMLU-Redux 2.0.", ["mit", "cc-by-4.0"], notes))
    metrics["mmlu"] = {"counts": registries[-1]["change_types"], "notes": notes}
    print("mmlu", metrics["mmlu"]["counts"], flush=True)
    index = {"schema_version": 1, "normalization": "NFC and Python whitespace collapse", "registries": registries}
    index_path = args.output / "index.json"
    index_path.write_text(json.dumps(index, indent=2) + "\n")
    load_index(index_path)
    Path("eval/known_fixes.json").write_text(json.dumps(metrics, indent=2) + "\n")


if __name__ == "__main__":
    main()
