import hashlib

import pytest

pytest.importorskip("duckdb")

from eval.run import audit_answer_key, resolve_data, verify_file
from prefdiff.compare import compare_indexes, index_records
from prefdiff.loader import ColumnMapping, Record


MAPPING = ColumnMapping("prompt", "chosen", "rejected")


def row(prompt, status="swapped", original_chosen="yes", original_rejected="no", **changes):
    answers = (original_rejected, original_chosen) if status == "swapped" else (original_chosen, original_rejected)
    return {"prompt": prompt, "chosen": answers[0], "rejected": answers[1], "original_chosen": original_chosen, "original_rejected": original_rejected, "status": status, **changes}


def audit(rows, old_records=None):
    if old_records is None:
        old_records = [Record(r["prompt"], r["original_chosen"], r["original_rejected"], "old", i) for i, r in enumerate(rows)]
    new_records = [Record(r["prompt"], r["chosen"], r["rejected"], "new", i) for i, r in enumerate(rows)]
    old, new = index_records(old_records), index_records(new_records)
    return audit_answer_key(old, new, compare_indexes(old, new), rows, MAPPING, "new")


def test_eligible_and_full_marker_recall_are_separate():
    rows = [row("unique"), row("duplicate"), row("duplicate", "unchanged"), row("tie", "tie", "same", " same")]
    metrics, disagreements, exclusions = audit(rows)
    assert metrics["precision"] == 1
    assert metrics["recall"] == 0.5
    assert metrics["eligible_recall"] == 1
    assert metrics["eligible_pairs"] == 1
    assert metrics["ambiguous_old_rows"] == metrics["ambiguous_new_rows"] == 3
    assert len(disagreements) == 1
    assert disagreements[0]["new_row_index"] == 1
    assert "duplicate_identity" in disagreements[0]["reasons"]
    assert len(exclusions) == 3


def test_repeated_prompt_with_distinct_answers_remains_eligible():
    rows = [row("p"), row("p", "unchanged", "another", "answer")]
    metrics, disagreements, exclusions = audit(rows)
    assert metrics["eligible_pairs"] == 2
    assert metrics["detected_reversals"] == 1
    assert metrics["precision"] == metrics["recall"] == 1
    assert metrics["ambiguous_old_rows"] == metrics["ambiguous_new_rows"] == 0
    assert disagreements == exclusions == []


def test_marker_disagreement_is_not_silently_excluded():
    metrics, disagreements, _ = audit([row("p", chosen="yes", rejected="no")])
    assert metrics["eligible_pairs"] == 1
    assert metrics["false_negatives"] == 1
    assert metrics["marker_inconsistencies"] == 1
    assert not disagreements[0]["marker_consistent"]


def test_unmarked_reversal_is_a_false_positive():
    metrics, disagreements, _ = audit([row("p", "unchanged", chosen="no", rejected="yes")])
    assert metrics["false_positives"] == 1
    assert metrics["precision"] == 0
    assert metrics["recall"] is None
    assert len(disagreements) == 1


def test_edited_pair_is_excluded_and_counted_as_unmatched():
    metrics, disagreements, exclusions = audit([row("p", chosen="edited")])
    assert metrics["eligible_pairs"] == 0
    assert metrics["unmatched_old_rows"] == metrics["unmatched_new_rows"] == 1
    assert "edited_pair_identity" in exclusions[0]["reasons"]
    assert len(disagreements) == 1


def test_missing_original_is_not_eligible():
    metrics, _, exclusions = audit([row("p")], old_records=[])
    assert metrics["unmatched_original_rows"] == 1
    assert "original_pair_not_in_old" in exclusions[0]["reasons"]


def test_unknown_answer_key_status_fails():
    with pytest.raises(ValueError, match="Unknown Argilla status"):
        audit([row("p", status="unexpected")])


def test_checksum_mismatch_fails(tmp_path):
    path = tmp_path / "data.jsonl"
    path.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        verify_file(path, "0" * 64)


def test_unpinned_evaluation_manifest_fails_before_download():
    with pytest.raises(ValueError, match="40-character"):
        resolve_data({"revision": "main"}, None)


def test_cached_symlink_keeps_data_file_extension(tmp_path):
    blob = tmp_path / "blobhash"
    blob.write_bytes(b'{"prompt":"p","chosen":"a","rejected":"b"}\n')
    snapshot = tmp_path / "train.jsonl"
    try:
        snapshot.symlink_to(blob)
    except OSError:
        pytest.skip("Symlink creation is unavailable")
    entry = {
        "revision": "a" * 40,
        "files": ["train.jsonl"],
        "sha256": {"train.jsonl": hashlib.sha256(blob.read_bytes()).hexdigest()},
    }
    assert resolve_data(entry, snapshot) == snapshot.absolute()
