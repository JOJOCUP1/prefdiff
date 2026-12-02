# Outreach status

Saved drafts report exact old-version matches against published Orca and UltraFeedback changes, not objective answer errors or actual model training.

No selected dataset qualifies for the byte-identical, explicitly declared Intel mirror exemption. GenRM's file is byte-identical, but its card names OpenOrca without declaring an Intel mirror.

| Dataset | Status | Discussion | Note |
| --- | --- | --- | --- |
| `mlabonne/chatml_dpo_pairs` | blocked | Not posted | Hugging Face CLI is not logged in; browser token creation was blocked |
| `jan-hq/bagel_dpo_binarized` | blocked | Not posted | Hugging Face CLI is not logged in; browser token creation was blocked |
| `GenRM/orca_dpo_pairs-Intel` | skipped | Not posted | Not selected for this round by request |
| `HuggingFaceH4/orca_dpo_pairs` | blocked | Not posted | Hugging Face CLI is not logged in; browser token creation was blocked |
| `Sharathhebbar24/orca_dpo_pairs` | skipped | Not posted | Not selected for this round by request |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | skipped | Not posted | Not selected for this round by request |
| `bunkalab/topic_based_chatml_dpo_pairs` | skipped | Not posted | Not selected for this round by request |

Run `python scripts/post_outreach.py` after setting `HF_TOKEN` in the environment. Tokens are used in memory only. Existing recorded URLs are skipped. A request interrupted after submission is marked for review and is not retried automatically; inspect the dataset's discussions before clearing that state.

Published links:

- release:0.3.0: https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.3.0
- prefdiff-0.3.0-py3-none-any.whl: https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0-py3-none-any.whl
- prefdiff-0.3.0.tar.gz: https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0.tar.gz

## Remaining publication

On 2026-12-02, the browser connector timed out and desktop Computer Use stopped
because it could not reliably determine Opera's current URL. No Hugging Face or
PyPI token was created. `hf auth whoami` reports not logged in; twine has no
saved PyPI credential. GitHub publication used the existing authenticated CLI.

The three selected discussion drafts use the current Tier 1 results: H4 Orca
1,966, Mlabonne 1,966, and Bagel 3,670 (2,136 reversals plus 1,534 chosen-answer
changes). No discussion or registry was published. All five registries and the
legacy Orca export remain prepared locally.

PyPI 0.3.0 still returns HTTP 404. The clean install checked the local wheel,
not PyPI, so the README still documents installation from source. Other prepared
PRs, issues, the watcher and the article remain unpublished. Social drafts remain
files and the GPU experiment remains unrun. See [RELEASE.md](../RELEASE.md).
