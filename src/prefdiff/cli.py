"""Command line entry points for the comparison core."""

from dataclasses import asdict
import json
from pathlib import Path
from typing import Annotated

import typer

from . import __version__
from .api import check_downstream, check_registry, compare
from .registry import load_registry
from .report import write_registry_reports, write_reports

app = typer.Typer(no_args_is_help=True, help="Find exact preference reversals between dataset revisions.")


def _same_path(left: Path, right: Path) -> bool:
    return left.resolve() == right.resolve() or (
        left.exists() and right.exists() and left.samefile(right)
    )


def validate_output_paths(outputs: list[Path], inputs: list[Path]) -> None:
    for index, output in enumerate(outputs):
        if any(_same_path(output, source) for source in inputs):
            raise ValueError("Report outputs must not overwrite an input or column mapping")
        if any(_same_path(output, other) for other in outputs[:index]):
            raise ValueError("Report output paths must be distinct")
        if output.is_dir():
            raise ValueError(f"Report output is a directory: {output}")


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(__version__)


@app.command("compare")
def compare_command(
    old: Annotated[str, typer.Argument(help="Local JSONL/Parquet file or Hugging Face owner/dataset.")],
    new: Annotated[str, typer.Argument(help="Local JSONL/Parquet file or Hugging Face owner/dataset.")],
    old_mapping: Annotated[Path, typer.Option(exists=True, dir_okay=False, help="Old column mapping JSON.")],
    new_mapping: Annotated[Path, typer.Option(exists=True, dir_okay=False, help="New column mapping JSON.")],
    old_revision: Annotated[str | None, typer.Option(help="Full old Hub commit hash.")] = None,
    new_revision: Annotated[str | None, typer.Option(help="Full new Hub commit hash.")] = None,
    old_file: Annotated[list[str] | None, typer.Option(help="Old Hub file; repeat for shards.")] = None,
    new_file: Annotated[list[str] | None, typer.Option(help="New Hub file; repeat for shards.")] = None,
    downstream: Annotated[str | None, typer.Option(help="Optional downstream local file or Hub dataset.")] = None,
    downstream_mapping: Annotated[Path | None, typer.Option(exists=True, dir_okay=False, help="Downstream column mapping JSON.")] = None,
    downstream_revision: Annotated[str | None, typer.Option(help="Full downstream Hub commit hash.")] = None,
    downstream_file: Annotated[list[str] | None, typer.Option(help="Downstream Hub file; repeat for shards.")] = None,
    cache_dir: Annotated[Path | None, typer.Option(help="Hub download cache directory.")] = None,
    findings_json: Annotated[Path | None, typer.Option(help="Save all classifications and source rows as JSON.")] = None,
    summary_json: Annotated[Path | None, typer.Option("--json", help="Write the summary and unparseable coordinates as JSON.")] = None,
    csv_path: Annotated[Path | None, typer.Option("--csv", help="Write one CSV row per finding.")] = None,
    html_path: Annotated[Path | None, typer.Option("--html", help="Write a self-contained HTML report.")] = None,
    html_limit: Annotated[int | None, typer.Option("--html-limit", min=0, help="Show only this many reversed pairs in HTML; keep full summary counts.")] = None,
    fuzzy: Annotated[bool, typer.Option(help="Find heuristic edited matches after exact matching.")] = False,
    fuzzy_threshold: Annotated[float, typer.Option(help="Minimum normalized edit similarity for fuzzy matches.")] = 0.9,
    full_context: Annotated[bool, typer.Option(help="Include all preceding chat messages in the identity.")] = False,
    streaming: Annotated[bool, typer.Option(help="Use disk-backed DuckDB comparison; requires the stream extra.")] = False,
    memory_limit: Annotated[str, typer.Option(help="DuckDB memory limit in streaming mode.")] = "128MB",
    temp_dir: Annotated[Path | None, typer.Option(help="Parent directory for streaming temporary files.")] = None,
) -> None:
    """Print a JSON summary. Duplicate pair keys and equal answers remain ambiguous."""
    try:
        if html_limit is not None and html_path is None:
            raise ValueError("--html-limit requires --html")
        if streaming and (fuzzy or downstream is not None or findings_json is not None):
            raise ValueError("--streaming does not support --fuzzy, --downstream or --findings-json; use CSV for all findings")
        if downstream is not None and downstream_mapping is None:
            raise ValueError("--downstream requires --downstream-mapping")
        if downstream is None and any(value is not None for value in (downstream_mapping, downstream_revision, downstream_file)):
            raise ValueError("Downstream mapping, revision and files require --downstream")
        outputs = [path for path in (findings_json, summary_json, csv_path, html_path) if path is not None]
        inputs = [Path(value) for value in (old, new, old_mapping, new_mapping, downstream, downstream_mapping) if value is not None]
        validate_output_paths(outputs, inputs)
        old_issues, new_issues, downstream_issues = [], [], []
        input_paths: list[Path] = []
        if streaming:
            from .streaming import write_streaming_reports

            with compare(old, new, old_mapping=old_mapping, new_mapping=new_mapping,
                         old_revision=old_revision, new_revision=new_revision,
                         old_files=old_file, new_files=new_file, cache_dir=cache_dir,
                         streaming=True, memory_limit=memory_limit, temp_dir=temp_dir,
                         full_context=full_context, input_paths=input_paths,
                         fuzzy_threshold=fuzzy_threshold) as disk:
                validate_output_paths(outputs, inputs + input_paths)
                summary = write_streaming_reports(disk, json_path=summary_json, csv_path=csv_path,
                                                  html_path=html_path, html_limit=html_limit)
            typer.echo(json.dumps(summary, indent=2))
            return
        comparison = compare(
            old, new, old_mapping=old_mapping, new_mapping=new_mapping,
            old_revision=old_revision, new_revision=new_revision,
            old_files=old_file, new_files=new_file, cache_dir=cache_dir,
            old_unparseable=old_issues, new_unparseable=new_issues, input_paths=input_paths,
            fuzzy=fuzzy, fuzzy_threshold=fuzzy_threshold, full_context=full_context,
            memory_limit=memory_limit, temp_dir=temp_dir,
        )
        downstream_result = None
        if downstream is not None:
            downstream_result = check_downstream(
                comparison,
                downstream, mapping=downstream_mapping, revision=downstream_revision,
                files=downstream_file, cache_dir=cache_dir,
                unparseable=downstream_issues, input_paths=input_paths,
                full_context=full_context,
            )
        validate_output_paths(outputs, inputs + input_paths)
        summary = write_reports(
            comparison,
            json_path=summary_json,
            csv_path=csv_path,
            html_path=html_path,
            downstream=downstream_result,
            unparseable={"old": old_issues, "new": new_issues},
            reversed_limit=html_limit,
        )
        if findings_json is not None:
            findings_json.parent.mkdir(parents=True, exist_ok=True)
            findings_json.write_text(
                json.dumps({"summary": summary, "findings": [asdict(f) for f in comparison.findings]}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
    except (ValueError, OSError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(json.dumps(summary, indent=2))


@app.command("check-registry")
def registry_command(
    dataset: Annotated[str, typer.Argument(help="Local JSONL/Parquet file or Hugging Face owner/dataset.")],
    mapping: Annotated[Path, typer.Option(exists=True, dir_okay=False, help="Column mapping JSON.")],
    registry: Annotated[Path, typer.Option(exists=True, dir_okay=False, help="Known-reversal registry JSONL.")],
    revision: Annotated[str | None, typer.Option(help="Full Hub commit hash.")] = None,
    files: Annotated[list[str] | None, typer.Option("--file", help="Hub file; repeat for splits or shards.")] = None,
    cache_dir: Annotated[Path | None, typer.Option(help="Hub download cache directory.")] = None,
    summary_json: Annotated[Path | None, typer.Option("--json", help="Write the summary and unparseable coordinates as JSON.")] = None,
    csv_path: Annotated[Path | None, typer.Option("--csv", help="Write one CSV row per registry key.")] = None,
    html_path: Annotated[Path | None, typer.Option("--html", help="Write a self-contained HTML report.")] = None,
    html_limit: Annotated[int | None, typer.Option("--html-limit", min=0, help="Limit matched-pair cards in HTML; keep full counts and exceptions.")] = None,
) -> None:
    """Check a dataset against hashes of known preference reversals."""
    try:
        if html_limit is not None and html_path is None:
            raise ValueError("--html-limit requires --html")
        outputs = [path for path in (summary_json, csv_path, html_path) if path is not None]
        inputs = [Path(dataset), mapping, registry]
        validate_output_paths(outputs, inputs)
        entries = load_registry(registry)
        issues, input_paths = [], []
        result = check_registry(
            dataset, registry=entries, mapping=mapping, revision=revision,
            files=files, cache_dir=cache_dir, unparseable=issues, input_paths=input_paths,
        )
        validate_output_paths(outputs, inputs + input_paths)
        summary = write_registry_reports(
            result, entries, json_path=summary_json, csv_path=csv_path,
            html_path=html_path, match_limit=html_limit,
        )
    except (ValueError, OSError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(json.dumps(summary, indent=2))


@app.command("doctor")
def doctor_command(
    dataset: Annotated[str, typer.Argument(help="Local data file or pinned Hub dataset.")],
    registry_index: Annotated[Path | None, typer.Option(help="Typed registry index; defaults to the bundled index.")] = None,
    revision: Annotated[str | None, typer.Option(help="Full Hub revision hash.")] = None,
    files: Annotated[list[str] | None, typer.Option("--file", help="Explicit Hub data files.")] = None,
    cache_dir: Annotated[Path | None, typer.Option()] = None,
    mapping: Annotated[Path | None, typer.Option(help="Optional existing preference mapping; otherwise detect supported formats.")] = None,
    json_path: Annotated[Path | None, typer.Option("--json")] = None,
    csv_path: Annotated[Path | None, typer.Option("--csv")] = None,
    html_path: Annotated[Path | None, typer.Option("--html")] = None,
    html_limit: Annotated[int, typer.Option(min=0)] = 50,
) -> None:
    """Report exact old, fixed and neither matches for every registered change."""
    from .doctor import doctor, write_doctor_reports
    try:
        result = doctor(dataset, registry_index=registry_index, revision=revision, files=files,
                        cache_dir=cache_dir, mapping=mapping)
        summary = write_doctor_reports(result, json_path=json_path, csv_path=csv_path,
                                       html_path=html_path, html_limit=html_limit)
    except (ValueError, OSError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(json.dumps(summary, indent=2))


@app.command("propose")
def propose_command(
    dataset: Annotated[str, typer.Argument()],
    output_dir: Annotated[Path, typer.Option(help="New or empty directory for copies and PR.md.")],
    registry_index: Annotated[Path | None, typer.Option()] = None,
    revision: Annotated[str | None, typer.Option()] = None,
    files: Annotated[list[str] | None, typer.Option("--file")] = None,
    cache_dir: Annotated[Path | None, typer.Option()] = None,
    mapping: Annotated[Path | None, typer.Option()] = None,
    include_removals: Annotated[bool, typer.Option(help="Apply source-specific removals after reviewing their relevance.")] = False,
) -> None:
    """Write a corrected copy and a review description; never submit it automatically."""
    from .propose import propose
    try:
        result = propose(dataset, output_dir=output_dir, registry_index=registry_index,
                         revision=revision, files=files, cache_dir=cache_dir, mapping=mapping, include_removals=include_removals)
    except (ValueError, OSError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(json.dumps({"changed_rows": result["changed_rows"], "skipped": len(result["skipped"]), "output_dir": str(output_dir)}, indent=2))


if __name__ == "__main__":
    app()

