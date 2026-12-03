# Installation

Use Python 3.11 or newer. Create an isolated environment to avoid system-Python restrictions. These commands do not require shell activation or a PowerShell execution-policy change.

macOS/Linux (bash):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install prefdiff
.venv/bin/prefdiff doctor data.parquet --html report.html
```

Windows (PowerShell):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install prefdiff
.\.venv\Scripts\prefdiff.exe doctor data.parquet --html report.html
```

Replace `data.parquet` with your dataset. In other examples, `python`, `pip` and `prefdiff` mean the executables in your chosen Python environment. If it is not activated, use the explicit paths above. The Windows launcher may also select a newer installed Python version.

## Development

Git and Python are required. The source checkout includes evaluation scripts and example files; the wheel installs only the CLI and its runtime registries. DuckDB is optional for normal use and included in the `eval` and `stream` extras.

macOS/Linux (bash):

```bash
git clone https://github.com/JOJOCUP1/prefdiff.git
cd prefdiff
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,eval]'
.venv/bin/python -m pytest -q
.venv/bin/prefdiff compare examples/old.jsonl examples/new.jsonl --old-mapping examples/simple.mapping.json --new-mapping examples/simple.mapping.json --html report.html
```

Windows (PowerShell):

```powershell
git clone https://github.com/JOJOCUP1/prefdiff.git
cd prefdiff
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[dev,eval]'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\prefdiff.exe compare examples/old.jsonl examples/new.jsonl --old-mapping examples/simple.mapping.json --new-mapping examples/simple.mapping.json --html report.html
```

The example finds one reversal and one unchanged pair. CI tests Python 3.11 and 3.12 on Ubuntu, macOS and Windows. Normal tests make no network requests.

For the previously measured dependency versions, install `requirements.lock` into a separate environment before installing the project with `--no-deps`. Optional network tests can be enabled explicitly:

macOS/Linux (bash):

```bash
PREFDIFF_NETWORK_TESTS=1 .venv/bin/python -m pytest -q -m network
```

Windows (PowerShell):

```powershell
$env:PREFDIFF_NETWORK_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q -m network
Remove-Item Env:PREFDIFF_NETWORK_TESTS
```
