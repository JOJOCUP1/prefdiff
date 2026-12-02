"""Write portable summaries, coordinate tables, and a static comparison report."""

from __future__ import annotations

import csv
from dataclasses import asdict
from html import escape
import io
import json
from pathlib import Path
from typing import TYPE_CHECKING, Mapping, Sequence

from .compare import Comparison, Finding, IndexedRecord

if TYPE_CHECKING:
    from .downstream import DownstreamResult
    from .loader import UnparseableRow


CLASS_LABELS = {
    "same_orientation": "Same orientation",
    "reversed": "Reversed",
    "only_in_old": "Only in old",
    "only_in_new": "Only in new",
    "ambiguous": "Ambiguous",
}
DOWNSTREAM_LABELS = {
    "contains_old_orientation": "Old orientation in mix",
    "contains_new_orientation": "New orientation in mix",
    "not_present": "Not present in parsed mix",
    "ambiguous": "Ambiguous in mix",
}
REASON_LABELS = {
    "duplicate_identity_old": "Pair key occurs more than once in the old revision.",
    "duplicate_identity_new": "Pair key occurs more than once in the new revision.",
    "duplicate_identity_downstream": "Pair key occurs more than once in the downstream mix.",
    "identical_answers": "Answers are identical after normalization.",
    "duplicate_prompt_old": "Prompt occurs more than once in the old revision; pair identity is checked separately.",
    "duplicate_prompt_new": "Prompt occurs more than once in the new revision; pair identity is checked separately.",
}
CSV_FIELDS = (
    "key", "class", "reasons", "notes", "old_coordinates", "new_coordinates",
    "downstream_status", "downstream_coordinates",
)


def _issues(
    downstream: DownstreamResult | None,
    unparseable: Mapping[str, Sequence[UnparseableRow]] | None,
) -> dict[str, Sequence[UnparseableRow]]:
    issues = {"old": (), "new": ()}
    if unparseable:
        issues.update(unparseable)
    if downstream is not None:
        issues["downstream"] = downstream.unparseable
    return issues


def build_summary(
    comparison: Comparison,
    *,
    downstream: DownstreamResult | None = None,
    unparseable: Mapping[str, Sequence[UnparseableRow]] | None = None,
) -> dict:
    """Include parse failures so excluded rows remain visible in JSON output."""
    issues = _issues(downstream, unparseable)
    summary = comparison.summary()
    summary["unparseable_rows"] = {side: len(rows) for side, rows in issues.items()}
    summary["unparseable"] = {side: [asdict(row) for row in rows] for side, rows in issues.items()}
    if downstream is not None:
        summary["downstream"] = downstream.summary()
    return summary


def _coordinates(rows: Sequence[IndexedRecord]) -> list[dict]:
    return [{"source": item.record.source, "row_index": item.record.row_index} for item in rows]


def render_csv(comparison: Comparison, *, downstream: DownstreamResult | None = None) -> str:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=CSV_FIELDS)
    writer.writeheader()
    for finding in comparison.findings:
        match = downstream.findings.get(finding.key) if downstream else None
        writer.writerow({
            "key": finding.key,
            "class": finding.classification,
            "reasons": ";".join(finding.reasons),
            "notes": ";".join(finding.notes),
            "old_coordinates": json.dumps(_coordinates(finding.old), ensure_ascii=False),
            "new_coordinates": json.dumps(_coordinates(finding.new), ensure_ascii=False),
            "downstream_status": match.status if match else "",
            "downstream_coordinates": json.dumps(_coordinates(match.matches) if match else [], ensure_ascii=False),
        })
    return output.getvalue()


