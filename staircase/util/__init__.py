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


def _parse_interval(tuple_: Sequence[Any]) -> tuple[Any, Any]:
    # replaces None with infinities, and converts strings to timestamps
    if tuple_ == (-inf, inf):
        return cast(tuple[Any, Any], tuple_)
    left, right = (pd.Timestamp(x) if isinstance(x, str) else x for x in tuple_)
    if left is None:
        left = -inf
    if right is None:
        right = inf
    return (left, right)
