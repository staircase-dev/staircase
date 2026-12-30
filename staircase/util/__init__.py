from __future__ import annotations

import datetime
from typing import TYPE_CHECKING, Any, Sequence, cast

import numpy as np
import pandas as pd

import staircase as sc
from staircase.constants import inf

if TYPE_CHECKING:
    from staircase._typing import Number
    from staircase.core.stairs import Stairs


def _is_datetime_like(x):
    return isinstance(
        x,
        (
            pd.Timestamp,
            pd.Timedelta,
            datetime.timedelta,
            datetime.datetime,
            datetime.date,
            np.datetime64,
            np.timedelta64,
        ),
    )


def _values(obj):
    """
    Equivalent to obj.values for a pandas.Series or pandas.Index, except that
    timezone-aware datetimes are explicitly converted to timezone-naive UTC.

    This preserves the pandas<3 behaviour of .values for timezone-aware data,
    which is deprecated in pandas 3 (in favour of returning a DatetimeArray).
    """
    if isinstance(obj.dtype, pd.DatetimeTZDtype):
        if isinstance(obj, pd.Index):
            obj = obj.tz_convert(None)
        else:
            obj = obj.dt.tz_convert(None)
    return obj.values


def _make_insertable(index: pd.Index, point: Any) -> pd.Index:
    """
    Returns *index* in a form which *point* can be inserted into without an error.

    Inserting a point into an index can require a different dtype, or resolution for
    datetimes and timedeltas.  This is not always handled by pandas>=3.
    """
    if isinstance(index, pd.RangeIndex) and len(index):
        # RangeIndex.insert gives an error, or an incorrect index, if point is the
        # midpoint of an index with length 2
        return pd.Index(index.to_numpy(), name=index.name)
    if isinstance(index, (pd.DatetimeIndex, pd.TimedeltaIndex)):
        scalar_type: Any = (
            pd.Timestamp if isinstance(index, pd.DatetimeIndex) else pd.Timedelta
        )
        scalar = scalar_type(point)
        units = ["s", "ms", "us", "ns"]
        is_finer = units.index(scalar.unit) > units.index(index.unit)
        if is_finer and scalar.as_unit(index.unit) != scalar:
            return index.as_unit(scalar.unit)
    return index


def _sanitize_binary_operands(
    self: Stairs | Number, other: Stairs | Number, copy_other: bool = False
) -> tuple[Stairs, Stairs]:
    if not isinstance(self, sc.Stairs):
        self = sc.Stairs(initial_value=self, closed=cast(sc.Stairs, other).closed)
    else:
        self = self.copy()

    if not isinstance(other, sc.Stairs):
        other = sc.Stairs(initial_value=other, closed=self.closed)
    else:
        if copy_other:
            other = other.copy()
    return self, other


def _get_lims(stairs, closed):

    if stairs._closed == "left":
        return {
            "both": ("right", "right"),
            "left": ("right", "left"),
            "right": ("right", "right"),
            "neither": ("right", "left"),
        }[closed]
    else:
        return {
            "both": ("left", "left"),
            "left": ("left", "left"),
            "right": ("right", "left"),
            "neither": ("right", "left"),
        }[closed]


def _parse_infinity(point: Any) -> Any:
    # replaces infinite floats, such as np.inf, with staircase.inf or -staircase.inf
    if isinstance(point, (float, np.floating)) and np.isinf(point):
        return inf if point > 0 else -inf
    return point


def _parse_interval(tuple_: Sequence[Any]) -> tuple[Any, Any]:
    # replaces None and infinite floats with staircase's infinities, and converts
    # strings to timestamps
    if tuple_ == (-inf, inf):
        return cast(tuple[Any, Any], tuple_)
    left, right = (
        pd.Timestamp(x) if isinstance(x, str) else _parse_infinity(x) for x in tuple_
    )
    if left is None:
        left = -inf
    if right is None:
        right = inf
    return (left, right)
