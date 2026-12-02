"""Write portable summaries, coordinate tables, and a static comparison report."""

from __future__ import annotations

import csv
from dataclasses import asdict
from html import escape
import io
import json
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Mapping, Sequence

from .compare import Comparison, Finding, IndexedRecord

if TYPE_CHECKING:
    from .downstream import DownstreamResult
    from .loader import UnparseableRow
    from .registry import RegistryEntry


CLASS_LABELS = {
    "same_orientation": "Same orientation",
    "reversed": "Reversed",
    "only_in_old": "Only in old",
    "only_in_new": "Only in new",
    "ambiguous": "Ambiguous",
    "edited_and_reversed": "Edited and reversed (heuristic)",
    "edited_same": "Edited, same orientation (heuristic)",
}
DOWNSTREAM_LABELS = {
    "contains_old_orientation": "Old orientation in mix",
    "contains_new_orientation": "New orientation in mix",
    "not_present": "Not present in parsed mix",
    "ambiguous": "Ambiguous in mix",
}
REASON_LABELS = {
    "tied_scores": "The mapped scores are tied; no strict preference is inferred.",
    "fuzzy_exact_answer_anchor": "An unchanged answer anchors this heuristic match; the other answer is edited.",
    "fuzzy_ambiguous_candidates": "Multiple possible edited matches exist; no match was selected.",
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
    labels = []
    for value in values:
        if value.startswith("fuzzy_similarity:"):
            labels.append("Normalized edit similarity: " + value.split(":", 1)[1] + ". This is not a probability.")
        elif value.startswith("fuzzy_new_key:"):
            labels.append("New pair key: " + value.split(":", 1)[1])
        else:
            labels.append(REASON_LABELS.get(value, value))
    items = "".join(f"<li>{escape(value)}</li>" for value in labels)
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
        f'<div><h3>{escape(CLASS_LABELS[finding.classification])} pair {number:,}</h3><div class="key">{escape(finding.key)}</div></div>',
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
            (f'<p>Mapped scores: chosen {record.chosen_score}, rejected {record.rejected_score}. '
             'Answers are ordered by score in this view.</p>' if record.chosen_score is not None else ''),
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
            ("Findings" if any(name.startswith("edited_") for name in summary["counts"]) else "Pair keys", len(comparison.findings)),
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
    edited = [finding for finding in comparison.findings if finding.classification in {"edited_and_reversed", "edited_same"}]
    if edited:
        parts.append('</section><section id="edited"><h2>Edited matches (heuristic)</h2>'
                     '<p>These are approximate candidates, not exact reversals. Replacement pairs can resemble edits. '
                     'They are excluded from exact downstream and registry checks.</p>')
        shown_edited = edited[:reversed_limit]
        if reversed_limit is not None:
            parts.append(f'<p>Showing {len(shown_edited):,} of {len(edited):,} edited matches; summary counts include all.</p>')
        for number, finding in enumerate(shown_edited, 1):
            parts.append(_reversed_html(finding, number, None))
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


REGISTRY_LABELS = {
    "contains_old_orientation": "Old orientation",
    "contains_new_orientation": "New orientation",
    "not_present": "Not present among parsed rows",
    "ambiguous": "Ambiguous",
}
REGISTRY_CSV_FIELDS = (
    "key", "class", "reasons", "coordinates", "old_chosen_hash", "new_chosen_hash",
    "old_source", "new_source",
)


def _registry_entries(result: DownstreamResult, registry: Iterable[RegistryEntry]) -> dict[str, RegistryEntry]:
    from .registry import validate_registry

    entries = {entry.key: entry for entry in validate_registry(registry)}
    if entries.keys() != result.findings.keys():
        raise ValueError("Report registry keys must match the checked registry keys")
    return entries


def build_registry_summary(result: DownstreamResult, registry: Iterable[RegistryEntry]) -> dict:
    entries = _registry_entries(result, registry)
    sources = {(entry.old_source.repo_id, entry.old_source.revision,
                entry.new_source.repo_id, entry.new_source.revision) for entry in entries.values()}
    return {
        "registry_entries": len(entries), **result.summary(),
        "unparseable": [asdict(row) for row in result.unparseable],
        "registry_sources": [
            {"old": {"repo_id": old, "revision": old_revision},
             "new": {"repo_id": new, "revision": new_revision}}
            for old, old_revision, new, new_revision in sorted(sources)
        ],
    }


def render_registry_csv(result: DownstreamResult, registry: Iterable[RegistryEntry]) -> str:
    entries = _registry_entries(result, registry)
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=REGISTRY_CSV_FIELDS)
    writer.writeheader()
    for key, entry in entries.items():
        finding = result.findings[key]
        writer.writerow({
            "key": key, "class": finding.status, "reasons": ";".join(finding.reasons),
            "coordinates": json.dumps(_coordinates(finding.matches), ensure_ascii=False),
            "old_chosen_hash": entry.old_chosen_hash, "new_chosen_hash": entry.new_chosen_hash,
            "old_source": json.dumps(asdict(entry.old_source)), "new_source": json.dumps(asdict(entry.new_source)),
        })
    return output.getvalue()


