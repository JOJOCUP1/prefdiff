"""Keep the normal suite independent of external services."""

import os
import socket

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "network: requires PREFDIFF_NETWORK_TESTS=1")


def pytest_collection_modifyitems(items):
    if os.environ.get("PREFDIFF_NETWORK_TESTS") == "1":
        return
    skip = pytest.mark.skip(reason="Set PREFDIFF_NETWORK_TESTS=1 to run network tests")
    for item in items:
        if item.get_closest_marker("network"):
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def block_unmarked_network(request, monkeypatch):
    if request.node.get_closest_marker("network") and os.environ.get("PREFDIFF_NETWORK_TESTS") == "1":
        return

    def blocked(*args, **kwargs):
        raise RuntimeError("Network access requires @pytest.mark.network and PREFDIFF_NETWORK_TESTS=1")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
