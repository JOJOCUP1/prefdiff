"""Run three paired DPO comparisons locally, only when CUDA is available."""

from __future__ import annotations

import argparse
from collections import Counter
import gc
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import time

from .data import digest_rows, format_rows, heldout_rows, make_arms
from .metrics import aggregate, completion_positions, preference_score

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parents[1]


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def cuda_device():
    if importlib.util.find_spec("torch") is None:
        return False, "PyTorch is not installed; no CUDA runtime is available to this environment"
    import torch

    if not torch.cuda.is_available():
        return False, "torch.cuda.is_available() is false"
    return True, torch.cuda.get_device_name(0)


def check_versions():
    actual = {}
    for line in (DIRECTORY / "requirements.txt").read_text().splitlines():
        name, expected = line.split("==")
        actual[name] = importlib.metadata.version(name)
        if actual[name].split("+")[0] != expected:
            raise ValueError(f"Install the experiment requirements: {name} must be {expected}")
    return actual


def download_checked(entry, filename, checksum, cache):
    from huggingface_hub import hf_hub_download

    path = Path(hf_hub_download(entry["repo_id"], filename, repo_type="dataset",
                                revision=entry["revision"], cache_dir=cache))
    with path.open("rb") as handle:
        actual = hashlib.file_digest(handle, "sha256").hexdigest()
    if actual != checksum:
        raise ValueError("Dataset checksum mismatch")
    return path


def config_for(seed, steps, bf16):
    return {"seed": seed, "data_seed": seed, "max_steps": steps, "learning_rate": 5e-5,
            "per_device_train_batch_size": 2, "gradient_accumulation_steps": 8,
            "max_prompt_length": 512, "max_completion_length": 512, "max_length": 1024,
            "beta": 0.1, "loss_type": "sigmoid", "lr_scheduler_type": "cosine", "warmup_ratio": 0.1,
            "gradient_checkpointing": True, "gradient_checkpointing_kwargs": {"use_reentrant": False},
            "bf16": bf16, "fp16": not bf16, "tf32": False, "optim": "adamw_torch",
            "logging_steps": 20, "save_strategy": "no", "eval_strategy": "no", "report_to": [],
            "dataloader_num_workers": 0, "dataloader_drop_last": False, "group_by_length": False,
            "remove_unused_columns": False, "disable_dropout": True, "precompute_ref_log_probs": True,
            "precompute_ref_batch_size": 2, "dataset_num_proc": 1, "push_to_hub": False}


def train_arm(rows, seed, arm, config, pins, tokenizer, output, cache):
    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, set_seed
    from trl import DPOConfig, DPOTrainer

    set_seed(seed)
    model = AutoModelForCausalLM.from_pretrained(
        pins["model"]["repo_id"], revision=pins["model"]["revision"], cache_dir=cache,
        torch_dtype=torch.bfloat16 if config["bf16"] else torch.float16,
        attn_implementation="eager", trust_remote_code=False,
    )
    model.config.use_cache = False
    folder = output / f"seed-{seed}" / arm
    trainer = DPOTrainer(
        model=model, ref_model=None, args=DPOConfig(output_dir=str(folder), **config),
        train_dataset=Dataset.from_list(rows), processing_class=tokenizer,
        peft_config=LoraConfig(r=16, lora_alpha=32, lora_dropout=0.0, bias="none",
                               task_type="CAUSAL_LM", target_modules=["q_proj", "k_proj", "v_proj", "o_proj"]),
    )
    started = time.perf_counter()
    result = trainer.train()
    training_seconds = time.perf_counter() - started
    trainer.save_model(str(folder / "adapter"))
    tokenizer.save_pretrained(folder / "adapter")
    write_json(folder / "training.json", {"seed": seed, "arm": arm, "config": config,
               "metrics": result.metrics, "wall_seconds": training_seconds,
               "peak_cuda_allocated_bytes": torch.cuda.max_memory_allocated()})
    del trainer, model
    gc.collect()
    torch.cuda.empty_cache()
    return folder


def encode_answer(tokenizer, prompt, answer, config):
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    answer_ids = tokenizer(answer, add_special_tokens=False)["input_ids"] + [tokenizer.eos_token_id]
    truncated = {"prompt": len(prompt_ids) > config["max_prompt_length"],
                 "answer": len(answer_ids) > config["max_completion_length"]}
    return prompt_ids[-config["max_prompt_length"]:], answer_ids[:config["max_completion_length"]], truncated


def log_probability(model, prompt_ids, answer_ids):
    import torch

    positions = completion_positions(len(prompt_ids), len(answer_ids))
    inputs = torch.tensor([prompt_ids + answer_ids], device="cuda", dtype=torch.long)
    with torch.inference_mode():
        logits = model(input_ids=inputs, attention_mask=torch.ones_like(inputs), use_cache=False).logits
        selected = logits[0, positions.start:positions.stop].float()
        targets = torch.tensor(answer_ids, device="cuda", dtype=torch.long)
        logps = selected.log_softmax(-1).gather(-1, targets.unsqueeze(-1)).squeeze(-1)
    return logps.sum().item()


