"""Prepare paired training arms and an external preference evaluation set."""

from collections import Counter
import hashlib
import json

from prefdiff.identity import identify, normalize
from prefdiff.loader import Record
from prefdiff.registry import validate_registry


def digest_rows(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def make_arms(rows, registry):
    """Keep every field and row position; change only the registered choices."""
    entries = {entry.key: entry for entry in validate_registry(registry)}
    original, corrected, seen = [], [], Counter()
    for index, row in enumerate(rows):
        identity = identify(Record(row["question"], row["chosen"], row["rejected"], "intel", index))
        original.append(dict(row))
        changed = dict(row)
        if identity.key in entries:
            if identity.chosen_hash != entries[identity.key].old_chosen_hash:
                raise ValueError("Training input does not have the registry's original orientation")
            seen[identity.key] += 1
            changed["chosen"], changed["rejected"] = row["rejected"], row["chosen"]
        corrected.append(changed)
    if set(seen) != set(entries) or any(count != 1 for count in seen.values()):
        raise ValueError("Every registry key must occur exactly once in the training data")
    return {"original": original, "registry_flipped": corrected}


def messages(row, *, question="question"):
    result = []
    system = row.get("system")
    if system:
        if not isinstance(system, str):
            raise ValueError("System text must be a string")
        result.append({"role": "system", "content": system})
    result.append({"role": "user", "content": row[question]})
    return result


def format_rows(rows, tokenizer, *, question="question"):
    return [{"prompt": tokenizer.apply_chat_template(messages(row, question=question), tokenize=False,
                                                      add_generation_prompt=True),
             "chosen": row["chosen"], "rejected": row["rejected"]} for row in rows]


def prompt_hash(text):
    return hashlib.sha256(normalize(text).encode()).hexdigest()


def heldout_rows(rows, training):
    training_prompts = {prompt_hash(row["question"]) for row in training}
    training_prompts.update(prompt_hash(row["system"] + "\n\n" + row["question"])
                            for row in training if row.get("system"))
    candidates, excluded = [], []
    for index, row in enumerate(rows):
        reason = None
        if any(not isinstance(row.get(field), str) for field in ("prompt", "chosen", "rejected")):
            reason = "invalid_text_fields"
        elif prompt_hash(row["prompt"]) in training_prompts:
            reason = "training_prompt_overlap"
        elif normalize(row["chosen"]) == normalize(row["rejected"]):
            reason = "identical_answers"
        if reason:
            excluded.append({"row_index": index, "reason": reason})
        else:
            key = identify(Record(row["prompt"], row["chosen"], row["rejected"], "benchmark", index)).key
            candidates.append((index, row, key))
    counts = Counter(key for _, _, key in candidates)
    selected = []
    for index, row, key in candidates:
        if counts[key] > 1:
            excluded.append({"row_index": index, "reason": "duplicate_pair_identity"})
        else:
            selected.append({**row, "source_row_index": index})
    return selected, sorted(excluded, key=lambda row: row["row_index"])
