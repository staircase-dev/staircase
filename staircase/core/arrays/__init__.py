from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable

import pandas as pd

from staircase.constants import inf
from staircase.core.arrays import docstrings

# importing this module also registers the accessor with pandas
from staircase.core.arrays.accessor import StairsAccessor
from staircase.core.arrays.extension import StairsArray
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from matplotlib.axes import Axes

    from staircase._typing import Interval, Point, Points, Side, StairsCollection
    from staircase.core.stairs import Stairs


def _get_accessor(collection: StairsCollection) -> StairsAccessor:
    # equivalent to the "sc" attribute of the series, which type checkers can't see
    data: Any = collection
    return StairsAccessor(pd.Series(data, dtype="Stairs"))


@Appender(docstrings.make_docstring("toplevel", "agg"), join="\n", indents=1)
def agg(collection: StairsCollection, func: Callable[..., Any]) -> Stairs:
    return StairsArray(collection).agg(func)


@Appender(docstrings.make_docstring("toplevel", "max"), join="\n", indents=1)
def max(collection: StairsCollection) -> Stairs:  # noqa
    return StairsArray(collection).max()


@Appender(docstrings.make_docstring("toplevel", "min"), join="\n", indents=1)
def min(collection: StairsCollection) -> Stairs:  # noqa
    return StairsArray(collection).min()


@Appender(docstrings.make_docstring("toplevel", "mean"), join="\n", indents=1)
def mean(collection: StairsCollection) -> Stairs:
    return StairsArray(collection).mean()


@Appender(docstrings.make_docstring("toplevel", "median"), join="\n", indents=1)
def median(collection: StairsCollection) -> Stairs:
    return StairsArray(collection).median()


@Appender(docstrings.make_docstring("toplevel", "sum"), join="\n", indents=1)
def sum(collection: StairsCollection) -> Stairs:  # noqa
    return StairsArray(collection).sum()


@Appender(docstrings.make_docstring("toplevel", "logical_or"), join="\n", indents=1)
def logical_or(collection: StairsCollection) -> Stairs:
    return StairsArray(collection).logical_or()


@Appender(docstrings.make_docstring("toplevel", "logical_and"), join="\n", indents=1)
def logical_and(collection: StairsCollection) -> Stairs:
    return StairsArray(collection).logical_and()


@Appender(docstrings.make_docstring("toplevel", "corr"), join="\n", indents=1)
def corr(collection: StairsCollection, where: Interval = (-inf, inf)) -> pd.DataFrame:
    return _get_accessor(collection).corr(where)


@Appender(docstrings.make_docstring("toplevel", "cov"), join="\n", indents=1)
def cov(collection: StairsCollection, where: Interval = (-inf, inf)) -> pd.DataFrame:
    return _get_accessor(collection).cov(where)


@Appender(docstrings.make_docstring("toplevel", "limit"), join="\n", indents=1)
def limit(
    collection: StairsCollection, x: Point | Points, side: Side = "right"
) -> pd.DataFrame:
    return _get_accessor(collection).limit(x, side)


@Appender(docstrings.make_docstring("toplevel", "sample"), join="\n", indents=1)
def sample(collection: StairsCollection, x: Point | Points) -> pd.DataFrame:
    return _get_accessor(collection).sample(x)


@Appender(docstrings.make_docstring("toplevel", "plot"), join="\n", indents=1)
def plot(collection: StairsCollection, ax: Axes | None = None, **kwargs: Any) -> Axes:
    return _get_accessor(collection).plot(ax, **kwargs)
