"""

staircase
==============

staircase is a MIT licensed library, written in pure-Python, for
modelling step functions. See :ref:`Getting Started <getting_started>` for more information.
"""

from __future__ import annotations

import warnings
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Iterable,
    Literal,
    Sequence,
    cast,
    overload,
)

import numpy as np
import pandas as pd
from pandas.api.types import (
    is_datetime64_dtype,
    is_number,
    is_numeric_dtype,
    is_timedelta64_dtype,
)

from staircase import docstrings
from staircase.constants import inf
from staircase.core import stats
from staircase.core.accessor import CachedAccessor
from staircase.core.layering import _check_args_dtypes
from staircase.plotting.accessor import PlotAccessor
from staircase.util import (
    _parse_interval,
    _union_points,
    _values,
    _widen_index,
    _widen_scalar,
    _widen_series,
)
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from typing import Self

    from staircase._typing import (
        Bound,
        HistBins,
        HistStat,
        Interval,
        IntervalClosed,
        Number,
        Numbers,
        Offset,
        Point,
        Points,
        Side,
    )
    from staircase.core.slicing import StairsSlicer
    from staircase.core.stats.distribution import ECDF, Dist, Fractiles, Percentiles


def _make_deltas_from_vals(init_val: float, vals: pd.Series) -> pd.Series:
    if not np.isnan(vals).any():
        result = pd.Series(
            np.diff((np.append([init_val], vals.to_numpy()))), dtype="float64"
        )
    else:
        temp = pd.Series(np.append([init_val], vals.to_numpy()), dtype="float64")
        result = pd.Series.add(
            temp[pd.notnull(temp)].diff(), temp[pd.isnull(temp)], fill_value=0
        )[1:]
    if np.isnan(init_val):
        result.iloc[0] = vals.iloc[0]
    result.index = vals.index
    return result


def _make_vals_from_deltas(init_val: float, deltas: pd.Series) -> pd.Series:
    base = 0 if np.isnan(init_val) else init_val
    return deltas.cumsum() + base


