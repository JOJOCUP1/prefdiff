"""Write reviewable copies using verified replacements from pinned sources."""

from collections import defaultdict
from copy import deepcopy
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

from .doctor import doctor, default_registry_index
from .fixes import load_index
from .formats import adapt, read_rows, resolve_inputs, text_hash, csv_member


def replacement_rows(needed, cache_dir):
    from huggingface_hub import hf_hub_download
    result = {}
    grouped = defaultdict(list)
    for metadata, entry in needed:
        coord = entry["fixed_coordinate"]
        if coord:
            source = metadata["sources"]["fixed"]
            grouped[(source["repo_id"], source["revision"], coord["file"], source["sha256"][coord["file"]])].append(entry)
    for (repo, revision, filename, checksum), entries in grouped.items():
        path = Path(hf_hub_download(repo, filename, repo_type="dataset", revision=revision, cache_dir=cache_dir, token=False))
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != checksum:
                raise ValueError("Replacement source checksum mismatch")
        requested = {e["fixed_coordinate"]["row_index"] for e in entries}
        rows = {index: row for index, row in read_rows(path, filename=filename) if index in requested}
        for entry in entries:
            row = rows.get(entry["fixed_coordinate"]["row_index"])
            if row is None or entry["fixed"] not in adapt(row).fingerprints():
                raise ValueError("Replacement row does not match the registered fixed version")
            result[entry["id"]] = row
    return result


def repair_row(row, entry, replacement=None, mapping=None):
    current = adapt(row, mapping=mapping)
    if entry["old"] not in current.fingerprints():
        raise ValueError("Input changed since the doctor check")
    if "label" in row and ("messages" in row or {"prompt", "completion"} <= row.keys()):
        raise ValueError("Unary labeled preferences need a reviewed update across positive and negative rows")
    if entry["change_type"] == "removed":
        return None
    value = deepcopy(row)
    if entry["change_type"] == "reversed":
        if current.primary["kind"] != "preference":
            raise ValueError("Reversal needs a complete preference pair")
        chosen, rejected = current.mapping.chosen, current.mapping.rejected
        if current.mapping.chosen_score is not None or any(name in row for name in ("chosen_score", "rejected_score", "score_chosen", "score_rejected", "rating_chosen", "rating_rejected")):
            raise ValueError("Scored preferences need a reviewed score update")
        if isinstance(value[chosen], list) and value[chosen][:-1] != value[rejected][:-1]:
            raise ValueError("Chosen and rejected chat histories differ")
        value[chosen], value[rejected] = value[rejected], value[chosen]
    else:
        target = adapt(replacement)
        if current.format == "alpaca":
            if "text" in row:
                raise ValueError("Rendered text column needs a format-specific rewrite alongside output")
            value["output"] = target.answer
        elif current.format.startswith("response:"):
            if any(name in row for name in ("answer_only", "answer_zh", "answer_zh-cn", "text")):
                raise ValueError("Companion answer or rendered text columns need a reviewed rewrite")
            value[current.format.split(":")[2]] = target.answer
        elif current.format == "messages":
            value["messages"][-1]["content"] = target.answer
        elif current.format.startswith("multiple_choice") and "error_type" not in row:
            choices = row.get("choices", row.get("options"))
            if choices is None and current.format == "multiple_choice_columns":
                choices = [row["option_" + letter] for letter in "abcd"]
            labels = choices.get("label") if isinstance(choices, dict) else None
            texts = choices["text"] if isinstance(choices, dict) else choices
            indices = [i for i, text in enumerate(texts) if text_hash(text) == text_hash(target.answer)]
            if len(indices) != 1:
                raise ValueError("Replacement choice is absent or ambiguous")
            index = indices[0]
            original = value["answer"]
            if labels is not None:
                value["answer"] = labels[index]
            elif isinstance(original, int):
                value["answer"] = index
            elif original.strip() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" and len(original.strip()) == 1:
                value["answer"] = chr(ord("A") + index)
            elif original.strip().isdigit():
                value["answer"] = str(index)
            else:
                value["answer"] = texts[index]
        else:
            raise ValueError("No safe replacement rule for this row format; a chosen-answer change does not determine the rejected answer")
    if entry["fixed"] not in adapt(value, mapping=mapping).fingerprints():
        raise ValueError("Proposed row does not match the registered replacement")
    return value


