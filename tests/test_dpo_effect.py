from copy import deepcopy
from dataclasses import replace

import pytest

from experiments.dpo_effect.data import format_rows, heldout_rows, make_arms, messages
from experiments.dpo_effect.metrics import aggregate, completion_positions, preference_score
from experiments.dpo_effect.run import config_for, encode_answer, run_experiment, summarize, write_json
from prefdiff import compare
from prefdiff.loader import Record
from prefdiff.registry import SourceRevision, registry_from_comparison


@pytest.fixture
def training():
    raw = [{"question": "p0", "chosen": "a", "rejected": "b", "system": "System text", "id": "first", "other": 42},
           {"question": "p1", "chosen": "c", "rejected": "d", "system": "", "id": "second", "other": 13},
           {"question": "equal", "chosen": "same", "rejected": "same", "system": "", "id": "third", "other": 7}]
    old = [Record(r["question"], r["chosen"], r["rejected"], "fixture", i) for i, r in enumerate(raw)]
    new = [replace(old[0], chosen="b", rejected="a"), *old[1:]]
    registry = registry_from_comparison(compare(old, new), old_source=SourceRevision("owner/old", "a" * 40),
                                        new_source=SourceRevision("owner/new", "b" * 40))
    return raw, registry


def test_training_arms_preserve_all_rows_order_and_fields_except_registered_answers(training):
    raw, registry = training
    before = deepcopy(raw)
    arms = make_arms(raw, registry)
    assert raw == before == arms["original"]
    assert len(arms["registry_flipped"]) == len(raw)
    assert arms["registry_flipped"][0] == {**raw[0], "chosen": "b", "rejected": "a"}
    assert arms["registry_flipped"][1:] == raw[1:]
    for old, new in zip(arms["original"], arms["registry_flipped"]):
        assert {k: v for k, v in old.items() if k not in {"chosen", "rejected"}} == {k: v for k, v in new.items() if k not in {"chosen", "rejected"}}


def test_training_registry_requires_exactly_one_original_orientation_match(training):
    raw, registry = training
    for changed in ([*raw, raw[0]], raw[1:], [{**raw[0], "chosen": "b", "rejected": "a"}, *raw[1:]]):
        with pytest.raises(ValueError):
            make_arms(changed, registry)


def test_original_system_context_survives_formatting(training):
    raw, _ = training
    assert messages(raw[0]) == [{"role": "system", "content": "System text"}, {"role": "user", "content": "p0"}]
    assert messages(raw[1]) == [{"role": "user", "content": "p1"}]

    class Tokenizer:
        def apply_chat_template(self, value, **kwargs):
            assert kwargs == {"tokenize": False, "add_generation_prompt": True}
            return repr(value)

    formatted = format_rows(raw, Tokenizer())
    assert "System text" in formatted[0]["prompt"]
    assert formatted[0]["chosen"] == "a"


def test_external_holdout_excludes_entire_prompt_overlap_and_ambiguous_pairs(training):
    raw, _ = training
    evaluation = [{"prompt": " p0\n", "chosen": "different", "rejected": "answers"},
                  {"prompt": "System text\n\np0", "chosen": "yes", "rejected": "no"},
                  {"prompt": "unique", "chosen": "x", "rejected": "x "},
                  {"prompt": "duplicate", "chosen": "yes", "rejected": "no"},
                  {"prompt": "duplicate", "chosen": "no", "rejected": "yes"},
                  {"prompt": "heldout", "chosen": "yes", "rejected": "no"}]
    selected, excluded = heldout_rows(evaluation, raw)
    assert len(selected) == 1 and selected[0]["source_row_index"] == 5
    assert [row["reason"] for row in excluded] == ["training_prompt_overlap", "training_prompt_overlap",
                                                      "identical_answers", "duplicate_pair_identity", "duplicate_pair_identity"]


