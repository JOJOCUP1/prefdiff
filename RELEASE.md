# Release status

Version **0.3.0 is prepared, not published**, 2026-12-02. The existing public
release is [GitHub v0.2.0](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0).
There is no verified PyPI release URL: the package endpoint returned 404 during
the initial 0.3.0 preparation. Install the current source checkout with `python -m pip install .`.

The [strict summary](eval/HUB_TIERS.md) has five Tier 1 preference datasets and
three Tier 2 evaluation copies. The historical 22-of-43 inventory is retained
with its weak-match breakdown, rather than used as the headline.

## Verified locally

- 418 tests passed; one opt-in network test skipped. The earlier Orca precision
  and recall remain 100%, with 1,966 recorded swaps and no false positives.
- Both 0.2.0 and 0.3.0 wheels/source archives passed Twine checks. Package scope
  inspection excludes caches, credentials, raw inputs and full report outputs.
  The 0.3.0 wheel includes all five checksummed catalogs, 52,344 entries total.
- A separate Python 3.11 environment installed the 0.3.0 wheel and dependencies.
  Imports resolve to its site-packages, version is 0.3.0, `pip check` passes,
  and DuckDB is absent. Installed doctor finds the expected one old Orca match
  in a pinned source-row smoke check. CLI help and report outputs were checked.
- [Package checks and artifact SHA-256 values](eval/package_checks.json) record
  the inspected files. This is a local-wheel install, not a PyPI install.
- [The complete Hub audit](eval/HUB_AUDIT.md) includes zero results, partial
  coverage, exclusions and resource limits. [KTO verification](eval/KTO_CHECK.md)
  independently excludes every negative label from old-match coordinates.
- [The TRL review](eval/TRL_EDITS.md) verifies all 15 Alpaca edit overlaps and
  equality with the newer H4 multiset of 63,135 normalized preference identities.
  TRL has zero old UltraFeedback matches and 1,981 fixed matches.
- The GenRM and Zangs [prepared proposals](eval/proposals.json) each update
  1,966 rows and leave zero unambiguous old-version matches. No PR was opened.

## Publication status

At the start of this run, `PYPI_TOKEN`, `HF_TOKEN` and `GITHUB_TOKEN` were absent
from the process and persistent user/machine environment. No values were saved
or printed, and publication did not fall back to cached credentials. The
configured Git transport can still push source commits; it does not substitute
for the named-token requirement on the actions below.