STYLE = """
:root { color-scheme: light; font-family: system-ui, -apple-system, 'Segoe UI', sans-serif;
  color: #17283d; background: #f3f6fa; line-height: 1.55; }
* { box-sizing: border-box; }
body { margin: 0; }
main { max-width: 1280px; margin: auto; padding: 36px 28px 64px; }
header { margin-bottom: 28px; }
h1 { margin: 0 0 8px; font-size: 2rem; letter-spacing: -.025em; }
h2 { margin: 0 0 16px; font-size: 1.35rem; }
h3 { margin: 0 0 10px; font-size: 1.05rem; }
h4 { margin: 18px 0 8px; font-size: .9rem; }
p { margin: 8px 0; }
a { color: #245eb4; }
nav { display: flex; flex-wrap: wrap; gap: 20px; margin: 18px 0; }
.muted, .coordinate { color: #52657a; font-size: .85rem; }
.summary-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; }
.panel, .pair, .exception { background: white; border: 1px solid #d5deea; border-radius: 10px; padding: 22px; }
.panel { margin-bottom: 20px; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 7px 0; border-bottom: 1px solid #e8edf4; text-align: left; vertical-align: top; }
th { font-weight: 500; }
td.count { text-align: right; font-variant-numeric: tabular-nums; font-weight: 650; }
section { margin-top: 30px; }
.pair, .exception { margin: 16px 0; }
.pair-title { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 10px; }
.key { font-size: .75rem; color: #607087; overflow-wrap: anywhere; }
.badge { display: inline-block; border-radius: 5px; background: #eef2f7; color: #40536a;
  border: 1px solid #d4dfeb; padding: 4px 9px; font-size: .78rem; font-weight: 650; }
.contains_old_orientation { color: #923d26; background: #fff1e9; border-color: #efc8b7; }
.contains_new_orientation { color: #1a6250; background: #eaf6f1; border-color: #c2e0d4; }
.ambiguous { color: #72521f; background: #fff8e6; border-color: #e8d8a9; }
.prompt { padding: 16px; background: #f1f5fb; border-radius: 6px; margin: 16px 0; }
.answers { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 20px; }
.revision { min-width: 0; padding: 16px; border: 1px solid #dce5ef; border-radius: 6px; }
.text { white-space: pre-wrap; overflow-wrap: anywhere; font-family: inherit; margin: 0; font-size: .92rem; }
.coordinate { overflow-wrap: anywhere; margin: 8px 0; }
code { font-family: ui-monospace, Consolas, monospace; overflow-wrap: anywhere; }
details { border: 1px solid #d8e2ed; border-radius: 5px; background: #fafcff; }
summary { cursor: pointer; padding: 10px 12px; color: #245eb4; font-size: .85rem; }
details > .text { padding: 0 12px 12px; }
.notes { padding-left: 20px; color: #52657a; font-size: .83rem; }
.issue-table { overflow-wrap: anywhere; }
.issue-table th, .issue-table td { padding: 10px; }
.issue-table th { font-weight: 650; }
.issue-table td:first-child { width: 13%; }
.issue-table td:nth-child(2) { width: 48%; }
footer { color: #52657a; margin-top: 28px; font-size: .85rem; }
@media (max-width: 720px) { main { padding: 22px 14px; } .answers { grid-template-columns: 1fr; }
  .panel, .pair, .exception { padding: 16px; } .issue-table th, .issue-table td { padding: 6px; } }
@media print { :root { background: white; } main { max-width: none; padding: 0; }
  .pair { break-inside: avoid; } nav { display: none; } }
"""


def _text(value: str, label: str) -> str:
    content = f'<div class="text">{escape(value)}</div>'
    if len(value) > 800:
        return f'<details><summary>Show {escape(label)} ({len(value):,} characters)</summary>{content}</details>'
    return content


def _coordinate_html(rows: Sequence[IndexedRecord]) -> str:
    if not rows:
        return '<p class="coordinate">No matching row.</p>'
    return "".join(
        f'<p class="coordinate"><code>{escape(item.record.source)}</code> · row {item.record.row_index}</p>'
        for item in rows
    )


def _messages(values: Sequence[str], label: str) -> str:
    if not values:
        return ""
    items = "".join(f"<li>{escape(REASON_LABELS.get(value, value))}</li>" for value in values)
    return f'<p class="muted">{escape(label)}</p><ul class="notes">{items}</ul>'


def _summary_table(rows: Sequence[tuple[str, int]]) -> str:
    return '<table><tbody>' + "".join(
        f'<tr><th scope="row">{escape(label)}</th><td class="count">{count:,}</td></tr>'
        for label, count in rows
    ) + "</tbody></table>"


