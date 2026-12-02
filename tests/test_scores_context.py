from dataclasses import replace
import json

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from prefdiff import check_downstream, check_registry, compare
from prefdiff.identity import identify
from prefdiff.loader import ColumnMapping, Record, iter_records, load_mapping
from prefdiff.registry import SourceRevision, registry_from_comparison


TEXT = ColumnMapping("prompt", "chosen", "rejected")
SCORED = replace(TEXT, chosen_score="a_score", rejected_score="b_score")
CHAT = ColumnMapping(None, "chosen", "rejected", "chat_last_turn")
FULL = replace(CHAT, context="full")


def write_rows(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    return path


def scored_row(a=8, b=2):
    return dict(prompt="Question", chosen="Answer A", rejected="Answer B", a_score=a, b_score=b)


def test_score_only_change_reverses_preference(tmp_path):
    old = write_rows(tmp_path / "old.jsonl", [scored_row()])
    new = write_rows(tmp_path / "new.jsonl", [scored_row(1, 9)])
    result = compare(old, new, old_mapping=SCORED, new_mapping=SCORED)
    finding, = result.findings
    assert finding.classification == "reversed"
    assert finding.old[0].record.chosen == "Answer A"
    assert finding.new[0].record.chosen == "Answer B"
    assert finding.new[0].record.chosen_score == 9
    assert finding.new[0].record.rejected_score == 1
    assert finding.new[0].record.row_index == 0


def test_direct_scored_records_use_the_same_preference_rule():
    old = Record("Question", "A", "B", "old", 0, 7, 3)
    new = Record("Question", "A", "B", "new", 0, -1, 2.5)
    finding, = compare(iter([old]), iter([new])).findings
    assert finding.classification == "reversed"
    assert new.chosen == "B" and new.rejected == "A"
    assert new.chosen_score == 2.5 and new.rejected_score == -1
    assert identify(new).chosen_hash == identify(Record("Question", "B", "A", "reference", 0)).chosen_hash


@pytest.mark.parametrize("side", ["old", "new", "both", "old_only", "new_only"])
def test_score_ties_abstain_on_either_revision(side):
    normal = Record("Question", "A", "B", "old", 0, 9, 1)
    tie = Record("Question", "A", "B", "tie", 0, 5, 5)
    old = [] if side == "new_only" else [tie if side in {"old", "both", "old_only"} else normal]
    new = [] if side == "old_only" else [tie if side in {"new", "both", "new_only"} else normal]
    finding, = compare(old, new).findings
    assert finding.classification == "ambiguous"
    assert finding.reasons == ("tied_scores",)
    assert identify(tie).orientation is None
    assert identify(tie).key == identify(normal).key


@pytest.mark.parametrize("duplicate", [False, True])
def test_downstream_and_registry_abstain_on_ties(duplicate):
    old = Record("Question", "A", "B", "old", 0)
    new = replace(old, chosen="B", rejected="A", source="new")
    result = compare([old], [new])
    registry = registry_from_comparison(result, old_source=SourceRevision("owner/old", "a" * 40),
                                        new_source=SourceRevision("owner/new", "b" * 40))
    tie = replace(old, chosen_score=5, rejected_score=5)
    mix = [tie, new] if duplicate else [tie]
    downstream = check_downstream(result, mix)
    assert check_registry(mix, registry=registry) == downstream
    finding, = downstream.findings.values()
    assert finding.status == "ambiguous"
    assert "tied_scores" in finding.reasons


def test_downstream_and_registry_follow_scores():
    old = Record("Question", "A", "B", "old", 0)
    new = replace(old, chosen="B", rejected="A")
    comparison = compare([old], [new])
    registry = registry_from_comparison(comparison, old_source=SourceRevision("owner/old", "a" * 40),
                                        new_source=SourceRevision("owner/new", "b" * 40))
    scored = replace(old, chosen_score=1, rejected_score=9)
    result = check_downstream(comparison, [scored])
    assert result.summary()["counts"]["contains_new_orientation"] == 1
    assert check_registry([scored], registry=registry) == result


@pytest.mark.parametrize("bad", [None, True, False, "9", [], float("nan"), float("inf"), -float("inf")])
def test_invalid_scores_are_unparseable_with_coordinates(tmp_path, bad):
    path = write_rows(tmp_path / "scores.jsonl", [scored_row(bad, 2), scored_row()])
    issues = []
    records = list(iter_records(path, SCORED, unparseable=issues))
    assert [row.row_index for row in records] == [1]
    assert issues[0].row_index == 0
    assert issues[0].source == str(path.resolve())
    assert "finite numbers" in issues[0].reason
    with pytest.raises(ValueError, match="finite numbers"):
        Record("Question", "A", "B", "direct", 0, bad, 2)


def test_mapped_null_scores_and_missing_column_are_not_unscored(tmp_path):
    missing = scored_row()
    del missing["b_score"]
    path = write_rows(tmp_path / "scores.jsonl", [scored_row(None, None), missing])
    issues = []
    assert list(iter_records(path, SCORED, unparseable=issues)) == []
    assert [row.row_index for row in issues] == [0, 1]
    assert "missing column 'b_score'" in issues[1].reason


def test_score_mapping_requires_two_distinct_columns(tmp_path):
    path = tmp_path / "mapping.json"
    path.write_text(json.dumps(dict(prompt="prompt", chosen="chosen", rejected="rejected",
                                   chosen_score="a_score", rejected_score="b_score")))
    assert load_mapping(path) == SCORED
    with pytest.raises(ValueError, match="both"):
        replace(TEXT, chosen_score="a_score")
    with pytest.raises(ValueError, match="distinct"):
        replace(TEXT, chosen_score="chosen", rejected_score="b_score")


def test_unmapped_scores_are_ignored_and_parquet_projection_is_explicit(tmp_path, monkeypatch):
    path = tmp_path / "scores.parquet"
    pq.write_table(pa.Table.from_pylist([scored_row(1, 9)]), path)
    calls = []
    original = pq.ParquetFile.iter_batches

    def tracked(self, *args, **kwargs):
        calls.append(kwargs["columns"])
        return original(self, *args, **kwargs)

    monkeypatch.setattr(pq.ParquetFile, "iter_batches", tracked)
    plain, = iter_records(path, TEXT)
    scored, = iter_records(path, SCORED)
    assert calls == [["prompt", "chosen", "rejected"],
                     ["prompt", "chosen", "rejected", "a_score", "b_score"]]
    assert plain.chosen == "Answer A" and plain.chosen_score is None
    assert scored.chosen == "Answer B"
    invalid = write_rows(tmp_path / "ignored.jsonl", [scored_row(None, "bad")])
    row, = iter_records(invalid, TEXT)
    assert row.chosen == "Answer A" and not row.tied_scores


def chat_row(system="Be concise", earlier="Earlier question"):
    context = [{"role": "system", "content": system}, {"role": "user", "content": earlier},
               {"role": "assistant", "content": "Earlier answer"}, {"role": "user", "content": "Latest question"}]
    return {"chosen": context + [{"role": "assistant", "content": "A"}],
            "rejected": context + [{"role": "assistant", "content": "B"}]}


@pytest.mark.parametrize("change", [{"system": "Different instruction"}, {"earlier": "Different history"}])
def test_full_context_distinguishes_earlier_turns_and_system(tmp_path, change):
    old = write_rows(tmp_path / "old.jsonl", [chat_row()])
    new = write_rows(tmp_path / "new.jsonl", [chat_row(**change)])
    last = compare(old, new, old_mapping=CHAT, new_mapping=CHAT)
    assert last.summary()["counts"]["same_orientation"] == 1
    full = compare(old, new, old_mapping=FULL, new_mapping=FULL)
    assert {finding.classification for finding in full.findings} == {"only_in_old", "only_in_new"}


def test_full_context_serializes_roles_and_message_boundaries(tmp_path):
    row = chat_row()
    path = write_rows(tmp_path / "chat.jsonl", [row])
    record, = iter_records(path, FULL)
    assert json.loads(record.prompt) == [[message["role"], message["content"]] for message in row["chosen"][:-1]]
    changed = chat_row()
    for column in ("chosen", "rejected"):
        changed[column] = [{"role": "user", "content": "Be concise Earlier question Earlier answer"},
                           {"role": "user", "content": "Latest question"}, changed[column][-1]]
    other_path = write_rows(tmp_path / "other.jsonl", [changed])
    other, = iter_records(other_path, FULL)
    assert identify(record).key != identify(other).key
    for column in ("chosen", "rejected"):
        changed[column][0]["role"] = "system"
    role_path = write_rows(tmp_path / "roles.jsonl", [changed])
    roles, = iter_records(role_path, FULL)
    assert identify(other).key != identify(roles).key


def test_full_context_canonicalizes_unicode_and_whitespace(tmp_path):
    row = chat_row(system="Caf\u00e9 instructions", earlier="Earlier question")
    row["rejected"] = [dict(message) for message in row["rejected"]]
    row["rejected"][0] = {"role": " system\t", "content": "Cafe\u0301\n instructions "}
    path = write_rows(tmp_path / "chat.jsonl", [row])
    record, = iter_records(path, FULL)
    assert json.loads(record.prompt)[0] == ["system", "Caf\u00e9 instructions"]
    assert record.chosen == "A" and record.rejected == "B"


def test_full_context_requires_chosen_and_rejected_histories_to_agree(tmp_path):
    row = chat_row()
    row["rejected"] = chat_row(system="Different system")["rejected"]
    path = write_rows(tmp_path / "chat.jsonl", [row])
    assert len(list(iter_records(path, CHAT))) == 1
    issues = []
    assert list(iter_records(path, FULL, unparseable=issues)) == []
    assert "full contexts differ" in issues[0].reason
    assert issues[0].row_index == 0


def test_full_context_mapping_validation_and_scores(tmp_path):
    path = tmp_path / "mapping.json"
    path.write_text(json.dumps(dict(chosen="chosen", rejected="rejected", extraction="chat_last_turn",
                                   context="full", chosen_score="a_score", rejected_score="b_score")))
    mapping = load_mapping(path)
    assert mapping == replace(FULL, chosen_score="a_score", rejected_score="b_score")
    row = dict(chat_row(), a_score=1, b_score=9)
    dataset = write_rows(tmp_path / "chat.jsonl", [row])
    record, = iter_records(dataset, mapping)
    assert record.chosen == "B" and record.chosen_score == 9
    with pytest.raises(ValueError, match="message arrays"):
        replace(TEXT, context="full")
    with pytest.raises(ValueError, match="last_turn or full"):
        replace(CHAT, context="latest")
