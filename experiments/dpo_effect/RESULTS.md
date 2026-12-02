# DPO effect results

Status: **NOT RUN** as of 2026-12-02.

The available Windows machine reports only Intel UHD Graphics. `nvidia-smi` is absent and PyTorch is not installed in the project environment. There is no usable CUDA GPU for this experiment. No model weights were downloaded, no adapters were trained and no preference accuracies, differences or confidence intervals were measured.

The complete local runner is `python -m experiments.dpo_effect.run`. It guards CUDA availability before downloading inputs and trains the original and registry-flipped arms with matched settings at three seeds. [README.md](README.md) describes the pinned model, external held-out evaluation, token masking, paired confidence interval, dependency setup and unmeasured planning estimates.

CPU validation covers registry-only swaps, preserved row order and other fields including system messages, overlap exclusions, completion prediction positions, implicit-reward arithmetic and paired-seed aggregation. This does not substitute for a GPU integration test.

Once run on a supported GPU, the runner writes measured per-seed evaluations, `results.json` and `RESULTS.md` under the requested ignored output directory. A confidence interval containing zero is reported as no clear effect. There is currently no evidence from this project for either a beneficial, harmful or null training effect.