def _reversed_html(finding: Finding, number: int, downstream: DownstreamResult | None) -> str:
    match = downstream.findings.get(finding.key) if downstream else None
    status = match.status if match else "not_checked"
    badge = DOWNSTREAM_LABELS.get(status, "Downstream not checked")
    parts = [
        f'<article class="pair" id="pair-{escape(finding.key)}">',
        '<div class="pair-title">',
        f'<div><h3>Reversed pair {number:,}</h3><div class="key">{escape(finding.key)}</div></div>',
        f'<span class="badge {escape(status)}">{escape(badge)}</span></div>',
        '<div class="prompt"><h4>Prompt</h4>',
        _text(finding.old[0].record.prompt, "prompt"),
        '</div><div class="answers">',
    ]
    for label, rows in (("Old revision", finding.old), ("New revision", finding.new)):
        record = rows[0].record
        parts += [
            f'<div class="revision"><h3>{label}</h3>',
            _coordinate_html(rows),
            '<h4>Chosen answer</h4>', _text(record.chosen, "chosen answer"),
            '<h4>Rejected answer</h4>', _text(record.rejected, "rejected answer"), '</div>',
        ]
    parts += ['</div>', _messages(finding.notes, "Notes")]
    if match is not None:
        parts.append('<h4>Downstream source</h4>')
        parts.append(_coordinate_html(match.matches))
        parts.append(_messages(match.reasons, "Downstream reasons"))
    parts.append('</article>')
    return "".join(parts)


