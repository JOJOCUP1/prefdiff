import csv
from dataclasses import replace
from html import escape
from html.parser import HTMLParser
import json

import pytest

from prefdiff.compare import compare_records
from prefdiff.downstream import check_downstream
from prefdiff.loader import Record, UnparseableRow
from prefdiff.report import build_summary, render_html, write_reports


def row(prompt, chosen="yes", rejected="no", source="old.jsonl", index=0):
    return Record(prompt, chosen, rejected, source, index)


@pytest.fixture
def comparison():
    old = [row("reversed prompt"), row("unchanged prompt", index=1), row("removed prompt", index=2),
           row("duplicate pair", index=3), row("duplicate pair", index=4)]
    new = [row("reversed prompt", "no", "yes", "new.parquet", 7),
           row("unchanged prompt", source="new.parquet", index=8), row("added prompt", source="new.parquet", index=9),
           row("duplicate pair", source="new.parquet", index=10)]
    return compare_records(old, new)


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.attributes = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes.extend(attrs)


def test_three_reports_share_counts_and_preserve_every_finding(tmp_path, comparison):
    downstream = check_downstream(comparison, [row("reversed prompt", source="mix.parquet", index=13)])
    issue = UnparseableRow("broken.jsonl", 4, "chosen must be a string")
    summary = write_reports(comparison, json_path=tmp_path / "summary.json", csv_path=tmp_path / "findings.csv",
                            html_path=tmp_path / "report.html", downstream=downstream, unparseable={"old": [issue]})
    assert json.loads((tmp_path / "summary.json").read_text(encoding="utf-8")) == summary
    assert summary["counts"] == {"same_orientation": 1, "reversed": 1, "only_in_old": 1, "only_in_new": 1, "ambiguous": 1}
    assert summary["unparseable"]["old"] == [{"source": "broken.jsonl", "row_index": 4, "reason": "chosen must be a string"}]
    assert summary["downstream"]["counts"]["contains_old_orientation"] == 1
    with (tmp_path / "findings.csv").open(encoding="utf-8", newline="") as handle:
        records = list(csv.DictReader(handle))
    assert len(records) == len(comparison.findings)
    assert {record["key"] for record in records} == {finding.key for finding in comparison.findings}
    reversed_row, = [record for record in records if record["class"] == "reversed"]
    assert json.loads(reversed_row["old_coordinates"]) == [{"source": "old.jsonl", "row_index": 0}]
    assert json.loads(reversed_row["new_coordinates"]) == [{"source": "new.parquet", "row_index": 7}]
    assert reversed_row["downstream_status"] == "contains_old_orientation"
    assert json.loads(reversed_row["downstream_coordinates"]) == [{"source": "mix.parquet", "row_index": 13}]
    ambiguous, = [record for record in records if record["class"] == "ambiguous"]
    assert len(json.loads(ambiguous["old_coordinates"])) == 2
    assert ambiguous["reasons"] == "duplicate_identity_old"
    assert "duplicate_prompt_old" in ambiguous["notes"]
    assert all(record["downstream_status"] == "" for record in records if record["class"] != "reversed")
    html = (tmp_path / "report.html").read_text(encoding="utf-8")
    assert html.count('class="pair"') == 1
    assert "reversed prompt" in html and "Old orientation in mix" in html
    assert "broken.jsonl" in html and "chosen must be a string" in html


def test_html_escapes_all_untrusted_text_and_has_no_external_resources():
    prompt = '<script>alert("prompt")</script>& café'
    source = '<img src="https://example.test/track">'
    old = row(prompt, '<svg onload="alert(1)">', 'safe & sound', source)
    new = replace(old, chosen=old.rejected, rejected=old.chosen, source='new" onclick="bad')
    comparison = compare_records([old], [new])
    issue = UnparseableRow('<iframe src="https://example.test/">', 8, '<script>issue</script>')
    html = render_html(comparison, unparseable={"new": [issue]})
    assert html.count(escape(prompt)) == 1
    assert escape(old.chosen) in html and escape(source) in html
    assert escape(issue.source) in html and escape(issue.reason) in html
    parsed = Elements()
    parsed.feed(html)
    assert not {"script", "img", "iframe", "svg", "link"} & set(parsed.tags)
    assert "style" in parsed.tags
    assert all(value.startswith("#") for name, value in parsed.attributes if name in {"href", "src"})
    assert all(not name.startswith("on") for name, _ in parsed.attributes)
    assert "default-src 'none'" in html


def test_long_text_is_collapsed_without_truncating():
    prompt = "Long prompt " * 100
    answer = "Long answer & detail " * 100
    old = row(prompt, answer, "short")
    new = replace(old, chosen=old.rejected, rejected=old.chosen)
    html = render_html(compare_records([old], [new]))
    parsed = Elements()
    parsed.feed(html)
    assert parsed.tags.count("details") == 3
    assert not any(name == "open" for name, _ in parsed.attributes)
    assert html.count(escape(prompt)) == 1
    assert html.count(escape(answer)) == 2


