"""Generate bounded batches and measure an exact comparison in a fresh process."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import time


def generate(directory: Path, rows: int) -> dict:
    import pyarrow as pa
    import pyarrow.parquet as pq

    if rows < 1:
        raise ValueError("Rows must be positive")
    directory.mkdir(parents=True, exist_ok=True)
    multiplier = 104729
    while math.gcd(multiplier, rows) != 1:
        multiplier += 2
    schema = pa.schema([(name, pa.string()) for name in ("id", "prompt", "chosen", "rejected")])
    result = {"rows_per_revision": rows, "expected_reversed": (rows + 96) // 97,
              "permutation_multiplier": multiplier, "permutation_offset": 17, "files": {}}
    for side in ("old", "new"):
        path = directory / f"{side}.parquet"
        with pq.ParquetWriter(path, schema, compression="zstd") as writer:
            for start in range(0, rows, 4096):
                batch = []
                for position in range(start, min(start + 4096, rows)):
                    index = position if side == "old" else (position * multiplier + 17) % rows
                    chosen, rejected = f"Answer A for record {index}.", f"Answer B for record {index}."
                    if side == "new" and index % 97 == 0:
                        chosen, rejected = rejected, chosen
                    batch.append({"id": f"{side}-{position}", "prompt": f"Request {index}: compare the two recorded choices.",
                                  "chosen": chosen, "rejected": rejected})
                writer.write_table(pa.Table.from_pylist(batch, schema=schema))
        actual = pq.ParquetFile(path).metadata.num_rows
        if actual != rows:
            raise RuntimeError(f"Expected {rows} rows in {path}, found {actual}")
        result["files"][side] = {"path": path.as_posix(), "rows": actual, "bytes": path.stat().st_size}
    return result


def peak_rss_bytes() -> int:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        *[(name, ctypes.c_size_t) for name in ("PeakWorkingSetSize", "WorkingSetSize",
                          "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                          "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]]

        current = ctypes.windll.kernel32.GetCurrentProcess
        current.restype = wintypes.HANDLE
        measure = ctypes.windll.psapi.GetProcessMemoryInfo
        measure.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        measure.restype = wintypes.BOOL
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if not measure(current(), ctypes.byref(counters), counters.cb):
            raise ctypes.WinError()
        return counters.PeakWorkingSetSize
    import resource

    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(value if sys.platform == "darwin" else value * 1024)


def worker(directory: Path, memory_limit: str) -> dict:
    import duckdb
    import pyarrow
    from prefdiff import compare
    from prefdiff.loader import ColumnMapping

    start = time.perf_counter()
    mapping = ColumnMapping("prompt", "chosen", "rejected")
    with compare(directory / "old.parquet", directory / "new.parquet", old_mapping=mapping, new_mapping=mapping,
                 streaming=True, memory_limit=memory_limit, temp_dir=directory / "temporary") as comparison:
        summary = comparison.summary()
        disk_bytes = comparison.disk_bytes()
    elapsed = time.perf_counter() - start
    return {"seconds": elapsed, "peak_rss_bytes": peak_rss_bytes(), "retained_working_disk_bytes": disk_bytes,
            "memory_limit": memory_limit, "summary": summary, "python": platform.python_version(),
            "platform": platform.platform(), "duckdb": duckdb.__version__, "pyarrow": pyarrow.__version__}


def write_results(output: Path, result: dict) -> None:
    output.mkdir(parents=True, exist_ok=True)
    (output / "scale_metrics.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    measurement = result["measurement"]
    rows = result["input"]["rows_per_revision"]
    total_input = sum(entry["bytes"] for entry in result["input"]["files"].values())
    mib = 1024 ** 2
    unsuccessful = ""
    if result.get("unsuccessful_attempts"):
        unsuccessful = "\nEarlier unsuccessful attempts (no usable completed measurement):\n\n"
        for attempt in result["unsuccessful_attempts"]:
            note = attempt.get("note", "Worker diagnostics are retained in the ignored work directory.")
            unsuccessful += f"- {attempt['memory_limit']}, exit code {attempt['returncode']}: {note}\n"
        unsuccessful += "\nThis report does not establish successful completion at those unsuccessful limits.\n"
    report = f"""# Streaming scale check

Measured {result['measured_at']} in one fresh worker process, with **{rows:,} rows per revision** ({rows * 2:,} input rows). This is a generated exact-identity workload, not a throughput estimate for long real conversations.
{unsuccessful}

