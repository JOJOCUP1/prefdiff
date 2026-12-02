"""Classify every pair key once without guessing duplicate matches."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterable

from .identity import Identity, identify
from .loader import Record

CLASSES = ("same_orientation", "reversed", "only_in_old", "only_in_new", "ambiguous")


@dataclass(frozen=True)
class IndexedRecord:
    record: Record
    identity: Identity


@dataclass
class DatasetIndex:
    by_key: dict[str, list[IndexedRecord]]
    prompt_counts: dict[str, int]
    row_count: int


@dataclass(frozen=True)
class Finding:
    key: str
    classification: str
    old: tuple[IndexedRecord, ...]
    new: tuple[IndexedRecord, ...]
    reasons: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Comparison:
    findings: tuple[Finding, ...]
    old_rows: int
    new_rows: int

    @property
    def reversed_keys(self) -> set[str]:
        return {f.key for f in self.findings if f.classification == "reversed"}

    def summary(self) -> dict:
        counts = Counter(f.classification for f in self.findings)
        classes = CLASSES + tuple(name for name in ("edited_same", "edited_and_reversed") if counts[name])
        return {
            "old_rows": self.old_rows,
            "new_rows": self.new_rows,
            "pair_keys": len(self.findings),
            "counts": {name: counts[name] for name in classes},
            "ambiguous_old_rows": sum(len(f.old) for f in self.findings if f.classification == "ambiguous"),
            "ambiguous_new_rows": sum(len(f.new) for f in self.findings if f.classification == "ambiguous"),
        }


def index_records(records: Iterable[Record]) -> DatasetIndex:
    by_key: dict[str, list[IndexedRecord]] = defaultdict(list)
    prompt_counts: Counter[str] = Counter()
    row_count = 0
    for record in records:
        identity = identify(record)
        by_key[identity.key].append(IndexedRecord(record, identity))
        prompt_counts[identity.prompt_hash] += 1
        row_count += 1
    return DatasetIndex(dict(by_key), dict(prompt_counts), row_count)


def compare_indexes(old: DatasetIndex, new: DatasetIndex) -> Comparison:
    findings = []
    for key in sorted(old.by_key.keys() | new.by_key.keys()):
        old_rows = tuple(old.by_key.get(key, ()))
        new_rows = tuple(new.by_key.get(key, ()))
        representative = (old_rows or new_rows)[0].identity
        reasons = []
        notes = []
        if old.prompt_counts.get(representative.prompt_hash, 0) > 1:
            notes.append("duplicate_prompt_old")
        if new.prompt_counts.get(representative.prompt_hash, 0) > 1:
            notes.append("duplicate_prompt_new")
        if len(old_rows) > 1:
            reasons.append("duplicate_identity_old")
        if len(new_rows) > 1:
            reasons.append("duplicate_identity_new")
        if representative.chosen_hash == representative.rejected_hash:
            reasons.append("identical_answers")
        if any(row.record.tied_scores for row in old_rows + new_rows):
            reasons.append("tied_scores")
        if reasons:
            classification = "ambiguous"
        elif not old_rows:
            classification = "only_in_new"
        elif not new_rows:
            classification = "only_in_old"
        elif old_rows[0].identity.orientation == new_rows[0].identity.orientation:
            classification = "same_orientation"
        else:
            classification = "reversed"
        findings.append(Finding(key, classification, old_rows, new_rows, tuple(reasons), tuple(notes)))
    return Comparison(tuple(findings), old.row_count, new.row_count)


def compare_records(old: Iterable[Record], new: Iterable[Record]) -> Comparison:
    return compare_indexes(index_records(old), index_records(new))

