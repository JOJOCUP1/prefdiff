import json

import pytest

pytest.importorskip("duckdb")
import pyarrow as pa
import pyarrow.parquet as pq

from baseline import run as baseline
from prefdiff.compare import compare_records
from prefdiff.loader import ColumnMapping, Record


def record(prompt, chosen="yes", rejected="no", row_index=0):
    return Record(prompt, chosen, rejected, "fixture", row_index)


@pytest.mark.parametrize("old,new", [
    ([record("p")], [record("p", "no", "yes")]),
    ([record("p"), record("q")], [record("q"), record("p")]),
    ([record("p"), record("p", "third", "fourth", 1)], [record("p", "no", "yes")]),
    ([record("p")], [record("p", "edited", "yes")]),
    ([record("p")], []),
    ([], [record("p")]),
    ([], []),
    ([record("p", "same", "same")], [record("p", "same", "same")]),
    ([record("p"), record("p", row_index=1)], [record("p", "no", "yes")]),
    ([record("p")], [record("p", "no", "yes"), record("p", "edited", "answer", 1)]),
    ([record("Cafe\u0301\u001c question", " yes\u00a0here ", " no\u3000there")],
     [record("Café question", "no there", "yes here")]),
])
def test_sql_matches_all_python_classifications(old, new):
    expected = {finding.key: finding.classification for finding in compare_records(old, new).findings}
    with baseline.connect_records(old, new) as connection:
        baseline.prepare(connection)
        assert baseline.compare(connection) == expected


def test_sql_normalizes_every_python_whitespace_character():
    whitespace = "".join(chr(codepoint) for codepoint in range(0x110000) if chr(codepoint).isspace())
    old = [record(f"{whitespace}prompt{whitespace}two{whitespace}", f"yes{whitespace}answer", "no")]
    new = [record("prompt two", "no", "yes answer")]
    expected = {finding.key: finding.classification for finding in compare_records(old, new).findings}
    assert list(expected.values()) == ["reversed"]
    with baseline.connect_records(old, new) as connection:
        baseline.prepare(connection)
        assert baseline.compare(connection) == expected


def test_sql_reverses_unique_pair_under_repeated_prompt():
    old = [record("p"), record("p", "another", "answer", 1)]
    new = [record("p", "no", "yes"), record("p", "another", "answer", 1)]
    expected = {finding.key: finding.classification for finding in compare_records(old, new).findings}
    assert sorted(expected.values()) == ["reversed", "same_orientation"]
    with baseline.connect_records(old, new) as connection:
        baseline.prepare(connection)
        assert baseline.compare(connection) == expected


def test_sql_reads_mapped_jsonl_and_parquet(tmp_path):
    old_path = tmp_path / "old's.jsonl"
    new_path = tmp_path / "new.parquet"
    old_path.write_text(json.dumps({"question": "p", "answer": "yes", "bad": "no", "status": "ignored"}) + "\n", encoding="utf-8")
    pq.write_table(pa.Table.from_pylist([{"input": "p", "chosen": "no", "rejected": "yes", "original_chosen": "unused"}]), new_path)
    result = baseline.run(old_path, new_path, ColumnMapping("question", "answer", "bad"), ColumnMapping("input", "chosen", "rejected"))
    assert list(result.values()) == ["reversed"]


def test_sql_reads_snapshot_symlinks(tmp_path):
    blob = tmp_path / "blobhash"
    blob.write_text('{"prompt":"p","chosen":"a","rejected":"b"}\n', encoding="utf-8")
    snapshot = tmp_path / "train.jsonl"
    try:
        snapshot.symlink_to(blob)
    except OSError:
        pytest.skip("Symlink creation is unavailable")
    mapping = ColumnMapping("prompt", "chosen", "rejected")
    assert list(baseline.run(snapshot, snapshot, mapping, mapping).values()) == ["same_orientation"]