class Stairs:

    class_name: str | None = "Stairs"

    if TYPE_CHECKING:
        # These methods are attached to the class by _add_operations, which type
        # checkers can't see, so their signatures are repeated here. Aliases such as
        # "mean = stats.mean" don't work, as mypy can't resolve decorated functions
        # through the circular imports. tests/test_typing.py checks that the
        # signatures match the real methods. Any is used where the type of the result
        # depends on the arguments or the domain.

        # fmt: off
        def negate(self) -> Stairs: ...
        def add(self, other: Stairs | Number) -> Stairs: ...
        def subtract(self, other: Stairs | Number) -> Stairs: ...
        def multiply(self, other: Stairs | Number) -> Stairs: ...
        def divide(self, other: Stairs | Number) -> Stairs: ...
        def radd(self, other: Stairs | Number) -> Stairs: ...
        def rsubtract(self, other: Stairs | Number) -> Stairs: ...
        def rmultiply(self, other: Stairs | Number) -> Stairs: ...
        def rdivide(self, other: Stairs | Number) -> Stairs: ...
        def clip(self, lower: Bound | str = -inf, upper: Bound | str = inf) -> Stairs: ...
        def mask(self, other: Stairs | tuple[Bound | str, Bound | str]) -> Stairs: ...
        def where(self, other: Stairs | tuple[Bound | str, Bound | str]) -> Stairs: ...
        def isna(self) -> Stairs: ...
        def notna(self) -> Stairs: ...

        def fillna(
            self, value: Stairs | Number | Literal["pad", "ffill", "backfill", "bfill"]
        ) -> Stairs: ...

        def eq(self, other: Stairs | Number) -> Stairs: ...
        def ne(self, other: Stairs | Number) -> Stairs: ...
        def lt(self, other: Stairs | Number) -> Stairs: ...
        def gt(self, other: Stairs | Number) -> Stairs: ...
        def le(self, other: Stairs | Number) -> Stairs: ...
        def ge(self, other: Stairs | Number) -> Stairs: ...

        def identical(
            self, other: Stairs | Number, *, rtol: float = 0, atol: float = 0
        ) -> bool: ...

        def invert(self) -> Stairs: ...
        def make_boolean(self) -> Stairs: ...
        def logical_and(self, other: Stairs | Number) -> Stairs: ...
        def logical_or(self, other: Stairs | Number) -> Stairs: ...
        def logical_xor(self, other: Stairs | Number) -> Stairs: ...
        def logical_rand(self, other: Stairs | Number) -> Stairs: ...
        def logical_ror(self, other: Stairs | Number) -> Stairs: ...
        def logical_rxor(self, other: Stairs | Number) -> Stairs: ...

        __neg__ = negate
        __invert__ = invert

        # For other types these return NotImplemented, so that the operator of the
        # other operand is used, e.g. StairsArray.__radd__ for Stairs + StairsArray.
        def __add__(self, other: Stairs | Number) -> Stairs: ...
        def __sub__(self, other: Stairs | Number) -> Stairs: ...
        def __mul__(self, other: Stairs | Number) -> Stairs: ...
        def __truediv__(self, other: Stairs | Number) -> Stairs: ...
        def __radd__(self, other: Stairs | Number) -> Stairs: ...
        def __rsub__(self, other: Stairs | Number) -> Stairs: ...
        def __rmul__(self, other: Stairs | Number) -> Stairs: ...
        def __rtruediv__(self, other: Stairs | Number) -> Stairs: ...
        def __lt__(self, other: Stairs | Number) -> Stairs: ...
        def __gt__(self, other: Stairs | Number) -> Stairs: ...
        def __le__(self, other: Stairs | Number) -> Stairs: ...
        def __ge__(self, other: Stairs | Number) -> Stairs: ...
        def __and__(self, other: Stairs | Number) -> Stairs: ...
        def __or__(self, other: Stairs | Number) -> Stairs: ...
        def __xor__(self, other: Stairs | Number) -> Stairs: ...
        def __rand__(self, other: Stairs | Number) -> Stairs: ...
        def __ror__(self, other: Stairs | Number) -> Stairs: ...
        def __rxor__(self, other: Stairs | Number) -> Stairs: ...

        # object.__eq__ and object.__ne__ return bool
        def __eq__(self, other: Stairs | Number) -> Stairs: ...  # type: ignore[override]
        def __ne__(self, other: Stairs | Number) -> Stairs: ...  # type: ignore[override]

        # type checkers treat a class which declares __eq__ as unhashable otherwise
        def __hash__(self) -> int: ...

        def integral(self) -> Any: ...
        def mean(self) -> float: ...
        def median(self) -> float: ...
        def mode(self) -> float: ...
        def std(self) -> float: ...
        def var(self) -> float: ...

        def value_sums(
            self, dropna: bool = True, group: bool = True
        ) -> pd.Series | None: ...

        def values_in_range(
            self, where: Interval = (-inf, inf), closed: IntervalClosed | None = None
        ) -> np.ndarray: ...

        @overload
        def agg(
            self,
            name: str | Callable,
            where: Interval = (-inf, inf),
            closed: IntervalClosed | None = None,
        ) -> Any: ...

        @overload
        def agg(
            self,
            name: Sequence[str | Callable],
            where: Interval = (-inf, inf),
            closed: IntervalClosed | None = None,
        ) -> pd.Series: ...

        def agg(
            self,
            name: str | Callable | Sequence[str | Callable],
            where: Interval = (-inf, inf),
            closed: IntervalClosed | None = None,
        ) -> Any: ...

        def cov(
            self,
            other: Stairs,
            where: Interval = (-inf, inf),
            lag: Offset | None = 0,
            clip: Literal["pre", "post"] = "pre",
        ) -> float: ...

        def corr(
            self,
            other: Stairs,
            where: Interval = (-inf, inf),
            lag: Offset | None = 0,
            clip: Literal["pre", "post"] = "pre",
        ) -> float: ...
        dist: Dist

        def layer(
            self,
            start: Bound | Points | str = None,
            end: Bound | Points | str = None,
            value: Number | Numbers | str | None = None,
            frame: pd.DataFrame | None = None,
        ) -> Stairs: ...

        @overload
        def sample(self, x: Point, include_index: Literal[False] = False) -> float: ...

        @overload
        def sample(
            self, x: Points, include_index: Literal[False] = False
        ) -> np.ndarray: ...
        @overload
        def sample(self, x: Point | Points, include_index: Literal[True]) -> pd.Series: ...
        @overload
        def sample(self, x: Point | Points, include_index: bool) -> Any: ...

        def sample(
            self, x: Point | Points, include_index: bool = False
        ) -> float | np.ndarray | pd.Series: ...

        @overload
        def limit(
            self, x: Point, side: Side = "right", include_index: Literal[False] = False
        ) -> float: ...

        @overload
        def limit(
            self, x: Points, side: Side = "right", include_index: Literal[False] = False
        ) -> np.ndarray: ...

        @overload
        def limit(
            self, x: Point | Points, side: Side = "right", *, include_index: Literal[True]
        ) -> pd.Series: ...

        @overload
        def limit(
            self, x: Point | Points, side: Side, include_index: Literal[True]
        ) -> pd.Series: ...

        @overload
        def limit(
            self, x: Point | Points, side: Side = "right", *, include_index: bool
        ) -> Any: ...

        @overload
        def limit(self, x: Point | Points, side: Side, include_index: bool) -> Any: ...

        def limit(
            self,
            x: Point | Points,
            side: Side = "right",
            include_index: bool = False,
        ) -> float | np.ndarray | pd.Series: ...

        def slice(
            self, cuts: Points, closed: IntervalClosed = "left"
        ) -> StairsSlicer: ...
        # fmt: on

    @Appender(docstrings.Stairs_docstring, join="\n", indents=2)
    def __init__(
        self,
        frame: pd.DataFrame | None = None,
        start: Bound | Points | str = None,
        end: Bound | Points | str = None,
        value: Number | Numbers | str | None = None,
        initial_value: Number = 0,
        closed: Side = "left",
    ):
        assert frame is None or isinstance(frame, pd.DataFrame)
        self._data: pd.DataFrame | None = None
        self._valid_deltas = False
        self._valid_values = False
        self._masked = False
        self._closed = closed
        self.initial_value: float = cast(float, _widen_scalar(initial_value))
        self._clear_cache()

        if any([x is not None for x in (start, end, value)]):
            self.layer(start, end, value, frame)

    def _clear_cache(self) -> None:
        self.dist._reset()
        self._integral_and_mean: tuple[Any, Any] | None = None

    @classmethod
    def _new(
        cls,
        initial_value: float,
        data: pd.DataFrame | None,
        closed: Side = "left",
    ) -> Self:
        new_instance = cls(closed=closed)
        new_instance.initial_value = initial_value
        new_instance._data = data
        new_instance._valid_deltas = False if data is None else "delta" in data.columns
        new_instance._valid_values = False if data is None else "value" in data.columns
        return new_instance

    @classmethod
    def from_values(
        cls,
        initial_value: float = 0,
        values: pd.Series | None = None,
        closed: Side = "left",
    ) -> Stairs:
        """
        Construct :class:`Stairs` from :class:`pandas.Series`.

        Parameters
        ----------
        initial_value : float, default 0
            The value of the step function at negative infinity.
        values : :class:`pandas.Series`
            The step function values' when approaching the change points from the right.
            Missing values indicate where the step function is undefined.
        closed : {"left", "right"}
            Indicates whether the half-open intervals comprising the step function should be interpreted
            as left-closed or right-closed.

        Returns
        -------
        :class:`Stairs`
        """

        if not isinstance(values, pd.Series) or values.empty:
            raise ValueError("values must be a not empty Series")

        _check_args_dtypes(values.index)

        if is_numeric_dtype(values.index) and np.isinf(values.index).any():
            raise ValueError("Invalid value for Series index")

        initial_value = _widen_scalar(initial_value)
        if not is_numeric_dtype(values) or not is_number(initial_value):
            raise ValueError("Invalid dtype for from_values()")

        if not values.index.is_monotonic_increasing:
            raise ValueError("Series index must be monotonic")

        # copied, because with pandas<3 the data is otherwise shared with the Series
        values = _widen_series(values).copy()
        values.index = _widen_index(values.index)
        series_values_inf_mask = np.isinf(values)
        if series_values_inf_mask.any():
            values = values.mask(series_values_inf_mask)
            warnings.warn("Infinity values detected and have been converted to NaN")

        new_instance = cls(initial_value=cast(float, initial_value), closed=closed)
        new_instance._data = values.to_frame("value")
        new_instance._valid_deltas = False
        new_instance._valid_values = True
        return new_instance

    def _has_na(self) -> bool:
        if self._data is None:
            return bool(np.isnan(self.initial_value))
        return bool(np.isnan(self._data.values).any() or np.isnan(self.initial_value))

    def _create_values(self) -> Stairs:
        assert self._valid_deltas and self._data is not None
        self._data["value"] = _make_vals_from_deltas(
            self.initial_value, self._data["delta"]
        )
        self._valid_values = True
        return self

    def _create_deltas(self) -> Stairs:
        assert self._valid_values and self._data is not None
        self._data["delta"] = _make_deltas_from_vals(
            self.initial_value, self._data["value"]
        )
        self._valid_deltas = True
        return self

    def _get_deltas(self) -> pd.Series:
        if self._data is None:
            return pd.Series(dtype="float64")
        if not self._valid_deltas:
            self._create_deltas()
        return self._data["delta"]

    def _get_values(self) -> pd.Series:
        if self._data is None:
            return pd.Series(dtype="float64")
        if not self._valid_values:
            self._create_values()
        return self._data["value"]

    @property
    def closed(self) -> Side:
        return self._closed

    @property
    @Appender(stats.docstrings.ecdf_example, join="\n", indents=2)
    def ecdf(self) -> ECDF:
        """
        Calculates an `empirical cumulative distribution function <https://en.wikipedia.org/wiki/Empirical_distribution_function>`_
        for the corresponding step function values.

        Returns
        -------
        :class:`ECDF`
            This is zero everywhere if there are no defined values between the first and last step points.

        See Also
        --------
        Stairs.hist
        Stairs.percentile
        Stairs.fractile
        """
        return self.dist.ecdf

    @property
    def fractile(self) -> Fractiles:
        """
        This property returns a :class:`staircase.Fractiles` object.

        Fractiles is a subclass of Stairs.  Although it inherits all methods of Stairs,
        it is expected that it will typically only be used as a callable class, to
        calculate the x fractile with the following parameters.

        Parameters
        ----------
        x : float or array-like of float
            Fractile or sequence of fractiles to compute.  Must be between 0 and 1.
        include_index : bool, default False
            Indicates if the values returned should be a :class:`numpy.ndarray`, or in a :class:`pandas.Series`
            indexed by the values in *x*

        Returns
        -------
        float, :class:`numpy.ndarray` of floats or :class:`pandas.Series`
            NaN if there are no defined values between the first and last step points.

        See Also
        --------
        Stairs.percentile, Stairs.quantiles

        Notes
        -----
        The value at a step point is the average of the limits from the left and the right.
        Methods which return a different step function, such as *clip* and *shift*, give an
        ordinary left-closed :class:`Stairs`, whose value there is the limit from the right.

        Examples
        --------

        .. plot::
            :context: close-figs

            >>> sf = sc.Stairs().layer([0,1,2,3,4], [6,7,8,9,10])
            >>> fig, axes = plt.subplots(ncols=2, figsize=(7,3), sharey=True)
            >>> sf.plot(axes[0])
            >>> axes[0].set_title("sf")
            >>> sf.fractile.plot(axes[1])
            >>> axes[1].set_title("fractile function")

        >>> sf.fractile
        <staircase.Fractiles, id=2151414503360>

        >>> sf.fractile(0.5)
        3

        >>> sf.fractile([0.25, 0.5, 0.75])
        array([2., 3., 4.])
        """
        return self.dist.fractile

    @property
    def percentile(self) -> Percentiles:
        """
        This property returns a :class:`staircase.Percentiles` object.

        Percentiles is a subclass of Stairs.  Although it inherits all methods of Stairs,
        it is expected that it will typically only be used as a callable class, to
        calculate the x-th percentile with the following parameters.

        Parameters
        ----------
        x : int or array-like of int
            Percentile or sequence of percentiles to compute.  Must be between 0 and 100.
        include_index : bool, default False
            Indicates if the values returned should be a :class:`numpy.ndarray`, or in a :class:`pandas.Series`
            indexed by the values in *x*

        Returns
        -------
        float, :class:`numpy.ndarray` of floats or :class:`pandas.Series`
            NaN if there are no defined values between the first and last step points.

        See Also
        --------
        Stairs.fractile, Stairs.quantiles

        Notes
        -----
        The value at a step point is the average of the limits from the left and the right.
        Methods which return a different step function, such as *clip* and *shift*, give an
        ordinary left-closed :class:`Stairs`, whose value there is the limit from the right.

        Examples
        --------

        .. plot::
            :context: close-figs

            >>> sf = sc.Stairs().layer([0,1,2,3,4], [6,7,8,9,10])
            >>> fig, axes = plt.subplots(ncols=2, figsize=(7,3), sharey=True)
            >>> sf.plot(axes[0])
            >>> axes[0].set_title("sf")
            >>> sf.percentile.plot(axes[1])
            >>> axes[1].set_title("percentile function")

        >>> sf.percentile
        <staircase.Percentiles, id=2151414790944>

        >>> sf.percentile(50)
        3

        >>> sf.percentile([25,50,75])
        array([2., 3., 4.])
        """
        return self.dist.percentile

    @Appender(stats.docstrings.hist_example, join="\n", indents=2)
    def hist(
        self,
        bins: HistBins = "unit",
        closed: Side = "left",
        stat: HistStat = "sum",
    ) -> pd.Series:
        """
        Calculates histogram data for the corresponding step function values

        Parameters
        ----------
        bins : "unit", sequence or :class:`pandas.IntervalIndex`
            If *bins* is "unit" then the histogram bins will have unit length and cover the range
            of step function values.  If *bins* is a sequence, it defines a monotonically
            increasing array of bin edges.  If *bins* are defined by :class:`pandas.IntervalIndex`
            they should be non-overlapping and monotonic increasing.
        closed : {"left", "right"}, default "left"
            Indicates whether the histogram bins are left-closed right-open
            or right-closed left-open. Only relevant when *bins* is not a :class:`pandas.IntervalIndex`
        stat : {"sum", "frequency", "density", "probability"}, default "sum"
            The aggregate statistic to compute in each bin.  Inspired by :meth:`seaborn.histplot` stat parameter.
                - ``sum`` the magnitude of observations
                - ``frequency`` values of the histogram are divided by the corresponding bin width
                - ``density`` normalises values of the histogram so that the area is 1, and needs finite bin edges
                - ``probability`` normalises values so that the histogram values sum to 1

        Returns
        -------
        :class:`pandas.Series`
            If there are no defined values between the first and last step points then
            the result is zero for each bin, and has no bins if *bins* is "unit".
            If none of the values are in the bins then the result is zero for each bin.
        """
        return self.dist.hist(bins=bins, closed=closed, stat=stat)

    def quantiles(self, q: int) -> np.ndarray:
        """
        Returns an array of q-quantiles.

        Quantiles are cut points which divide a distribution into continuous intervals with equal probabilities.
        The 2-quantile is more commonly known as the median.
        The 4-quantiles are more commonly known as quartiles.
        The 100-quantiles are more commonly known as percentiles.

        Parameters
        ----------
        q : int

        Returns
        -------
        :class:`numpy.ndarray` of floats
            These are NaN if there are no defined values between the first and last step points.

        See Also
        --------
        Stairs.percentile, Stairs.fractile

        Examples
        --------

        .. plot::
            :context: close-figs

            >>> sf = sc.Stairs().layer([0,1,2,3,4], [6,7,8,9,10])
            >>> fig, axes = plt.subplots(ncols=2, figsize=(7,3))
            >>> sf.plot(axes[0])
            >>> axes[0].set_title("sf")
            >>> sf.fractile.plot(axes[1])
            >>> axes[1].set_title("fractile function")

        >>> sf.quantiles(4)
        array([2., 3., 4.])
        """
        return self.dist.quantiles(q)

    @Appender(stats.docstrings.simple_max_example, join="\n", indents=2)
    def max(self) -> float:
        """
        The maximum of the step function.

        Returns
        -------
        float
            The maximum of the step function

        See Also
        --------
        Stairs.min, Stairs.values_in_range
        """
        return stats.max(self)

    @Appender(stats.docstrings.simple_min_example, join="\n", indents=2)
    def min(self) -> float:
        """
        The minimum of the step function.

        Returns
        -------
        float
            The minimum of the step function

        See Also
        --------
        Stairs.max, Stairs.values_in_range
        """
        return stats.min(self)

    plot = CachedAccessor("plot", PlotAccessor)

    @property
    def step_changes(self) -> pd.Series:
        """
        A pandas Series of key, value pairs of indicating where step changes occur in the step function, and the change in value

        Returns
        -------
        :class:`pandas.Series`

        See Also
        --------
        Stairs.step_points
        Stairs.step_values
        Stairs.number_of_steps

        Examples
        --------

        .. plot::
            :context: close-figs

            >>> s1.plot()
            >>> s1.step_changes
            1    1
            2   -1
            3    1
            4   -2
            5    1
            dtype: int64
        """
        return self._get_deltas().copy()

    @property
    def step_values(self) -> pd.Series:
        """
        A pandas Series of key, value pairs of indicating where step changes occur in the step function, and
        the limit of the step function when it approaches these points from the right.

        Returns
        -------
        :class:`pandas.Series`

        See Also
        --------
        Stairs.step_points
        Stairs.step_changes
        Stairs.number_of_steps

        Examples
        --------

        .. plot::
            :context: close-figs

            >>> s1.plot()
            >>> s1.step_values
            1    1
            2    0
            3    1
            4   -1
            5    0
            dtype: int64
        """
        return self._get_values().copy()

    @property
    def step_points(self) -> np.ndarray:
        """
        A numpy arrauy of domain values indicating where step changes occur in the step function.

        Returns
        -------
        :class:`numpy.ndarray`

        See Also
        --------
        Stairs.step_values
        Stairs.step_changes
        Stairs.number_of_steps

        Examples
        --------

        .. plot::
            :context: close-figs

            >>> s1.plot()
            >>> s1.step_values
            array([1, 2, 3, 4, 5], dtype=int64)
        """
        if self._data is None:
            return np.array([])
        return _values(self._data.index)

    @property
    @Appender(docstrings.examples.number_of_steps_example, join="\n", indents=2)
    def number_of_steps(self) -> int:
        """
        Calculates the number of step changes

        Returns
        -------
        int

        See Also
        --------
        Stairs.step_changes
        Stairs.step_values
        Stairs.step_points
        """
        return len(self.step_points)

    def _remove_redundant_step_points(self) -> Stairs:

        # preferred over values method
        def remove_via_deltas() -> None:
            assert self._data is not None
            remove_index = (
                self._data["delta"].isna() & self._data["delta"].isna().shift()
            ) | (self._data["delta"] == 0)
            self._data = self._data.loc[~remove_index]

        # do we just make deltas and then run above method?
        def remove_via_values() -> None:
            assert self._data is not None
            remove_index = (
                self._data["value"].isna() & self._data["value"].isna().shift()
            ) | (self._data["value"] == self._data["value"].shift())
            if (self._data["value"].iloc[0] == self.initial_value) or (
                pd.isnull(self._data.loc[:, "value"].iloc[0])
                and pd.isnull(self.initial_value)
            ):
                remove_index.iloc[0] = True
            self._data = self._data.loc[~remove_index]

        if self._data is not None:
            if self._valid_deltas:
                remove_via_deltas()
            elif self._valid_values:
                remove_via_values()
            else:
                raise RuntimeError(
                    "Invalid Stairs state: neither deltas nor values are valid."
                )
            if len(self._data) == 0:
                self._data = None

        return self

    def copy(self) -> Self:
        """
        Returns a deep copy of this Stairs instance

        Returns
        -------
        :class:`Stairs`
        """
        new_instance = type(self)._new(
            initial_value=self.initial_value,
            data=self._data.copy() if self._data is not None else None,
            closed=self.closed,
        )
        return new_instance

    def __bool__(self) -> bool:
        """
        Return True if and only if step function has a value of 1 everywhere.

        Returns
        -------
        boolean
        """
        if self.initial_value == 1 and self.number_of_steps == 0:
            return True
        return False

    @Appender(docstrings.examples.describe_example, join="\n", indents=2)
    def describe(
        self,
        where: Interval = (-inf, inf),
        percentiles: Iterable[float] = (25, 50, 75),
    ) -> pd.Series:
        """
        Generate descriptive statistics for the step function values over a specified domain.

        Parameters
        ----------
        where : tuple or list of length two, optional
            Indicates the domain interval over which to evaluate the step function.
            Default is (-sc.inf, sc.inf) or equivalently (None, None).
            Strings are converted to :class:`pandas.Timestamp`.
        percentiles: array-like of float, default [25, 50, 70]
            The percentiles to include in output.  Numbers should be in the range 0 to 100.

        Returns
        -------
        :class:`pandas.Series`

        See Also
        --------
        Stairs.mean, Stairs.std, Stairs.min, Stairs.percentile, Stairs.max
        """
        where = _parse_interval(where)
        stairs = self if where == (-inf, inf) else self.clip(*where)

        return pd.Series(
            {
                **{
                    "unique": max(
                        stairs.percentile.clip(0, 100).number_of_steps - 1, 0
                    ),
                    "mean": stairs.mean(),
                    "std": stairs.std(),
                    "min": stairs.min(),
                },
                **{f"{perc}%": stairs.percentile(perc) for perc in percentiles},
                **{"max": stairs.max()},
            }
        )

    @Appender(docstrings.examples.shift_example, join="\n", indents=2)
    def shift(self, delta: Offset) -> Stairs:
        """
        Returns a stairs instance corresponding to a horizontal translation by delta

        If delta is positive the corresponding step function is moved right.
        If delta is negative the corresponding step function is moved left.

        Parameters
        ----------
        delta : int, float or pandas.Timedelta
            the amount by which to translate.  A pandas.Timedelta is only valid when using dates.
            If using dates and delta is an int or float, then it is interpreted as a number of hours.

        Returns
        -------
        :class:`Stairs`

        See Also
        --------
        Stairs.diff
        """
        if self._data is None:
            return Stairs(initial_value=self.initial_value, closed=self.closed)
        return Stairs._new(
            initial_value=self.initial_value,
            # pandas-stubs has no overload which accepts a union for delta
            data=self._data.set_index(self._data.index + delta),  # type: ignore[type-var,operator]
            closed=self.closed,
        )

    @Appender(docstrings.examples.diff_example, join="\n", indents=2)
    def diff(self, delta: Offset) -> Stairs:
        """
        Returns a stairs instance corresponding to the difference between the step function corresponding to *self*
        and the same step-function translated by delta.

        Parameters
        ----------
        delta : int, float or pandas.Timedelta
            the amount by which to translate.  A pandas.Timestamp is only valid when using dates.
            If using dates and delta is an int or float, then it is interpreted as a number of hours.

        Returns
        -------
        :class:`Stairs`

        See Also
        --------
        Stairs.shift
        """
        return self - self.shift(delta)

    def _accumulate(self, func: Literal["cummax", "cummin"]) -> Stairs:
        if self._data is None:
            return Stairs(initial_value=self.initial_value, closed=self.closed)
        values = self._get_values()
        # the initial value counts too, because it applies from negative infinity
        with_initial = pd.Series(np.append([self.initial_value], values.to_numpy()))
        accumulated = getattr(with_initial, func)().to_numpy()
        return Stairs._new(
            initial_value=self.initial_value,
            data=pd.DataFrame({"value": accumulated[1:]}, index=values.index),
            closed=self.closed,
        )._remove_redundant_step_points()

    @Appender(docstrings.examples.cummax_example, join="\n", indents=2)
    def cummax(self) -> Stairs:
        """
        Returns the cumulative maximum of the step function.

        The value of the result at a point is the largest value that the step function has
        at, or anywhere before, that point.  This includes the initial value, so the
        result is never smaller than it.

        Where the step function is undefined the result is too.  These parts are otherwise
        ignored, as in :meth:`pandas.Series.cummax`.

        .. versionadded:: 2.9.0

        Returns
        -------
        :class:`Stairs`

        See Also
        --------
        Stairs.cummin
        Stairs.max
        """
        return self._accumulate("cummax")

    @Appender(docstrings.examples.cummin_example, join="\n", indents=2)
    def cummin(self) -> Stairs:
        """
        Returns the cumulative minimum of the step function.

        The value of the result at a point is the smallest value that the step function has
        at, or anywhere before, that point.  This includes the initial value, so the
        result is never larger than it.

        Where the step function is undefined the result is too.  These parts are otherwise
        ignored, as in :meth:`pandas.Series.cummin`.

        .. versionadded:: 2.9.0

        Returns
        -------
        :class:`Stairs`

        See Also
        --------
        Stairs.cummax
        Stairs.min
        """
        return self._accumulate("cummin")

    @Appender(docstrings.examples.rolling_mean_example, join="\n", indents=2)
    def rolling_mean(
        self,
        window: Sequence[Offset] = (0, 0),
        where: Interval = (-inf, inf),
    ) -> pd.Series:
        """
        Returns coordinates defining rolling mean

        The rolling mean of a step function is a continous piece-wise linear function, hence it can
        be described by a sequence of x,y coordinates which mark where function changes gradient.  These
        x,y coordinates are returned as a :class:`pandas.Series` which could then be used with
        :meth:`matplotlib.axes.Axes.plot`, or equivalent, to visualise.

        A rolling mean requires a window around a point x (referred to as the focal point) to be defined.
        In this implementation the window is defined by two values paired into an array-like parameter called *window*.
        These two numbers are the distance from the focal point to the left boundary of the window, and the right boundary
        of the window respectively.  This allows for trailing windows, leading windows and everything between
        (including a centred window).

        Parameters
        ----------
        window : array-like of int, float or pandas.Timedelta
            should be length of 2. Defines distances from focal point to window boundaries.
        where : tuple or list of length two, optional
            Indicates the domain interval over which to evaluate the step function.
            Default is (-sc.inf, sc.inf) or equivalently (None, None).
            Strings are converted to :class:`pandas.Timestamp`.

        Returns
        -------
        :class:`pandas.Series`

        See Also
        --------
        Stairs.mean
        """
        where = _parse_interval(where)
        if len(window) != 2:
            raise ValueError(
                "'window' must be a list-like object of length 2, "
                f"got length {len(window)}."
            )
        left_delta: Any
        right_delta: Any
        # small integers could overflow when subtracted
        left_delta, right_delta = map(_widen_scalar, window)
        lower, upper = map(_widen_scalar, where)
        clipped = self.clip(lower, upper)
        if clipped._data is None:
            return pd.Series([clipped.initial_value] * 2, index=where)
        step_points = clipped._data.index
        sample_points = _union_points(
            step_points - left_delta,
            step_points - right_delta,
        )
        ii = pd.IntervalIndex.from_arrays(
            sample_points + left_delta, sample_points + right_delta
        )
        s = pd.Series(
            clipped.slice(ii).mean().values,
            index=sample_points,
        )
        if lower != -inf:
            s = s.loc[s.index >= lower - left_delta]
        if upper != inf:
            s = s.loc[s.index <= upper - right_delta]
        return s

    def to_frame(self) -> pd.DataFrame:
        """
        Returns a pandas.DataFrame with columns 'start', 'end' and 'value'

        The rows of the dataframe can be interpreted as the interval definitions
        which make up the step function.

        Returns
        -------
        :class:`pandas.DataFrame`

        Examples
        --------

        .. plot::
            :context: close-figs

            >>> s1.plot()

        >>> s1.to_frame()
        0  -inf    1      0
        1     1    2      1
        2     2    3      0
        3     3    4      1
        4     4    5     -1
        5     5  inf      0
        """
        if self._data is None:
            starts = [-inf]
            ends = [inf]
            values: list | np.ndarray = [self.initial_value]
        else:
            if not self._valid_values:
                self._create_values()
            step_points = self._data.index
            starts = [-inf] + step_points.to_list()
            ends = step_points.to_list() + [inf]
            values = np.append(self.initial_value, self._data["value"].to_numpy())
        return pd.DataFrame({"start": starts, "end": ends, "value": values})

    def pipe(self, func: Callable, *args: Any, **kwargs: Any) -> Any:
        """
        Applies func and returns the result.

        Primarily intended to facilitate method chaining.

        Parameters
        ----------
        func : callable
            Function to apply to *self*.
        args : , optional
            Positional arguments passed into *func*.
        kwargs : mapping, optional
            A dictionary of keyword arguments passed into *func*.

        Returns
        -------
        object
            return type of *func*
        """
        return func(self, *args, **kwargs)

    def __str__(self) -> str:
        """
        Return str(self)
        """
        return f"<staircase.{self.class_name}, id={id(self)}>"

    def __repr__(self) -> str:
        """
        Return string representation of Stairs
        """
        return str(self)

    # the same overloads as the sample method
    @overload
    def __call__(self, x: Point, include_index: Literal[False] = False) -> float:
        ...

    @overload
    def __call__(self, x: Points, include_index: Literal[False] = False) -> np.ndarray:
        ...

    @overload
    def __call__(self, x: Point | Points, include_index: Literal[True]) -> pd.Series:
        ...

    @overload
    def __call__(self, x: Point | Points, include_index: bool) -> Any:
        ...

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        return self.sample(*args, **kwargs)


def _add_operations() -> None:
    from staircase.core import layering, ops, sampling, slicing

    ops.add_operations(Stairs)
    stats.add_methods(Stairs)
    sampling.add_methods(Stairs)
    layering.add_methods(Stairs)
    slicing.add_methods(Stairs)
