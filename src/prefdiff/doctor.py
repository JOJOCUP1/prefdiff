"""Check exact row versions against every typed registry."""

from collections import Counter, defaultdict
from dataclasses import dataclass
import csv
from html import escape
import json
from pathlib import Path
import warnings

from .fixes import load_index
from .formats import adapt, fingerprint_key, read_rows, resolve_inputs
from .loader import ColumnMapping, load_mapping


def default_registry_index():
    packaged = Path(__file__).parent / "data/registry/index.json"
    checkout = Path(__file__).resolve().parents[2] / "registry/index.json"
    for path in (packaged, checkout):
        if path.is_file():
            return path
    raise ValueError("Registry index not found; supply --registry-index")


@dataclass
class DoctorResult:
    findings: list
    rows: int
    parsed_rows: int
    unparseable: list
    formats: dict
    input_paths: list
    registry_paths: list

    def summary(self):
        by_registry = {}
        old_coordinates, fixed_coordinates = set(), set()
        for finding in self.findings:
            group = by_registry.setdefault(finding["registry"], {"fixes": 0, "statuses": {}, "old_rows": 0, "fixed_rows": 0})
            group["fixes"] += 1
            status = finding["status"]
            group["statuses"][status] = group["statuses"].get(status, 0) + 1
            group["old_rows"] += finding["old_rows"]
            group["fixed_rows"] += finding["fixed_rows"]
            if status != "ambiguous":
                old_coordinates.update((c["source"], c["row_index"]) for c in finding["old_coordinates"])
                fixed_coordinates.update((c["source"], c["row_index"]) for c in finding["fixed_coordinates"])
        return {"rows": self.rows, "parsed_rows": self.parsed_rows, "unparseable_rows": len(self.unparseable),
                "formats": self.formats, "known_fixes": len(self.findings), "by_registry": by_registry,
                "superseded_rows": len(old_coordinates), "fixed_rows": len(fixed_coordinates),
                "scope": "Exact registered versions; superseded is relative to the cited revision, not an independent quality judgment. Duplicate matches abstain."}


def doctor(dataset, *, registry_index=None, revision=None, files=None, cache_dir=None, mapping=None, local_files_only=False):
    index_path = Path(registry_index or default_registry_index()).resolve()
    registries = load_index(index_path)
    if mapping is not None and not isinstance(mapping, ColumnMapping):
        mapping_path = Path(mapping).resolve()
        mapping = load_mapping(mapping_path)
    else:
        mapping_path = None
    paths = []
    if isinstance(dataset, (str, Path)):
        inputs = resolve_inputs(dataset, revision=revision, files=files, cache_dir=cache_dir, local_files_only=local_files_only)
        paths = [path for path, _, _ in inputs]
        stream = ((row, source, index) for path, source, name in inputs for index, row in read_rows(path, filename=name))
    else:
        if revision is not None or files:
            raise ValueError("Row iterables do not accept revision or file options")
        stream = ((row, "<memory>", index) for index, row in enumerate(dataset))
    findings, lookup = [], defaultdict(list)
    for metadata, entries in registries:
        for entry in entries:
            result = {"registry": metadata["id"], "fix_id": entry["id"], "change_type": entry["change_type"],
                      "old": entry["old"], "fixed": entry["fixed"], "old_coordinates": [], "fixed_coordinates": []}
            findings.append(result)
            for side in ("old", "fixed"):
                if entry[side] is not None:
                    lookup[fingerprint_key(entry[side])].append((result, side))
    rows = parsed = 0
    issues, formats = [], Counter()
    for row, source, index in stream:
        rows += 1
        coordinate = {"source": source, "row_index": index}
        try:
            item = adapt(row, mapping=mapping)
        except (ValueError, TypeError) as error:
            issues.append({**coordinate, "reason": str(error)})
            continue
        parsed += 1
        formats[item.format] += 1
        for version in item.fingerprints():
            for result, side in lookup.get(fingerprint_key(version), ()):
                result[side + "_coordinates"].append(coordinate)
    if rows and not parsed:
        raise ValueError(f"No parseable rows; {issues[0]['source']} row {issues[0]['row_index']}: {issues[0]['reason']}")
    for result in findings:
        old_count, fixed_count = len(result["old_coordinates"]), len(result["fixed_coordinates"])
        if old_count > 1 or fixed_count > 1:
            status = "ambiguous"
        elif old_count and fixed_count:
            status = "both"
        elif old_count:
            status = "old"
        elif fixed_count:
            status = "fixed"
        else:
            status = "neither"
        result.update(status=status, old_rows=old_count, fixed_rows=fixed_count,
                      neither_rows=parsed - old_count - fixed_count)
    registry_paths = [index_path, *[(index_path.parent / item["path"]).resolve() for item, _ in registries]]
    return DoctorResult(findings, rows, parsed, issues, dict(formats), paths + ([mapping_path] if mapping_path else []), registry_paths)


