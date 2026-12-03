# Outreach status

Saved drafts report exact old-version matches against published Orca and UltraFeedback changes, not objective answer errors or actual model training.

No selected dataset qualifies for the byte-identical, explicitly declared Intel mirror exemption. GenRM's file is byte-identical, but its card names OpenOrca without declaring an Intel mirror.

| Dataset | Status | Discussion | Note |
| --- | --- | --- | --- |
| `mlabonne/chatml_dpo_pairs` | blocked | Not posted | HTTP 429; complete post-attempt review found only the two pre-existing unrelated threads. Public actions halted. |
| `jan-hq/bagel_dpo_binarized` | blocked | Not posted | Not attempted after the Mlabonne request returned HTTP 429. Public actions halted. |
| `GenRM/orca_dpo_pairs-Intel` | skipped | Not posted | Not selected for this round by request |
| `HuggingFaceH4/orca_dpo_pairs` | blocked | Not posted | Not attempted after the Mlabonne request returned HTTP 429. Public actions halted. |
| `Sharathhebbar24/orca_dpo_pairs` | skipped | Not posted | Not selected for this round by request |
| `Zangs3011/intel_orca_dpo_pairs_ChatML_format` | skipped | Not posted | Not selected for this round by request |
| `bunkalab/topic_based_chatml_dpo_pairs` | skipped | Not posted | Not selected for this round by request |

Run `python scripts/post_outreach.py` after setting `HF_TOKEN` in the environment. Tokens are used in memory only. Existing recorded URLs are skipped. A request interrupted after submission is marked for review and is not retried automatically; inspect the dataset's discussions before clearing that state.

## Published URLs

- [GitHub v0.3.0 release and changelog](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.3.0)
- [0.3.0 wheel](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0-py3-none-any.whl)
- [0.3.0 source archive](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0.tar.gz)
- [All five typed registries at the published revision](https://huggingface.co/datasets/matejoju/prefdiff-known-fixes/tree/0711c215afd3b3143578cea18827c93c8756f769)
- [Legacy Orca reversal registry at the published revision](https://huggingface.co/datasets/matejoju/prefdiff-known-reversals/tree/f1ba0163b12c84e8e46bf1dcd8aae24fc9feb9b5)

## Current status

On 2026-12-03, the Hugging Face account and CLI authentication were completed.
Both registry repositories are published, with all uploaded registry files
downloaded again at the published revisions and checked against local SHA-256
values. Tokens were not printed or committed.

The three selected drafts use the strict Tier 1 counts: H4 Orca 1,966,
Mlabonne 1,966, and Bagel 3,670 (2,136 reversals plus 1,534 chosen-answer
changes). Only these three destinations were selected. The table above records
the actual outcome of the fresh duplicate-report review and publication.

The first discussion request, to Mlabonne, returned HTTP 429. A complete read-only
review afterward found only the two pre-existing unrelated threads; no new
discussion was observed. H4 and Bagel were not attempted. Public actions and Git
pushes remain halted. The new publication records are committed locally.

The PyPI account `matejoju` is created and its primary email is verified.
API token creation redirects to mandatory 2FA setup. The owner needs to save
recovery codes and enroll an authenticator or security device. No PyPI upload or clean
installation from PyPI has been claimed. Other prepared PRs, integration issues,
the watcher and the article remain unpublished. Social drafts remain files and
the GPU experiment remains unrun. See [RELEASE.md](../RELEASE.md).