| Deliverable | Status and reason |
| --- | --- |
| PyPI 0.2.0 and 0.3.0 | Not uploaded: PYPI_TOKEN absent; install from PyPI unverified |
| GitHub 0.3.0 release | Not created: GITHUB_TOKEN absent |
| Orca Hub registry and typed catalog | Prepared locally; HF_TOKEN absent |
| H4 Orca, Mlabonne and Bagel discussions | Three drafts selected; HF_TOKEN absent |
| Other four discussion drafts | Skipped this round by request |
| GenRM and Zangs Hub PRs | Two corrected copies prepared; HF_TOKEN absent |
| TRL and Axolotl feature issues | Drafts and prior-issue search saved; GITHUB_TOKEN absent |
| Watcher Space | Prepared, not deployed: HF_TOKEN absent; free CPU account eligibility must be checked |
| HF community article | [Ready-to-paste Markdown](docs/blog_hf.md); not published without account authorization |
| LinkedIn, Show HN, Reddit and X | Updated files only, as requested |
| T4 training experiment | [Colab notebook](https://colab.research.google.com/github/JOJOCUP1/prefdiff/blob/main/experiments/dpo_effect/colab.ipynb) prepared; no GPU run or measured training effects |

No new public discussion, PR, issue, registry, Space or article URL exists from
this run. [Outreach status](outreach/STATUS.md) records the individual targets.
No entire requested registry was skipped; [KNOWN_FIXES.md](eval/KNOWN_FIXES.md)
explains the unreliable subsets excluded from each family.

## Remaining commands

Run from the repository root in an environment where the needed named tokens
are already configured. Never put token values into shell history or files.
Install the local tools first:

```powershell
python -m pip install -e ".[dev,eval]"
python -m pip install build twine
python -m pytest -q
```

The checked artifacts are already in ignored `outputs/releases/0.2.0/` and
`outputs/releases/0.3.0/` in this workspace. The publisher verifies their
committed checksums. On another checkout, obtain those exact artifacts from this
workspace; a rebuild requires rerunning package checks and committing the new
checksums. Do not silently substitute different bytes.

```powershell
python -m scripts.release_tasks pypi --version 0.2.0
python -m venv outputs/pypi020
& outputs/pypi020/Scripts/python.exe -m pip install prefdiff==0.2.0
& outputs/pypi020/Scripts/prefdiff.exe version
& outputs/pypi020/Scripts/python.exe -m pip check

python -m scripts.release_tasks orca-registry
python -m scripts.release_tasks registry
python scripts/post_outreach.py
python -m scripts.release_tasks proposals
python -m scripts.release_tasks issues
python -m scripts.release_tasks space

python -m scripts.release_tasks pypi --version 0.3.0
python -m venv outputs/pypi030
& outputs/pypi030/Scripts/python.exe -m pip install prefdiff==0.3.0
& outputs/pypi030/Scripts/prefdiff.exe version
& outputs/pypi030/Scripts/python.exe -m pip check
python -m scripts.release_tasks github-release --version 0.3.0
```

Each publisher verifies committed results and passing tests. The shared gate
waits at least two minutes after each public action, records pending submissions
before sending, avoids duplicate destinations, and halts after a rate limit.
Do not reset an uncertain submission until its destination has been inspected.
Existing related reports conservatively suppress proposals and discussions.
Actual successful URLs are recorded in `outreach/publications.json`, this file
and `outreach/STATUS.md`. Switch the README install line only after the clean
PyPI installation succeeds.

The two proposal copies already exist here. To reproduce them on a new checkout:

```powershell
python -m eval.prepare_proposals --cache-dir .cache/huggingface
git add eval/proposals.json
git commit -m "Record regenerated proposal checksums"
```

The Space helper deploys only CPU Basic and leaves `PREFDIFF_POST=0`. After
reviewing dry-run logs, configure a restricted `HF_TOKEN` secret yourself in
Space settings. Enable `PREFDIFF_POST=1` only after all other publishers finish;
do not run them concurrently. [Current Hub documentation](https://huggingface.co/docs/hub/spaces-overview)
describes account-plan eligibility for compute Spaces. [Free CPU Spaces sleep](https://huggingface.co/docs/hub/spaces-gpus#sleep-time),
so this is not guaranteed continuous monitoring. No paid plan or hardware was
requested. Its watchlist is limited to already audited repositories and paths.

For the community article, use the official editor after checking your account
for an earlier copy and waiting two minutes after the last public action:

```powershell
Get-Content -Raw docs/blog_hf.md | Set-Clipboard
Start-Process 'https://huggingface.co/new-blog'
```

Paste and preview the prepared article, publish once, then record its actual URL
in this file and `outreach/STATUS.md`. Stop if any service rate-limits an action.
LinkedIn, Show HN, Reddit and X drafts remain manual files under `launch/`.

## Earlier release checks

The public 0.2.0 release passed six OS/Python jobs in [release-tag CI](https://github.com/JOJOCUP1/prefdiff/actions/runs/46790994658).
The earlier [manual network run](https://github.com/JOJOCUP1/prefdiff/actions/runs/46789137462)
also passed the reusable action smoke test: 12,857 unchanged identities, two
equal-answer ambiguities and zero reversals on identical Intel revisions.
The [scale check](eval/SCALE.md) completed at two million rows per revision;
its earlier unsuccessful 128 MB attempt remains disclosed. No GPU training
experiment has been run locally.
