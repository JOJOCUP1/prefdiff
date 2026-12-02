"""Stage exact identities in disk-backed DuckDB and read findings lazily."""

from __future__ import annotations

from contextlib import contextmanager
import csv
from dataclasses import asdict, replace
from html import escape
import json
from pathlib import Path
import tempfile

from .compare import CLASSES, Finding, IndexedRecord
from .identity import identify
from .loader import ColumnMapping, Record, load_mapping

BATCH_SIZE = 4096


def _batches(connection):
    reader = getattr(connection, "to_arrow_reader", connection.fetch_record_batch)
    return reader(BATCH_SIZE)


def _append(connection, table, rows):
    if not rows:
        return
    import pyarrow as pa

    connection.register("incoming", pa.Table.from_pylist(rows))
    try:
        connection.execute(f"INSERT INTO {table} SELECT * FROM incoming")
    finally:
        connection.unregister("incoming")


class IssueSink:
    def __init__(self, connection, side, mirror=None):
        self.connection, self.side, self.mirror = connection, side, mirror
        self.buffer, self.count = [], 0

    def append(self, issue):
        self.buffer.append({"side": self.side, **asdict(issue)})
        self.count += 1
        if self.mirror is not None:
            self.mirror.append(issue)
        if len(self.buffer) >= BATCH_SIZE:
            self.flush()

    def flush(self):
        _append(self.connection, "issues", self.buffer)
        self.buffer.clear()


class DiskComparison:
    def __init__(self, connection, directory, row_counts, issue_counts):
        self.connection, self.directory = connection, directory
        self.row_counts, self.issue_counts = row_counts, issue_counts
        counts = dict(connection.execute("SELECT class, count(*) FROM findings GROUP BY class").fetchall())
        ambiguous = connection.execute("SELECT coalesce(sum(old_count),0), coalesce(sum(new_count),0) FROM findings WHERE class='ambiguous'").fetchone()
        self._summary = {"old_rows": row_counts["old"], "new_rows": row_counts["new"],
                         "pair_keys": sum(counts.values()), "counts": {name: counts.get(name, 0) for name in CLASSES},
                         "ambiguous_old_rows": ambiguous[0], "ambiguous_new_rows": ambiguous[1],
                         "unparseable_rows": dict(issue_counts)}

    def summary(self):
        return {**self._summary, "counts": dict(self._summary["counts"]), "unparseable_rows": dict(self.issue_counts)}

    def iter_findings(self, *, classification=None, limit=None):
        if classification is not None and classification not in CLASSES:
            raise ValueError("Unknown exact classification")
        if limit is not None and (not isinstance(limit, int) or limit < 0):
            raise ValueError("Finding limit must be a nonnegative integer")
        parameters = []
        selection = "SELECT * FROM findings"
        if classification is not None:
            selection += " WHERE class=?"
            parameters.append(classification)
        selection += " ORDER BY key"
        if limit is not None:
            selection += " LIMIT ?"
            parameters.append(limit)
        query = f"""WITH selected AS ({selection})
            SELECT f.class, f.old_count, f.new_count, f.identical AS group_identical, f.tied AS group_tied,
                   f.old_prompt_count, f.new_prompt_count, r.*
            FROM selected f JOIN records r USING (key) ORDER BY r.key, r.side, r.seq"""
        reader = _batches(self.connection.execute(query, parameters))
        key, metadata, old, new = None, None, [], []
        for batch in reader:
            for row in batch.to_pylist():
                if key is not None and row["key"] != key:
                    yield self._finding(key, metadata, old, new)
                    old, new = [], []
                key, metadata = row["key"], row
                scores = json.loads(row["scores"])
                record = Record(row["prompt"], row["chosen"], row["rejected"], row["source"], row["row_index"], *scores)
                (old if row["side"] == "old" else new).append(IndexedRecord(record, identify(record)))
        if key is not None:
            yield self._finding(key, metadata, old, new)

    @staticmethod
    def _finding(key, row, old, new):
        reasons = []
        if row["old_count"] > 1:
            reasons.append("duplicate_identity_old")
        if row["new_count"] > 1:
            reasons.append("duplicate_identity_new")
        if row["group_identical"]:
            reasons.append("identical_answers")
        if row["group_tied"]:
            reasons.append("tied_scores")
        notes = []
        if row["old_prompt_count"] > 1:
            notes.append("duplicate_prompt_old")
        if row["new_prompt_count"] > 1:
            notes.append("duplicate_prompt_new")
        return Finding(key, row["class"], tuple(old), tuple(new), tuple(reasons), tuple(notes))

    def iter_issues(self, side):
        reader = _batches(self.connection.execute("SELECT source,row_index,reason FROM issues WHERE side=? ORDER BY source,row_index", [side]))
        for batch in reader:
            yield from batch.to_pylist()

    def disk_bytes(self):
        return sum(path.stat().st_size for path in self.directory.rglob("*") if path.is_file())


