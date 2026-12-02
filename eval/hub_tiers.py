"""Separate substantial preference matches from the broad audit inventory."""

import json
from collections import Counter
from pathlib import Path

QUALIFYING = {"reversed", "chosen_changed", "corrected"}
COPY_CONTROLS = {"GenRM/orca_dpo_pairs-Intel"}
FIXTURES = {"HuggingFaceH4/testing_alpaca_small"}
KTO = {"argilla/ultrafeedback-binarized-preferences-cleaned-kto"}
EVALUATION_COPIES = {"CohereLabs/Global-MMLU", "meta-math/GSM8K_zh", "swulling/gsm8k_chinese"}

GROUPS = {
    "tier_1": "Tier 1", "tier_2": "Tier 2", "copy_control": "Byte-identical copy control",
    "partial_coverage": "Incomplete parsing", "fixture": "Test fixture", "kto": "KTO completions",
    "below_threshold": "Fewer than 100 qualifying rows", "edited_only": "Alpaca edits only",
    "removal_only": "Removal overlap only", "other_overlap": "Other overlap",
}


def coordinates(findings, kinds):
    return {(c["source"], c["row_index"]) for f in findings
            if f["status"] in {"old", "both"} and f["change_type"] in kinds
            for c in f["old_coordinates"]}


def classify(record, findings):
    count = len(coordinates(findings, QUALIFYING))
    if record["control"]:
        return "reference_control"
    if not record["summary"]["superseded_rows"]:
        return "zero"
    repo = record["repo_id"]
    if repo in COPY_CONTROLS:
        return "copy_control"
    if repo in FIXTURES:
        return "fixture"
    if repo in KTO:
        return "kto"
    if repo in EVALUATION_COPIES and coordinates(findings, {"corrected"}):
        return "tier_2"
    if count >= 100:
        return "partial_coverage" if record["summary"]["unparseable_rows"] else "tier_1"
    if count:
        return "below_threshold"
    kinds = {f["change_type"] for f in findings if f["status"] in {"old", "both"}}
    if kinds == {"edited"}:
        return "edited_only"
    if kinds == {"removed"}:
        return "removal_only"
    return "other_overlap"


