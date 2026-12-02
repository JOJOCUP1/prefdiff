import json

import pyarrow as pa
import pyarrow.ipc as ipc
import pyarrow.parquet as pq
import pytest

from prefdiff.fixes import make_fix
from prefdiff.formats import adapt, read_rows
from prefdiff.propose import repair_row, write_copy


def fix(old, new=None, kind="corrected"):
    coord = {"source": "old", "file": "data.jsonl", "row_index": 0}
    return make_fix(kind, adapt(old).primary, adapt(new).primary if new else None,
                    coord, {**coord, "source": "fixed"} if new else None)


def test_swap_preserves_extra_fields_and_rejects_mismatched_history():
    old = {"prompt": "q", "chosen": "a", "rejected": "b", "id": 7}
    new = {**old, "chosen": "b", "rejected": "a"}
    assert repair_row(old, fix(old, new, "reversed")) == new
    chat = {"chosen": [{"role": "system", "content": "s1"}, {"role": "user", "content": "q"}, {"role": "assistant", "content": "a"}],
            "rejected": [{"role": "system", "content": "s2"}, {"role": "user", "content": "q"}, {"role": "assistant", "content": "b"}]}
    with pytest.raises(ValueError, match="histories differ"):
        repair_row(chat, fix(chat, {"chosen": chat["rejected"], "rejected": chat["chosen"]}, "reversed"))


def test_multiple_choice_preserves_local_order_and_label_representation():
    old = {"question": "q", "choices": ["a", "b"], "answer": "A"}
    new = {"question": "q", "choices": ["b", "a"], "answer": 0}
    changed = repair_row(old, fix(old, new), new)
    assert changed == {**old, "answer": "B"}


def test_chosen_only_change_does_not_invent_rejected_answer():
    old = {"prompt": "q", "chosen": "a", "rejected": "b"}
    entry = fix({"question": "q", "answer": "a"}, {"question": "q", "answer": "c"}, "chosen_changed")
    with pytest.raises(ValueError, match="No safe replacement"):
        repair_row(old, entry, {"question": "q", "answer": "c"})


@pytest.mark.parametrize("suffix", [".json", ".jsonl", ".csv", ".parquet", ".arrow"])
def test_copy_roundtrip_replacement_removal_and_unmodified_columns(tmp_path, suffix):
    rows = [{"question": "q", "answer": "a", "extra": "keep"}, {"question": "r", "answer": "b", "extra": "remove"}, {"question": "s", "answer": "c", "extra": "same"}]
    source, dest = tmp_path / ("source" + suffix), tmp_path / ("copy" + suffix)
    if suffix == ".json":
        source.write_text(json.dumps(rows))
    elif suffix == ".jsonl":
        source.write_text("".join(json.dumps(r) + "\n" for r in rows))
    elif suffix == ".csv":
        source.write_text("question,answer,extra\nq,a,keep\nr,b,remove\ns,c,same\n")
    else:
        table = pa.Table.from_pylist(rows)
        if suffix == ".parquet":
            pq.write_table(table, source)
        else:
            with ipc.new_stream(str(source), table.schema) as writer:
                writer.write_table(table)
    before = source.read_bytes()
    write_copy(source, dest, {0: {**rows[0], "answer": "fixed"}, 1: None}, source.name)
    assert [r for _, r in read_rows(dest)] == [{**rows[0], "answer": "fixed"}, rows[2]]
    assert source.read_bytes() == before


def test_jsonl_keeps_unparseable_lines_and_blank_line_coordinates(tmp_path):
    source, dest = tmp_path / "in.jsonl", tmp_path / "out.jsonl"
    source.write_text('\ninvalid\n{"question":"q","answer":"a"}\n')
    write_copy(source, dest, {2: {"question": "q", "answer": "b"}}, source.name)
    assert dest.read_text().startswith("\ninvalid\n")
    assert list(read_rows(dest))[1][0] == 2