def test_downstream_unparseable_rows_are_audited(comparison):
    issue = UnparseableRow("mix.parquet", 99, "missing final assistant message")
    downstream = check_downstream(comparison, [], unparseable=[issue])
    summary = build_summary(comparison, downstream=downstream)
    assert summary["unparseable_rows"]["downstream"] == 1
    assert summary["unparseable"]["downstream"][0]["row_index"] == 99
    html = render_html(comparison, downstream=downstream)
    assert "Not present in parsed mix" in html
    assert "no exact match among parsed rows" in html
    assert "missing final assistant message" in html


def test_ambiguous_downstream_matches_are_listed_at_the_end(comparison):
    downstream = check_downstream(comparison, [row("reversed prompt", source="mix", index=4),
                                              row("reversed prompt", "no", "yes", "mix", 5)])
    html = render_html(comparison, downstream=downstream)
    ending = html.split('<section id="ambiguous">', 1)[1]
    assert "Ambiguous downstream matches" in ending
    assert "row 4" in ending and "row 5" in ending


def test_notes_do_not_become_ambiguity_reasons(tmp_path):
    old = [row("same prompt"), row("same prompt", "third", "fourth", index=1)]
    new = [replace(old[0], chosen="no", rejected="yes"), old[1]]
    comparison = compare_records(old, new)
    write_reports(comparison, csv_path=tmp_path / "out.csv")
    with (tmp_path / "out.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert {record["class"] for record in rows} == {"reversed", "same_orientation"}
    assert all(record["reasons"] == "" for record in rows)
    assert all(record["notes"] == "duplicate_prompt_old;duplicate_prompt_new" for record in rows)


def test_empty_report_has_explicit_empty_sections():
    html = render_html(compare_records([], []))
    assert "No reversed pairs." in html
    assert "No ambiguous pairs." in html
    assert "No unparseable rows." in html


def test_reports_are_deterministic(tmp_path, comparison):
    path = tmp_path / "nested" / "report.html"
    write_reports(comparison, html_path=path)
    first = path.read_bytes()
    write_reports(comparison, html_path=path)
    assert path.read_bytes() == first


def test_report_paths_must_be_distinct(tmp_path, comparison):
    path = tmp_path / "same.txt"
    with pytest.raises(ValueError, match="must be distinct"):
        write_reports(comparison, json_path=path, html_path=path)
    assert not path.exists()


def test_html_sample_keeps_full_summary_and_exceptions(tmp_path):
    old = [row(f"prompt {index}", index=index) for index in range(60)]
    new = [replace(record, chosen=record.rejected, rejected=record.chosen) for record in old]
    old.append(row("equal answers", "same", "same", index=60))
    new.append(old[-1])
    comparison = compare_records(old, new)
    downstream = check_downstream(comparison, [])
    issue = UnparseableRow("mix.jsonl", 100, "missing assistant")
    paths = {name: tmp_path / f"report.{name}" for name in ("json", "csv", "html")}
    summary = write_reports(
        comparison, json_path=paths["json"], csv_path=paths["csv"], html_path=paths["html"],
        downstream=downstream, unparseable={"old": [issue]}, reversed_limit=50,
    )
    html = paths["html"].read_text(encoding="utf-8")
    assert html.count('class="pair"') == 50
    assert "first 50 of 60 reversed pairs in pair-key order" in html
    assert "Summary counts and the ambiguity/unparseable sections cover the full comparison" in html
    assert '<th scope="row">Reversed</th><td class="count">60</td>' in html
    assert '<th scope="row">Not present in parsed mix</th><td class="count">60</td>' in html
    assert html.count('class="exception"') == 1
    assert "missing assistant" in html
    reversed_keys = [finding.key for finding in comparison.findings if finding.classification == "reversed"]
    for key in reversed_keys[:50]:
        assert f'id="pair-{key}"' in html
    for key in reversed_keys[50:]:
        assert f'id="pair-{key}"' not in html
    assert summary["counts"]["reversed"] == 60
    assert json.loads(paths["json"].read_text()) == summary
    with paths["csv"].open(encoding="utf-8", newline="") as handle:
        assert len(list(csv.DictReader(handle))) == 61


def test_zero_limit_shows_summary_without_claiming_no_reversals(comparison):
    html = render_html(comparison, reversed_limit=0)
    assert 'class="pair"' not in html
    assert "first 0 of 1 reversed pairs" in html
    assert "No reversed pairs." not in html


@pytest.mark.parametrize("limit", [-1, 1.5])
def test_invalid_html_limit_does_not_write_outputs(tmp_path, comparison, limit):
    with pytest.raises(ValueError, match="nonnegative integer"):
        render_html(comparison, reversed_limit=limit)
    path = tmp_path / "summary.json"
    with pytest.raises(ValueError, match="nonnegative integer"):
        write_reports(comparison, json_path=path, reversed_limit=limit)
    assert not path.exists()