def write_markdown(result):
    positive = [r for r in result["datasets"] if not r["reference_control"] and r["all_old_rows"]]
    lines = ["# Strict audit tiers", "",
        "Tier 1 contains five preference datasets with at least 100 distinct old-version rows from registered reversals, "
        "chosen-answer changes or answer corrections. Edited outputs and removals never contribute to that threshold. "
        "Exclude reference controls, the documented GenRM byte-identical copy control, test fixtures and KTO. "
        "Retain the earlier headline rule excluding incomplete parsing, which removes Sharath. Duplicate matches abstain.", "",
        "Tier 2 separates three evaluation copies: Global-MMLU has 85 original English labels with MMLU-Redux corrections; "
        "each Chinese GSM8K copy has 10 original English answers with Platinum corrections. The 110 source removals in each "
        "GSM8K copy are excluded from Tier 2. A translation may keep the original English fields deliberately. "
        "These findings do not establish errors in the translations.", "",
        "Counts cover all audited files and splits, not only training rows. Different copies overlap; do not sum them as "
        "independent corrected examples. These are source-relative versions, not an independent judgment of answer quality, "
        "actual training exposure or Hub-wide prevalence.", "",
        "## Every positive dataset", "",
        "Qualifying rows count only reversed/chosen_changed/corrected matches. Tier 2 uses the corrected subset. "
        "All-old counts retain every registered change type for the historical inventory.", "",
        "| Dataset | Group | Qualifying old rows | Corrected subset | All-old rows |",
        "| --- | --- | ---: | ---: | ---: |"]
    for r in positive:
        link = f"https://huggingface.co/datasets/{r['repo_id']}/tree/{r['revision']}"
        lines.append(f"| [{r['repo_id']}]({link}) | {GROUPS[r['group']]} | {r['qualifying_old_rows']} | {r['corrected_old_rows']} | {r['all_old_rows']} |")
    loose = result["loose_count"]
    lines += ["", "## Loose inventory count", "",
        f"{loose['positive']} of {loose['audited']} audited datasets have any unambiguous old-version match. "
        "This is retained for comparison with the earlier audit, not used as the strict headline. "
        "The historical denominator excludes seven reference repositories but includes GenRM; the stricter headline "
        "also excludes that previously documented copy control.", "",
        "| Disjoint positive group | Datasets |", "| --- | ---: |"]
    lines += [f"| {GROUPS[group]} | {count} |" for group, count in loose["groups"].items()]
    lines += ["", "Six positives have just one to four old-version rows:", ""]
    tiny = set(loose["one_to_four_row_datasets"])
    lines += [f"- `{r['repo_id']}`: {r['all_old_rows']}." for r in positive if r["repo_id"] in tiny]
    lines += ["", "The five edited-only positives contain 25 row matches in total; these are Alpaca output differences, "
        "not established answer corrections. The fixture contributes another 105 Alpaca edits. KTO contributes 70 "
        "chosen-answer changes and 35 Alpaca edits, but these are positive completions rather than complete pair reversals. "
        "The removal-only positive is one TruthfulQA question overlap in vicgalle/alpaca-gpt4. "
        "The smaller qualifying groups are Argilla UltraFeedback (29 qualifying rows plus 14 edits), "
        "RLHFlow (28 plus 15 edits), ai2-adapt-dev (33), and MMLU-Pro (4).", "",
        "[All 15 TRL edit matches were reviewed](TRL_EDITS.md): six punctuation/quotation changes, one added preface, "
        "and eight wording/content rewrites. TRL matches the newer H4 preference identity multiset exactly and has zero old UltraFeedback matches.", "",
        "Reproduce with `python -m eval.hub_tiers` after the pinned audit. The script checks cached finding summaries "
        "against committed audit results, deduplicates coordinates across qualifying types, and partitions all 22 positives. "
        "[Machine-readable counts and policy](hub_tiers.json); [full audit including zeros and exclusions](HUB_AUDIT.md).", ""]
    Path("eval/HUB_TIERS.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    audit = json.loads(Path("eval/hub_audit.json").read_text())
    if not audit["complete"]:
        raise ValueError("Complete the audit before summarizing tiers")
    rows = []
    for record in audit["datasets"]:
        if record["status"] != "audited":
            continue
        path = Path("outputs/hub_audit") / (record["repo_id"].replace("/", "--") + ".matches.json")
        matches = json.loads(path.read_text())
        if matches["summary"] != record["summary"]:
            raise ValueError("Cached findings differ from the committed audit")
        findings = matches["findings"]
        strict = coordinates(findings, QUALIFYING)
        all_old = coordinates(findings, {"reversed", "chosen_changed", "corrected", "edited", "removed"})
        if len(all_old) != record["summary"]["superseded_rows"]:
            raise ValueError("Old coordinate count differs from the committed audit")
        by_type = {kind: len(coordinates(findings, {kind})) for kind in ("reversed", "chosen_changed", "corrected", "edited", "removed")}
        if {kind: count for kind, count in by_type.items() if count} != record["old_by_change_type"]:
            raise ValueError("Change-type coordinates differ from the committed audit")
        rows.append({"repo_id": record["repo_id"], "revision": record["revision"], "reference_control": record["control"],
            "group": classify(record, findings), "qualifying_old_rows": len(strict),
            "corrected_old_rows": len(coordinates(findings, {"corrected"})), "all_old_rows": len(all_old),
            "unparseable_rows": record["summary"]["unparseable_rows"], "old_by_change_type": record["old_by_change_type"],
            "qualifying_by_file": dict(sorted(Counter(source for source, _ in strict).items()))})
    positive = [r for r in rows if not r["reference_control"] and r["all_old_rows"]]
    result = {"audit": "eval/hub_audit.json", "qualifying_change_types": sorted(QUALIFYING), "minimum_rows": 100,
        "tier_1_policy": "Exclude reference and byte-identical copy controls, fixtures, KTO, edited/removal matches, and incomplete parsing. Count distinct unambiguous old row coordinates across all audited splits.",
        "tier_2_policy": "Named evaluation copies: count only corrected answers. English fields may be retained deliberately alongside translations.",
        "loose_count": {"positive": len(positive), "audited": sum(not r["reference_control"] for r in rows),
                        "groups": dict(Counter(r["group"] for r in positive)),
                        "one_to_four_row_datasets": [r["repo_id"] for r in positive if r["all_old_rows"] <= 4]},
        "datasets": sorted(rows, key=lambda r: (-r["qualifying_old_rows"], r["repo_id"]))}
    if result["loose_count"]["positive"] != audit["positive"] or result["loose_count"]["audited"] != audit["audited"]:
        raise ValueError("Tier partition changed the historical loose denominator")
    Path("eval/hub_tiers.json").write_text(json.dumps(result, indent=2) + "\n")
    write_markdown(result)
    print(json.dumps({"tier_1": [(r["repo_id"], r["qualifying_old_rows"]) for r in rows if r["group"] == "tier_1"],
                      "tier_2": [(r["repo_id"], r["corrected_old_rows"]) for r in rows if r["group"] == "tier_2"],
                      "loose_count": result["loose_count"]}, indent=2))


if __name__ == "__main__":
    main()
