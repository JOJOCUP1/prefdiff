"""Publish the legacy Orca export with the shared publication checks."""

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.release_tasks import main


if __name__ == "__main__":
    main(["orca-registry"])
