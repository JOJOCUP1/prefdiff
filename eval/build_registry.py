"""Build the hash-only registry and verify its original downstream checks."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from eval.downstream import load_entry
from prefdiff import compare, check_registry
from prefdiff.registry import SourceRevision, registry_from_comparison, load_registry


def build(manifest_path: Path, output: Path, cache_dir: Path | None = None) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sources, rows = {}, {}
    for side in ("old", "new"):
        entry = manifest["datasets"][side]
        issues = []
        rows[side] = load_entry(entry, manifest_path.parent, cache_dir, issues)
        if issues:
            raise ValueError(f"Unparseable {side} reference rows")
        sources[side] = SourceRevision(entry["repo_id"], entry["revision"])
    registry = registry_from_comparison(compare(rows["old"], rows["new"]),
                                       old_source=sources["old"], new_source=sources["new"])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(asdict(entry), separators=(",", ":")) + "\n"
                              for entry in registry), encoding="utf-8")
    registry = load_registry(output)
    expected = json.loads(Path(__file__).with_name("original_downstreams.json").read_text(encoding="utf-8"))
    expected = {entry["repo_id"]: entry for entry in expected["datasets"]}
    results = []
    for entry in manifest["original_downstreams"].values():
        issues = []
        records = load_entry(entry, manifest_path.parent, cache_dir, issues)
        result = check_registry(records, registry=registry, unparseable=issues)
        if result.summary() != expected[entry["repo_id"]]["summary"]:
            raise AssertionError(f"Registry disagrees with prior audit: {entry['repo_id']}")
        results.append({"repo_id": entry["repo_id"], "revision": entry["revision"],
                        **result.summary()})
    return {"registry_entries": len(registry), "matches_previous_audit": True, "datasets": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("examples/manifest.json"))
    parser.add_argument("--output", type=Path, default=Path("registry/intel_orca_argilla.jsonl"))
    parser.add_argument("--cache-dir", type=Path)
    args = parser.parse_args()
    result = build(args.manifest, args.output, args.cache_dir)
    Path("eval/registry_validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
