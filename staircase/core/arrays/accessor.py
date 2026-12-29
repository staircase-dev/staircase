from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pandas as pd
from pandas.api.extensions import register_series_accessor

from staircase.constants import inf
from staircase.core.arrays import docstrings
from staircase.core.arrays.extension import StairsArray, StairsDtype
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from matplotlib.axes import Axes

    from staircase._typing import Interval, Point, Points, Side
    from staircase.core.stairs import Stairs


@register_series_accessor("sc")
class StairsAccessor:
    def __init__(self, pandas_obj: pd.Series) -> None:
        if not isinstance(pandas_obj.dtype, StairsDtype):
            raise AttributeError(
                'sc accessor only valid for Series with Stairs dtype.  Convert using .astype("Stairs").'
            )
        self._obj = pandas_obj

    @property
    def _array(self) -> StairsArray:
        return cast(StairsArray, self._obj.values)

    @Appender(docstrings.make_docstring("accessor", "corr"), join="\n", indents=1)
    def corr(self, where: Interval = (-inf, inf)) -> pd.DataFrame:
        return pd.DataFrame(
            self._array.corr(where),
            index=self._obj.index,
            columns=self._obj.index,
        )

    @Appender(docstrings.make_docstring("accessor", "cov"), join="\n", indents=1)
    def cov(self, where: Interval = (-inf, inf)) -> pd.DataFrame:
        return pd.DataFrame(
            self._array.cov(where),
            index=self._obj.index,
            columns=self._obj.index,
        )

    @Appender(docstrings.make_docstring("accessor", "logical_or"), join="\n", indents=1)
    def logical_or(self) -> Stairs:
        return self._array.logical_or()

    @Appender(
        docstrings.make_docstring("accessor", "logical_and"), join="\n", indents=1
    )
    def logical_and(self) -> Stairs:
        return self._array.logical_and()

    @Appender(docstrings.make_docstring("accessor", "sample"), join="\n", indents=1)
    def sample(self, x: Point | Points) -> pd.DataFrame:
        result = self._array.sample(x)
        result.index = self._obj.index
        return result

    @Appender(docstrings.make_docstring("accessor", "limit"), join="\n", indents=1)
    def limit(self, x: Point | Points, side: Side = "right") -> pd.DataFrame:
        result = self._array.limit(x, side)
        result.index = self._obj.index
        return result

    @Appender(docstrings.make_docstring("accessor", "plot"), join="\n", indents=1)
    def plot(self, ax: Axes | None = None, **kwargs: Any) -> Axes:
        labels = self._obj.index
        return self._array.plot(ax, labels, **kwargs)
