from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Iterable, cast

import numpy as np
import pandas as pd
from pandas.api.types import is_list_like, is_numeric_dtype

import staircase as sc
from staircase.core.ops.masking import clip
from staircase.core.stats.statistic import _get_stairs_method
from staircase.docstrings import slicing as docstrings
from staircase.util import _union_points
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from staircase._typing import HistBins, HistStat, IntervalClosed, Points, Side


class StairsSlicer:

    if TYPE_CHECKING:
        # Attached to the class at runtime, at the bottom of this module
        _max: Callable[[], pd.Series]
        _min: Callable[[], pd.Series]
        mean: Callable[[], pd.Series]
        median: Callable[[], pd.Series]
        integral: Callable[[], pd.Series]
        mode: Callable[[], pd.Series]

    def __init__(self, stairs: sc.Stairs, interval_index: pd.IntervalIndex) -> None:
        self._stairs = stairs
        self._interval_index = interval_index
        self._slices: pd.Series | None = None

    def _create_slices(self) -> None:
        slices = self._interval_index.map(lambda i: clip(self._stairs, i.left, i.right))
        self._slices = pd.Series(slices, index=self._interval_index)

    def _get_slices(self) -> pd.Series:
        if self._slices is None:
            self._create_slices()
        assert self._slices is not None
        return self._slices

    @Appender(docstrings.agg_docstring, join="\n", indents=1)
    def agg(self, funcs: str | Iterable[str]) -> pd.DataFrame:
        if isinstance(funcs, str):
            funcs = [funcs]
        df = pd.DataFrame(index=self._get_slices().index)
        for func in funcs:
            df[func] = getattr(self, func)()
        return df

    @Appender(docstrings.apply_docstring, join="\n", indents=1)
    def apply(self, func: Callable, *args: Any, **kwargs: Any) -> pd.Series:
        return self._get_slices().apply(func, args=args, **kwargs)

    @Appender(docstrings._docstrings["max"], join="\n", indents=1)
    def max(self) -> pd.Series:
        result = self._max()
        # fmax ignores NaN, because the endpoints may be undefined
        if self._stairs._closed == "left" and self._interval_index.closed in (
            "right",
            "both",
        ):
            result = np.fmax(result, self._stairs(self._interval_index.right))
        elif self._stairs._closed == "right" and self._interval_index.closed in (
            "left",
            "both",
        ):
            result = np.fmax(result, self._stairs(self._interval_index.left))
        return result

    @Appender(docstrings._docstrings["min"], join="\n", indents=1)
    def min(self) -> pd.Series:
        result = self._min()
        # fmin ignores NaN, because the endpoints may be undefined
        if self._stairs._closed == "left" and self._interval_index.closed in (
            "right",
            "both",
        ):
            result = np.fmin(result, self._stairs(self._interval_index.right))
        elif self._stairs._closed == "right" and self._interval_index.closed in (
            "left",
            "both",
        ):
            result = np.fmin(result, self._stairs(self._interval_index.left))
        return result

    @Appender(docstrings.hist_docstring, join="\n", indents=1)
    def hist(
        self,
        bins: HistBins = "unit",
        closed: Side = "left",
        stat: HistStat = "sum",
    ) -> pd.DataFrame:
        # the domain is taken from the slices, because there may be no step points
        left = self._interval_index.left
        zero: Any = 0.0
        if isinstance(left, (pd.DatetimeIndex, pd.TimedeltaIndex)) and stat not in (
            "density",
            "probability",
        ):
            zero = pd.Timedelta(0).as_unit(left.unit)

        def slice_hist(stairs: sc.Stairs) -> pd.Series:
            result = stairs.hist(bins, closed, stat)
            if stairs.number_of_steps == 0:
                # the slice is undefined, and its zeros may have the wrong type
                return pd.Series(zero, index=result.index)
            return result

        return self._get_slices().apply(slice_hist).fillna(zero)

    @Appender(docstrings.resample_docstring, join="\n", indents=1)
    def resample(self, func: str) -> sc.Stairs:
        # this property is missing from pandas-stubs
        if not self._interval_index.is_non_overlapping_monotonic:  # type: ignore[attr-defined]
            raise ValueError(
                "Slices must be monotonic increasing (ascending order) and not overlapping"
            )
        new_values = getattr(self, func)()
        if new_values.empty:
            return self._stairs.copy()
        if not is_numeric_dtype(new_values):
            raise TypeError(
                f"Cannot resample with '{func}', because the results have dtype "
                f"{new_values.dtype} and step function values must be numeric"
            )
        return self._replace_slices(new_values.sort_index())

    def _replace_slices(self, new_values: pd.Series) -> sc.Stairs:
        # new_values is indexed by the slices, in ascending order.  It is null for
        # slices which are undefined in the result.
        slices = cast(pd.IntervalIndex, new_values.index)
        left, right = slices.left, slices.right
        # not left.union(right), which can be incorrect with pandas 2 if they have a
        # frequency and the resolution is not nanoseconds
        points = left.append(right).unique().sort_values()
        if self._stairs._data is not None:
            step_points = self._stairs._data.index
            points = _union_points(step_points, points)
            if isinstance(step_points, pd.DatetimeIndex) and step_points.tz is not None:
                points = cast(pd.DatetimeIndex, points).tz_convert(step_points.tz)
        if is_numeric_dtype(points):
            points = points[np.isfinite(points)]

        # the slice each point belongs to, where the slices include their left endpoint
        # because these are the values to the right of each point
        position = left.searchsorted(points, side="right") - 1
        in_slice = (position >= 0) & (points < right[position])
        values = np.where(
            in_slice,
            new_values.to_numpy()[position],
            self._stairs.limit(points, side="right"),
        )

        initial_value = self._stairs.initial_value
        if left[0] == -np.inf:
            initial_value = new_values.iloc[0]

        result = sc.Stairs._new(
            initial_value=initial_value,
            data=pd.DataFrame({"value": values}, index=points),
            closed=self._stairs.closed,
        )
        result._remove_redundant_step_points()
        return result


