# Outreach status

Saved drafts concern agreement with Argilla's LLM-based re-rating, not objective answer errors.

No selected dataset qualifies for the byte-identical, explicitly declared Intel mirror exemption. GenRM's file is byte-identical, but its card names OpenOrca without declaring an Intel mirror.

| Dataset | Status | Discussion | Note |
| --- | --- | --- | --- |
| `mlabonne/chatml_dpo_pairs` | skipped | Not posted | HF_TOKEN is not set |
| `jan-hq/bagel_dpo_binarized` | skipped | Not posted | HF_TOKEN is not set |
| `GenRM/orca_dpo_pairs-Intel` | skipped | Not posted | Not selected for this round by request |
| `HuggingFaceH4/orca_dpo_pairs` | skipped | Not posted | HF_TOKEN is not set |
| `Sharathhebbar24/orca_dpo_pairs` | skipped | Not posted | Not selected for this round by request |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | skipped | Not posted | Not selected for this round by request |
| `bunkalab/topic_based_chatml_dpo_pairs` | skipped | Not posted | Not selected for this round by request |

Run `python scripts/post_outreach.py` after setting `HF_TOKEN` in the environment. Tokens are used in memory only. Existing recorded URLs are skipped. A request interrupted after submission is marked for review and is not retried automatically; inspect the dataset's discussions before clearing that state.

## Remaining publication

No new external URLs were created in this run. HF_TOKEN is absent for the two
registry uploads, two prepared PRs (GenRM and Zangs), watcher Space and community
article. GITHUB_TOKEN is absent for the TRL/Axolotl feature issues and GitHub
0.3.0 release. PYPI_TOKEN is absent for PyPI 0.2.0 and 0.3.0. Social drafts remain
files by request; the three-seed GPU experiment remains unrun.

See [RELEASE.md](../RELEASE.md) for exact remaining commands and
[integration searches](integration_search.json) plus the
[additional queries](integration_search_additional.json). Publication helpers
recheck earlier reports, verify committed results and tests, and record actual
URLs here only after success. No proposed URL is presented as a live result.
