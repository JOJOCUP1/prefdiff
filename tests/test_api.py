from dataclasses import asdict, replace
import json

import huggingface_hub
import pytest
from typer.testing import CliRunner

from prefdiff import check_downstream, check_registry, compare
from prefdiff.cli import app
from prefdiff.loader import ColumnMapping, Record
from prefdiff.registry import RegistryEntry, SourceRevision, load_registry, registry_from_comparison


def pair(index=0):
    return Record(f"prompt {index}", "answer a", "answer b", "fixture", index)


def swapped(record):
    return replace(record, chosen=record.rejected, rejected=record.chosen)


def entries(old):
    return registry_from_comparison(
        compare(old, [swapped(row) for row in old]),
        old_source=SourceRevision("owner/old", "a" * 40),
        new_source=SourceRevision("owner/new", "b" * 40),
    )


def write_rows(path, rows):
    path.write_text("\n".join(json.dumps(asdict(row)) for row in rows), encoding="utf-8")
    return path


def test_public_api_record_iterables():
    old = pair()
    comparison = compare(iter([old]), iter([swapped(old)]))
    assert comparison.summary()["counts"]["reversed"] == 1
    result = check_downstream(comparison, [old])
    assert result.summary()["counts"]["contains_old_orientation"] == 1
    assert next(iter(result.findings.values())).matches[0].record == old


def test_file_api_mapping_objects_and_paths(tmp_path):
    old = write_rows(tmp_path / "old.jsonl", [pair()])
    new = write_rows(tmp_path / "new.jsonl", [swapped(pair())])
    mapping = tmp_path / "mapping.json"
    mapping.write_text('{"prompt":"prompt","chosen":"chosen","rejected":"rejected"}')
    paths = []
    comparison = compare(old, str(new), old_mapping=ColumnMapping("prompt", "chosen", "rejected"),
                         new_mapping=mapping, input_paths=paths)
    assert comparison.summary()["counts"]["reversed"] == 1
    assert set(paths) == {old.resolve(), new.resolve(), mapping.resolve()}
    result = check_downstream(comparison, new, mapping=mapping)
    assert result.summary()["counts"]["contains_new_orientation"] == 1


def test_file_api_requires_mapping(tmp_path):
    with pytest.raises(ValueError, match="explicit column mapping"):
        compare(tmp_path / "old.jsonl", [])


@pytest.mark.parametrize("kwargs", [{"old_mapping": "mapping.json"}, {"old_revision": "a" * 40}, {"old_files": ["a.jsonl"]}])
def test_iterable_api_rejects_ignored_loading_options(kwargs):
    with pytest.raises(ValueError, match="Record iterables"):
        compare([], [], **kwargs)


def test_api_keeps_fail_fast_and_collecting_modes(tmp_path):
    path = write_rows(tmp_path / "bad.jsonl", [pair()])
    with path.open("a", encoding="utf-8") as handle:
        handle.write('\n{"prompt": 42}')
    mapping = ColumnMapping("prompt", "chosen", "rejected")
    with pytest.raises(ValueError, match="row 1"):
        compare(path, [], old_mapping=mapping)
    issues = []
    result = check_registry(path, registry=entries([pair()]), mapping=mapping, unparseable=issues)
    assert result.summary()["parsed_rows"] == 1
    assert result.summary()["unparseable_rows"] == 1
    assert result.unparseable[0].source == str(path.resolve())
    assert result.unparseable[0].row_index == 1
    assert issues == list(result.unparseable)


def test_api_hub_pin_and_coordinates(tmp_path, monkeypatch):
    cached = write_rows(tmp_path / "cached.jsonl", [pair()])
    calls = []

    def download(**kwargs):
        calls.append(kwargs)
        return str(cached)

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", download)
    result = check_registry("owner/mix", registry=entries([pair()]),
                            mapping=ColumnMapping("prompt", "chosen", "rejected"),
                            revision="c" * 40, files=["train.jsonl"])
    finding, = result.findings.values()
    assert finding.matches[0].record.source == "hf://datasets/owner/mix@" + "c" * 40 + "/train.jsonl"
    assert calls[0]["revision"] == "c" * 40


def test_registry_matches_downstream_for_all_statuses():
    old = [pair(index) for index in range(4)]
    comparison = compare(old, [swapped(row) for row in old])
    mix = [old[0], swapped(old[1]), old[3], swapped(old[3])]
    assert check_registry(mix, registry=entries(old)) == check_downstream(comparison, mix)


def test_registry_roundtrip_contains_no_raw_text(tmp_path):
    registry = entries([pair()])
    path = tmp_path / "registry.jsonl"
    path.write_text("\n".join(json.dumps(asdict(entry)) for entry in registry), encoding="utf-8")
    assert load_registry(path) == registry
    assert "prompt 0" not in path.read_text()
    paths = []
    result = check_registry([pair()], registry=path, input_paths=paths)
    assert paths == [path.resolve()]
    assert result.summary()["counts"]["contains_old_orientation"] == 1


@pytest.mark.parametrize("field,value", [
    ("key", "0" * 64), ("prompt_hash", "not a hash"),
    ("answer_hashes", ["0" * 64, "0" * 64]),
    ("answer_hashes", "0" * 64), ("old_chosen_hash", "0" * 64),
    ("old_source", {"repo_id": "owner/data", "revision": "main"}),
    ("new_source", {"repo_id": "owner/data", "revision": "a" * 40, "text": "hidden"}),
    ("prompt", "raw text"),
])
def test_invalid_registry_rows_rejected_with_coordinates(tmp_path, field, value):
    row = asdict(entries([pair()])[0])
    row[field] = value
    path = tmp_path / "registry.jsonl"
    path.write_text("\n" + json.dumps(row), encoding="utf-8")
    with pytest.raises(ValueError, match="row 1"):
        load_registry(path)


def test_registry_rejects_duplicate_keys(tmp_path):
    entry, = entries([pair()])
    path = tmp_path / "registry.jsonl"
    path.write_text((json.dumps(asdict(entry)) + "\n") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate registry key"):
        load_registry(path)
    with pytest.raises(ValueError, match="Duplicate registry key"):
        check_registry([], registry=[entry, entry])


def test_registry_rejects_same_choice_on_both_sides():
    entry, = entries([pair()])
    with pytest.raises(ValueError, match="opposite answers"):
        replace(entry, new_chosen_hash=entry.old_chosen_hash)


def test_registry_excludes_unchanged_and_ambiguous_pairs():
    old = [pair(), pair(1), pair(1), replace(pair(2), rejected="answer a")]
    registry = registry_from_comparison(compare(old, old),
        old_source=SourceRevision("owner/old", "a" * 40),
        new_source=SourceRevision("owner/new", "b" * 40))
    assert registry == ()


def test_cli_calls_public_api(tmp_path, monkeypatch):
    from prefdiff import cli

    old = write_rows(tmp_path / "old.jsonl", [pair()])
    new = write_rows(tmp_path / "new.jsonl", [swapped(pair())])
    mapping = tmp_path / "mapping.json"
    mapping.write_text('{"prompt":"prompt","chosen":"chosen","rejected":"rejected"}')
    calls = []

    def observed(*args, **kwargs):
        calls.append(args)
        return compare(*args, **kwargs)

    monkeypatch.setattr(cli, "compare", observed)
    result = CliRunner().invoke(app, ["compare", str(old), str(new), "--old-mapping", str(mapping), "--new-mapping", str(mapping)])
    assert result.exit_code == 0, result.output
    assert calls == [(str(old), str(new))]
