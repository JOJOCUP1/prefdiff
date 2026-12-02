"""Validated typed fingerprints of published dataset changes."""

import hashlib
import json
from pathlib import Path
import re

from .formats import fingerprint_key

KINDS = {"prompt": {"prompt_hash"}, "response": {"prompt_hash", "answer_hash"},
         "preference": {"prompt_hash", "chosen_hash", "rejected_hash"},
         "multiple_choice": {"prompt_hash", "choices_hash", "answer_hash"}}
CHANGE_TYPES = {"reversed", "chosen_changed", "edited", "corrected", "removed"}


def validate_fingerprint(value):
    if not isinstance(value, dict) or value.get("kind") not in KINDS:
        raise ValueError("Unknown fingerprint kind")
    expected = KINDS[value["kind"]]
    if set(value) != expected | {"kind"} or any(not isinstance(value[k], str) or not re.fullmatch(r"[0-9a-f]{64}", value[k]) for k in expected):
        raise ValueError("Fingerprints contain only typed SHA-256 hashes")


def make_fix(change_type, old, fixed, old_coordinate, fixed_coordinate):
    value = {"change_type": change_type, "old": old, "fixed": fixed,
             "old_coordinate": old_coordinate, "fixed_coordinate": fixed_coordinate}
    value["id"] = fingerprint_key(value)
    validate_fix(value)
    return value


def validate_fix(value):
    fields = {"id", "change_type", "old", "fixed", "old_coordinate", "fixed_coordinate"}
    if not isinstance(value, dict) or set(value) != fields or value["change_type"] not in CHANGE_TYPES:
        raise ValueError("Unexpected known-fix fields or change type")
    validate_fingerprint(value["old"])
    if value["change_type"] == "removed":
        if value["fixed"] is not None or value["fixed_coordinate"] is not None:
            raise ValueError("Removed entries have no replacement row")
    else:
        validate_fingerprint(value["fixed"])
        if value["old"] == value["fixed"] or value["old"]["kind"] != value["fixed"]["kind"]:
            raise ValueError("Replacement must change the same fingerprint kind")
    for side in ("old", "fixed"):
        coord = value[side + "_coordinate"]
        if coord is None and side == "fixed" and value["change_type"] == "removed":
            continue
        if not isinstance(coord, dict) or set(coord) != {"source", "file", "row_index"}:
            raise ValueError("Coordinates require source, file and row_index")
        if coord["source"] != side or not isinstance(coord["file"], str) or Path(coord["file"]).is_absolute() or ".." in Path(coord["file"]).parts:
            raise ValueError("Invalid source coordinate")
        if type(coord["row_index"]) is not int or coord["row_index"] < 0:
            raise ValueError("Row index must be nonnegative")
    if value["id"] != fingerprint_key({k: v for k, v in value.items() if k != "id"}):
        raise ValueError("Fix ID does not match its content")


def load_index(path):
    path = Path(path).resolve()
    index = json.loads(path.read_text(encoding="utf-8"))
    if index.get("schema_version") != 1 or not isinstance(index.get("registries"), list):
        raise ValueError("Unsupported registry index")
    result, registry_ids = [], set()
    for item in index["registries"]:
        if item["id"] in registry_ids:
            raise ValueError("Duplicate registry ID")
        registry_ids.add(item["id"])
        data_path = (path.parent / item["path"]).resolve()
        if not data_path.is_relative_to(path.parent):
            raise ValueError("Registry path escapes index directory")
        blob = data_path.read_bytes()
        if hashlib.sha256(blob).hexdigest() != item["sha256"]:
            raise ValueError("Registry checksum mismatch")
        for source in item["sources"].values():
            if not re.fullmatch(r"[\w.-]+/[\w.-]+", source["repo_id"]) or not re.fullmatch(r"[0-9a-f]{40}", source["revision"]):
                raise ValueError("Registry sources must be pinned Hub repositories")
            if set(source["files"]) != set(source["sha256"]):
                raise ValueError("Every source file requires a checksum")
            if any(not re.fullmatch(r"[0-9a-f]{64}", digest) for digest in source["sha256"].values()):
                raise ValueError("Invalid source checksum")
        entries, ids = [], set()
        for line in blob.decode("utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            validate_fix(entry)
            if entry["id"] in ids:
                raise ValueError("Duplicate fix ID")
            ids.add(entry["id"])
            for side in ("old", "fixed"):
                coord = entry[side + "_coordinate"]
                if coord is not None and coord["file"] not in item["sources"][side]["files"]:
                    raise ValueError("Coordinate file is outside pinned source files")
            entries.append(entry)
        if len(entries) != item["entries"]:
            raise ValueError("Registry entry count mismatch")
        result.append((item, entries))
    return result