def _context_mapping(mapping, full_context, input_paths):
    if not full_context:
        return mapping
    if mapping is None:
        raise ValueError("Full context requires an explicit chat column mapping")
    if not isinstance(mapping, ColumnMapping):
        if input_paths is not None:
            input_paths.append(Path(mapping).resolve())
        mapping = load_mapping(mapping)
    return replace(mapping, context="full")


@contextmanager
def compare_streaming(
    old, new, *, old_mapping=None, new_mapping=None, old_revision=None, new_revision=None,
    old_files=None, new_files=None, cache_dir=None, input_paths=None,
    old_unparseable=None, new_unparseable=None, full_context=False,
    memory_limit="128MB", temp_dir=None,
):
    """Keep the temporary database alive until the context exits.

    Memory grows with an Arrow batch and the largest duplicate-key group,
    not total rows. Supplying an optional issue list deliberately mirrors all
    parse failures into caller memory; omit it for disk-only issue storage.
    """
    try:
        import duckdb
    except ImportError as error:
        raise ValueError("Streaming requires DuckDB; install prefdiff[stream]") from error
    from .api import _records

    if temp_dir is not None:
        Path(temp_dir).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="prefdiff-", dir=temp_dir) as temporary:
        directory = Path(temporary)
        connection = duckdb.connect(str(directory / "comparison.duckdb"))
        try:
            try:
                connection.execute("SET memory_limit=?", [memory_limit])
            except duckdb.Error as error:
                raise ValueError(f"Invalid DuckDB memory limit: {memory_limit}") from error
            connection.execute("SET threads=1")
            connection.execute("SET preserve_insertion_order=false")
            connection.execute("SET temp_directory=?", [str(directory / "spill")])
            connection.execute("""CREATE TABLE records(side VARCHAR,seq BIGINT,key VARCHAR,prompt_hash VARCHAR,
                orientation TINYINT,identical BOOLEAN,tied BOOLEAN,prompt VARCHAR,chosen VARCHAR,rejected VARCHAR,
                source VARCHAR,row_index BIGINT,scores VARCHAR)""")
            connection.execute("CREATE TABLE issues(side VARCHAR,source VARCHAR,row_index BIGINT,reason VARCHAR)")
            row_counts, sinks = {}, {}
            for side, source, mapping, revision, files, mirror in (
                ("old", old, old_mapping, old_revision, old_files, old_unparseable),
                ("new", new, new_mapping, new_revision, new_files, new_unparseable),
            ):
                sinks[side] = IssueSink(connection, side, mirror)
                mapping = _context_mapping(mapping, full_context, input_paths)
                rows = _records(source, mapping, revision, files, cache_dir, sinks[side], input_paths)
                buffer, count = [], 0
                for record in rows:
                    identity = identify(record)
                    buffer.append({"side": side, "seq": count, "key": identity.key, "prompt_hash": identity.prompt_hash,
                                   "orientation": identity.orientation, "identical": identity.chosen_hash == identity.rejected_hash,
                                   "tied": record.tied_scores, "prompt": record.prompt, "chosen": record.chosen,
                                   "rejected": record.rejected, "source": record.source, "row_index": record.row_index,
                                   "scores": json.dumps([record.chosen_score, record.rejected_score])})
                    count += 1
                    if len(buffer) >= BATCH_SIZE:
                        _append(connection, "records", buffer)
                        buffer.clear()
                _append(connection, "records", buffer)
                sinks[side].flush()
                row_counts[side] = count
            connection.execute("""CREATE TABLE pairs AS SELECT key,first(prompt_hash) AS prompt_hash,
                count(*) FILTER(WHERE side='old') AS old_count, count(*) FILTER(WHERE side='new') AS new_count,
                max(orientation) FILTER(WHERE side='old') AS old_orientation,
                max(orientation) FILTER(WHERE side='new') AS new_orientation,
                bool_or(identical) AS identical,bool_or(tied) AS tied FROM records GROUP BY key""")
            connection.execute("""CREATE TABLE prompts AS SELECT prompt_hash,
                count(*) FILTER(WHERE side='old') AS old_prompt_count,
                count(*) FILTER(WHERE side='new') AS new_prompt_count FROM records GROUP BY prompt_hash""")
            connection.execute("""CREATE TABLE findings AS SELECT p.*,q.old_prompt_count,q.new_prompt_count,
                CASE WHEN old_count>1 OR new_count>1 OR identical OR tied THEN 'ambiguous'
                     WHEN old_count=0 THEN 'only_in_new' WHEN new_count=0 THEN 'only_in_old'
                     WHEN old_orientation=new_orientation THEN 'same_orientation' ELSE 'reversed' END AS class
                FROM pairs p JOIN prompts q USING(prompt_hash)""")
            yield DiskComparison(connection, directory, row_counts, {side: sink.count for side, sink in sinks.items()})
        finally:
            connection.close()


