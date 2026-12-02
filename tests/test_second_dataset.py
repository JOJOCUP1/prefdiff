from dataclasses import replace

import pytest

from eval.second_dataset import check_sample_text, sample_reversals
from prefdiff import compare
from prefdiff.compare import IndexedRecord
from prefdiff.loader import Record


def fixture_comparison(size=40):
    old = [Record(f"question {i}", f"answer A {i}", f"answer B {i}", "old", i) for i in range(size)]
    new = [replace(row, chosen=row.rejected, rejected=row.chosen, source="new") for row in old]
    return compare(old, new)


def test_review_sample_is_seeded_unique_and_capped():
    comparison = fixture_comparison()
    sample = sample_reversals(comparison)
    assert len(sample) == len({row.key for row in sample}) == 30
    assert sample == sample_reversals(comparison)
    assert sample != sample_reversals(comparison, seed=7)
    assert len(sample_reversals(fixture_comparison(2))) == 2
    assert sample_reversals(fixture_comparison(0)) == []


def test_direct_text_check_does_not_trust_hashes():
    finding = fixture_comparison(1).findings[0]
    assert all(check_sample_text(finding).values())
    corrupted = replace(finding.new[0].record, chosen="unrelated answer")
    dishonest = replace(finding, new=(IndexedRecord(corrupted, finding.new[0].identity),))
    checks = check_sample_text(dishonest)
    assert not checks["old_rejected_equals_new_chosen"]
    assert not checks["raw_swap"]


def test_direct_text_check_handles_normalization_without_quality_claim():
    old = Record("Caf\u00e9 question", "one answer", "two answers", "old", 0)
    new = Record("Cafe\u0301\tquestion", "two\nanswers", "one answer", "new", 0)
    checks = check_sample_text(compare([old], [new]).findings[0])
    assert all(value for name, value in checks.items() if name != "raw_swap")
    assert not checks["raw_swap"]


def test_negative_review_size_rejected():
    with pytest.raises(ValueError, match="nonnegative"):
        sample_reversals(fixture_comparison(), size=-1)
