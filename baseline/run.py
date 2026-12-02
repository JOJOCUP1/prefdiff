"""Run the SQL baseline against mapped local dataset files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

import duckdb

from prefdiff.loader import ColumnMapping, Record, load_mapping


SQL_PATH = Path(__file__).with_name("reversals.sql")
PREPARE_SQL, COMPARE_SQL = SQL_PATH.read_text(encoding="utf-8").split(";\n\n", 1)


def quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def quote_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def file_projection(path: str | Path, mapping: ColumnMapping, side: str) -> str:
    if mapping.extraction != "text" or mapping.chosen_score is not None:
        raise ValueError("The SQL baseline accepts unscored flat text mappings only")
    path = Path(path).absolute()
    fields = [mapping.prompt, mapping.chosen, mapping.rejected]
    if path.suffix.lower() == ".parquet":
        reader = f"read_parquet({quote_string(str(path))})"
    elif path.suffix.lower() in {".jsonl", ".ndjson"}:
        columns = ", ".join(f"{quote_string(name)}: 'VARCHAR'" for name in dict.fromkeys(fields))
        reader = (
            f"read_json({quote_string(str(path))}, format='newline_delimited', "
            f"columns={{{columns}}})"
        )
    else:
        raise ValueError(f"Unsupported input format: {path}")
    projection = ", ".join(
        f"{quote_identifier(field)} AS {name}"
        for field, name in zip(fields, ["prompt", "chosen", "rejected"])
    )
    return f"SELECT {quote_string(side)} AS side, {projection} FROM {reader}"


def connect_files(
    old: str | Path, new: str | Path, old_mapping: ColumnMapping, new_mapping: ColumnMapping
) -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect()
    projections = [file_projection(old, old_mapping, "old"), file_projection(new, new_mapping, "new")]
    connection.execute("CREATE TEMP VIEW preferences AS " + " UNION ALL ".join(projections))
    return connection


def connect_records(old: Iterable[Record], new: Iterable[Record]) -> duckdb.DuckDBPyConnection:
    """Use small in-memory fixtures without involving the scanner's identity code."""
    import pyarrow as pa

    rows = []
    for side, records in [("old", old), ("new", new)]:
        for record in records:
            if record.chosen_score is not None:
                raise ValueError("The SQL baseline accepts unscored flat text mappings only")
            rows.append({"side": side, "prompt": record.prompt, "chosen": record.chosen, "rejected": record.rejected})
    schema = pa.schema([(name, pa.string()) for name in ("side", "prompt", "chosen", "rejected")])
    connection = duckdb.connect()
    connection.register("preferences", pa.Table.from_pylist(rows, schema=schema))
    return connection


def prepare(connection: duckdb.DuckDBPyConnection) -> None:
    connection.execute(PREPARE_SQL)


def compare(connection: duckdb.DuckDBPyConnection) -> dict[str, str]:
    return {key: classification for key, classification, _, _ in connection.execute(COMPARE_SQL).fetchall()}


def run(old: str | Path, new: str | Path, old_mapping: ColumnMapping, new_mapping: ColumnMapping) -> dict[str, str]:
    with connect_files(old, new, old_mapping, new_mapping) as connection:
        prepare(connection)
        return compare(connection)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument("--old-mapping", required=True, type=Path)
    parser.add_argument("--new-mapping", required=True, type=Path)
    args = parser.parse_args()
    findings = run(args.old, args.new, load_mapping(args.old_mapping), load_mapping(args.new_mapping))
    counts = {name: list(findings.values()).count(name) for name in sorted(set(findings.values()))}
    print(json.dumps({"counts": counts, "reversed_keys": sorted(k for k, v in findings.items() if v == "reversed")}, indent=2))


if __name__ == "__main__":
    main()
