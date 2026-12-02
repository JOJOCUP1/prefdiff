# Release status

Version **0.3.0 is published on GitHub**, 2026-12-02. PyPI and Hugging Face
publication remain blocked by missing credentials and unavailable browser automation.

## Published URLs

- [GitHub v0.3.0 release and changelog](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.3.0)
- [0.3.0 wheel](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0-py3-none-any.whl)
- [0.3.0 source archive](https://github.com/JOJOCUP1/prefdiff/releases/download/v0.3.0/prefdiff-0.3.0.tar.gz)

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

The current request explicitly authorized browser credentials and existing CLI
authentication. GitHub CLI was already authenticated as `JOJOCUP1` and published
the release. Hugging Face CLI reports not logged in, and twine has no saved PyPI
credential. No token was created, printed or committed.

The browser connector timed out. Desktop Computer Use then stopped because it
could not reliably determine Opera's current URL. Browser automation could not
continue in this turn, so it could not create the requested tokens.

| Deliverable | Status |
| --- | --- |
| GitHub 0.3.0 with changelog, wheel and sdist | Published; links above |
| PyPI 0.3.0 | Not uploaded; API token unavailable |
| Clean `pip install prefdiff==0.3.0` | Not run against PyPI; local-wheel smoke passed |
| All five Hub registries and legacy Orca export | Prepared locally; Hugging Face authentication unavailable |
| H4 Orca, Mlabonne and Bagel discussions | Current drafts committed; no discussions posted |
| Other four discussion drafts | Not selected for this round |

The selected discussions report 1,966 Tier 1 rows in H4 Orca, 1,966 in Mlabonne,
and 3,670 in Bagel: 2,136 reversals plus 1,534 chosen-answer changes. Bagel's nine
Alpaca edits are excluded. [Outreach status](outreach/STATUS.md) records each target.

## Remaining commands

Once the requested credentials are available, use the checked GitHub assets in
`outputs/releases/0.3.0/`. The helpers accept `PYPI_TOKEN` and `HF_TOKEN` through
the environment; never put token values in commands, logs or committed files.

```powershell
python -m scripts.release_tasks pypi --version 0.3.0
python -m venv outputs/pypi030
& outputs/pypi030/Scripts/python.exe -m pip install prefdiff==0.3.0
& outputs/pypi030/Scripts/prefdiff.exe version
& outputs/pypi030/Scripts/python.exe -m pip check

python -m scripts.release_tasks registry
python -m scripts.release_tasks orca-registry
python scripts/post_outreach.py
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
