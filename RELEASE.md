# Release status

Version **0.2.0**, 2026-12-02. Source release and package assets: [GitHub v0.2.0](https://github.com/JOJOCUP1/prefdiff/releases/tag/v0.2.0). Changes are in [CHANGELOG.md](CHANGELOG.md).

## Verified

- `python -m build` produced a wheel and source distribution; both passed `python -m twine check`. Final packaging uses an explicit source allowlist. Archive inspection confirms that full reports, scale inputs, caches and credentials are excluded. The wheel contains only the package and its metadata/license.
- A new Python 3.11 virtual environment installed the wheel with pip. `prefdiff version` and installed metadata report `0.2.0`; the bundled repository example gives one reversal and one unchanged pair. Imports resolve to that environment's site-packages, and `pip check` reports no broken requirements. The base install works without DuckDB.
- Local suite: **346 passed, 1 skipped**. The skipped network test is opt-in. All 11 streaming tests also passed with the declared minimum DuckDB 1.2.2 and PyArrow 23.0.1 in a separate environment.
- [Release-preparation CI](https://github.com/JOJOCUP1/prefdiff/actions/runs/46790600693) passed all six OS/Python jobs at `2d4ed97`: Ubuntu, Windows and macOS with Python 3.11 and 3.12.
- [Release-tag CI](https://github.com/JOJOCUP1/prefdiff/actions/runs/46790994658) also passed all six jobs at `b8e62e3`. Downloaded release assets match the local artifact checksums and GitHub's published digests.
- The [manual network run](https://github.com/JOJOCUP1/prefdiff/actions/runs/46789137462) passed all six jobs and the reusable action smoke test. Its downloaded artifacts have the expected identical-revision result: 12,857 unchanged pairs, two identical-answer ambiguities and zero reversals or parse failures. PR-comment submission is covered with mocks; the live smoke run writes the job summary and artifacts without a PR comment.
- The [scale check](eval/SCALE.md) completed with two million rows per revision. The earlier unsuccessful 128 MB attempt is disclosed separately.

## Not published or not run

**PyPI:** upload was skipped because `PYPI_TOKEN` was absent from the process and persistent user/machine environment. There is no verified PyPI release link. A clean installation from the built wheel is verified; `pip install prefdiff` from PyPI is not verified. Install from this checkout with `pip install .` or use the GitHub release wheel until publication.

**Hugging Face registry:** publication was skipped because `HF_TOKEN` was absent. There is no published registry dataset URL. The local [registry and card](registry/README.md) are complete and validated against the earlier downstream checks. After setting the token, run `python scripts/publish_registry.py`; it discovers the account and prints the published URL.

**Discussions:** all seven measured drafts are saved, but none was posted because `HF_TOKEN` was absent. [outreach/STATUS.md](outreach/STATUS.md) records each dataset. Run `python scripts/post_outreach.py` after setting the token. It records successful URLs and avoids automatically retrying uncertain submissions.

**Training:** [the paired DPO recipe](experiments/dpo_effect/README.md) is not run because this host has no usable CUDA GPU. No preference accuracy, training difference or confidence interval was measured. CPU preparation/scoring tests are not a GPU integration test.

## Finish PyPI publication

With `PYPI_TOKEN` set in the environment, rebuild and upload the two named artifacts. In PowerShell:

```powershell
python -m build
python -m twine check dist/prefdiff-0.2.0-py3-none-any.whl dist/prefdiff-0.2.0.tar.gz
$env:TWINE_USERNAME = '__token__'
$env:TWINE_PASSWORD = $env:PYPI_TOKEN
python -m twine upload --non-interactive dist/prefdiff-0.2.0-py3-none-any.whl dist/prefdiff-0.2.0.tar.gz
Remove-Item Env:TWINE_PASSWORD
```

Then verify `pip install prefdiff==0.2.0` and `prefdiff version` in another new virtual environment, and update this status with the actual PyPI URL. Keep token values out of commands, files and logs; the example references an environment variable and never expands its value into a command argument.

## Follow-up publication preflight

On 2026-12-02, PYPI_TOKEN, HF_TOKEN and GITHUB_TOKEN were all absent from process and persistent environments. Token-dependent publication/posting is skipped. This round selects only H4 Orca, Mlabonne and Bagel discussions; the other four are explicitly skipped. Git commits continue using the configured identity.
