from __future__ import annotations

import datetime
from typing import TYPE_CHECKING, Any, Sequence, cast

import numpy as np
import pandas as pd

import staircase as sc
from staircase.constants import inf

if TYPE_CHECKING:
    from staircase._typing import IntervalClosed, Number, Side
    from staircase.core.stairs import Stairs


def _is_datetime_like(x: Any) -> bool:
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


def _values(obj: pd.Series | pd.Index) -> np.ndarray:
    """
    Equivalent to obj.values for a pandas.Series or pandas.Index, except that
    timezone-aware datetimes are explicitly converted to timezone-naive UTC.

    This preserves the pandas<3 behaviour of .values for timezone-aware data,
    which is deprecated in pandas 3 (in favour of returning a DatetimeArray).
    """
    if isinstance(obj.dtype, pd.DatetimeTZDtype):
        if isinstance(obj, pd.Index):
            obj = cast(pd.DatetimeIndex, obj).tz_convert(None)
        else:
            obj = obj.dt.tz_convert(None)
    return cast(np.ndarray, obj.values)


def _widen_value(value: np.ndarray) -> np.ndarray:
    # Small and unsigned integers overflow when negated or added, and booleans can't
    # be negated.  These are converted to int64, or to float64 if they don't fit.
    if value.dtype == object:
        # e.g. nullable integers and booleans with pandas < 2.2
        inferred = np.array(value.tolist())
        if inferred.dtype.kind not in "biuf" or inferred.shape != value.shape:
            return value
        value = inferred
    if value.dtype.kind not in "biu":
        return value
    if value.dtype.kind == "u" and value.size:
        if int(value.max()) > np.iinfo("int64").max:
            return value.astype("float64")
    return value.astype("int64")


def _widen_scalar(value: Any) -> Any:
    # value can be anything, but only booleans, numpy scalars and 0-d arrays are converted
    if isinstance(value, (bool, np.generic)):
        return _widen_value(np.array(value))[()]
    if isinstance(value, np.ndarray) and value.ndim == 0:
        return _widen_value(value)[()]
    return value


def _widen_series(values: pd.Series) -> pd.Series:
    """
    Returns numeric *values* with a dtype which is safe to calculate with.

    Integers and booleans are converted as in _widen_value.  Nullable dtypes, such as
    "Int64", are converted to numpy dtypes, with nan for missing values.
    """
    dtype = values.dtype
    if dtype.kind not in "biuf":
        return values
    if isinstance(dtype, np.dtype):
        array = values.to_numpy()
    elif values.isna().any():
        array = values.to_numpy(dtype="float64", na_value=np.nan)
    else:
        numpy_dtype = {"b": "bool", "i": "int64", "u": "uint64", "f": "float64"}
        array = values.to_numpy(dtype=numpy_dtype[dtype.kind])
    widened = _widen_value(array)
    if widened.dtype == dtype:
        return values
    return pd.Series(widened, index=values.index, name=values.name)


def _widen_points(points: pd.Series) -> pd.Series:
    """
    Returns numeric *points* with a dtype which is safe to calculate with.

    The same as _widen_series, except that unsigned integers which are too large for
    int64 are not converted to floats, because different points could become equal.
    """
    widened = _widen_series(points)
    if points.dtype.kind == "u" and widened.dtype.kind == "f":
        if not points.isna().any():
            return points.astype("uint64")
    return widened


def _widen_index(index: pd.Index) -> pd.Index:
    # as in _widen_points
    if index.dtype.kind not in "biuf":
        return index
    points = pd.Series(index)
    widened = _widen_points(points)
    return index if widened is points else pd.Index(widened, name=index.name)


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


def _match_points(left: pd.Index, right: pd.Index) -> tuple[pd.Index, pd.Index]:
    """
    Returns two indexes of points in a form which pandas can align or combine.

    With pandas 2, the union of two indexes has incorrect points if both have a frequency
    and the resolution is not nanoseconds.  With pandas 2.0 and 2.1 it has object dtype
    for timezone-aware datetimes with different resolutions.
    """
    datetime_types = (pd.DatetimeIndex, pd.TimedeltaIndex)
    if isinstance(left, datetime_types) and isinstance(right, datetime_types):
        unit = max(left.unit, right.unit, key=["s", "ms", "us", "ns"].index)
        return _drop_freq(left.as_unit(unit)), _drop_freq(right.as_unit(unit))
    return left, right


