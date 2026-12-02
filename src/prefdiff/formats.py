"""Explicit row adapters shared by known-fix checks and proposals."""

from dataclasses import dataclass
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from .identity import normalize
from .loader import ColumnMapping, _record, _chat_turn

EXTENSIONS = {".jsonl", ".json", ".parquet", ".csv", ".arrow", ".zip"}


def text_hash(value):
    if not isinstance(value, str):
        raise ValueError("Mapped text must be a string")
    return hashlib.sha256(normalize(value).encode("utf-8")).hexdigest()


def fingerprint_key(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def response_fingerprint(prompt, answer):
    return {"kind": "response", "prompt_hash": text_hash(prompt), "answer_hash": text_hash(answer)}


def preference_fingerprint(record):
    return {"kind": "preference", "prompt_hash": text_hash(record.prompt),
            "chosen_hash": text_hash(record.chosen), "rejected_hash": text_hash(record.rejected)}


def instruction_prompt(instruction, context):
    if not isinstance(instruction, str) or not isinstance(context, str):
        raise ValueError("Instruction and input must be strings")
    return instruction if not normalize(context) else json.dumps([normalize(instruction), normalize(context)], ensure_ascii=False, separators=(",", ":"))


def answer_index(value, choices):
    if isinstance(value, bool):
        raise ValueError("A boolean is not a choice index")
    if isinstance(value, str):
        value = value.strip()
        if value in list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")[:len(choices)]:
            value = ord(value) - ord("A")
        elif value.isdigit():
            value = int(value)
        else:
            matches = [i for i, choice in enumerate(choices) if normalize(choice) == normalize(value)]
            if len(matches) != 1:
                raise ValueError("Answer must identify exactly one choice")
            value = matches[0]
    if not isinstance(value, int) or not 0 <= value < len(choices):
        raise ValueError("Choice index is out of bounds")
    return value


@dataclass(frozen=True)
class Adapted:
    primary: dict
    prompt: str
    answer: str | None
    format: str
    mapping: ColumnMapping | None = None

    def fingerprints(self):
        values = [self.primary]
        if self.primary["kind"] == "preference":
            values.append(response_fingerprint(self.prompt, self.answer))
        values.append({"kind": "prompt", "prompt_hash": text_hash(self.prompt)})
        return values


def adapt(row, *, mapping=None, format=None):
    if not isinstance(row, dict):
        raise ValueError("Expected an object row")
    choice_columns = all(name in row for name in ("question", "option_a", "option_b", "option_c", "option_d", "answer"))
    if choice_columns and "choices" not in row and "options" not in row:
        row = {**row, "choices": [row["option_" + letter] for letter in "abcd"]}
    if mapping is not None or {"chosen", "rejected"} <= row.keys():
        if mapping is None:
            if isinstance(row["chosen"], list) and isinstance(row["rejected"], list):
                mapping = ColumnMapping(None, "chosen", "rejected", "chat_last_turn")
            else:
                prompt = next((name for name in ("prompt", "question", "input") if name in row), None)
                if prompt is None:
                    raise ValueError("Preference text requires prompt, question or input")
                value, chosen = row[prompt], row["chosen"]
                mode = "text"
                if isinstance(value, str) and isinstance(chosen, str):
                    if value.startswith("<|im_start|>"):
                        mode = "chatml_messages" if chosen.startswith("<|im_start|>assistant\n") else "chatml_prompt"
                    elif value.endswith("<|endoftext|>"):
                        mode = "text_end_tokens"
                    elif any(token in str(row.get(name, "")) for name in (prompt, "chosen", "rejected")
                             for token in ("<|im_start|>", "<|im_end|>", "<|endoftext|>")):
                        raise ValueError("Unrecognized or rotated serialized preference fields")
                mapping = ColumnMapping(prompt, "chosen", "rejected", mode)
        record = _record(row, mapping, "", 0)
        if record.tied_scores:
            raise ValueError("Explicitly tied preference scores have no strict orientation")
        return Adapted(preference_fingerprint(record), record.prompt, record.chosen, "preference", mapping)
    if "label" in row and ("messages" in row or {"prompt", "completion"} <= row.keys()):
        if type(row["label"]) is not bool:
            raise ValueError("Unary preference label must be Boolean")
        if not row["label"]:
            raise ValueError("Negative-only preference row is excluded from positive-answer matching")
    if {"instruction", "input", "output"} <= row.keys():
        prompt = instruction_prompt(row["instruction"], row["input"])
        return Adapted(response_fingerprint(prompt, row["output"]), prompt, row["output"], "alpaca")
    if "question" in row and ("choices" in row or "options" in row) and "answer" in row:
        choices = row.get("choices", row.get("options"))
        if isinstance(choices, dict) and set(choices) >= {"text", "label"}:
            labels, choices = choices["label"], choices["text"]
            value = labels.index(row["answer"]) if row["answer"] in labels else row["answer"]
        else:
            value = row["answer"]
        if not isinstance(choices, list) or len(choices) < 2 or any(not isinstance(x, str) for x in choices):
            raise ValueError("Choices must be a list of strings")
        hashes = [text_hash(x) for x in choices]
        if len(set(hashes)) != len(hashes):
            raise ValueError("Duplicate choice texts are ambiguous")
        if format == "mmlu_redux_fixed":
            if row.get("error_type") != "wrong_groundtruth":
                raise ValueError("Redux row has no unambiguous replacement label")
            value = row.get("correct_answer")
        elif "error_type" in row and row.get("error_type") == "wrong_groundtruth":
            value = row.get("correct_answer")
        index = answer_index(value, choices)
        fp = {"kind": "multiple_choice", "prompt_hash": text_hash(row["question"]),
              "choices_hash": fingerprint_key(sorted(hashes)), "answer_hash": hashes[index]}
        return Adapted(fp, row["question"], choices[index], "multiple_choice_columns" if choice_columns else "multiple_choice")
    if "messages" in row:
        prompt, answer = _chat_turn(row["messages"], "messages", "last_turn")
        return Adapted(response_fingerprint(prompt, answer), prompt, answer, "messages")
    for prompt, answer in (("question", "answer"), ("prompt", "response"), ("prompt", "completion"), ("instruction", "response")):
        if {prompt, answer} <= row.keys():
            return Adapted(response_fingerprint(row[prompt], row[answer]), row[prompt], row[answer], f"response:{prompt}:{answer}")
    raise ValueError("Unknown row format; supported: preferences, instruction/input/output, question/answer, choices, messages")


def csv_member(archive):
    members = [item for item in archive.infolist() if not item.is_dir() and item.filename.lower().endswith(".csv")]
    if len(members) != 1 or sum(item.file_size for item in archive.infolist()) > 256 * 1024**2:
        raise ValueError("ZIP input must contain exactly one CSV member and expand to at most 256 MiB")
    return members[0]


def read_rows(path, *, filename=None):
    path = Path(path)
    suffix = Path(filename or path).suffix.lower()
    if suffix == ".parquet":
        import pyarrow.parquet as pq
        index = 0
        with pq.ParquetFile(path) as data:
            for batch in data.iter_batches(batch_size=4096):
                for row in batch.to_pylist():
                    yield index, row
                    index += 1
    elif suffix == ".arrow":
        import pyarrow as pa
        import pyarrow.ipc as ipc
        with pa.memory_map(str(path), "r") as data:
            try:
                table = ipc.open_stream(data).read_all()
            except pa.ArrowInvalid:
                data.seek(0)
                table = ipc.open_file(data).read_all()
            yield from enumerate(table.to_pylist())
    elif suffix == ".json":
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(value, list):
            raise ValueError("JSON input must be a top-level row array")
        yield from enumerate(value)
    elif suffix == ".jsonl":
        with path.open(encoding="utf-8-sig") as handle:
            for index, line in enumerate(handle):
                if line.strip():
                    try:
                        yield index, json.loads(line)
                    except json.JSONDecodeError:
                        yield index, None
    elif suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as handle:
            yield from enumerate(csv.DictReader(handle, strict=True))
    elif suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            member = csv_member(archive)
            with archive.open(member) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as handle:
                yield from enumerate(csv.DictReader(handle, strict=True))
    else:
        raise ValueError(f"Unsupported format: {suffix}")


def resolve_inputs(dataset, *, revision=None, files=None, cache_dir=None, local_files_only=False):
    local = Path(dataset)
    if local.is_file():
        if revision is not None or files:
            raise ValueError("Local inputs do not accept revision or Hub files")
        return [(local.resolve(), str(local.resolve()), local.name)]
    if not isinstance(dataset, str) or not re.fullmatch(r"[\w.-]+/[\w.-]+", dataset):
        raise ValueError("Input must be an existing file or owner/dataset")
    if not revision or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Hub input requires a full lowercase revision hash")
    from huggingface_hub import HfApi, hf_hub_download
    if files is None:
        if local_files_only:
            raise ValueError("Offline Hub reads require explicit files")
        files = [p for p in HfApi(token=False).list_repo_files(dataset, repo_type="dataset", revision=revision)
                 if Path(p).suffix.lower() in EXTENSIONS and not p.endswith(("dataset_info.json", "state.json"))]
        if len(files) != 1:
            raise ValueError("Select explicit --file entries when the revision has multiple data files")
    if not files or len(files) != len(set(files)):
        raise ValueError("Select distinct nonempty files")
    def download(name):
        from huggingface_hub.errors import LocalEntryNotFoundError
        try:
            return hf_hub_download(dataset, name, repo_type="dataset", revision=revision, cache_dir=cache_dir, token=False, local_files_only=True)
        except LocalEntryNotFoundError:
            if local_files_only:
                raise
            return hf_hub_download(dataset, name, repo_type="dataset", revision=revision, cache_dir=cache_dir, token=False)
    return [(Path(download(name)),
             f"hf://datasets/{dataset}@{revision}/{name}", name) for name in files]
