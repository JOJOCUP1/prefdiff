# Outreach status

## Release 0.3.1

Published and verified on PyPI and GitHub; clean public-index installation
passed. Runtime registries and strict Tier 1 counts are unchanged.

- [pypi:0.3.1](https://pypi.org/project/prefdiff/0.3.1/)
- [release:0.3.1](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.3.1)
- [pypi-file:prefdiff-0.3.1-py3-none-any.whl](https://files.pythonhosted.org/packages/78/62/71cab25f6c120903e87b668b4a928e3dbb5ff4da9ff1902fffddfc731ddb/prefdiff-0.3.1-py3-none-any.whl)
- [pypi-file:prefdiff-0.3.1.tar.gz](https://files.pythonhosted.org/packages/c8/f0/6f365fda277cd4d45cba58bef55bc50c2587b1b2ed5883072e8d0e8b7b52/prefdiff-0.3.1.tar.gz)
- [prefdiff-0.3.1-py3-none-any.whl](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.1/prefdiff-0.3.1-py3-none-any.whl)
- [prefdiff-0.3.1.tar.gz](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.1/prefdiff-0.3.1.tar.gz)

The Space watcher has been replaced on main by the [daily GitHub watcher](../bot/README.md).
It makes no Hugging Face writes and uses one issue in this repository for changed
results. Published 0.3.1 files are unchanged. The three selected dataset discussions
remain blocked by their separate account restriction.

[The manual watcher run](https://github.com/JOJOCUP1/prefdiff/actions/runs/47149880357) passed: all 43 datasets checked, 0 changes and 0 errors. No issue was needed.

## Dataset discussions

Saved drafts report exact old-version matches against published Orca and UltraFeedback changes, not objective answer errors or actual model training.

No selected dataset qualifies for the byte-identical, explicitly declared Intel mirror exemption. GenRM's file is byte-identical, but its card names OpenOrca without declaring an Intel mirror.

| Dataset | Status | Discussion | Note |
| --- | --- | --- | --- |
| `mlabonne/chatml_dpo_pairs` | blocked | Not posted | HTTP 429; complete post-attempt review found no new thread. The Hub UI still disables discussion creation for this new account. |
| `jan-hq/bagel_dpo_binarized` | blocked | Not posted | Not attempted while the Hub UI disables discussion creation for this new account. |
| `GenRM/orca_dpo_pairs-Intel` | skipped | Not posted | Not selected for this round by request |
| `HuggingFaceH4/orca_dpo_pairs` | blocked | Not posted | Not attempted while the Hub UI disables discussion creation for this new account. |
| `Sharathhebbar24/orca_dpo_pairs` | skipped | Not posted | Not selected for this round by request |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | skipped | Not posted | Not selected for this round by request |
| `bunkalab/topic_based_chatml_dpo_pairs` | skipped | Not posted | Not selected for this round by request |

## Published URLs

- [GitHub v0.3.0 release and changelog](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.3.0)
- [GitHub wheel](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0-py3-none-any.whl)
- [GitHub source archive](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0.tar.gz)
- [All five typed registries at the published revision](https://huggingface.co/datasets/matejoju/prefdiff-known-fixes/tree/0711c215afd3b3143578cea18827c93c8756f769)
- [Legacy Orca reversal registry at the published revision](https://huggingface.co/datasets/matejoju/prefdiff-known-reversals/tree/f1ba0163b12c84e8e46bf1dcd8aae24fc9feb9b5)
- [PyPI 0.3.0](https://pypi.org/project/prefdiff/0.3.0/)
- [PyPI wheel](https://files.pythonhosted.org/packages/94/b8/1afb715d265e5a815e7da28e1561997c9e11da9b74ba45387ab2e6ebfddb/prefdiff-0.3.0-py3-none-any.whl)
- [PyPI source archive](https://files.pythonhosted.org/packages/69/cc/a53916f5c916d5df7709bff53903b62cdc3fe2dc3381b1ce4ae0d2e43ce4/prefdiff-0.3.0.tar.gz)

## Current status

On 2026-12-03, both Hub registry repositories and PyPI 0.3.0 were published.
Public registry files, dataset cards and release artifacts match the recorded
checksums. A clean Python 3.11 environment installed the checked wheel from PyPI
and passed the catalog, CLI, report and dependency checks. The README now uses
`pip install prefdiff`.

The three selected drafts use the strict Tier 1 counts: H4 Orca 1,966, Mlabonne
1,966, and Bagel 3,670 (2,136 reversals plus 1,534 chosen-answer changes).
Mlabonne's first submission returned HTTP 429; a complete read-only review found
no new thread. The Hub UI still disables discussion creation for the new account.
H4 and Bagel were not attempted. The user resumed the work; after reviewing the
halt, independent PyPI and GitHub publication continued. No HF discussion was
retried, and the two-minute public-action interval remains in use.

Recheck existing discussions and the saved submission state when the Hub limit
clears. Other prepared PRs, integration issues and the article
remain unpublished. Social drafts remain files and the GPU experiment remains
unrun. See [RELEASE.md](../RELEASE.md).
