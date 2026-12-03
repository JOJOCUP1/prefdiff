# Streaming scale check

Measured 2026-12-02T01:48:13.351327+00:00 in one fresh worker process, with **2,000,000 rows per revision** (4,000,000 input rows). This is a generated exact-identity workload, not a throughput estimate for long real conversations.

Earlier unsuccessful attempts (no usable completed measurement):

- 128MB, exit code 1: Initial wrapper did not retain captured worker stderr; failure cause unknown. No completed comparison measurement.

This report does not establish successful completion at those unsuccessful limits.


| Measurement | Result |
| --- | ---: |
| Comparison wall time | 406.372 seconds |
| Process peak resident memory | 682.88 MiB |
| DuckDB configured memory limit | 512MB |
| Retained database and spill files at completion | 1253.31 MiB |
| Two compressed Parquet inputs | 48.91 MiB |
| Reversed keys | 20,619 |
| Same-orientation keys | 1,979,381 |
| Only-old / only-new / ambiguous keys | 0 / 0 / 0 |
| Unparseable rows | 0 |

The generator writes Arrow batches of 4,096 rows. Every prompt and answer pair is unique; the new revision applies the bijection `(position * 104729 + 17) % rows`, changes every ID, and reverses canonical indices divisible by 97. The expected 20,619 reversals and all other class counts are checked before these results are written. Parquet metadata verifies both physical row counts. Input generation runs outside the measured worker.

Timing covers source reads, normalization, hashing, Arrow ingestion, SQL classification, summary and temporary database cleanup. It excludes input generation and CSV/HTML export. Input generation can warm the filesystem cache; a fresh process does not imply cold-cache disk reads. Peak memory is the OS process peak (Windows PeakWorkingSetSize or Unix ru_maxrss), including Python, Arrow and DuckDB; DuckDB's limit is not a process-wide RSS cap. Disk size is the retained working set immediately before cleanup, not sampled peak disk usage. One completed trial is reported; this is a capacity check, not a stable latency comparison with the in-memory implementation or SQL baseline.

Streaming stores parse failures on disk by default. CSV visits every finding lazily, JSON streams parse-failure coordinates, and HTML defaults to 50 reversed pairs while retaining full summary counts and exception sections. Memory can still grow with the text in one Arrow batch and the largest duplicate-identity group, because all coordinates for that finding must be returned together. Explicit caller-supplied issue collectors also retain their copied failures in memory.

Environment: Python 3.11.18, DuckDB 1.5.6, PyArrow 23.0.1; Windows-10-10.0.26200-SP0.

Reproduce from the repository root:

macOS/Linux (bash):

```bash
python -m pip install -e ".[stream]"
python -m eval.scale --rows 2000000 --work-dir outputs/scale --output eval --memory-limit 512MB
```

Windows (PowerShell):

```powershell
python -m pip install -e ".[stream]"
python -m eval.scale --rows 2000000 --work-dir outputs/scale --output eval --memory-limit 512MB
```

The large generated files stay under ignored `outputs/scale/`. Small parity fixtures separately cover duplicates, all exact classes, normalization, tied scores, source coordinates, unparseable rows and HTML escaping.
