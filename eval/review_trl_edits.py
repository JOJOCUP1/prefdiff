"""Review every TRL Alpaca edit match against pinned source rows."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from prefdiff.fixes import load_index
from prefdiff.formats import adapt, fingerprint_key, read_rows, resolve_inputs
from prefdiff.identity import normalize


def edit_shape(old, fixed):
    """Describe literal differences, without deciding answer quality."""
    old, fixed = normalize(old), normalize(fixed)
    if fixed == '"' + old + '"':
        return "outer_quotes_added"
    if old == fixed + "." or fixed == old + ".":
        return "terminal_period_changed"
    quotes = str.maketrans("", "", "\"'\u2018\u2019\u201c\u201d")
    if old != fixed and old.translate(quotes) == fixed.translate(quotes):
        return "quotation_marks_changed"
    if fixed == "Here is the list of the requested items: " + old:
        return "prefatory_line_added"
    return "wording_or_content_rewrite"


def verified_rows(spec, cache):
    for path, source, name in resolve_inputs(spec["repo_id"], revision=spec["revision"], files=spec["files"],
                                             cache_dir=cache, local_files_only=True):
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != spec["sha256"][name]:
                raise ValueError("Pinned source checksum mismatch")
        for index, row in read_rows(path, filename=name):
            yield {"source": source, "file": name, "row_index": index}, row


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path)
    args = parser.parse_args(argv)
    audit = json.loads(Path("eval/hub_audit.json").read_text())
    target = next(r for r in audit["datasets"] if r["repo_id"] == "trl-lib/ultrafeedback_binarized")
    catalog = {meta["id"]: (meta, entries) for meta, entries in load_index("registry/index.json")}
    alpaca, entries = catalog["alpaca"]
    ultra, uf_entries = catalog["ultrafeedback"]
    old_lookup = {fingerprint_key(e["old"]): e for e in entries}
    uf_lookup = defaultdict(list)
    for e in uf_entries:
        for side in ("old", "fixed"):
            if e[side] is not None:
                uf_lookup[fingerprint_key(e[side])].append((side, e["id"]))
    target_pairs, uf_counts, matches = Counter(), Counter(), []
    for coordinate, row in verified_rows(target, args.cache_dir):
        item = adapt(row)
        pair = fingerprint_key(item.primary)
        target_pairs[pair] += 1
        for fp in item.fingerprints():
            key = fingerprint_key(fp)
            for side, fix_id in uf_lookup.get(key, []):
                uf_counts[side, fix_id] += 1
            if key in old_lookup:
                matches.append((old_lookup[key], coordinate, pair, item.answer))
    if len(matches) != 15 or len({e["id"] for e, *_ in matches}) != 15:
        raise ValueError("The pinned set of 15 unique edit matches changed")
    wanted_pairs = {pair for _, _, pair, _ in matches}
    h4_pairs, h4_coordinates = Counter(), defaultdict(list)
    for coordinate, row in verified_rows(ultra["sources"]["fixed"], args.cache_dir):
        pair = fingerprint_key(adapt(row).primary)
        h4_pairs[pair] += 1
        if pair in wanted_pairs:
            h4_coordinates[pair].append(coordinate)
    if target_pairs != h4_pairs:
        raise ValueError("TRL and the fixed H4 revision differ in normalized preference identities")
    source_rows = {}
    for side in ("old", "fixed"):
        wanted = {(e[side + "_coordinate"]["file"], e[side + "_coordinate"]["row_index"]) for e, *_ in matches}
        source_rows[side] = {(c["file"], c["row_index"]): adapt(row) for c, row in verified_rows(alpaca["sources"][side], args.cache_dir)
                             if (c["file"], c["row_index"]) in wanted}
    reviewed = []
    for entry, coordinate, pair, answer in sorted(matches, key=lambda match: match[0]["id"]):
        answers = {}
        for side in ("old", "fixed"):
            c = entry[side + "_coordinate"]
            item = source_rows[side][c["file"], c["row_index"]]
            if item.primary != entry[side]:
                raise ValueError("Alpaca source row disagrees with its registry fingerprint")
            answers[side] = item.answer
        if normalize(answer) != normalize(answers["old"]):
            raise ValueError("Target chosen answer differs from the original Alpaca answer")
        reviewed.append({"fix_id": entry["id"], "change_type": entry["change_type"], "registry": "alpaca",
            "target_coordinate": coordinate, "h4_fixed_coordinates": h4_coordinates[pair],
            "old_coordinate": entry["old_coordinate"], "fixed_coordinate": entry["fixed_coordinate"],
            "old": entry["old"], "fixed": entry["fixed"], "edit_shape": edit_shape(**answers)})
    result = {"target": {k: target[k] for k in ("repo_id", "revision", "files", "sha256")},
        "alpaca_sources": alpaca["sources"], "h4_fixed": ultra["sources"]["fixed"],
        "registry_sha256": hashlib.sha256(Path("registry/index.json").read_bytes()).hexdigest(),
        "target_rows": sum(target_pairs.values()), "h4_fixed_rows": sum(h4_pairs.values()),
        "same_normalized_preference_multiset": True,
        "ultrafeedback_old_matches": sum(n for (side, _), n in uf_counts.items() if side == "old"),
        "ultrafeedback_fixed_matches": sum(n for (side, _), n in uf_counts.items() if side == "fixed"),
        "edit_shapes": dict(Counter(r["edit_shape"] for r in reviewed)), "reviewed_matches": reviewed}
    Path("eval/trl_edits.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in {"target", "alpaca_sources", "h4_fixed", "reviewed_matches"}}, indent=2))


if __name__ == "__main__":
    main()
