from dataclasses import asdict
import json

import pytest
from typer.testing import CliRunner

from prefdiff import compare
from prefdiff.cli import app
from prefdiff.loader import Record
from prefdiff.report import render_html


def test_fuzzy_api_and_html_keep_exact_reversals_separate():
    row = Record("q", "one unchanged answer", "a long second answer with its own distinct information", "old", 0)
    new = Record("q", row.rejected + "!", row.chosen, "new", 0)
    exact = compare([row], [new])
    assert exact.summary()["counts"]["reversed"] == 0
    result = compare([row], [new], fuzzy=True)
    assert result.summary()["counts"]["edited_and_reversed"] == 1
    assert result.reversed_keys == set()
    html = render_html(result)
    assert "Edited matches (heuristic)" in html
    assert "not exact reversals" in html
    assert "a probability" in html


def test_full_context_cli_changes_matching_scope(tmp_path):
    def row(system):
        prefix = [{"role": "system", "content": system}, {"role": "user", "content": "q"}]
        return {"chosen": prefix + [{"role": "assistant", "content": "a"}],
                "rejected": prefix + [{"role": "assistant", "content": "b"}]}
    old, new, mapping = (tmp_path / name for name in ("old.jsonl", "new.jsonl", "map.json"))
    old.write_text(json.dumps(row("first history")))
    new.write_text(json.dumps(row("second history")))
    mapping.write_text('{"chosen":"chosen","rejected":"rejected","extraction":"chat_last_turn"}')
    args = ["compare", str(old), str(new), "--old-mapping", str(mapping), "--new-mapping", str(mapping)]
    normal = CliRunner().invoke(app, args)
    full = CliRunner().invoke(app, args + ["--full-context"])
    assert normal.exit_code == full.exit_code == 0
    assert json.loads(normal.output)["counts"]["same_orientation"] == 1
    assert json.loads(full.output)["counts"]["only_in_old"] == 1
    assert json.loads(full.output)["counts"]["only_in_new"] == 1


def test_streaming_cli_outputs_and_input_protection(tmp_path):
    old, new, mapping = (tmp_path / name for name in ("old.jsonl", "new.jsonl", "map.json"))
    old.write_text(json.dumps(asdict(Record("q", "a", "b", "", 0))))
    new.write_text(json.dumps(asdict(Record("q", "b", "a", "", 0))))
    mapping.write_text('{"prompt":"prompt","chosen":"chosen","rejected":"rejected"}')
    args = ["compare", str(old), str(new), "--old-mapping", str(mapping), "--new-mapping", str(mapping), "--streaming"]
    result = CliRunner().invoke(app, args + ["--json", str(tmp_path / "summary.json"), "--html", str(tmp_path / "report.html")])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["counts"]["reversed"] == 1
    original = old.read_bytes()
    blocked = CliRunner().invoke(app, args + ["--csv", str(old)])
    assert blocked.exit_code == 1 and old.read_bytes() == original
    unsupported = CliRunner().invoke(app, args + ["--fuzzy"])
    assert unsupported.exit_code == 1 and "does not support" in unsupported.output


def test_unused_feature_options_are_not_silently_ignored():
    with pytest.raises(ValueError, match="requires fuzzy"):
        compare([], [], fuzzy_threshold=0.8)
    with pytest.raises(ValueError, match="require streaming"):
        compare([], [], memory_limit="32MB")


def test_sql_baseline_rejects_score_semantics(tmp_path):
    from baseline.run import file_projection, connect_records
    from prefdiff.loader import ColumnMapping

    with pytest.raises(ValueError, match="unscored"):
        file_projection(tmp_path / "input.jsonl", ColumnMapping("p", "a", "b", chosen_score="s1", rejected_score="s2"), "old")
    with pytest.raises(ValueError, match="unscored"):
        connect_records([Record("q", "a", "b", "", 0, 1, 1)], [])
