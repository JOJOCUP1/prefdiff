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
    prompt: str | None
    chosen: str
    rejected: str
    extraction: str = "text"

    def __post_init__(self) -> None:
        if self.extraction not in {"text", "chat_last_turn", "chatml_prompt", "chatml_messages", "text_end_tokens"}:
            raise ValueError("extraction must be text, chat_last_turn, chatml_prompt, chatml_messages or text_end_tokens")
        if self.extraction == "chat_last_turn" and self.prompt is not None:
            raise ValueError("chat_last_turn derives its prompt; omit the prompt column")
        names = (self.chosen, self.rejected) if self.extraction == "chat_last_turn" else (self.prompt, self.chosen, self.rejected)
        if any(not isinstance(name, str) or not name.strip() for name in names):
            raise ValueError("Mapped column names must be nonempty strings")
        if len(set(names)) != len(names):
            raise ValueError("Map preference fields to distinct columns")

    @property
    def columns(self) -> list[str]:
        if self.extraction == "chat_last_turn":
            return [self.chosen, self.rejected]
        return [self.prompt, self.chosen, self.rejected]


@dataclass(frozen=True)
class UnparseableRow:
    source: str
    row_index: int
    reason: str


def load_mapping(path: str | Path) -> ColumnMapping:
    """Load flat text columns or an explicit chat last-turn extraction."""
    with Path(path).open(encoding="utf-8-sig") as handle:
        values = json.load(handle)
    if not isinstance(values, dict):
        raise ValueError("Column mapping must be a JSON object")
    required = {"chosen", "rejected"}
    if values.get("extraction", "text") != "chat_last_turn":
        required.add("prompt")
    if not required <= values.keys() or not values.keys() <= required | {"extraction"}:
        raise ValueError("Column mapping must contain the selected preference columns and optional extraction")
    values.setdefault("prompt", None)
    return ColumnMapping(**values)


def _chat_turn(value: object, column: str) -> tuple[str, str]:
    if not isinstance(value, list) or not value:
        raise ValueError(f"column {column!r} must be a nonempty message array")
    for index, message in enumerate(value):
        if not isinstance(message, dict) or not isinstance(message.get("role"), str) or not isinstance(message.get("content"), str):
            raise ValueError(f"column {column!r}, message {index}: role and content must be strings")
    if value[-1]["role"] != "assistant":
        raise ValueError(f"column {column!r}: final message must be an assistant turn")
    user_messages = [message for message in value[:-1] if message["role"] == "user"]
    if not user_messages:
        raise ValueError(f"column {column!r}: no user message before final assistant turn")
    return user_messages[-1]["content"], value[-1]["content"]


def _chatml_content(value: str) -> str:
    if "<|im_start|>" in value or "<|im_end|>" in value:
        raise ValueError("reserved ChatML delimiter inside message content")
    return value


def _chatml_prompt(value: str) -> str:
    """Read the single-user ChatML template used by mlabonne's Intel copy."""
    ending = "<|im_end|>\n"
    if value.startswith("<|im_start|>system\n"):
        system, separator, value = value[len("<|im_start|>system\n"):].partition(ending)
        if not separator:
            raise ValueError("ChatML system message is missing its terminator")
        _chatml_content(system)
    prefix = "<|im_start|>user\n"
    if not value.startswith(prefix):
        raise ValueError("ChatML prompt must contain a user message after the optional system")
    prompt, separator, suffix = value[len(prefix):].partition(ending)
    if not separator or suffix != "<|im_start|>assistant\n":
        raise ValueError("ChatML prompt must end after one user message and the assistant prefix")
    return _chatml_content(prompt)


def _chatml_answer(value: str) -> str:
    ending = "<|im_end|>\n"
    if not value.endswith(ending):
        raise ValueError("ChatML answer must end with the exact message terminator")
    return _chatml_content(value[:-len(ending)])


def _strip_end_token(value: str, ending: str) -> str:
    if not value.endswith(ending):
        raise ValueError(f"text_end_tokens requires the exact {ending!r} suffix")
    content = value[:-len(ending)]
    if any(token in content for token in ("<|endoftext|>", "<|im_start|>", "<|im_end|>")):
        raise ValueError("reserved end token inside text content")
    return content


def _end_token_prompt(value: str) -> str:
    ending = "<|endoftext|>"
    if not value.endswith(ending):
        raise ValueError("text_end_tokens prompt must end with <|endoftext|>")
    parts = value[:-len(ending)].split(ending)
    if len(parts) not in {1, 2}:
        raise ValueError("text_end_tokens prompt allows one question and an optional system prefix")
    for part in parts:
        _chatml_content(part)
    return parts[-1]


