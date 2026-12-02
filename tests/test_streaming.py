import csv
from dataclasses import replace
from html.parser import HTMLParser
import json

import pytest

from prefdiff.compare import compare_records
from prefdiff.loader import ColumnMapping, Record
from prefdiff.streaming import compare_streaming, write_streaming_reports


def pair(prompt="p", chosen="a", rejected="b", source="rows.jsonl", index=0, **kwargs):
    return Record(prompt, chosen, rejected, source, index, **kwargs)


def test_streaming_matches_every_class_reason_note_and_coordinate(tmp_path):
    old = [pair("reverse"), pair("same", index=1), pair("removed", index=2), pair("duplicate", index=3),
           pair("duplicate", source="other.jsonl", index=0), pair("equal", "x", "x", index=5),
           pair("shared", "first", "second", index=6), pair("shared", "third", "fourth", index=7)]
    new = [replace(old[0], chosen="b", rejected="a", source="new.parquet", row_index=8), old[1],
           old[3], old[5], old[6], pair("added", index=9), old[7]]
    expected = compare_records(old, new)
    with compare_streaming(iter(old), iter(new), temp_dir=tmp_path) as actual:
        summary = actual.summary()
        assert {k: v for k, v in summary.items() if k != "unparseable_rows"} == expected.summary()
        assert tuple(actual.iter_findings()) == expected.findings
        assert actual.disk_bytes() > 0
        temporary = actual.directory
    assert not temporary.exists()


def test_streaming_normalization_scores_and_ties_match_in_memory():
    old = [pair("café", "a \t", "b"), pair("scored", chosen_score=1, rejected_score=2),
           pair("new tie"), pair("old tie", chosen_score=1, rejected_score=1)]
    new = [pair("cafe\u0301\n", "b", " a"), pair("scored", chosen_score=3, rejected_score=2),
           pair("new tie", chosen_score=5, rejected_score=5), pair("old tie")]
    with compare_streaming(old, new) as actual:
        assert tuple(actual.iter_findings()) == compare_records(old, new).findings


def test_streaming_preserves_large_integer_score_values():
    old = pair(chosen_score=10**100, rejected_score=10**100 - 1)
    with compare_streaming([old], [old]) as actual:
        finding, = actual.iter_findings()
        assert finding.old[0].record == old


def test_streaming_bad_rows_live_on_disk_and_optional_collector_is_explicit(tmp_path, monkeypatch):
    monkeypatch.setattr("prefdiff.streaming.BATCH_SIZE", 2)
    path = tmp_path / "rows.jsonl"
    path.write_text('{"prompt":"p","chosen":"a","rejected":"b"}\n' + '{"bad":true}\n' * 7)
    mapping = ColumnMapping("prompt", "chosen", "rejected")
    mirrored = []
    with compare_streaming(path, [], old_mapping=mapping, old_unparseable=mirrored) as actual:
        assert actual.summary()["unparseable_rows"] == {"old": 7, "new": 0}
        issues = list(actual.iter_issues("old"))
        assert [row["row_index"] for row in issues] == list(range(1, 8))
        assert len(mirrored) == 7
        write_streaming_reports(actual, json_path=tmp_path / "summary.json")
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary["unparseable"]["old"] == issues
    assert summary["old_rows"] == 1


def test_streaming_empty_and_one_sided_inputs():
    for old, new in (([], []), ([pair()], []), ([], [pair()])):
        with compare_streaming(old, new) as actual:
            assert tuple(actual.iter_findings()) == compare_records(old, new).findings


