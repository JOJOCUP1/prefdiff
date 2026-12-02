import json
from pathlib import Path
import socket

from huggingface_hub import HfApi
import pytest


def test_unmarked_network_is_blocked():
    with pytest.raises(RuntimeError, match="Network access requires"):
        socket.create_connection(("example.com", 443))


@pytest.mark.network
def test_pinned_reference_is_available_on_hub():
    manifest = json.loads((Path(__file__).parents[1] / "examples/manifest.json").read_text(encoding="utf-8"))
    entry = manifest["datasets"]["old"]
    info = HfApi(token=False).dataset_info(entry["repo_id"], revision=entry["revision"], timeout=30)
    assert info.sha == entry["revision"]
    assert set(entry["files"]) <= {file.rfilename for file in info.siblings}
