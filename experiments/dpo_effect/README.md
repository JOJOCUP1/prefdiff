# Paired DPO experiment

Status: **NOT RUN**. The development machine exposes Intel UHD Graphics, no `nvidia-smi`, and no installed PyTorch. No model weights were downloaded and no training or evaluation accuracy was measured.

[Open the three-seed Colab notebook](https://colab.research.google.com/github/JOJOCUP1/prefdiff/blob/main/experiments/dpo_effect/colab.ipynb).
Select a free T4 runtime. It installs the pinned experiment in an isolated
Python 3.11 environment and can keep completed arms on Drive. Free GPU
availability and session length are not guaranteed; this notebook has not
been executed on a T4 here. An interrupted training arm restarts from scratch.

This experiment asks whether changing only the 1,966 recorded Intel/Argilla preference orientations changes an external preference accuracy measure for a small model. It does not assume Argilla's LLM-based re-rating is objectively correct.

## Run

Use a separate Python 3.11 environment. The planned GPU recipe targets Linux with a supported NVIDIA CUDA driver. The commands below also run in PowerShell, but GPU training is unvalidated on every platform and the runner stops clearly without CUDA. A 16 GB GPU is a planning target, not a measured minimum. From the repository checkout:

macOS/Linux (bash):

```bash
python3 -m venv .venv-dpo
.venv-dpo/bin/python -m pip install . -r experiments/dpo_effect/requirements.txt
.venv-dpo/bin/python -m experiments.dpo_effect.run
```

Windows (PowerShell):

```powershell
py -3.11 -m venv .venv-dpo
.\.venv-dpo\Scripts\python.exe -m pip install . -r experiments/dpo_effect/requirements.txt
.\.venv-dpo\Scripts\python.exe -m experiments.dpo_effect.run
```

The final command runs all six fits: two arms at each of seeds 11, 29 and 47. Without CUDA it exits with status 2 and writes `outputs/dpo_effect/NOT_RUN.json` before any model or dataset download. Heavy training imports are deferred. Outputs, adapters, row-level margins and logs stay under ignored `outputs/dpo_effect/`. Supply `--output`, `--cache-dir`, `--steps` or at least three distinct `--seeds` to change the run; every setting is recorded. Use `--resume` after interruption to retain completed arms; pins, data and settings must match. `--aggregate-only` recomputes summaries from completed evaluations without a GPU.

The requirements pin a deliberately fixed stack, rather than following latest releases. The uv resolver accepted these pins together with the base package requirements for Python 3.11. The implementation was checked against the pinned upstream APIs and tested for data preparation and scoring arithmetic on CPU; **GPU integration is not yet validated**. Install these requirements together with the package in the separate environment, not into the development environment.

## Design

- Model: `Qwen/Qwen2.5-0.5B-Instruct` at `7ae557604adf67be50417f59c2c2f167def9a775`. Its card describes a 0.49B parameter model. Both arms start independently from that same base revision.
- Original arm: all 12,859 pinned Intel rows, including the two equal-answer pairs. Registry-flipped arm: the same rows, fields and order, with only the registered chosen/rejected strings exchanged. The script requires exactly one original-orientation occurrence of every registry key. It never loads Argilla scores, original-answer columns or status markers.
- Original nonempty Intel system text remains a Qwen system message, followed by the question as the user message. The registry key still uses the question only. IDs and other metadata are preserved in preparation but are not model input.
- LoRA rank 16, alpha 32, dropout 0; `q_proj`, `k_proj`, `v_proj`, `o_proj`; sigmoid DPO, beta 0.1, learning rate 5e-5, cosine schedule, warmup 10%, batch 2 and accumulation 8. The default 804 optimizer steps is approximately one pass at effective batch 16 on one GPU. Do not use multi-GPU launch without redefining the experiment's exposure budget.
- For each seed, both arms use the same seed, data seed, row order, LoRA initialization procedure and hyperparameters. Arm execution order alternates by seed. Dropout is disabled; eager attention and deterministic PyTorch algorithms are requested. Deterministic settings can fail on unsupported GPU kernels rather than silently changing the recipe.
- Prompts keep their final 512 tokens; answers keep their first 512 tokens, including an appended EOS before truncation. Total length is at most 1,024. Truncation can remove meaningful content and is a stated limitation. Evaluation reports truncation counts. All raw rows remain in the training dataset.

## External evaluation and uncertainty

The evaluation uses `allenai/reward-bench`, pinned filtered Parquet split and SHA-256 in `pins.json`. Repository metadata was verified; actual downloaded bytes are verified before running. The benchmark is not an Intel holdout, so all 1,966 registry flips remain available for training. Rows with a full normalized prompt hash equal to an Intel question or `system + blank line + question` are excluded. This is an exact overlap check; it cannot detect paraphrases, formatting differences beyond NFC/whitespace, or pretraining contamination. Invalid fields, equal answers and duplicate pair identities are excluded with original row coordinates in `data.json`.

For each retained pair, score each completion by the **sum** of its token log probabilities after the Qwen prompt. Prompt tokens are masked, no padding is added, and response EOS is included unless truncated. Prompt and answer tokenization follows the pinned TRL DPO tokenization convention. Compare implicit rewards `beta * (policy logp - frozen-base logp)`, with the reference obtained by disabling the adapter. A positive chosen-minus-rejected reward margin scores 1, a negative margin 0 and an exact tie 0.5.

The result is micro preference accuracy over the retained pairs, **not an official RewardBench leaderboard score**. The summary reports paired accuracy differences over at least three distinct seeds and a 95% percentile bootstrap interval over those seed differences. Three seeds give a coarse, potentially under-covering interval; it does not include benchmark sampling uncertainty. If the interval contains zero, the report explicitly says there is no clear effect in that run. It does not infer a general benefit or harm from a single small model and benchmark.

## Time and cost planning

No throughput, memory use, cost or completion time has been measured. A provisional assumption of 0.5â€“5 seconds per optimizer step gives about **0.7â€“6.7 GPU-hours for six 804-step fits**, before reference precomputation, six complete evaluations, loading and downloads. This is a planning range, not a hardware benchmark or promise. Evaluation performs four forward passes per pair per arm and may add substantially to that total.

First run `--steps 20 --output outputs/dpo_calibration` with the same three seeds to measure step and evaluation time; that is a pilot, not the default experiment. Estimate the full training time as `6 * 804 * measured_seconds_per_step`, then add measured precomputation/evaluation/load time. Monetary cost is total billable GPU-hours multiplied by your provider's quoted hourly rate, plus any storage or transfer charges. No provider pricing is assumed. The runner records arm wall times and peak allocated CUDA memory for revising this estimate.

## Sources

- [Pinned TRL DPO implementation](https://github.com/huggingface/trl/blob/v0.15.2/trl/trainer/dpo_trainer.py) and [configuration](https://github.com/huggingface/trl/blob/v0.15.2/trl/trainer/dpo_config.py): training, tokenization and disabled-adapter reference behavior.
- [PEFT LoRA documentation](https://huggingface.co/docs/peft/v0.14.0/en/package_reference/lora): adapter configuration.
- [Pinned Qwen model card](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/7ae557604adf67be50417f59c2c2f167def9a775/README.md).
- [Pinned RewardBench card](https://huggingface.co/datasets/allenai/reward-bench/blob/168d848cdbbea9764fae4a544dc9ca1e6cca4931/README.md). Respect the dataset's ODC-BY license and attribution requirements when redistributing its data; this repository contains no benchmark text.
