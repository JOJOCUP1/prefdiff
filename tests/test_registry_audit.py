from dataclasses import replace

from eval.audit_registry import summarize, markdown_table
from prefdiff import compare
from prefdiff.loader import Record, UnparseableRow
from prefdiff.registry import SourceRevision, registry_from_comparison


def test_registry_audit_preserves_split_scope():
    row = Record("question", "a", "b", "reference", 0)
    registry = registry_from_comparison(compare([row], [replace(row, chosen="b", rejected="a")]),
                                       old_source=SourceRevision("owner/old", "a" * 40),
                                       new_source=SourceRevision("owner/new", "b" * 40))
    entry = {"repo_id": "owner/mix", "revision": "c" * 40,
             "split_files": {"train": ["train.jsonl"], "test": ["test.jsonl"]}}
    prefix = f"hf://datasets/owner/mix@{'c' * 40}/"
    records = [replace(row, source=prefix + "train.jsonl", row_index=9)]
    issues = [UnparseableRow(prefix + "test.jsonl", 4, "bad answer")]
    result = summarize(records, issues, registry, entry)
    assert result["by_split"]["train"]["counts"]["contains_old_orientation"] == 1
    assert result["by_split"]["test"]["counts"]["not_present"] == 1
    assert result["by_split"]["test"]["unparseable_rows"] == 1
    assert result["examples"][0]["coordinates"][0]["row_index"] == 9
    assert "`test` | 1 | 0 | 0 | 1 | 0 | 1" in markdown_table([result])