def test_streaming_full_context_distinguishes_earlier_messages(tmp_path):
    def messages(earlier, answer):
        return [{"role": "system", "content": earlier}, {"role": "user", "content": "p"}, {"role": "assistant", "content": answer}]
    old, new = tmp_path / "old.jsonl", tmp_path / "new.jsonl"
    old.write_text(json.dumps({"chosen": messages("old", "a"), "rejected": messages("old", "b")}))
    new.write_text(json.dumps({"chosen": messages("new", "b"), "rejected": messages("new", "a")}))
    mapping = ColumnMapping(None, "chosen", "rejected", "chat_last_turn")
    with compare_streaming(old, new, old_mapping=mapping, new_mapping=mapping, full_context=True) as actual:
        assert actual.summary()["counts"]["reversed"] == 0
        assert actual.summary()["counts"]["only_in_old"] == actual.summary()["counts"]["only_in_new"] == 1


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.attributes = [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes.extend(attrs)


def test_streaming_reports_sample_html_and_keep_all_csv_rows(tmp_path):
    old = [pair(f"<script>{i}</script>", source='<img src="https://bad.test">', index=i) for i in range(3)]
    new = [replace(row, chosen=row.rejected, rejected=row.chosen) for row in old]
    old += [pair("ambiguous", index=4), pair("ambiguous", index=5)]
    new += [pair("ambiguous", index=6)]
    with compare_streaming(old, new) as actual:
        summary = write_streaming_reports(actual, json_path=tmp_path / "summary.json", csv_path=tmp_path / "all.csv",
                                          html_path=tmp_path / "sample.html", html_limit=1)
    assert summary["counts"]["reversed"] == 3
    with (tmp_path / "all.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 4
    html = (tmp_path / "sample.html").read_text(encoding="utf-8")
    assert html.count('class="pair"') == 1
    assert 'class="exception"' in html and "row 5" in html
    parsed = Elements()
    parsed.feed(html)
    assert not {"script", "img", "iframe", "svg", "link"} & set(parsed.tags)
    assert all(value.startswith("#") for name, value in parsed.attributes if name in {"href", "src"})
    assert all(not name.startswith("on") for name, _ in parsed.attributes)


def test_streaming_limit_never_splits_duplicate_group():
    rows = [pair(index=i) for i in range(20)]
    with compare_streaming(rows, [rows[0]]) as actual:
        findings = list(actual.iter_findings(limit=1))
        assert len(findings) == 1 and len(findings[0].old) == 20


def test_streaming_invalid_memory_limit_has_clear_error():
    with pytest.raises(ValueError, match="memory limit"):
        with compare_streaming([], [], memory_limit="not-a-limit"):
            pass


def test_scale_generator_reorders_once_and_only_swaps_known_indices(tmp_path):
    import pyarrow.parquet as pq
    from eval.scale import generate, peak_rss_bytes

    metadata = generate(tmp_path, 200)
    old = pq.read_table(tmp_path / "old.parquet").to_pylist()
    new = pq.read_table(tmp_path / "new.parquet").to_pylist()
    assert metadata["expected_reversed"] == 3
    assert metadata["files"]["old"]["rows"] == metadata["files"]["new"]["rows"] == 200
    lookup = {row["prompt"]: row for row in old}
    assert len({row["prompt"] for row in new}) == 200
    assert [row["prompt"] for row in new] != [row["prompt"] for row in old]
    for row in new:
        original = lookup[row["prompt"]]
        index = int(original["id"].removeprefix("old-"))
        expected = (original["rejected"], original["chosen"]) if index % 97 == 0 else (original["chosen"], original["rejected"])
        assert (row["chosen"], row["rejected"]) == expected
        assert row["id"] != original["id"]
    assert peak_rss_bytes() > 0


def test_streaming_none_html_limit_keeps_default_sample(tmp_path):
    old = [pair(f"prompt {i}") for i in range(51)]
    new = [replace(row, chosen=row.rejected, rejected=row.chosen) for row in old]
    with compare_streaming(old, new) as actual:
        write_streaming_reports(actual, html_path=tmp_path / "sample.html", html_limit=None)
    html = (tmp_path / "sample.html").read_text(encoding="utf-8")
    assert html.count('class="pair"') == 50
    assert "Showing 50 of 51" in html