| Measurement | Result |
| --- | ---: |
| Comparison wall time | {measurement['seconds']:.3f} seconds |
| Process peak resident memory | {measurement['peak_rss_bytes'] / mib:.2f} MiB |
| DuckDB configured memory limit | {measurement['memory_limit']} |
| Retained database and spill files at completion | {measurement['retained_working_disk_bytes'] / mib:.2f} MiB |
| Two compressed Parquet inputs | {total_input / mib:.2f} MiB |
| Reversed keys | {measurement['summary']['counts']['reversed']:,} |
| Same-orientation keys | {measurement['summary']['counts']['same_orientation']:,} |
| Only-old / only-new / ambiguous keys | 0 / 0 / 0 |
| Unparseable rows | 0 |

The generator writes Arrow batches of 4,096 rows. Every prompt and answer pair is unique; the new revision applies the bijection `(position * {result['input']['permutation_multiplier']} + 17) % rows`, changes every ID, and reverses canonical indices divisible by 97. The expected {result['input']['expected_reversed']:,} reversals and all other class counts are checked before these results are written. Parquet metadata verifies both physical row counts. Input generation runs outside the measured worker.

Timing covers source reads, normalization, hashing, Arrow ingestion, SQL classification, summary and temporary database cleanup. It excludes input generation and CSV/HTML export. Input generation can warm the filesystem cache; a fresh process does not imply cold-cache disk reads. Peak memory is the OS process peak (Windows PeakWorkingSetSize or Unix ru_maxrss), including Python, Arrow and DuckDB; DuckDB's limit is not a process-wide RSS cap. Disk size is the retained working set immediately before cleanup, not sampled peak disk usage. One completed trial is reported; this is a capacity check, not a stable latency comparison with the in-memory implementation or SQL baseline.

Streaming stores parse failures on disk by default. CSV visits every finding lazily, JSON streams parse-failure coordinates, and HTML defaults to 50 reversed pairs while retaining full summary counts and exception sections. Memory can still grow with the text in one Arrow batch and the largest duplicate-identity group, because all coordinates for that finding must be returned together. Explicit caller-supplied issue collectors also retain their copied failures in memory.

Environment: Python {measurement['python']}, DuckDB {measurement['duckdb']}, PyArrow {measurement['pyarrow']}; {measurement['platform']}.

Reproduce from the repository root:

```console
python -m pip install -e ".[stream]"
python -m eval.scale --rows {rows} --work-dir outputs/scale --output eval --memory-limit {measurement['memory_limit']}
```

The large generated files stay under ignored `outputs/scale/`. Small parity fixtures separately cover duplicates, all exact classes, normalization, tied scores, source coordinates, unparseable rows and HTML escaping.
"""
    (output / "SCALE.md").write_text(report, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=2_000_000)
    parser.add_argument("--work-dir", type=Path, default=Path("outputs/scale"))
    parser.add_argument("--output", type=Path, default=Path("eval"))
    parser.add_argument("--memory-limit", default="128MB")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker:
        print(json.dumps(worker(args.work_dir, args.memory_limit)))
        return
    print(f"Generating {args.rows:,} rows per revision", flush=True)
    inputs = generate(args.work_dir, args.rows)
    print("Measuring comparison in a fresh worker", flush=True)
    completed = subprocess.run([sys.executable, "-m", "eval.scale", "--worker", "--work-dir", str(args.work_dir.resolve()),
                                "--memory-limit", args.memory_limit], text=True, capture_output=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    for label, content in (("stdout", completed.stdout), ("stderr", completed.stderr)):
        (args.work_dir / f"worker-{stamp}.{label}").write_text(content, encoding="utf-8")
    with (args.work_dir / "attempts.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"memory_limit": args.memory_limit, "rows_per_revision": args.rows,
                                 "returncode": completed.returncode, "diagnostic_stem": f"worker-{stamp}"}) + "\n")
    if completed.returncode:
        sys.stderr.write(completed.stderr)
        completed.check_returncode()
    measurement = json.loads(completed.stdout)
    expected = {"same_orientation": args.rows - inputs["expected_reversed"], "reversed": inputs["expected_reversed"],
                "only_in_old": 0, "only_in_new": 0, "ambiguous": 0}
    summary = measurement["summary"]
    if summary["counts"] != expected or summary["old_rows"] != args.rows or summary["new_rows"] != args.rows:
        raise RuntimeError(f"Unexpected comparison counts: {summary}")
    if any(summary["unparseable_rows"].values()):
        raise RuntimeError(f"Unexpected parse failures: {summary}")
    result = {"measured_at": datetime.now(timezone.utc).isoformat(), "trials": 1, "worker_returncode": completed.returncode,
              "input": inputs, "measurement": measurement}
    attempts = [json.loads(line) for line in (args.work_dir / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]
    result["unsuccessful_attempts"] = [attempt for attempt in attempts if attempt["returncode"] and attempt["rows_per_revision"] == args.rows]
    write_results(args.output, result)
    print(json.dumps(measurement, indent=2))


if __name__ == "__main__":
    main()