def test_both_arms_have_identical_seed_and_hyperparameters():
    original = config_for(11, 804, True)
    flipped = config_for(11, 804, True)
    assert original == flipped
    assert original["seed"] == original["data_seed"] == 11
    assert original["disable_dropout"] and original["report_to"] == []


def test_completion_mask_excludes_prompt_predictions_and_includes_final_token():
    assert list(completion_positions(3, 2)) == [2, 3]
    assert list(completion_positions(1, 1)) == [0]
    with pytest.raises(ValueError):
        completion_positions(0, 1)


def test_evaluation_encoding_matches_separate_prompt_and_completion_truncation():
    class Tokenizer:
        eos_token_id = 99

        def __call__(self, value, **kwargs):
            assert kwargs == {"add_special_tokens": False}
            return {"input_ids": list(map(int, value.split()))}

    prompt, answer, truncated = encode_answer(Tokenizer(), "1 2 3 4", "5 6", {"max_prompt_length": 3, "max_completion_length": 4})
    assert prompt == [2, 3, 4] and answer == [5, 6, 99]
    assert truncated == {"prompt": True, "answer": False}
    _, answer, truncated = encode_answer(Tokenizer(), "1", "5 6", {"max_prompt_length": 3, "max_completion_length": 2})
    assert answer == [5, 6] and truncated["answer"]


def test_implicit_reward_uses_reference_and_handles_ties():
    assert preference_score(-10, -5, -12, -5, .1) == {"margin": .2, "score": 1}
    assert preference_score(-10, -5, -10, -5, .1) == {"margin": 0, "score": .5}
    assert preference_score(-10, -5, -9, -5, .1)["score"] == 0


def test_paired_seed_interval_is_on_differences_not_independent_arm_means():
    paired = [{"seed": i, "original_accuracy": old, "registry_flipped_accuracy": old + .125}
              for i, old in enumerate((.125, .5, .75))]
    summary = aggregate(paired, resamples=100)
    assert summary["mean_accuracy_difference"] == .125
    assert summary["ci95"] == [.125, .125]
    null = aggregate([{**row, "registry_flipped_accuracy": row["original_accuracy"]} for row in paired], resamples=100)
    assert null["ci95"] == [0, 0]
    assert not null["clear_effect_in_this_run"]
    with pytest.raises(ValueError, match="distinct paired seeds"):
        aggregate([paired[0]] * 3)


def test_no_gpu_stops_before_dependency_validation_or_download(tmp_path, monkeypatch):
    monkeypatch.setattr("experiments.dpo_effect.run.cuda_device", lambda: (False, "No CUDA"))
    monkeypatch.setattr("experiments.dpo_effect.run.check_versions", lambda: pytest.fail("must stop before heavy dependencies"))
    monkeypatch.setattr("experiments.dpo_effect.run.download_checked", lambda *a: pytest.fail("must not download without GPU"))
    result = run_experiment(tmp_path / "output", [11, 29, 47], 804, tmp_path / "cache")
    assert result["status"] == "NOT RUN"
    assert result["training_started"] is False and result["model_downloaded"] is False


def test_aggregation_requires_same_benchmark_and_settings_across_seeds(tmp_path):
    seeds = [11, 29, 47]
    for seed in seeds:
        for arm in ("original", "registry_flipped"):
            folder = tmp_path / f"seed-{seed}" / arm
            write_json(folder / "evaluation.json", {"accuracy": .5, "findings": [{"source_row_index": 7}]})
            write_json(folder / "training.json", {"config": config_for(seed, 804, True)})
    assert summarize(tmp_path, seeds)["ci95"] == [0, 0]
    for arm in ("original", "registry_flipped"):
        write_json(tmp_path / "seed-47" / arm / "evaluation.json", {"accuracy": .5, "findings": [{"source_row_index": 9}]})
    with pytest.raises(ValueError, match="different benchmark rows"):
        summarize(tmp_path, seeds)
