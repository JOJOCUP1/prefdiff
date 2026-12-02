"""Whitespace and Unicode identities, independent of answer orientation."""

from dataclasses import dataclass
from hashlib import sha256
import unicodedata

from .loader import Record


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def _digest(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Identity:
    key: str
    prompt_hash: str
    chosen_hash: str
    rejected_hash: str
    orientation: int | None


def identify(record: Record) -> Identity:
    prompt_hash = _digest(normalize(record.prompt))
    chosen_hash = _digest(normalize(record.chosen))
    rejected_hash = _digest(normalize(record.rejected))
    low, high = sorted((chosen_hash, rejected_hash))
    key = _digest(f"{prompt_hash}:{low}:{high}")
    orientation = None if low == high or record.tied_scores else int(chosen_hash == high)
    return Identity(key, prompt_hash, chosen_hash, rejected_hash, orientation)

