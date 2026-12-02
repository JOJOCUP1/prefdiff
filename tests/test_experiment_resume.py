import json

import pytest

from experiments.dpo_effect.run import resume_action


def test_resume_preserves_completed_arms_and_rejects_config_changes(tmp_path):
    config = {"seed": 11, "max_steps": 804}
    assert resume_action(tmp_path, config) == "train"
    (tmp_path / "training.json").write_text(json.dumps({"config": config}))
    with pytest.raises(ValueError, match="missing its adapter"):
        resume_action(tmp_path, config)
    (tmp_path / "adapter").mkdir()
    (tmp_path / "adapter/adapter_config.json").write_text("{}")
    assert resume_action(tmp_path, config) == "evaluate"
    (tmp_path / "evaluation.json").write_text("{}")
    assert resume_action(tmp_path, config) == "done"
    with pytest.raises(ValueError, match="settings differ"):
        resume_action(tmp_path, {**config, "seed": 29})
