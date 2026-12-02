"""Locate reversed identities in a downstream dataset."""

from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Sequence

from .compare import Comparison, IndexedRecord, index_records
from .loader import Record, UnparseableRow

STATUSES = ("contains_old_orientation", "contains_new_orientation", "not_present", "ambiguous")


@dataclass(frozen=True)
class DownstreamFinding:
    key: str
    status: str
    matches: tuple[IndexedRecord, ...]
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class DownstreamResult:
    findings: dict[str, DownstreamFinding]
    parsed_rows: int
    unparseable: tuple[UnparseableRow, ...] = ()

    def summary(self) -> dict:
        counts = Counter(finding.status for finding in self.findings.values())
        return {
            "parsed_rows": self.parsed_rows,
            "unparseable_rows": len(self.unparseable),
            "counts": {status: counts[status] for status in STATUSES},
        }


def check_downstream(
    comparison: Comparison,
    records: Iterable[Record],
    *,
    unparseable: Sequence[UnparseableRow] = (),
) -> DownstreamResult:
    """Classify reversed keys among parsed rows; duplicate matches abstain."""
    index = index_records(records)
    findings = {}
    for finding in comparison.findings:
        if finding.classification != "reversed":
            continue
        matches = tuple(index.by_key.get(finding.key, ()))
        reasons = ()
        if not matches:
            status = "not_present"
        elif len(matches) > 1:
            status = "ambiguous"
            reasons = ("duplicate_identity_downstream",) + (("tied_scores",) if any(row.record.tied_scores for row in matches) else ())
        elif matches[0].record.tied_scores:
            status = "ambiguous"
            reasons = ("tied_scores",)
        elif matches[0].identity.orientation is None:
            status = "ambiguous"
            reasons = ("identical_answers",)
        elif matches[0].identity.orientation == finding.old[0].identity.orientation:
            status = "contains_old_orientation"
        else:
            status = "contains_new_orientation"
        findings[finding.key] = DownstreamFinding(finding.key, status, matches, reasons)
    return DownstreamResult(findings, index.row_count, tuple(unparseable))
