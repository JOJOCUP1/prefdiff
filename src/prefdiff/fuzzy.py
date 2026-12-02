"""Conservative edited-pair matching, separate from exact reversals."""

from collections import defaultdict
from dataclasses import replace
import math

from .compare import Comparison, Finding
from .identity import normalize

FUZZY_CLASSES = ("edited_and_reversed", "edited_same")


def _distance(left: str, right: str, limit: int) -> int | None:
    """Banded Levenshtein distance; None means the limit was exceeded."""
    if abs(len(left) - len(right)) > limit:
        return None
    prefix = 0
    while prefix < min(len(left), len(right)) and left[prefix] == right[prefix]:
        prefix += 1
    left, right = left[prefix:], right[prefix:]
    suffix = 0
    while suffix < min(len(left), len(right)) and left[-suffix - 1] == right[-suffix - 1]:
        suffix += 1
    if suffix:
        left, right = left[:-suffix], right[:-suffix]
    if not left or not right:
        distance = max(len(left), len(right))
        return distance if distance <= limit else None
    if len(left) < len(right):
        left, right = right, left
    previous = {index: index for index in range(min(len(right), limit) + 1)}
    infinity = limit + 1
    for row, character in enumerate(left, 1):
        low, high = max(0, row - limit), min(len(right), row + limit)
        current = {0: row} if low == 0 else {}
        for column in range(max(1, low), high + 1):
            current[column] = min(
                previous.get(column, infinity) + 1,
                current.get(column - 1, infinity) + 1,
                previous.get(column - 1, infinity) + (character != right[column - 1]),
            )
        if not current or min(current.values()) > limit:
            return None
        previous = current
    distance = previous.get(len(right), infinity)
    return distance if distance <= limit else None


def validate_threshold(threshold: float) -> None:
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or not 0 < threshold <= 1:
        raise ValueError("Fuzzy threshold must be a finite number in (0, 1]")


def edit_similarity(left: str, right: str, *, threshold: float = 0.9) -> float | None:
    """Return 1 - distance/max_length after NFC/whitespace normalization.

    A value below the threshold is returned as None. Distance counts Unicode
    code points, not bytes or tokens. Empty equal strings have similarity 1.
    """
    validate_threshold(threshold)
    left, right = normalize(left), normalize(right)
    length = max(len(left), len(right))
    if length == 0:
        return 1.0
    limit = math.floor((1 - threshold) * length + 1e-9)
    distance = _distance(left, right, limit)
    if distance is None:
        return None
    similarity = 1 - distance / length
    return similarity if similarity >= threshold else None


def _candidate(old: Finding, new: Finding, threshold: float) -> tuple[str, float] | None:
    old_item, new_item = old.old[0], new.new[0]
    old_id, new_id = old_item.identity, new_item.identity
    if old_id.prompt_hash != new_id.prompt_hash:
        return None
    shared = {old_id.chosen_hash, old_id.rejected_hash} & {new_id.chosen_hash, new_id.rejected_hash}
    if len(shared) != 1:
        return None
    anchor, = shared
    old_anchor_chosen = old_id.chosen_hash == anchor
    new_anchor_chosen = new_id.chosen_hash == anchor
    old_other = old_item.record.rejected if old_anchor_chosen else old_item.record.chosen
    new_other = new_item.record.rejected if new_anchor_chosen else new_item.record.chosen
    similarity = edit_similarity(old_other, new_other, threshold=threshold)
    if similarity is None:
        return None
    classification = "edited_same" if old_anchor_chosen == new_anchor_chosen else "edited_and_reversed"
    return classification, similarity


def compare_fuzzy(comparison: Comparison, threshold: float = 0.9) -> Comparison:
    """Link only mutually unique edited candidates with an exact answer anchor.

    Existing exact matches and ambiguities are preserved. Multiple candidates
    remain separate unmatched findings with a note; no best-match guess is made.
    A merged finding uses the old key and retains the actual new row identity.
    """
    validate_threshold(threshold)
    old = {finding.key: finding for finding in comparison.findings if finding.classification == "only_in_old"}
    new = {finding.key: finding for finding in comparison.findings if finding.classification == "only_in_new"}
    anchors = defaultdict(set)
    for key, finding in new.items():
        identity = finding.new[0].identity
        for answer_hash in (identity.chosen_hash, identity.rejected_hash):
            anchors[identity.prompt_hash, answer_hash].add(key)
    old_edges, new_edges, candidates = defaultdict(list), defaultdict(list), {}
    for key, finding in old.items():
        identity = finding.old[0].identity
        possible = anchors[identity.prompt_hash, identity.chosen_hash] | anchors[identity.prompt_hash, identity.rejected_hash]
        for new_key in sorted(possible):
            candidate = _candidate(finding, new[new_key], threshold)
            if candidate is not None:
                old_edges[key].append(new_key)
                new_edges[new_key].append(key)
                candidates[key, new_key] = candidate
    replacements, consumed = {}, set()
    for old_key, new_keys in old_edges.items():
        if len(new_keys) != 1 or len(new_edges[new_keys[0]]) != 1:
            continue
        new_key = new_keys[0]
        old_finding, new_finding = old[old_key], new[new_key]
        classification, similarity = candidates[old_key, new_key]
        notes = tuple(dict.fromkeys((*old_finding.notes, *new_finding.notes,
                                     "fuzzy_exact_answer_anchor", f"fuzzy_similarity:{similarity:.6f}",
                                     f"fuzzy_new_key:{new_key}")))
        replacements[old_key] = Finding(old_key, classification, old_finding.old, new_finding.new, notes=notes)
        consumed.add(new_key)
    findings = []
    for finding in comparison.findings:
        if finding.key in consumed:
            continue
        if finding.key in replacements:
            findings.append(replacements[finding.key])
        elif finding.key in old_edges or finding.key in new_edges:
            findings.append(replace(finding, notes=(*finding.notes, "fuzzy_ambiguous_candidates")))
        else:
            findings.append(finding)
    return Comparison(tuple(findings), comparison.old_rows, comparison.new_rows)
