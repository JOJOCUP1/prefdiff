"""Public entry points shared by Python callers and the CLI."""

from __future__ import annotations

from pathlib import Path
from dataclasses import replace
from contextlib import AbstractContextManager
from typing import Iterable, TYPE_CHECKING

from .compare import Comparison, compare_records
from .downstream import DownstreamResult, check_downstream as _check_downstream
from .loader import ColumnMapping, Record, UnparseableRow, iter_records, load_mapping
from .registry import RegistryEntry, check_registry_records, load_registry

if TYPE_CHECKING:
    from .streaming import DiskComparison

Dataset = str | Path | Iterable[Record]
Mapping = ColumnMapping | str | Path


def _records(
    source: Dataset, mapping: Mapping | None, revision: str | None,
    files: list[str] | None, cache_dir: str | Path | None,
    unparseable: list[UnparseableRow] | None, input_paths: list[Path] | None,
    full_context: bool = False,
) -> Iterable[Record]:
    if isinstance(source, (str, Path)):
        if mapping is None:
            raise ValueError("File and Hub inputs require an explicit column mapping")
        if not isinstance(mapping, ColumnMapping):
            if input_paths is not None:
                input_paths.append(Path(mapping).resolve())
            mapping = load_mapping(mapping)
        if full_context:
            mapping = replace(mapping, context="full")
        return iter_records(source, mapping, revision=revision, files=files, cache_dir=cache_dir,
                            unparseable=unparseable, input_paths=input_paths)
    if mapping is not None or revision is not None or files is not None or full_context:
        raise ValueError("Record iterables do not accept mapping, revision or files")
    return source


def compare(
    old: Dataset, new: Dataset, *, old_mapping: Mapping | None = None,
    new_mapping: Mapping | None = None, old_revision: str | None = None,
    new_revision: str | None = None, old_files: list[str] | None = None,
    new_files: list[str] | None = None, cache_dir: str | Path | None = None,
    old_unparseable: list[UnparseableRow] | None = None,
    new_unparseable: list[UnparseableRow] | None = None,
    input_paths: list[Path] | None = None,
    fuzzy: bool = False, fuzzy_threshold: float = 0.9, full_context: bool = False,
    streaming: bool = False, memory_limit: str = "128MB", temp_dir: str | Path | None = None,
) -> Comparison | AbstractContextManager[DiskComparison]:
    """Compare local files, pinned Hub inputs or iterables of Record objects.

    File and Hub inputs require mappings. In-memory comparisons raise on
    malformed rows unless given collectors. Streaming saves parse failures
    on disk and optionally mirrors them into the supplied collectors.
    No reports are written by this function. Streaming results must be closed;
    use them as a context manager. Fuzzy matching is opt-in and heuristic.
    """
    if not fuzzy and fuzzy_threshold != 0.9:
        raise ValueError("A fuzzy threshold requires fuzzy=True")
    if streaming:
        if fuzzy:
            raise ValueError("Streaming and fuzzy matching cannot be combined")
        from .streaming import compare_streaming

        return compare_streaming(old, new, old_mapping=old_mapping, new_mapping=new_mapping,
                                 old_revision=old_revision, new_revision=new_revision,
                                 old_files=old_files, new_files=new_files, cache_dir=cache_dir,
                                 old_unparseable=old_unparseable, new_unparseable=new_unparseable,
                                 input_paths=input_paths, full_context=full_context,
                                 memory_limit=memory_limit, temp_dir=temp_dir)
    if temp_dir is not None or memory_limit != "128MB":
        raise ValueError("Memory limit and temporary directory require streaming=True")
    comparison = compare_records(
        _records(old, old_mapping, old_revision, old_files, cache_dir, old_unparseable, input_paths, full_context),
        _records(new, new_mapping, new_revision, new_files, cache_dir, new_unparseable, input_paths, full_context),
    )
    if fuzzy:
        from .fuzzy import compare_fuzzy

        return compare_fuzzy(comparison, threshold=fuzzy_threshold)
    return comparison


def check_downstream(
    comparison: Comparison, dataset: Dataset, *, mapping: Mapping | None = None,
    revision: str | None = None, files: list[str] | None = None,
    cache_dir: str | Path | None = None,
    unparseable: list[UnparseableRow] | None = None,
    input_paths: list[Path] | None = None,
    full_context: bool = False,
) -> DownstreamResult:
    """Locate a comparison's reversed keys in another dataset."""
    records = _records(dataset, mapping, revision, files, cache_dir, unparseable, input_paths, full_context)
    return _check_downstream(comparison, records, unparseable=unparseable if unparseable is not None else ())


def check_registry(
    dataset: Dataset, *, registry: str | Path | Iterable[RegistryEntry],
    mapping: Mapping | None = None, revision: str | None = None,
    files: list[str] | None = None, cache_dir: str | Path | None = None,
    unparseable: list[UnparseableRow] | None = None,
    input_paths: list[Path] | None = None,
    full_context: bool = False,
) -> DownstreamResult:
    """Check known reversals without reading either original source dataset."""
    if isinstance(registry, (str, Path)):
        if input_paths is not None:
            input_paths.append(Path(registry).resolve())
        entries = load_registry(registry)
    else:
        entries = registry
    records = _records(dataset, mapping, revision, files, cache_dir, unparseable, input_paths, full_context)
    return check_registry_records(records, entries, unparseable=unparseable if unparseable is not None else ())