def _union_points(left: pd.Index, right: pd.Index) -> pd.Index:
    left, right = _match_points(left, right)
    return left.union(right)


def _match_all_points(indexes: list[Any]) -> list[Any]:
    """
    Returns indexes of points with the same resolution, if they are all datetimes or all
    timedeltas, so that numpy can combine them.

    An error is raised if a point is out of bounds.  numpy < 2.5 doesn't check for this.
    """
    for index_type in (pd.DatetimeIndex, pd.TimedeltaIndex):
        if all(isinstance(index, index_type) for index in indexes):
            units = {index.unit for index in indexes}
            if len(units) > 1:
                unit = max(units, key=["s", "ms", "us", "ns"].index)
                return [index.as_unit(unit) for index in indexes]
    return indexes


def _search_points(index: pd.Index, points: Any, side: Side) -> Any:
    """
    Equivalent to numpy.searchsorted for the points in *index*, except that datetimes and
    timedeltas with different resolutions are compared exactly.

    numpy converts them to the higher resolution, which some points may be out of bounds
    for.  numpy < 2.5 gives incorrect results if so, and later versions an error.
    """
    step_points = _values(index)
    kind = step_points.dtype.kind
    points = np.asarray(points)
    if kind in "mM" and points.dtype == object:
        # pandas uses object dtype if no resolution suits every point, and pandas < 3
        # for any point which is out of bounds for nanoseconds
        types: Any = (datetime.datetime, np.datetime64)
        if kind == "m":
            types = (datetime.timedelta, np.timedelta64)
        if all(isinstance(point, types) for point in points.flat):
            scalar_type: Any = pd.Timestamp if kind == "M" else pd.Timedelta
            scalars = [scalar_type(point) for point in points.flat]
            if kind == "M":
                scalars = [x.tz_convert(None) if x.tzinfo else x for x in scalars]
            found = [_search_points(index, x.to_numpy(), side) for x in scalars]
            return np.array(found, dtype="int64").reshape(points.shape)
    if kind in "mM" and points.dtype.kind == kind:
        per_second = {"s": 1, "ms": 10**3, "us": 10**6, "ns": 10**9}
        index_resolution = per_second[np.datetime_data(step_points.dtype)[0]]
        points_resolution = per_second[np.datetime_data(points.dtype)[0]]
        numbers = points.astype("int64")
        if points_resolution > index_resolution:
            # Rounding can't overflow.  The direction is the one which doesn't change how
            # any step point compares with any of the points.
            ratio = points_resolution // index_resolution
            rounded = -(-numbers // ratio) if side == "left" else numbers // ratio
            missing = np.array("NaT", dtype=step_points.dtype)
            points = np.where(
                np.isnat(points), missing, rounded.astype(step_points.dtype)
            )
        elif points_resolution < index_resolution:
            ratio = index_resolution // points_resolution
            limit = np.iinfo("int64").max // ratio
            # like numpy, missing values are after every step point
            after = (numbers > limit) | np.isnat(points)
            before = (numbers < -limit) & ~after
            converted = np.where(after | before, 0, numbers) * ratio
            positions = np.searchsorted(
                step_points, converted.astype(step_points.dtype), side=side
            )
            return np.where(after, len(step_points), np.where(before, 0, positions))
    return np.searchsorted(step_points, points, side=side)


def _drop_freq(index: Any) -> Any:
    if index.freq is not None:
        # the frequency belongs to the data, which a shallow copy would share
        index = index.copy(deep=True)
        index.freq = None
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


def _get_lims(stairs: Stairs, closed: IntervalClosed) -> tuple[Side, Side]:
    lims: dict[IntervalClosed, tuple[Side, Side]]
    if stairs._closed == "left":
        lims = {
            "both": ("right", "right"),
            "left": ("right", "left"),
            "right": ("right", "right"),
            "neither": ("right", "left"),
        }
    else:
        lims = {
            "both": ("left", "left"),
            "left": ("left", "left"),
            "right": ("right", "left"),
            "neither": ("right", "left"),
        }
    return lims[closed]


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
