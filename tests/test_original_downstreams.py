from dataclasses import replace

from eval.original_downstreams import summarize_candidate
from prefdiff.compare import compare_records, index_records
from prefdiff.loader import Record, UnparseableRow


def test_original_downstream_counts_separate_train_from_test():
    entry = {"repo_id": "owner/mix", "revision": "a" * 40, "split_files": {"train": ["train.jsonl"], "test": ["test.jsonl"]}}
    base = f"hf://datasets/{entry['repo_id']}@{entry['revision']}/"
    old = [Record("p", "a", "b", "old", 0), Record("q", "c", "d", "old", 1)]
    new = [replace(record, chosen=record.rejected, rejected=record.chosen) for record in old]
    records = [replace(old[0], source=base + "train.jsonl"), replace(old[1], source=base + "test.jsonl")]
    issues = [UnparseableRow(base + "test.jsonl", 2, "bad turn")]
    result = summarize_candidate(compare_records(old, new), index_records(old), records, issues, entry)
    assert result["summary"]["counts"]["contains_old_orientation"] == 2
    assert result["by_split"]["train"]["counts"]["contains_old_orientation"] == 1
    assert result["by_split"]["test"]["unparseable_rows"] == 1
    assert result["total_source_rows"] == 3
    assert result["matches_any_original_key"] == 2
    assert result["distinct_original_keys"] == 2


def test_duplicate_downstream_key_is_not_counted_as_unique_old_match():
    entry = {"repo_id": "owner/mix", "revision": "a" * 40, "split_files": {"train": ["train.jsonl"]}}
    source = f"hf://datasets/{entry['repo_id']}@{entry['revision']}/train.jsonl"
    old = Record("p", "a", "b", "old", 0)
    new = replace(old, chosen="b", rejected="a")
    records = [replace(old, source=source), replace(old, source=source, row_index=1)]
    result = summarize_candidate(compare_records([old], [new]), index_records([old]), records, [], entry)
    assert result["summary"]["counts"]["ambiguous"] == 1
    assert result["summary"]["counts"]["contains_old_orientation"] == 0
    assert result["matches_any_original_key"] == 2
    assert result["distinct_original_keys"] == 1
