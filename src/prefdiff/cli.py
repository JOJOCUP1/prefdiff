"""Command line entry points for the comparison core."""

from dataclasses import asdict
import json
from pathlib import Path
from typing import Annotated

import typer

from . import __version__
from .compare import compare_records
from .loader import iter_records, load_mapping

app = typer.Typer(no_args_is_help=True, help="Find exact preference reversals between dataset revisions.")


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
    cache_dir: Annotated[Path | None, typer.Option(help="Hub download cache directory.")] = None,
    findings_json: Annotated[Path | None, typer.Option(help="Save all classifications and source rows as JSON.")] = None,
) -> None:
    """Print a JSON summary. Duplicate pair keys and equal answers remain ambiguous."""
    try:
        if findings_json is not None:
            inputs = {Path(value).resolve() for value in (old, new, old_mapping, new_mapping)}
            if findings_json.resolve() in inputs:
                raise ValueError("Findings output must not overwrite an input or column mapping")
        comparison = compare_records(
            iter_records(old, load_mapping(old_mapping), revision=old_revision, files=old_file, cache_dir=cache_dir),
            iter_records(new, load_mapping(new_mapping), revision=new_revision, files=new_file, cache_dir=cache_dir),
        )
        summary = comparison.summary()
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


if __name__ == "__main__":
    app()

