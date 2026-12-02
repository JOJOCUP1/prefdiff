"""Exact preference comparison for local and pinned datasets."""

__version__ = "0.2.0"

from .api import check_downstream, check_registry, compare

__all__ = ["compare", "check_downstream", "check_registry", "__version__"]

