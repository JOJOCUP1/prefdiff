"""Validate and check a registry containing hashes and pinned sources only."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Iterable, Sequence

from .compare import Comparison, index_records
from .downstream import DownstreamFinding, DownstreamResult
from .loader import Record, UnparseableRow


def _is_hash(value: object, length: int) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{" + str(length) + "}", value) is not None


@dataclass(frozen=True)
class SourceRevision:
    repo_id: str
    revision: str

    def __post_init__(self) -> None:
        if not isinstance(self.repo_id, str) or not re.fullmatch(r"[\w.-]+/[\w.-]+", self.repo_id):
            raise ValueError("Registry sources require an owner/dataset ID")
        if not _is_hash(self.revision, 40):
            raise ValueError("Registry sources require full lowercase 40-character revision hashes")


@dataclass(frozen=True)
class RegistryEntry:
    key: str
    prompt_hash: str
    answer_hashes: tuple[str, str]
    old_chosen_hash: str
    new_chosen_hash: str
    old_source: SourceRevision
    new_source: SourceRevision

    def __post_init__(self) -> None:
        if not isinstance(self.answer_hashes, tuple) or len(self.answer_hashes) != 2:
            raise ValueError("Registry answer_hashes must contain two sorted distinct hashes")
        hashes = (self.key, self.prompt_hash, self.old_chosen_hash, self.new_chosen_hash, *self.answer_hashes)
        if any(not _is_hash(value, 64) for value in hashes):
            raise ValueError("Registry hashes must be lowercase SHA-256 digests")
        if self.answer_hashes[0] >= self.answer_hashes[1]:
            raise ValueError("Registry answer_hashes must contain two sorted distinct hashes")
        if {self.old_chosen_hash, self.new_chosen_hash} != set(self.answer_hashes):
            raise ValueError("Registry old and new choices must be opposite answers")
        expected = sha256(":".join((self.prompt_hash, *self.answer_hashes)).encode("ascii")).hexdigest()
        if self.key != expected:
            raise ValueError("Registry key does not agree with its prompt and answer hashes")
        if not isinstance(self.old_source, SourceRevision) or not isinstance(self.new_source, SourceRevision):
            raise ValueError("Registry entries require pinned old and new sources")


def validate_registry(entries: Iterable[RegistryEntry]) -> tuple[RegistryEntry, ...]:
    result = []
    keys = set()
    for entry in entries:
        if not isinstance(entry, RegistryEntry):
            raise ValueError("Registry entries must be RegistryEntry objects")
        if entry.key in keys:
            raise ValueError(f"Duplicate registry key: {entry.key}")
        keys.add(entry.key)
        result.append(entry)
    return tuple(sorted(result, key=lambda entry: entry.key))


def load_registry(path: str | Path) -> tuple[RegistryEntry, ...]:
    """Reject malformed entries, duplicate keys and unexpected raw-text fields."""
    entries = []
    fields = {"key", "prompt_hash", "answer_hashes", "old_chosen_hash", "new_chosen_hash", "old_source", "new_source"}
    with Path(path).open(encoding="utf-8-sig") as handle:
        for index, line in enumerate(handle):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                if not isinstance(row, dict) or set(row) != fields:
                    raise ValueError("Registry fields must contain hashes and pinned sources only")
                if not isinstance(row["answer_hashes"], list):
                    raise ValueError("Registry answer_hashes must be an array")
                for name in ("old_source", "new_source"):
                    if not isinstance(row[name], dict) or set(row[name]) != {"repo_id", "revision"}:
                        raise ValueError("Registry sources must contain only repo_id and revision")
                    row[name] = SourceRevision(**row[name])
                row["answer_hashes"] = tuple(row["answer_hashes"])
                entries.append(RegistryEntry(**row))
            except (TypeError, ValueError) as error:
                raise ValueError(f"{path}, row {index}: {error}") from error
    return validate_registry(entries)


def registry_from_comparison(
    comparison: Comparison, *, old_source: SourceRevision, new_source: SourceRevision,
) -> tuple[RegistryEntry, ...]:
    """Keep the identities of unambiguous reversals without retaining their text."""
    entries = []
    for finding in comparison.findings:
        if finding.classification != "reversed":
            continue
        old, new = finding.old[0].identity, finding.new[0].identity
        entries.append(RegistryEntry(
            finding.key, old.prompt_hash, tuple(sorted((old.chosen_hash, old.rejected_hash))),
            old.chosen_hash, new.chosen_hash, old_source, new_source,
        ))
    return validate_registry(entries)


def check_registry_records(
    records: Iterable[Record], entries: Iterable[RegistryEntry], *,
    unparseable: Sequence[UnparseableRow] = (),
) -> DownstreamResult:
    entries = validate_registry(entries)
    index = index_records(records)
    findings = {}
    for entry in entries:
        matches = tuple(index.by_key.get(entry.key, ()))
        reasons = ()
        if not matches:
            status = "not_present"
        elif len(matches) > 1:
            status = "ambiguous"
            reasons = ("duplicate_identity_downstream",) + (("tied_scores",) if any(row.record.tied_scores for row in matches) else ())
        elif matches[0].record.tied_scores:
            status = "ambiguous"
            reasons = ("tied_scores",)
        elif matches[0].identity.chosen_hash == entry.old_chosen_hash:
            status = "contains_old_orientation"
        elif matches[0].identity.chosen_hash == entry.new_chosen_hash:
            status = "contains_new_orientation"
        else:
            status = "ambiguous"
            reasons = ("registry_orientation_mismatch",)
        findings[entry.key] = DownstreamFinding(entry.key, status, matches, reasons)
    return DownstreamResult(findings, index.row_count, tuple(unparseable))