def write_streaming_reports(result, *, json_path=None, csv_path=None, html_path=None, html_limit=50):
    """Stream outputs; HTML limits reversed cards while retaining all exceptions."""
    from .report import STYLE, CLASS_LABELS, CSV_FIELDS, _coordinates, _coordinate_html, _messages, _reversed_html, _summary_table

    if html_limit is None:
        html_limit = 50
    if not isinstance(html_limit, int) or html_limit < 0:
        raise ValueError("HTML limit must be a nonnegative integer")
    paths = [Path(path) for path in (json_path, csv_path, html_path) if path is not None]
    for index, path in enumerate(paths):
        if any(path.resolve() == other.resolve() or (path.exists() and other.exists() and path.samefile(other)) for other in paths[:index]):
            raise ValueError("Report output paths must be distinct")
        if path.is_dir():
            raise ValueError("Report output cannot be a directory")
        path.parent.mkdir(parents=True, exist_ok=True)
    summary = result.summary()
    if json_path is not None:
        with Path(json_path).open("w", encoding="utf-8") as handle:
            handle.write(json.dumps(summary, indent=2)[:-1] + ',\n  "unparseable": {')
            for number, side in enumerate(("old", "new")):
                handle.write(("," if number else "") + json.dumps(side) + ":[")
                for index, issue in enumerate(result.iter_issues(side)):
                    handle.write(("," if index else "") + json.dumps(issue, ensure_ascii=False))
                handle.write("]")
            handle.write("}}\n")
    if csv_path is not None:
        with Path(csv_path).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
            writer.writeheader()
            for finding in result.iter_findings():
                writer.writerow({"key": finding.key, "class": finding.classification, "reasons": ";".join(finding.reasons),
                                 "notes": ";".join(finding.notes), "old_coordinates": json.dumps(_coordinates(finding.old), ensure_ascii=False),
                                 "new_coordinates": json.dumps(_coordinates(finding.new), ensure_ascii=False),
                                 "downstream_status": "", "downstream_coordinates": "[]"})
    if html_path is not None:
        with Path(html_path).open("w", encoding="utf-8") as handle:
            handle.write('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                         '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
                         '<title>prefdiff streaming comparison</title><style>' + STYLE + '</style></head><body><main><h1>Preference comparison</h1>')
            reversed_count = summary["counts"]["reversed"]
            shown = reversed_count if html_limit is None else min(reversed_count, html_limit)
            handle.write(f'<p>Showing {shown:,} of {reversed_count:,} reversed pairs in pair-key order. Summary and exception sections cover the complete comparison.</p>')
            handle.write('<div class="panel">' + _summary_table([("Old parsed rows", summary["old_rows"]), ("New parsed rows", summary["new_rows"]),
                         *[(CLASS_LABELS[name], count) for name, count in summary["counts"].items()],
                         ("Unparseable rows", sum(summary["unparseable_rows"].values()))]) + '</div>')
            handle.write('<section id="reversed"><h2>Reversed pairs</h2>')
            for number, finding in enumerate(result.iter_findings(classification="reversed", limit=html_limit), 1):
                handle.write(_reversed_html(finding, number, None))
            handle.write('</section><section id="ambiguous"><h2>Ambiguous pairs</h2>')
            for finding in result.iter_findings(classification="ambiguous"):
                handle.write('<article class="exception"><div class="key">' + escape(finding.key) + '</div>' + _messages(finding.reasons, "Reasons")
                             + _messages(finding.notes, "Notes") + '<h3>Old coordinates</h3>' + _coordinate_html(finding.old)
                             + '<h3>New coordinates</h3>' + _coordinate_html(finding.new) + '</article>')
            handle.write('</section><section id="unparseable"><h2>Unparseable rows</h2>')
            for side in ("old", "new"):
                for issue in result.iter_issues(side):
                    handle.write(f'<p>{side}: <code>{escape(issue["source"])}</code> · row {issue["row_index"]}: {escape(issue["reason"])}</p>')
            handle.write('</section><footer>Preference changes describe dataset labels, not objective answer quality. '
                         'Not present means absent among parsed exact identities. This file makes no external requests.</footer></main></body></html>\n')
    return summary