def _registry_hashes(entry: RegistryEntry) -> str:
    return (f'<p class="key">Expected old chosen hash: <code>{escape(entry.old_chosen_hash)}</code></p>'
            f'<p class="key">Expected new chosen hash: <code>{escape(entry.new_chosen_hash)}</code></p>')


def _observed_row(item: IndexedRecord) -> str:
    record = item.record
    return (f'<div class="prompt"><h4>Observed prompt</h4>{_text(record.prompt, "prompt")}</div>'
            '<div class="answers"><div class="revision"><h4>Observed chosen answer</h4>'
            f'{_text(record.chosen, "chosen answer")}</div>'
            f'<div class="revision"><h4>Observed rejected answer</h4>{_text(record.rejected, "rejected answer")}</div></div>')


def render_registry_html(
    result: DownstreamResult, registry: Iterable[RegistryEntry], *, match_limit: int | None = None,
) -> str:
    if match_limit is not None and (not isinstance(match_limit, int) or match_limit < 0):
        raise ValueError("Matched-pair limit must be a nonnegative integer")
    entries = _registry_entries(result, registry)
    summary = build_registry_summary(result, entries.values())
    matched = [result.findings[key] for key in entries
               if result.findings[key].status in {"contains_old_orientation", "contains_new_orientation"}]
    shown = matched[:match_limit]
    sample_note = (
        f'<p><strong>Sample report: showing the first {len(shown):,} of {len(matched):,} matched pairs in pair-key order.</strong> '
        'Counts, absent keys, ambiguities and unparseable rows cover the complete check.</p>'
        if match_limit is not None else ""
    )
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
        f'<title>prefdiff registry check</title><style>{STYLE}</style></head><body><main>',
        '<header><h1>Known-reversal registry check</h1>',
        '<p>Exact matches to a registry of preference label changes.</p>', sample_note,
        '<p class="muted">The registry contains hashes, not source text. Answer text below comes only from the checked dataset. '
        'Old and new describe agreement with the pinned revisions; neither establishes objective answer quality. '
        'Row indexes are zero-based. Not present means no exact match among parsed rows.</p>',
        '<nav aria-label="Report sections"><a href="#matches">Matched pairs</a><a href="#absent">Absent keys</a>'
        '<a href="#ambiguous">Ambiguous pairs</a><a href="#unparseable">Unparseable rows</a></nav></header>',
        '<div class="summary-grid"><div class="panel"><h2>Registry summary</h2>',
        _summary_table([("Registry keys", len(entries)), ("Parsed rows", result.parsed_rows),
                        ("Unparseable rows", len(result.unparseable)),
                        *[(REGISTRY_LABELS[name], count) for name, count in summary["counts"].items()]]),
        '</div><div class="panel"><h2>Reference revisions</h2>',
    ]
    for source_pair in summary["registry_sources"]:
        for side, source in source_pair.items():
            parts.append(f'<p class="coordinate">{escape(side.title())}: <code>{escape(source["repo_id"])}@{escape(source["revision"])}</code></p>')
    if not summary["registry_sources"]:
        parts.append('<p>Empty registry.</p>')
    parts.append('</div></div><section id="matches"><h2>Matched pairs</h2>')
    if not matched:
        parts.append('<p>No unambiguous matched pairs.</p>')
    for number, finding in enumerate(shown, 1):
        parts += [
            f'<article class="pair" id="pair-{escape(finding.key)}"><div class="pair-title">',
            f'<div><h3>Matched pair {number:,}</h3><div class="key">{escape(finding.key)}</div></div>',
            f'<span class="badge {escape(finding.status)}">{escape(REGISTRY_LABELS[finding.status])}</span></div>',
            _coordinate_html(finding.matches), _registry_hashes(entries[finding.key]),
            _observed_row(finding.matches[0]), '</article>',
        ]
    parts.append('</section><section id="absent"><h2>Absent keys</h2>')
    absent = [key for key in entries if result.findings[key].status == "not_present"]
    if absent:
        parts.append(f'<details><summary>Show {len(absent):,} keys not present among parsed rows</summary><ul class="key">')
        parts.extend(f'<li><code>{escape(key)}</code></li>' for key in absent)
        parts.append('</ul></details>')
    else:
        parts.append('<p>No absent keys.</p>')
    parts.append('</section><section id="ambiguous"><h2>Ambiguous pairs</h2>')
    ambiguous = [result.findings[key] for key in entries if result.findings[key].status == "ambiguous"]
    if not ambiguous:
        parts.append('<p>No ambiguous pairs.</p>')
    for finding in ambiguous:
        parts += [f'<article class="exception"><h3>Ambiguous pair</h3><div class="key">{escape(finding.key)}</div>',
                  _messages(finding.reasons, "Reasons"), _registry_hashes(entries[finding.key])]
        for item in finding.matches:
            parts += [_coordinate_html([item]), '<details><summary>Show observed row</summary>', _observed_row(item), '</details>']
        parts.append('</article>')
    parts.append('</section><section id="unparseable"><h2>Unparseable rows</h2>')
    if result.unparseable:
        parts.append('<p>These rows did not produce identities and are excluded from matching.</p><div class="panel">'
                     '<table class="issue-table"><thead><tr><th>Coordinate</th><th>Reason</th></tr></thead><tbody>')
        for row in result.unparseable:
            parts.append(f'<tr><td><code>{escape(row.source)}</code> · row {row.row_index}</td><td>{escape(row.reason)}</td></tr>')
        parts.append('</tbody></table></div>')
    else:
        parts.append('<p>No unparseable rows.</p>')
    parts.append('</section><footer>Preference changes describe dataset labels; they do not establish answer quality. '
                 'This file is self-contained and makes no external requests.</footer></main></body></html>\n')
    return "\n".join(parts)