def _chatml_message(value: str, role: str) -> str:
    prefix, ending = f"<|im_start|>{role}\n", "<|im_end|>\n"
    if not value.startswith(prefix) or not value.endswith(ending):
        raise ValueError(f"chatml_messages requires one complete {role} message")
    return _chatml_content(value[len(prefix):-len(ending)])


def _record(row: object, mapping: ColumnMapping, source: str, index: int) -> Record:
    if not isinstance(row, dict):
        raise ValueError("expected an object")
    for column in mapping.columns:
        if column not in row:
            raise ValueError(f"missing column {column!r}")
    if mapping.extraction == "chat_last_turn":
        from .identity import normalize

        chosen_prompt, chosen = _chat_turn(row[mapping.chosen], mapping.chosen)
        rejected_prompt, rejected = _chat_turn(row[mapping.rejected], mapping.rejected)
        if normalize(chosen_prompt) != normalize(rejected_prompt):
            raise ValueError("chosen and rejected final user prompts differ after normalization")
        return Record(chosen_prompt, chosen, rejected, source, index)
    values = []
    for column in mapping.columns:
        value = row[column]
        if not isinstance(value, str):
            raise ValueError(f"column {column!r} must be a string")
        values.append(value)
    if mapping.extraction == "chatml_prompt":
        values = [_chatml_prompt(values[0]), _chatml_answer(values[1]), _chatml_answer(values[2])]
    elif mapping.extraction == "chatml_messages":
        values = [_chatml_prompt(values[0] + "<|im_start|>assistant\n"), _chatml_message(values[1], "assistant"),
                  _chatml_message(values[2], "assistant")]
    elif mapping.extraction == "text_end_tokens":
        values = [_end_token_prompt(values[0]),
                  _strip_end_token(values[1], "<|im_end|>\n"),
                  _strip_end_token(values[2], "<|im_end|>\n")]
    return Record(*values, source=source, row_index=index)


def _invalid(source: str, index: int, reason: str, unparseable: list[UnparseableRow] | None) -> None:
    if unparseable is None:
        raise ValueError(f"{source}, row {index}: {reason}")
    unparseable.append(UnparseableRow(source, index, reason))


def _parse_row(row: object, mapping: ColumnMapping, source: str, index: int, unparseable: list[UnparseableRow] | None) -> Iterator[Record]:
    try:
        record = _record(row, mapping, source, index)
    except ValueError as error:
        _invalid(source, index, str(error), unparseable)
    else:
        yield record


def _read_file(path: Path, mapping: ColumnMapping, source: str, unparseable: list[UnparseableRow] | None) -> Iterator[Record]:
    if path.suffix.lower() == ".jsonl":
        with path.open(encoding="utf-8-sig") as handle:
            for index, line in enumerate(handle):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as error:
                    _invalid(source, index, f"invalid JSON: {error.msg}", unparseable)
                    continue
                yield from _parse_row(row, mapping, source, index, unparseable)
    elif path.suffix.lower() == ".parquet":
        import pyarrow.parquet as pq

        with pq.ParquetFile(path) as parquet:
            missing = set(mapping.columns) - set(parquet.schema_arrow.names)
            if missing:
                raise ValueError(f"{source}: missing columns {sorted(missing)!r}")
            index = 0
            for batch in parquet.iter_batches(columns=mapping.columns, batch_size=4096):
                for row in batch.to_pylist():
                    yield from _parse_row(row, mapping, source, index, unparseable)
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
    unparseable: list[UnparseableRow] | None = None,
    input_paths: list[Path] | None = None,
) -> Iterator[Record]:
    """Read a local file or a Hub dataset pinned to a full commit hash.

    Hub datasets with more than one data file require an explicit file list.
    Row indexes are zero-based, per file; JSONL indexes count physical lines.
    Only mapped columns are consumed. Parquet reads project them. A supplied
    unparseable collector records bad rows instead of raising for each one.
    """
    path = Path(source)
    if path.is_file():
        if files is not None:
            raise ValueError("files is only supported for Hugging Face datasets")
        if input_paths is not None:
            input_paths.append(path.resolve())
        yield from _read_file(path, mapping, str(path.resolve()), unparseable)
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
        if input_paths is not None:
            input_paths.append(Path(downloaded).resolve())
        yield from _read_file(Path(downloaded), mapping, coordinate, unparseable)
