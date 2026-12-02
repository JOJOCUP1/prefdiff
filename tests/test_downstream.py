from dataclasses import replace

from prefdiff.compare import compare_records
from prefdiff.downstream import check_downstream
from prefdiff.loader import Record, UnparseableRow


def pair(prompt="p", chosen="a", rejected="b", row_index=0):
    return Record(prompt, chosen, rejected, "fixture", row_index)


def reversed_pair(record):
    return replace(record, chosen=record.rejected, rejected=record.chosen)


def test_downstream_old_new_missing_and_duplicate_orientations():
    old = [pair(str(index), row_index=index) for index in range(4)]
    new = [reversed_pair(row) for row in old]
    comparison = compare_records(old, new)
    mix = [old[0], new[1], old[3], new[3]]
    result = check_downstream(comparison, mix)
    assert result.summary() == {
        "parsed_rows": 4, "unparseable_rows": 0,
        "counts": {"contains_old_orientation": 1, "contains_new_orientation": 1,
                   "not_present": 1, "ambiguous": 1},
    }
    ambiguous, = [finding for finding in result.findings.values() if finding.status == "ambiguous"]
    assert ambiguous.reasons == ("duplicate_identity_downstream",)
    assert len(ambiguous.matches) == 2


def test_duplicate_same_orientation_stays_ambiguous():
    old = pair()
    result = check_downstream(compare_records([old], [reversed_pair(old)]), [old, replace(old, row_index=1)])
    finding, = result.findings.values()
    assert finding.status == "ambiguous"


def test_shared_prompt_different_answers_do_not_make_downstream_ambiguous():
    old = pair()
    mix = [old, pair(chosen="c", rejected="d", row_index=1)]
    result = check_downstream(compare_records([old], [reversed_pair(old)]), mix)
    finding, = result.findings.values()
    assert finding.status == "contains_old_orientation"
    assert finding.matches[0].record == old


def test_only_reversed_keys_are_checked():
    old = pair()
    result = check_downstream(compare_records([old], [old]), [old])
    assert result.findings == {}
    assert sum(result.summary()["counts"].values()) == 0


def test_unparseable_collector_is_captured_after_records_consumed():
    old = pair()
    issues = []

    def records():
        issues.append(UnparseableRow("mix.jsonl", 0, "bad chat"))
        yield replace(old, source="mix.jsonl", row_index=1)

    result = check_downstream(compare_records([old], [reversed_pair(old)]), records(), unparseable=issues)
    assert result.summary()["unparseable_rows"] == 1
    assert result.unparseable == tuple(issues)


def test_not_present_does_not_guess_from_matching_prompt():
    old = pair()
    result = check_downstream(compare_records([old], [reversed_pair(old)]), [pair(chosen="edited")])
    finding, = result.findings.values()
    assert finding.status == "not_present"
    assert finding.matches == ()