def write_registry_reports(
    result: DownstreamResult, registry: Iterable[RegistryEntry], *,
    json_path: str | Path | None = None, csv_path: str | Path | None = None,
    html_path: str | Path | None = None, match_limit: int | None = None,
) -> dict:
    """Write summaries and observed rows without inventing registry source text."""
    if match_limit is not None and (not isinstance(match_limit, int) or match_limit < 0):
        raise ValueError("Matched-pair limit must be a nonnegative integer")
    paths = [Path(path) for path in (json_path, csv_path, html_path) if path is not None]
    for index, path in enumerate(paths):
        if any(path.resolve() == other.resolve() or (path.exists() and other.exists() and path.samefile(other))
               for other in paths[:index]):
            raise ValueError("Report output paths must be distinct")
        if path.is_dir():
            raise ValueError(f"Report output is a directory: {path}")
    entries = _registry_entries(result, registry)
    summary = build_registry_summary(result, entries.values())
    outputs = []
    if json_path is not None:
        outputs.append((Path(json_path), json.dumps(summary, ensure_ascii=False, indent=2) + "\n"))
    if csv_path is not None:
        outputs.append((Path(csv_path), render_registry_csv(result, entries.values())))
    if html_path is not None:
        outputs.append((Path(html_path), render_registry_html(result, entries.values(), match_limit=match_limit)))
    for path, content in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            handle.write(content)
    return summary
