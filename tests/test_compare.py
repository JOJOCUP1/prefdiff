from dataclasses import replace

import pytest

from prefdiff.compare import compare_records
from prefdiff.identity import identify, normalize
from prefdiff.loader import Record


@pytest.fixture
def pair():
    return Record("Why?", "Because.", "No reason.", "old.jsonl", 0)


def reverse(record):
    return replace(record, chosen=record.rejected, rejected=record.chosen, source="new.jsonl")


def test_reversed_pair(pair):
    finding, = compare_records([pair], [reverse(pair)]).findings
    assert finding.classification == "reversed"
    assert finding.old[0].record == pair
    assert finding.new[0].record.source == "new.jsonl"


def test_reordered_rows(pair):
    other = replace(pair, prompt="Where?", row_index=1)
    result = compare_records([pair, other], [replace(other, row_index=0), replace(pair, row_index=1)])
    assert result.summary()["counts"]["same_orientation"] == 2
    assert not result.reversed_keys


def test_repeated_prompt_with_distinct_pairs_can_reverse(pair):
    other = replace(pair, chosen="Another answer", row_index=1)
    result = compare_records([pair, other], [other, reverse(pair)])
    assert len(result.findings) == 2
    by_key = {finding.key: finding for finding in result.findings}
    assert by_key[identify(pair).key].classification == "reversed"
    assert by_key[identify(other).key].classification == "same_orientation"
    assert all(f.reasons == () for f in result.findings)
    assert all(f.notes == ("duplicate_prompt_old", "duplicate_prompt_new") for f in result.findings)
    assert result.summary()["ambiguous_old_rows"] == 0
    assert result.summary()["ambiguous_new_rows"] == 0


def test_repeated_prompt_does_not_hide_removed_pair(pair):
    other = replace(pair, chosen="Another answer", row_index=1)
    result = compare_records([pair, other], [reverse(pair)])
    assert {f.classification for f in result.findings} == {"reversed", "only_in_old"}
    assert all(f.notes == ("duplicate_prompt_old",) for f in result.findings)


def test_duplicate_identity_is_not_matched_by_position(pair):
    result = compare_records([pair, replace(pair, row_index=1)], [reverse(pair)])
    finding, = result.findings
    assert finding.classification == "ambiguous"
    assert "duplicate_identity_old" in finding.reasons
    assert "duplicate_prompt_old" not in finding.reasons
    assert "duplicate_prompt_old" in finding.notes


def test_edited_answer_is_old_only_and_new_only(pair):
    result = compare_records([pair], [replace(pair, chosen="Edited answer")])
    assert {f.classification for f in result.findings} == {"only_in_old", "only_in_new"}


def test_removed_row(pair):
    finding, = compare_records([pair], []).findings
    assert finding.classification == "only_in_old"


def test_id_and_source_change_does_not_change_identity(pair):
    moved = replace(pair, source="different-id.jsonl", row_index=99)
    finding, = compare_records([pair], [moved]).findings
    assert finding.classification == "same_orientation"


def test_normalization_and_answer_order(pair):
    original = replace(pair, prompt="Caf\u00e9  question", chosen=" a\n b\t")
    new = replace(reverse(original), prompt="Cafe\u0301\u00a0question", rejected="a b")
    assert identify(original).key == identify(new).key
    assert identify(original).orientation != identify(new).orientation
    assert normalize("Case!") != normalize("case")


def test_equal_normalized_answers_are_ambiguous(pair):
    identical = replace(pair, chosen=" a ", rejected="a")
    finding, = compare_records([identical], [reverse(identical)]).findings
    assert finding.classification == "ambiguous"
    assert finding.reasons == ("identical_answers",)


def test_every_key_and_row_is_accounted_for(pair):
    other = replace(pair, prompt="Unique", row_index=1)
    result = compare_records([pair, other], [reverse(pair), replace(other, chosen="Edited")])
    assert len({f.key for f in result.findings}) == len(result.findings)
    assert sum(len(f.old) for f in result.findings) == 2
    assert sum(len(f.new) for f in result.findings) == 2
    assert sum(result.summary()["counts"].values()) == 3


def test_empty_datasets():
    result = compare_records([], [])
    assert result.findings == ()
    assert result.summary()["pair_keys"] == 0
