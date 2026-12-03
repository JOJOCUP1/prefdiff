# Release status

Version **0.3.0 is published on PyPI and GitHub**. Both Hugging Face registry
repositories are published under `matejoju`. The three requested dataset
discussions remain blocked by Hugging Face's new-account posting limit.

## Published URLs

- [GitHub v0.3.0 release and changelog](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.3.0)
- [GitHub wheel](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0-py3-none-any.whl)
- [GitHub source archive](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0.tar.gz)
- [All five typed registries at the published revision](https://huggingface.co/datasets/matejoju/prefdiff-known-fixes/tree/0711c215afd3b3143578cea18827c93c8756f769)
- [Legacy Orca reversal registry at the published revision](https://huggingface.co/datasets/matejoju/prefdiff-known-reversals/tree/f1ba0163b12c84e8e46bf1dcd8aae24fc9feb9b5)
- [PyPI 0.3.0](https://pypi.org/project/prefdiff/0.3.0/)
- [PyPI wheel](https://files.pythonhosted.org/packages/94/b8/1afb715d265e5a815e7da28e1561997c9e11da9b74ba45387ab2e6ebfddb/prefdiff-0.3.0-py3-none-any.whl)
- [PyPI source archive](https://files.pythonhosted.org/packages/69/cc/a53916f5c916d5df7709bff53903b62cdc3fe2dc3381b1ce4ae0d2e43ce4/prefdiff-0.3.0.tar.gz)

## Verification

- 418 tests passed; one opt-in network test skipped before publication.
- PyPI and GitHub contain the same checked wheel and source archive. Their sizes
  and SHA-256 digests match [package_checks.json](eval/package_checks.json).
- A clean Python 3.11 virtual environment installed `prefdiff==0.3.0` directly
  from the public PyPI index with pip's isolated mode and no download cache.
  The install report identifies the checked wheel from `files.pythonhosted.org`.
- Installed imports resolve to that environment's site-packages, version is
  0.3.0, `pip check` passes and DuckDB is absent. The bundled catalog has 52,344
  entries. `doctor` recovers the expected one old Orca match from a pinned source
  row, and its JSON, CSV, HTML and CLI help checks pass.
- Both public Hub registries were downloaded again at their published pins.
  Registry files and dataset cards match the local SHA-256 checksums. The
  compatibility export contains the same 1,966 Orca reversals.
- The README description is directly below the title and its install command is
  now `pip install prefdiff`. Repo-local Git author name is `Mate Jojua`.

The immutable 0.3.0 artifacts retain the pre-upload README snapshot, including
its old publication-pending sentence. The current GitHub README has the updated
install command. No published artifact was replaced or rebuilt.

The [strict summary](eval/HUB_TIERS.md) has five Tier 1 preference datasets and
three Tier 2 evaluation copies. The loose 22-of-43 inventory remains lower down,
with its weak-match breakdown. The original Orca result remains 1,966/1,966 with
100% precision and recall against recorded swaps. SQL is equally accurate and
faster for that exact detection task. No GPU training effect has been measured.

## Account and publication status

GitHub CLI uses `JOJOCUP1`. Hugging Face CLI and PyPI use `matejoju`. PyPI email
verification and authenticator 2FA are complete. Twine's project-scoped token is
stored in Windows Credential Manager; no credential value is committed.

| Deliverable | Status |
| --- | --- |
| PyPI 0.3.0 and clean public-index installation | Published and verified |
| GitHub 0.3.0 with changelog, wheel and sdist | Published; links above |
| All five Hub registries and legacy Orca export | Published and checksums verified |
| H4 Orca discussion: 1,966 Tier 1 rows | Blocked by the Hub account limit |
| Mlabonne discussion: 1,966 Tier 1 rows | HTTP 429; no new thread observed after review |
| Bagel discussion: 3,670 Tier 1 rows | Blocked by the Hub account limit |
| Other four discussion drafts | Not selected for this round |

Bagel's count is 2,136 reversals plus 1,534 chosen-answer changes; nine Alpaca
edits are excluded. [Outreach status](outreach/STATUS.md) records each target.

The first discussion request returned HTTP 429, so the public-action batch
stopped. A complete read-only review found only the two pre-existing unrelated
Mlabonne threads. On the user's resumed run, the Hub UI still disabled the title
field and Create discussion button and explained its new-account limit. No
discussion request was retried. After reviewing that halt, independent PyPI and
GitHub work resumed. Public actions keep a two-minute interval and stop on a new
rate-limit response.

## Remaining work

Post only the three selected discussions once Hugging Face allows the account
to create them. Recheck all open/closed threads first and inspect the saved
submission state before resuming; never retry an uncertain submission blindly.
No discussion URL is claimed before a thread exists.

## Earlier work

The [GitHub 0.2.0 release](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0)
and its [six-job CI](https://github.com/JOJOCUP1/prefdiff/actions/runs/46790994658)
remain available. The [manual network run](https://github.com/JOJOCUP1/prefdiff/actions/runs/46789137462)
passed the reusable action smoke test. [Scale results](eval/SCALE.md) include
both the completed two-million-row run and the unsuccessful smaller-memory attempt.

The GenRM and Zangs [prepared proposals](eval/proposals.json), TRL/Axolotl issue
drafts, watcher Space and [community article](docs/blog_hf.md) remain unpublished.
Social drafts remain under `launch/`. The [Colab recipe](https://colab.research.google.com/github/JOJOCUP1/prefdiff/blob/main/experiments/dpo_effect/colab.ipynb)
has not produced a GPU training result. [Registry evidence and exclusions](eval/KNOWN_FIXES.md),
[the complete Hub audit](eval/HUB_AUDIT.md), [KTO verification](eval/KTO_CHECK.md)
and [all 15 TRL edit overlaps](eval/TRL_EDITS.md) retain their measured scope.

Published pypi:0.3.0: https://pypi.org/project/prefdiff/0.3.0/

Published pypi-file:prefdiff-0.3.0-py3-none-any.whl: https://files.pythonhosted.org/packages/94/b8/1afb715d265e5a815e7da28e1561997c9e11da9b74ba45387ab2e6ebfddb/prefdiff-0.3.0-py3-none-any.whl

Published pypi-file:prefdiff-0.3.0.tar.gz: https://files.pythonhosted.org/packages/69/cc/a53916f5c916d5df7709bff53903b62cdc3fe2dc3381b1ce4ae0d2e43ce4/prefdiff-0.3.0.tar.gz