def warn_if_superseded(dataset, **kwargs):
    """Return a doctor result and emit one advisory warning for exact old versions."""
    result = doctor(dataset, **kwargs)
    count = result.summary()["superseded_rows"]
    if count:
        warnings.warn(f"prefdiff found {count} rows matching superseded registered versions. Review the cited revisions before training; this is not an answer-quality judgment.", UserWarning, stacklevel=2)
    return result


def write_doctor_reports(result, *, json_path=None, csv_path=None, html_path=None, html_limit=50):
    from .cli import validate_output_paths
    from .report import STYLE
    paths = [Path(p) for p in (json_path, csv_path, html_path) if p is not None]
    validate_output_paths(paths, result.input_paths + result.registry_paths)
    if html_limit < 0:
        raise ValueError("HTML limit must be nonnegative")
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
    summary = result.summary()
    if json_path:
        Path(json_path).write_text(json.dumps({"summary": summary, "findings": result.findings, "unparseable": result.unparseable}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if csv_path:
        fields = ["registry", "fix_id", "change_type", "status", "old_rows", "fixed_rows", "neither_rows", "old_coordinates", "fixed_coordinates"]
        with Path(csv_path).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for result_row in result.findings:
                writer.writerow({key: json.dumps(result_row[key], ensure_ascii=False) if key.endswith("coordinates") else result_row[key] for key in fields})
    if html_path:
        matched = [item for item in result.findings if item["status"] != "neither"]
        parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
                 '<meta name="viewport" content="width=device-width, initial-scale=1">',
                 '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
                 '<title>prefdiff doctor</title><style>' + STYLE + '</style></head><body><main><h1>Known dataset changes</h1>',
                 '<p>Superseded means agreement with a cited older revision. It is not an independent answer-quality judgment.</p>',
                 '<div class="panel"><table><tr><th>Registry</th><th>Known fixes</th><th>Old row matches</th><th>Fixed row matches</th></tr>']
        for name, values in summary["by_registry"].items():
            parts.append(f'<tr><td>{escape(name)}</td><td>{values["fixes"]}</td><td>{values["old_rows"]}</td><td>{values["fixed_rows"]}</td></tr>')
        parts += ['</table></div>', f'<p>{summary["parsed_rows"]:,} parsed rows; {summary["unparseable_rows"]:,} unparseable. Showing {min(html_limit, len(matched)):,} of {len(matched):,} matched fixes. JSON/CSV contain every fix.</p>',
                  '<p>Neither counts parsed rows matching neither registered version. For removals there is no replacement row; absence alone does not prove a fix was applied.</p>']
        for finding in matched[:html_limit]:
            parts.append('<article class="pair"><h2>' + escape(finding["registry"] + ': ' + finding["change_type"]) + '</h2><span class="badge">' + escape(finding["status"]) + '</span><details><summary>Version hashes and coordinates</summary><pre class="text">' + escape(json.dumps(finding, ensure_ascii=False, indent=2)) + '</pre></details></article>')
        parts.append('<section><h2>Ambiguous and unparseable rows</h2>')
        for finding in matched:
            if finding["status"] == "ambiguous":
                parts.append('<details><summary>Duplicate matches: ' + escape(finding["fix_id"]) + '</summary><pre class="text">' + escape(json.dumps(finding, indent=2)) + '</pre></details>')
        for issue in result.unparseable:
            parts.append('<p><code>' + escape(issue["source"]) + '</code> row ' + str(issue["row_index"]) + ': ' + escape(issue["reason"]) + '</p>')
        parts.append('</section></main></body></html>')
        Path(html_path).write_text("\n".join(parts), encoding="utf-8")
    return summary
