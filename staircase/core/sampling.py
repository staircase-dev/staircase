from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
from pandas.api.types import is_list_like

from staircase.core.stairs import Stairs
from staircase.docstrings import examples
from staircase.util import _is_datetime_like, _values
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from staircase._typing import Point, Points, Side


# capable of single or vector
@Appender(examples.sample_example, join="\n", indents=1)
def sample(
    self: Stairs, x: Point | Points, include_index: bool = False
) -> float | np.ndarray | pd.Series:
    """
    Evaluates the value of the step function at one, or more, points.

    The function can be called using parentheses.  See example below.

    Parameters
    ----------
    x : int, float or vector data
        Values at which to evaluate the function
    include_index : bool, default False
        Indicates if the values returned should be a :class:`numpy.ndarray`, or in a :class:`pandas.Series`
        indexed by the values in *x*

    Returns
    -------
    float, :class:`numpy.ndarray`, :class:`pandas.Series`

    See Also
    --------
    Stairs.limit
    staircase.sample
    """
    side: Side = "right" if self._closed == "left" else "left"
    return limit(self, x, side, include_index)


@Appender(examples.limit_example, join="\n", indents=1)
def limit(
    self: Stairs,
    x: Point | Points,
    side: Side = "right",
    include_index: bool = False,
) -> float | np.ndarray | pd.Series:
    """
    Evaluates the limit of the step function as it approaches one, or more, points.

    The results of this function should be considered as :math:`\\lim_{x \\to z^{-}} f(x)`
    or :math:`\\lim_{x \\to z^{+}} f(x)`, when side = 'left' or side = 'right' respectively. See
    :ref:`A note on interval endpoints<user_guide.interval_endpoints>` for an explanation.

    Parameters
    ----------
    x : int, float or vector data
        Values at which to evaluate the function
    side : {'left', 'right'}, default 'right'
        If points where step changes occur do not coincide with x then this parameter
        has no effect.  Where a step change occurs at a point given by x, this parameter
        determines if the step function is evaluated at the interval to the left, or the right.
    include_index : bool, default False
        Indicates if the values returned should be a :class:`numpy.ndarray`, or in a :class:`pandas.Series`
        indexed by the values in *x*

    Returns
    -------
    float, :class:`numpy.ndarray`, :class:`pandas.Series`

    See Also
    --------
    Stairs.sample
    staircase.sample
    """
    if side not in ("left", "right"):
        raise ValueError(f"'side' must be 'left' or 'right', got {side!r}.")
    points: Any = x
    index = points if is_list_like(points) else [points]
    values: float | np.ndarray | pd.Series
    if self._data is None:
        if is_list_like(points):
            values = self.initial_value * np.ones_like(points, dtype=float)
        else:
            values = self.initial_value
    else:
        if is_list_like(points) and len(points) == 0:
            # the domain can't be determined, and it may not match the step points
            points = _values(self._data.index[:0])
        amended_values = np.append(
            self._get_values().to_numpy(), [self.initial_value]
        )  # hack for -1 index value
        if is_list_like(points) and _is_datetime_like(next(iter(points), None)):
            points = _values(pd.Series(points))  # faster, but also bug free in numpy
        elif _is_datetime_like(points):
            points = _values(pd.Series([points]))[0]
        values = amended_values[
            np.searchsorted(_values(self._data.index), points, side=side) - 1
        ]
    if include_index:
        values = pd.Series(values, index=index)
    return values


def add_methods(cls: Any) -> None:
    cls.sample = sample
    cls.limit = limit