def make_slice_method(method_name: str) -> Callable:

    func = _get_stairs_method(method_name)
    docstring = docstrings._docstrings.get(method_name, "")

    @Appender(docstring, join="\n", indents=1)
    def method(self: StairsSlicer) -> pd.Series:
        return self._get_slices().map(func)

    return method


for method_name in ["_max", "_min", "mean", "median", "integral", "mode"]:
    method = make_slice_method(method_name)
    setattr(StairsSlicer, method_name, method)


def slice(
    self: sc.Stairs, cuts: Points, closed: IntervalClosed = "left"
) -> StairsSlicer:
    """
    Slice the step function into pieces.

    A slice corresponding to an interval *(a,b)* will be equal to *self* everywhere
    in *(a,b)* and undefined elsewhere.

    Parameters
    ----------
    self : Stairs : class
    cuts : sequence, :class:`pandas.IntervalIndex`, :class:`pandas.PeriodIndex`.
        Used to slice the step function.  If *cuts* is a sequence then it should comprised
        of monotonically increasing values from the step function domain.
    closed : {'left', 'right', 'both', 'neither'}
        Only relevant if *cuts* is not a :class:`pandas.IntervalIndex`, and indicates
        if the intervals derived from *cuts* should closed on the left-side, right-side, both or neither.

    Returns
    -------
    :class:`StairsSlicer`

    Examples
    --------

    .. plot::
        :context: close-figs

        >>> s3.plot(arrows=True)

    >>> s3.slice(np.linspace(1,5,9))
    <staircase.core.slicing.StairsSlicer at 0x20053f07400>

    >>> s3.slice(np.linspace(1,5,9)).mean()
    [1.0, 1.5)    1.0
    [1.5, 2.0)    1.0
    [2.0, 2.5)    0.0
    [2.5, 3.0)    NaN
    [3.0, 3.5)    NaN
    [3.5, 4.0)    1.0
    [4.0, 4.5)   -1.0
    [4.5, 5.0)   -1.0
    dtype: float64

    >>> s3.slice(np.linspace(0,6,4)).agg(["min", "max"])
                min  max
    [0.0, 2.0)  0.0  1.0
    [2.0, 4.0)  0.0  1.0
    [4.0, 6.0) -1.0  0.0

    >>> s3.slice(np.linspace(0,6,4)).hist(bins=[-1, -0.5, 0, 0.5, 1, 1.5])
                [-1.0, -0.5)  [-0.5, 0.0)  [0.0, 0.5)  [0.5, 1.0)  [1.0, 1.5)
    [0.0, 2.0)           0.0          0.0         1.0         0.0         1.0
    [2.0, 4.0)           0.0          0.0         0.5         0.0         0.5
    [4.0, 6.0)           1.0          0.0         1.0         0.0         0.0
    """
    if isinstance(cuts, pd.IntervalIndex):
        ii = cuts
    elif isinstance(cuts, pd.PeriodIndex):
        if isinstance(cuts.freq, pd.offsets.MonthEnd):
            freq: pd.offsets.BaseOffset = pd.offsets.MonthBegin()
        else:
            assert cuts.freq is not None
            freq = cuts.freq
        end_times = cuts.start_time + freq
        ii = pd.IntervalIndex.from_arrays(cuts.start_time, end_times, closed=closed)
    elif is_list_like(cuts):
        ii = pd.IntervalIndex.from_breaks(cast(Any, cuts), closed=closed)
    else:
        raise TypeError(
            "'cuts' must be a sequence, a pandas.IntervalIndex or a "
            f"pandas.PeriodIndex, got {type(cuts).__name__}."
        )

    return StairsSlicer(self, ii)


def add_methods(cls: Any) -> None:
    cls.slice = slice
