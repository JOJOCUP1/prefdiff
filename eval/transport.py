"""Read explicitly selected CSV archive members for the downstream audit."""

from __future__ import annotations

import csv
import io
from pathlib import Path
import re
from urllib.parse import quote
import zipfile

from huggingface_hub import hf_hub_download

from eval.downstream import load_entry
from eval.run import verify_file
from prefdiff.loader import Record, UnparseableRow, _parse_row, load_mapping


def candidate_sources(entry: dict, files: list[str] | None = None) -> set[str]:
    selected = entry["files"] if files is None else files
    prefix = f"hf://datasets/{entry['repo_id']}@{entry['revision']}/"
    if entry.get("transport") == "zip_csv":
        return {prefix + filename + "#member=" + quote(entry["archive_members"][filename], safe="/")
                for filename in selected}
    return {prefix + filename for filename in selected}


def load_candidate(entry: dict, directory: Path, cache_dir: Path | None, issues: list[UnparseableRow]) -> list[Record]:
    if entry.get("transport") is None:
        return load_entry(entry, directory, cache_dir, issues)
    if entry["transport"] != "zip_csv":
        raise ValueError(f"Unsupported audit transport: {entry['transport']}")
    if not re.fullmatch(r"[0-9a-f]{40}", entry["revision"]):
        raise ValueError("Pinned datasets require a full lowercase 40-character commit hash")
    if not entry["files"] or len(set(entry["files"])) != len(entry["files"]):
        raise ValueError("Select distinct archive files")
    if set(entry["archive_members"]) != set(entry["files"]):
        raise ValueError("Select exactly one explicit CSV member per archive")
    mapping = load_mapping(directory / entry["mapping"])
    records = []
    for filename in entry["files"]:
        member = entry["archive_members"][filename]
        if not filename.endswith(".zip") or not member.endswith(".csv"):
            raise ValueError("zip_csv requires a ZIP file and a CSV member")
        path = Path(hf_hub_download(entry["repo_id"], filename, repo_type="dataset",
                                   revision=entry["revision"], cache_dir=cache_dir))
        verify_file(path, entry["sha256"][filename])
        source, = candidate_sources(entry, [filename])
        with zipfile.ZipFile(path) as archive:
            if archive.namelist().count(member) != 1:
                raise ValueError(f"Expected exactly one archive member named {member!r}")
            with archive.open(member) as binary:
                reader = csv.DictReader(io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""), strict=True)
                missing = set(mapping.columns) - set(reader.fieldnames or ())
                if missing:
                    raise ValueError(f"{source}: missing columns {sorted(missing)!r}")
                for index, row in enumerate(reader):
                    records.extend(_parse_row(row, mapping, source, index, issues))
    return records
