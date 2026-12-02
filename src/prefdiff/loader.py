"""Read the three preference fields while retaining source coordinates."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path, PurePosixPath
import re
from typing import Iterator


@dataclass(frozen=True)
class Record:
    prompt: str
    chosen: str
    rejected: str
    source: str
    row_index: int


@dataclass(frozen=True)
class ColumnMapping:
    prompt: str
    chosen: str
    rejected: str

    def __post_init__(self) -> None:
        names = (self.prompt, self.chosen, self.rejected)
        if any(not isinstance(name, str) or not name.strip() for name in names):
            raise ValueError("Mapped column names must be nonempty strings")
        if len(set(names)) != 3:
            raise ValueError("Map prompt, chosen and rejected to distinct columns")

    @property
    def columns(self) -> list[str]:
        return [self.prompt, self.chosen, self.rejected]


def load_mapping(path: str | Path) -> ColumnMapping:
    """Load a JSON object with exactly prompt, chosen and rejected keys."""
    with Path(path).open(encoding="utf-8-sig") as handle:
        values = json.load(handle)
    if not isinstance(values, dict) or set(values) != {"prompt", "chosen", "rejected"}:
        raise ValueError("Column mapping must contain exactly prompt, chosen and rejected")
    return ColumnMapping(**values)


def _record(row: object, mapping: ColumnMapping, source: str, index: int) -> Record:
    if not isinstance(row, dict):
        raise ValueError(f"{source}, row {index}: expected an object")
    values = []
    for column in mapping.columns:
        if column not in row:
            raise ValueError(f"{source}, row {index}: missing column {column!r}")
        value = row[column]
        if not isinstance(value, str):
            raise ValueError(f"{source}, row {index}: column {column!r} must be a string")
        values.append(value)
    return Record(*values, source=source, row_index=index)


def _read_file(path: Path, mapping: ColumnMapping, source: str) -> Iterator[Record]:
    if path.suffix.lower() == ".jsonl":
        with path.open(encoding="utf-8-sig") as handle:
            for index, line in enumerate(handle):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(f"{source}, row {index}: invalid JSON: {error.msg}") from error
                yield _record(row, mapping, source, index)
    elif path.suffix.lower() == ".parquet":
        import pyarrow.parquet as pq

        with pq.ParquetFile(path) as parquet:
            missing = set(mapping.columns) - set(parquet.schema_arrow.names)
            if missing:
                raise ValueError(f"{source}: missing columns {sorted(missing)!r}")
            index = 0
            for batch in parquet.iter_batches(columns=mapping.columns, batch_size=4096):
                for row in batch.to_pylist():
                    yield _record(row, mapping, source, index)
                    index += 1
    else:
        raise ValueError(f"Unsupported file format for {source}; use .jsonl or .parquet")


def _hub_files(repo: str, revision: str, files: list[str] | None) -> list[str]:
    if files is None:
        from huggingface_hub import HfApi

        candidates = sorted(
            path
            for path in HfApi().list_repo_files(repo, repo_type="dataset", revision=revision)
            if path.lower().endswith((".parquet", ".jsonl"))
        )
        if len(candidates) != 1:
            raise ValueError(
                f"{repo}@{revision}: found {len(candidates)} data files; "
                "pass files explicitly to select the intended split and shards"
            )
        files = candidates
    if not files:
        raise ValueError("Select at least one dataset file")
    if len(set(files)) != len(files):
        raise ValueError("Dataset files must not be repeated")
    for file in files:
        path = PurePosixPath(file)
        if (
            not file
            or path.is_absolute()
            or ".." in path.parts
            or "\\" in file
            or ":" in file
            or path.suffix.lower() not in {".jsonl", ".parquet"}
        ):
            raise ValueError(f"Invalid dataset file {file!r}; use a relative JSONL or Parquet path")
    return files


def iter_records(
    source: str | Path,
    mapping: ColumnMapping,
    *,
    revision: str | None = None,
    files: list[str] | None = None,
    cache_dir: str | Path | None = None,
) -> Iterator[Record]:
    """Read a local file or a Hub dataset pinned to a full commit hash.

    Hub datasets with more than one data file require an explicit file list.
    Row indexes are zero-based, per file; JSONL indexes count physical lines.
    Only the three mapped columns are consumed. Parquet reads project them.
    """
    path = Path(source)
    if path.is_file():
        if files is not None:
            raise ValueError("files is only supported for Hugging Face datasets")
        yield from _read_file(path, mapping, str(path.resolve()))
        return
    if isinstance(source, Path) or path.suffix.lower() in {".jsonl", ".parquet"} or path.is_absolute():
        raise FileNotFoundError(f"Dataset file not found: {source}")
    repo = str(source)
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("Source must be a local file or a Hugging Face owner/dataset ID")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", revision):
        raise ValueError("Hugging Face datasets require a full 40-character commit hash")
    revision = revision.lower()
    selected = _hub_files(repo, revision, files)
    from huggingface_hub import hf_hub_download

    for file in selected:
        downloaded = hf_hub_download(
            repo_id=repo,
            filename=file,
            repo_type="dataset",
            revision=revision,
            cache_dir=cache_dir,
        )
        coordinate = f"hf://datasets/{repo}@{revision}/{file}"
        yield from _read_file(Path(downloaded), mapping, coordinate)
