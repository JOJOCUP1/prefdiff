# Release status

Version 0.2.0 is being prepared. Package publication, CI, registry publication and release links will be recorded here after verification. Installation from the source checkout is supported; a PyPI installation is not yet verified.

The extended tool passed all six OS/Python jobs at [86c90ac](https://github.com/JOJOCUP1/prefdiff/actions/runs/46789127566). The [manual network run](https://github.com/JOJOCUP1/prefdiff/actions/runs/46789137462) also passed all six jobs and the reusable action smoke test. Its downloaded artifacts contain the expected identical-revision result: 12,857 unchanged pairs, two identical-answer ambiguities and zero reversals or parse failures.

Hugging Face registry publication was skipped on 2026-12-02 because `HF_TOKEN` is absent from the process environment. No token value was printed or stored. After setting it, run `python scripts/publish_registry.py`; the script discovers the account and prints the published URL. The local registry and card are complete and validated against all three earlier downstream checks.
