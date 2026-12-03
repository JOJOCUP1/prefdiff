"""Exact preference comparison for local and pinned datasets."""

__version__ = "0.3.1"

from .api import check_downstream, check_registry, compare
from .doctor import doctor, warn_if_superseded

__all__ = ["compare", "check_downstream", "check_registry", "doctor", "warn_if_superseded", "__version__"]