def render_html(
    comparison: Comparison,
    *,
    downstream: DownstreamResult | None = None,
    unparseable: Mapping[str, Sequence[UnparseableRow]] | None = None,
    reversed_limit: int | None = None,
) -> str:
    if reversed_limit is not None and (not isinstance(reversed_limit, int) or reversed_limit < 0):
        raise ValueError("Reversed-pair limit must be a nonnegative integer")
    summary = build_summary(comparison, downstream=downstream, unparseable=unparseable)
    issues = _issues(downstream, unparseable)
    issue_count = sum(len(rows) for rows in issues.values())
    reversed_findings = sorted(
        (finding for finding in comparison.findings if finding.classification == "reversed"),
        key=lambda finding: finding.key,
    )
    shown_findings = reversed_findings[:reversed_limit]
    sample_note = (
        f'<p><strong>Sample report: showing the first {len(shown_findings):,} of '
        f'{len(reversed_findings):,} reversed pairs in pair-key order.</strong> '
        'Summary counts and the ambiguity/unparseable sections cover the full comparison.</p>'
        if reversed_limit is not None else ""
    )
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
        '<title>prefdiff · Preference comparison</title>',
        f'<style>{STYLE}</style></head><body><main>',
        '<header><h1>Preference comparison</h1>',
        '<p>Exact preference reversals between two dataset revisions.</p>',
        sample_note,
        '<p class="muted">Matching uses Unicode NFC and whitespace normalization. Source row indexes are zero-based. '
        'Each prompt is shown once, from the old revision. Text is preserved as loaded.</p>',
        '<nav aria-label="Report sections"><a href="#reversed">Reversed pairs</a>'
        '<a href="#ambiguous">Ambiguous pairs</a><a href="#unparseable">Unparseable rows</a></nav></header>',
        '<div class="summary-grid"><div class="panel"><h2>Comparison summary</h2>',
        _summary_table([
            ("Old parsed rows", comparison.old_rows), ("New parsed rows", comparison.new_rows),
            ("Pair keys", len(comparison.findings)),
            *[(CLASS_LABELS[name], count) for name, count in summary["counts"].items()],
            ("Unparseable rows", issue_count),
        ]), '</div>',
    ]
    if downstream is not None:
        downstream_summary = downstream.summary()
        parts += [
            '<div class="panel"><h2>Downstream check</h2>',
            _summary_table([
                ("Parsed mix rows", downstream.parsed_rows),
                ("Unparseable mix rows", len(downstream.unparseable)),
                *[(DOWNSTREAM_LABELS[name], count) for name, count in downstream_summary["counts"].items()],
            ]),
            '<p class="muted">Statuses cover reversed keys only. Not present means no exact match among parsed rows. '
            'Old orientation means the mix retains the preference from the old revision.</p></div>',
        ]
    parts += ['</div><section id="reversed"><h2>Reversed pairs</h2>']
    if not reversed_findings:
        parts.append('<p>No reversed pairs.</p>')
    for number, finding in enumerate(shown_findings, 1):
        parts.append(_reversed_html(finding, number, downstream))
    parts.append('</section><section id="ambiguous"><h2>Ambiguous pairs</h2>')
    ambiguous_findings = [f for f in comparison.findings if f.classification == "ambiguous"]
    ambiguous_downstream = [f for f in downstream.findings.values() if f.status == "ambiguous"] if downstream else []
    if not ambiguous_findings and not ambiguous_downstream:
        parts.append('<p>No ambiguous pairs.</p>')
    for finding in ambiguous_findings:
        parts += [
            '<article class="exception">',
            f'<h3>Ambiguous pair</h3><div class="key">{escape(finding.key)}</div>',
            _messages(finding.reasons, "Reasons"), _messages(finding.notes, "Notes"),
            '<h4>Old coordinates</h4>', _coordinate_html(finding.old),
            '<h4>New coordinates</h4>', _coordinate_html(finding.new), '</article>',
        ]
    for finding in ambiguous_downstream:
        parts += [
            '<article class="exception"><h3>Ambiguous downstream matches</h3>',
            f'<div class="key">{escape(finding.key)}</div>',
            _messages(finding.reasons, "Reasons"),
            '<h4>Downstream coordinates</h4>', _coordinate_html(finding.matches), '</article>',
        ]
    parts.append('</section><section id="unparseable"><h2>Unparseable rows</h2>')
    if issue_count:
        parts.append('<p>These rows did not produce identities and are excluded from matching.</p>')
        parts.append('<div class="panel"><table class="issue-table"><thead><tr>'
                     '<th scope="col">Input</th><th scope="col">Coordinate</th><th scope="col">Reason</th></tr></thead><tbody>')
        for side, rows in issues.items():
            for row in rows:
                parts.append(
                    f'<tr><td>{escape(side)}</td><td><code>{escape(row.source)}</code> · row {row.row_index}</td>'
                    f'<td>{escape(row.reason)}</td></tr>'
                )
        parts.append('</tbody></table></div>')
    else:
        parts.append('<p>No unparseable rows.</p>')
    parts.append('</section><footer>Preference changes describe dataset labels; they do not establish answer quality. '
                 'This file is self-contained and makes no external requests.</footer></main></body></html>\n')
    return "\n".join(parts)


def write_reports(
    comparison: Comparison,
    *,
    json_path: str | Path | None = None,
    csv_path: str | Path | None = None,
    html_path: str | Path | None = None,
    downstream: DownstreamResult | None = None,
    unparseable: Mapping[str, Sequence[UnparseableRow]] | None = None,
    reversed_limit: int | None = None,
) -> dict:
    """Write selected reports from the same comparison and return its summary."""
    if reversed_limit is not None and (not isinstance(reversed_limit, int) or reversed_limit < 0):
        raise ValueError("Reversed-pair limit must be a nonnegative integer")
    paths = [Path(path).resolve() for path in (json_path, csv_path, html_path) if path is not None]
    if len(paths) != len(set(paths)):
        raise ValueError("Report output paths must be distinct")
    summary = build_summary(comparison, downstream=downstream, unparseable=unparseable)
    outputs = []
    if json_path is not None:
        outputs.append((Path(json_path), json.dumps(summary, ensure_ascii=False, indent=2) + "\n"))
    if csv_path is not None:
        outputs.append((Path(csv_path), render_csv(comparison, downstream=downstream)))
    if html_path is not None:
        outputs.append((Path(html_path), render_html(comparison, downstream=downstream, unparseable=unparseable, reversed_limit=reversed_limit)))
    for path, content in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            handle.write(content)
    return summary