def evaluate_arm(folder, benchmark, config, pins, tokenizer, cache):
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM

    base = AutoModelForCausalLM.from_pretrained(
        pins["model"]["repo_id"], revision=pins["model"]["revision"], cache_dir=cache,
        torch_dtype=torch.bfloat16 if config["bf16"] else torch.float16,
        attn_implementation="eager", trust_remote_code=False,
    ).to("cuda")
    model = PeftModel.from_pretrained(base, folder / "adapter", is_trainable=False).eval()
    results, truncation = [], Counter()
    started = time.perf_counter()
    formatted = format_rows(benchmark, tokenizer, question="prompt")
    for row, text in zip(benchmark, formatted):
        scores = {}
        for side in ("chosen", "rejected"):
            prompt_ids, answer_ids, cut = encode_answer(tokenizer, text["prompt"], text[side], config)
            truncation.update(name for name, value in cut.items() if value)
            policy = log_probability(model, prompt_ids, answer_ids)
            with model.disable_adapter():
                reference = log_probability(model, prompt_ids, answer_ids)
            scores[side] = (policy, reference)
        measurement = preference_score(scores["chosen"][0], scores["rejected"][0],
                                       scores["chosen"][1], scores["rejected"][1], config["beta"])
        results.append({"source_row_index": row["source_row_index"], "subset": row.get("subset"), **measurement})
    if not results:
        raise ValueError("No eligible external evaluation pairs")
    output = {"accuracy": sum(row["score"] for row in results) / len(results), "pairs": len(results),
              "ties": sum(row["margin"] == 0 for row in results), "truncated_sequences": dict(truncation),
              "wall_seconds": time.perf_counter() - started, "findings": results}
    write_json(folder / "evaluation.json", output)
    del model, base
    gc.collect()
    torch.cuda.empty_cache()
    return output


