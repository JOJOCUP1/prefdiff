prefdiff 0.3.1 makes the first-use documentation shorter and removes audit outputs and large examples from the source distribution. Exact matching and all five bundled registries are unchanged.

- Start with installation, a three-line doctor example, strict Tier 1/Tier 2 results and explicit limits.
- Read full audits, SQL benchmarks, scale results and release verification under docs, with bash and PowerShell commands.
- Reduce the sdist from 10,709,010 to 9,240,797 bytes (13.71%) while retaining runtime registries and tests.
- Run the optional watcher in dry-run mode without credentials or remote writes. Deployment on the current Hugging Face account returned HTTP 402 because Docker Spaces require PRO; no Space or paid resource was created.

The tool does not judge answer quality, rescore with a reward model or perform noisy-label detection. Optional fuzzy matching has documented false positives; training effects remain unmeasured. SQL remains equally accurate and faster for exact reversals in the recorded benchmark.

Install from [PyPI](https://pypi.org/project/prefdiff/0.3.1/) with `pip install prefdiff==0.3.1` in your Python environment on bash or PowerShell. See [environment setup](https://github.com/JOJOCUP1/prefdiff/blob/v0.3.1/docs/installation.md) and [the changelog](https://github.com/JOJOCUP1/prefdiff/blob/v0.3.1/CHANGELOG.md).
