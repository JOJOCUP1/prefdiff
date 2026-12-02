# Release status

Version 0.2.0 is being prepared. Package publication, CI, registry publication and release links will be recorded here after verification. Installation from the source checkout is supported; a PyPI installation is not yet verified.

Release-readiness CI passed all six OS/Python jobs at [ed48beb](https://github.com/JOJOCUP1/prefdiff/actions/runs/46784313189).

Hugging Face registry publication was skipped on 2026-12-02 because `HF_TOKEN` is absent from the process environment. No token value was printed or stored. After setting it, run `python scripts/publish_registry.py`; the script discovers the account and prints the published URL. The local registry and card are complete and validated against all three earlier downstream checks.