def write_copy(source, destination, replacements, filename):
    suffix = Path(filename).suffix.lower()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".jsonl":
        with source.open(encoding="utf-8-sig") as inp, destination.open("w", encoding="utf-8", newline="") as out:
            for index, line in enumerate(inp):
                if index not in replacements:
                    out.write(line)
                elif replacements[index] is not None:
                    out.write(json.dumps(replacements[index], ensure_ascii=False) + "\n")
        return
    rows = [replacements.get(i, row) for i, row in read_rows(source, filename=filename)
            if i not in replacements or replacements[i] is not None]
    if suffix == ".json":
        destination.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif suffix == ".zip":
        with zipfile.ZipFile(source) as archive:
            member = csv_member(archive)
            fields = next(csv.reader(io.StringIO(archive.read(member).decode("utf-8-sig"))))
            buffer = io.StringIO(newline="")
            writer = csv.DictWriter(buffer, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
            with zipfile.ZipFile(destination, "w") as output:
                for item in archive.infolist():
                    output.writestr(item, buffer.getvalue().encode("utf-8") if item.filename == member.filename else archive.read(item))
    elif suffix == ".csv":
        with source.open(encoding="utf-8-sig", newline="") as handle:
            fields = next(csv.reader(handle))
        with destination.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    else:
        import pyarrow as pa
        import pyarrow.ipc as ipc
        import pyarrow.parquet as pq
        stream = False
        if suffix == ".parquet":
            schema = pq.read_schema(source)
        else:
            with pa.memory_map(str(source), "r") as handle:
                try:
                    schema = ipc.open_stream(handle).schema
                    stream = True
                except pa.ArrowInvalid:
                    handle.seek(0)
                    schema = ipc.open_file(handle).schema
        table = pa.Table.from_pylist(rows, schema=schema)
        if suffix == ".parquet":
            pq.write_table(table, destination)
        else:
            with (ipc.new_stream if stream else ipc.new_file)(str(destination), schema) as writer:
                writer.write_table(table)


def propose(dataset, *, output_dir, registry_index=None, revision=None, files=None, cache_dir=None, mapping=None, include_removals=False, replacements_loader=replacement_rows):
    from .loader import load_mapping
    output_dir = Path(output_dir).resolve()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError("Proposal directory must be new or empty")
    index = Path(registry_index or default_registry_index())
    result = doctor(dataset, registry_index=index, revision=revision, files=files, cache_dir=cache_dir, mapping=mapping)
    inputs = resolve_inputs(dataset, revision=revision, files=files, cache_dir=cache_dir)
    catalog = {e["id"]: (meta, e) for meta, entries in load_index(index) for e in entries}
    candidates, skipped = defaultdict(list), []
    for finding in result.findings:
        if finding["status"] == "old":
            if finding["change_type"] == "removed" and not include_removals:
                skipped.append({"fix_id": finding["fix_id"], "reason": "Source-specific removal needs --include-removals after reviewing applicability"})
                continue
            coord = finding["old_coordinates"][0]
            candidates[(coord["source"], coord["row_index"])].append(catalog[finding["fix_id"]])
        elif finding["status"] in {"ambiguous", "both"}:
            skipped.append({"fix_id": finding["fix_id"], "reason": finding["status"]})
    unique = {key: values[0] for key, values in candidates.items() if len(values) == 1}
    skipped += [{"source": key[0], "row_index": key[1], "reason": "Multiple registered changes overlap"} for key, values in candidates.items() if len(values) != 1]
    needed = [value for value in unique.values() if value[1]["change_type"] not in {"removed", "reversed"}]
    replacements = replacements_loader(needed, cache_dir)
    mapped = load_mapping(mapping) if mapping is not None else None
    plans, changed = [], []
    for path, source, name in inputs:
        destination = (output_dir / name).resolve()
        if not destination.is_relative_to(output_dir) or destination in result.input_paths + result.registry_paths or destination.exists():
            raise ValueError("Proposal output would overwrite a protected path")
        edits = {}
        for index_, row in read_rows(path, filename=name):
            candidate = unique.get((source, index_))
            if candidate:
                metadata, entry = candidate
                try:
                    edits[index_] = repair_row(row, entry, replacements.get(entry["id"]), mapped)
                except ValueError as error:
                    skipped.append({"source": source, "row_index": index_, "reason": str(error)})
                else:
                    changed.append({"source": source, "row_index": index_, "registry": metadata["id"], "fix_id": entry["id"], "change_type": entry["change_type"], "evidence": metadata.get("evidence", [])})
        plans.append((path, destination, edits, name))
    reserved = {output_dir / "proposal.json", output_dir / "PR.md"}
    if any(p[1] in reserved for p in plans):
        raise ValueError("Input filename conflicts with proposal metadata")
    for path, destination, edits, name in plans:
        write_copy(path, destination, edits, name)
    output_dir.mkdir(parents=True, exist_ok=True)
    payload = {"dataset": str(dataset), "revision": revision, "changed_rows": len(changed), "changes": changed, "skipped": skipped,
               "unparseable": result.unparseable, "files": [name for _, _, _, name in plans]}
    (output_dir / "proposal.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    evidence = sorted({url for item in changed for url in item["evidence"]})
    (output_dir / "PR.md").write_text(f"Update {len(changed):,} exact registered row versions\n\n"
        f"This proposed copy updates {len(changed):,} rows in `{dataset}` at `{revision or 'local input'}` to the cited published versions. "
        "All other rows and columns are preserved; serialization and compression may change. "
        "This is a source-relative update, not an independent answer-quality judgment. Preference re-rating does not establish objective correctness.\n\n"
        f"{len(skipped):,} ambiguous, conflicting or unsupported changes were left for review. "
        "The attached proposal.json records every changed coordinate and registry identity. Please review source suitability and licenses before merging.\n\n"
        + "\n".join(evidence) + "\n", encoding="utf-8")
    return payload
