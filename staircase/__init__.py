from staircase.core.stairs import Stairs, _add_operations  # isort: skip

_add_operations()

from staircase.constants import inf
from staircase.core.arrays import (
    agg,
    corr,
    cov,
    limit,
    logical_and,
    logical_or,
    max,
    mean,
    median,
    min,
    plot,
    sample,
    sum,
)
from staircase.core.arrays.extension import StairsArray
from staircase.core.slicing import StairsSlicer
from staircase.core.stats.distribution import Dist
from staircase.test_data import make_test_data

# Type checkers only treat these names as public because they are listed here.
__all__ = [
    "Dist",
    "Stairs",
    "StairsArray",
    "StairsSlicer",
    "agg",
    "corr",
    "cov",
    "get_version",
    "inf",
    "limit",
    "logical_and",
    "logical_or",
    "make_test_data",
    "max",
    "mean",
    "median",
    "min",
    "plot",
    "sample",
    "sum",
]


def get_version() -> str:
    from importlib.metadata import version

    try:
        return version(__name__)
    except Exception:
        return "unknown"


__version__ = get_version()
