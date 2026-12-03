# Release status

Version **0.3.0 is published on GitHub**. On 2026-12-03, both Hugging Face
registry repositories were published under `matejoju`. The PyPI account
`matejoju` is created and its email is verified. Publication still needs 2FA
setup and an API token.

## Published URLs

- [GitHub v0.3.0 release and changelog](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.3.0)
- [0.3.0 wheel](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0-py3-none-any.whl)
- [0.3.0 source archive](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0.tar.gz)
- [All five typed registries at the published revision](https://huggingface.co/datasets/matejoju/prefdiff-known-fixes/tree/0711c215afd3b3143578cea18827c93c8756f769)
- [Legacy Orca reversal registry at the published revision](https://huggingface.co/datasets/matejoju/prefdiff-known-reversals/tree/f1ba0163b12c84e8e46bf1dcd8aae24fc9feb9b5)

GitHub reports SHA-256 digests matching the committed [package checks](eval/package_checks.json)
for both assets. Keep these exact files for the eventual PyPI upload.

## Verified locally

- 418 tests passed; one opt-in network test skipped after the release preparation changes.
- The README description is directly below the title. Repo-local Git author name
  is `Mate Jojua`; the configured email is unchanged. Commits were pushed normally.
- The rebuilt wheel and source archive passed `twine check` and archive inspection.
  The wheel includes all five checksummed catalogs, 52,344 entries total.
- A fresh Python 3.11 environment installed the local wheel and dependencies.
  Imports resolve to its site-packages, version is 0.3.0, `pip check` passes,
  and DuckDB is absent. Installed `doctor` finds the expected one old Orca match
  from a pinned source row. JSON, CSV, HTML and CLI help were checked.
- PyPI's 0.3.0 JSON endpoint returned HTTP 404. Installation from PyPI has not
  been verified; the README retains `python -m pip install .`.

The [strict summary](eval/HUB_TIERS.md) has five Tier 1 preference datasets and
three Tier 2 evaluation copies. The loose 22-of-43 inventory remains lower down,
with its weak-match breakdown. The original Orca precision and recall remain
100%, recovering 1,966 recorded swaps with no false positives. SQL gives the
same classifications and is faster. No GPU training effect has been measured.

## Publication status

GitHub CLI uses the existing `JOJOCUP1` authentication. Hugging Face CLI is now
authenticated as `matejoju`, using a fine-grained token authorized for repository
creation/management of repositories created by that token and external dataset
discussions. The token is saved in the standard Hugging Face CLI credential
store. No token value was printed or committed.

The publisher reran the full suite on 2026-12-03: 418 passed, one opt-in network
test skipped. It checked committed registry checksums before upload, then
downloaded the published files without authentication at their new revision pins
and verified byte-for-byte SHA-256 equality with the local files. The typed
catalog contains 52,344 entries across Orca, UltraFeedback, Alpaca, GSM8K and MMLU;
the compatibility export contains the same 1,966 Orca reversals as before.

| Deliverable | Status |
| --- | --- |
| GitHub 0.3.0 with changelog, wheel and sdist | Published; links above |
| All five Hub registries and legacy Orca export | Published and downloaded checksums verified |
| PyPI 0.3.0 | Not uploaded; verified account requires 2FA before API token creation |
| Clean `pip install prefdiff==0.3.0` | Not run against PyPI; local-wheel smoke passed |
| Other four discussion drafts | Not selected for this round |

| Dataset | Discussion outcome |
| --- | --- |
| `HuggingFaceH4/orca_dpo_pairs` | blocked: Not attempted after the Mlabonne request returned HTTP 429. Public actions halted. |
| `mlabonne/chatml_dpo_pairs` | blocked: HTTP 429; complete post-attempt review found only the two pre-existing unrelated threads. Public actions halted. |
| `jan-hq/bagel_dpo_binarized` | blocked: Not attempted after the Mlabonne request returned HTTP 429. Public actions halted. |

The selected discussions report 1,966 Tier 1 rows in H4 Orca, 1,966 in Mlabonne,
and 3,670 in Bagel: 2,136 reversals plus 1,534 chosen-answer changes. Bagel's nine
Alpaca edits are excluded. Mlabonne's existing discussions were checked before
the first submission. That submission returned HTTP 429; the post-attempt
read-only review found only the two pre-existing unrelated threads. No new
discussion was observed. H4 and Bagel were not attempted. The global public-action
halt remains active, including Git pushes; the new Hub publication records are
committed locally. [Outreach status](outreach/STATUS.md) records each target.

## Remaining commands

After reviewing the rate-limit halt and creating the PyPI credential, use the checked GitHub assets in
`outputs/releases/0.3.0/`. The helpers accept `PYPI_TOKEN` and `HF_TOKEN` through
the environment; never put token values in commands, logs or committed files.

```powershell
python -m scripts.release_tasks pypi --version 0.3.0
python -m venv outputs/pypi030
& outputs/pypi030/Scripts/python.exe -m pip install prefdiff==0.3.0
& outputs/pypi030/Scripts/prefdiff.exe version
& outputs/pypi030/Scripts/python.exe -m pip check
```

After the clean PyPI install succeeds, change the README install line to
`pip install prefdiff`. Add only verified publication URLs to this file and
`outreach/STATUS.md`, then commit and push. Do not upload a rebuilt 0.3.0 under
the same filenames after publishing these assets.

Publishers verify committed results and passing tests, check for earlier related
reports, wait two minutes between public actions and stop on a rate limit.
An uncertain submission must be inspected before retrying. No duplicate
discussion, PR or issue should be opened.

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