def summarize(output, seeds):
    paired = []
    expected_positions = None
    expected_config = None
    for seed in seeds:
        arms = {arm: json.loads((output / f"seed-{seed}" / arm / "evaluation.json").read_text())
                for arm in ("original", "registry_flipped")}
        positions = [[row["source_row_index"] for row in arms[arm]["findings"]] for arm in arms]
        if positions[0] != positions[1]:
            raise ValueError("Paired arms evaluated different rows")
        if expected_positions is not None and positions[0] != expected_positions:
            raise ValueError("Seeds evaluated different benchmark rows")
        expected_positions = positions[0]
        configs = [json.loads((output / f"seed-{seed}" / arm / "training.json").read_text())["config"]
                   for arm in arms]
        if configs[0] != configs[1] or configs[0]["seed"] != seed or configs[0]["data_seed"] != seed:
            raise ValueError("Paired arms used different training settings")
        comparable = {key: value for key, value in configs[0].items() if key not in {"seed", "data_seed"}}
        if expected_config is not None and comparable != expected_config:
            raise ValueError("Seeds used different hyperparameters")
        expected_config = comparable
        paired.append({"seed": seed, "original_accuracy": arms["original"]["accuracy"],
                       "registry_flipped_accuracy": arms["registry_flipped"]["accuracy"]})
    result = aggregate(paired)
    write_json(output / "results.json", result)
    interval = result["ci95"]
    conclusion = "The interval excludes zero in this run." if result["clear_effect_in_this_run"] else "No clear effect: the interval includes zero."
    lines = ["# DPO effect results", "", "Status: RUN", "",
             "| Seed | Original accuracy | Registry-flipped accuracy |", "| --- | ---: | ---: |"]
    lines += [f"| {row['seed']} | {row['original_accuracy']:.4%} | {row['registry_flipped_accuracy']:.4%} |" for row in paired]
    lines += ["", f"Mean paired difference: {result['mean_accuracy_difference']:.4%}; 95% paired-seed bootstrap interval: [{interval[0]:.4%}, {interval[1]:.4%}].",
              conclusion, "", result["limitation"], "", "This is micro preference accuracy after declared filtering/truncation, not an official RewardBench leaderboard score.", ""]
    (output / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    return result


def resume_action(folder, config):
    training = folder / "training.json"
    if not training.exists():
        if (folder / "evaluation.json").exists():
            raise ValueError("Evaluation is missing its training record")
        return "train"
    if json.loads(training.read_text())["config"] != config:
        raise ValueError("Resume settings differ from the saved training run")
    if (folder / "evaluation.json").exists():
        return "done"
    if not (folder / "adapter/adapter_config.json").exists():
        raise ValueError("Saved training record is missing its adapter")
    return "evaluate"


def run_experiment(output, seeds, steps, cache, resume=False):
    if len(seeds) < 3 or len(set(seeds)) != len(seeds) or steps < 1:
        raise ValueError("Use at least three distinct seeds and positive training steps")
    if not resume and output.exists() and any(path.name != "NOT_RUN.json" for path in output.iterdir()):
        raise ValueError("Use an empty output directory; partial runs are retained for inspection")
    if resume and not (output / "run.json").exists():
        raise ValueError("Resume requires a saved run.json")
    available, device = cuda_device()
    if not available:
        result = {"status": "NOT RUN", "reason": device, "model_downloaded": False, "training_started": False}
        write_json(output / "NOT_RUN.json", result)
        return result
    versions = check_versions()
    (output / "NOT_RUN.json").unlink(missing_ok=True)
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    import torch
    import pyarrow.parquet as pq
    from transformers import AutoTokenizer
    from prefdiff.registry import load_registry

    torch.use_deterministic_algorithms(True)
    pins = json.loads((DIRECTORY / "pins.json").read_text())
    manifest = json.loads((ROOT / "examples/manifest.json").read_text())
    entry = manifest["datasets"]["old"]
    filename, = entry["files"]
    path = download_checked(entry, filename, entry["sha256"][filename], cache)
    training = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    registry = load_registry(ROOT / "registry/intel_orca_argilla.jsonl")
    if len(training) != 12859 or len(registry) != 1966:
        raise ValueError("This experiment requires the documented 12,859 rows and 1,966 reversals")
    for pair in registry:
        for side, source in (("old", pair.old_source), ("new", pair.new_source)):
            reference = manifest["datasets"][side]
            if (source.repo_id, source.revision) != (reference["repo_id"], reference["revision"]):
                raise ValueError("Registry sources differ from the pinned reference manifest")
    arms = make_arms(training, registry)
    benchmark_pin = pins["benchmark"]
    benchmark_path = download_checked(benchmark_pin, benchmark_pin["file"], benchmark_pin["sha256"], cache)
    benchmark, excluded = heldout_rows(pq.read_table(benchmark_path).to_pylist(), training)
    data_record = {"training_rows": len(training), "flipped_keys": len(registry),
               "arm_digests": {arm: digest_rows(rows) for arm, rows in arms.items()},
               "benchmark_rows": len(benchmark), "benchmark_exclusions": excluded,
               "benchmark_source": f"hf://datasets/{benchmark_pin['repo_id']}@{benchmark_pin['revision']}/{benchmark_pin['file']}"}
    if resume and json.loads((output / "data.json").read_text()) != data_record:
        raise ValueError("Resume data differs from the saved run")
    write_json(output / "data.json", data_record)
    tokenizer = AutoTokenizer.from_pretrained(pins["model"]["repo_id"], revision=pins["model"]["revision"],
                                             cache_dir=cache, trust_remote_code=False)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    bf16 = torch.cuda.is_bf16_supported()
    configs = {seed: config_for(seed, steps, bf16) for seed in seeds}
    run_record = {"pins": pins, "intel": entry, "seeds": seeds, "configs": configs,
               "versions": versions, "device": device, "cuda_version": torch.version.cuda,
               "lora": {"r": 16, "alpha": 32, "dropout": 0.0, "targets": ["q_proj", "k_proj", "v_proj", "o_proj"]}}
    if resume:
        previous = json.loads((output / "run.json").read_text())
        expected = json.loads(json.dumps(run_record))
        if any(previous[key] != expected[key] for key in ("pins", "intel", "seeds", "configs", "versions", "lora")):
            raise ValueError("Resume configuration or pinned inputs differ")
    else:
        write_json(output / "run.json", run_record)
    formatted = {arm: format_rows(rows, tokenizer) for arm, rows in arms.items()}
    for index, seed in enumerate(seeds):
        order = ("original", "registry_flipped") if index % 2 == 0 else ("registry_flipped", "original")
        for arm in order:
            folder = output / f"seed-{seed}" / arm
            action = resume_action(folder, configs[seed]) if resume else "train"
            if action == "done":
                continue
            torch.cuda.reset_peak_memory_stats()
            if action == "train":
                folder = train_arm(formatted[arm], seed, arm, configs[seed], pins, tokenizer, output, cache)
            measured = evaluate_arm(folder, benchmark, configs[seed], pins, tokenizer, cache)
            print(json.dumps({"seed": seed, "arm": arm, "accuracy": measured["accuracy"]}), flush=True)
    return summarize(output, seeds)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/dpo_effect")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / ".cache/huggingface")
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 29, 47])
    parser.add_argument("--steps", type=int, default=804)
    parser.add_argument("--aggregate-only", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Keep completed arms; restart an interrupted training arm")
    args = parser.parse_args()
    result = summarize(args.output, args.seeds) if args.aggregate_only else run_experiment(args.output, args.seeds, args.steps, args.cache_dir, resume=args.resume)
    print(json.dumps(result, indent=2))
    if result.get("status") == "NOT RUN":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
