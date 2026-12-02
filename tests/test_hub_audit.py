from types import SimpleNamespace

from eval.hub_audit import select_files, describe_matches


def test_audit_keeps_all_shards_of_one_representation():
    info = SimpleNamespace(siblings=[SimpleNamespace(rfilename=p) for p in
        ["README.md", "state.json", "data/train-0.parquet", "data/test.parquet", "alternate.jsonl"]])
    files, reason = select_files(info)
    assert [f.rfilename for f in files] == ["data/train-0.parquet", "data/test.parquet"]
    assert "other representations excluded" in reason


def test_removal_only_is_distinct_from_corrected_labels_and_duplicates():
    row = {"source": "file", "row_index": 0}
    record = {}
    finding = {"status": "old", "change_type": "removed", "registry": "one", "old_coordinates": [row]}
    describe_matches(record, [finding, {**finding, "status": "ambiguous", "change_type": "corrected"}])
    assert record["removal_only"]
    assert record["old_by_change_type"] == {"removed": 1}
    describe_matches(record, [finding, {**finding, "change_type": "corrected"}])
    assert not record["removal_only"]
