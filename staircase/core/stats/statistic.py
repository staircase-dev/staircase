from __future__ import annotations

import warnings
from typing import TYPE_CHECKING, Any, Callable, Literal, Sequence, cast

import numpy as np
import pandas as pd
from pandas.api.types import is_list_like

import staircase as sc
from staircase.constants import inf
from staircase.core.ops.masking import _get_slice_index
from staircase.core.stats import docstrings
from staircase.docstrings import examples
from staircase.util import _get_lims, _parse_interval, _values, _widen_scalar
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from staircase._typing import Interval, IntervalClosed, Offset
    from staircase.core.stairs import Stairs


def _cache_integral_and_mean(self):
    if self._data is None or len(self._data) < 2:
        self._integral_and_mean = np.nan, np.nan
    else:
        value_sums = self.value_sums(group=False)
        value_sums = value_sums[value_sums.index.notnull()]
        if value_sums.empty:
            # multiplied by a float so that the integral is 0.0 or Timedelta(0)
            self._integral_and_mean = value_sums.sum() * 1.0, np.nan
            return
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                # integral calculated this way to force an overflow error if required
                # pandas.TimedeltaIndex * int is not raising an overflow error when it ideally should
                integral = np.array(
                    [x * y for x, y in zip(value_sums.index, value_sums)]
                ).sum()
                mean = integral / value_sums.sum()
                self._integral_and_mean = (integral, mean)
        except (OverflowError, ValueError) as exc:
            integral = None
            mean = ((value_sums / value_sums.sum()) * value_sums.index).sum()
            self._integral_and_mean = (integral, mean)
            raise exc


@Appender(docstrings.integral_docstring, join="\n", indents=1)
def integral(self: Stairs) -> Any:
    # the cached integral is None if the calculation overflowed when it was cached,
    # in which case it is calculated again to raise the error
    if self._integral_and_mean is None or self._integral_and_mean[0] is None:
        try:
            _cache_integral_and_mean(self)
        except (OverflowError, ValueError):
            raise OverflowError(
                "Integral calculation results in overflow error.  Consider scaling down step function values to accommodate."
            )
    assert self._integral_and_mean is not None
    return self._integral_and_mean[0]


@Appender(docstrings.mean_docstring, join="\n", indents=1)
def mean(self: Stairs) -> float:
    if self._integral_and_mean is None:
        try:
            _cache_integral_and_mean(self)
        except (OverflowError, ValueError):
            # pandas>=3.1 raises OutOfBoundsTimedelta (a ValueError) on overflow
            pass
    assert self._integral_and_mean is not None
    return self._integral_and_mean[1]


@Appender(docstrings.median_docstring, join="\n", indents=1)
def median(self: Stairs) -> float:
    return self.dist.percentile(50)


@Appender(docstrings.value_sums_docstring, join="\n", indents=1)
def value_sums(
    self: Stairs, dropna: bool = True, group: bool = True
) -> pd.Series | None:

    if self._data is None:
        return None

    value_sums = pd.Series(
        np.diff(_values(self._data.index)), index=self._get_values().iloc[:-1]
    )
    # .values used to avoid a strange numpy Future Warning
    if group:
        result = value_sums.groupby(value_sums.index.values).sum()
    else:
        return value_sums
    if not dropna:
        isna = value_sums.index.isna()
        if isna.any():
            na_val = value_sums.where(
                isna  # type: ignore[call-overload]
            ).first_valid_index()
            result[na_val] = value_sums[isna].sum()
    return result


@Appender(docstrings.mode_docstring, join="\n", indents=1)
def mode(self: Stairs) -> float:
    sums = value_sums(self)
    if sums is None or sums.empty:
        return np.nan
    return cast(Any, sums).idxmax()


@Appender(docstrings.var_docstring, join="\n", indents=1)
def var(self: Stairs) -> float:
    if self.dist.ecdf.number_of_steps == 0:
        return np.nan
    percentile_minus_mean = self.dist.percentile - mean(self)
    values = percentile_minus_mean._get_values()
    squared_values = values * values
    return (
        sc.Stairs._new(
            initial_value=0,
            data=pd.DataFrame({"value": squared_values}),
        ).agg("integral", (0, 100))
        / 100
    )


@Appender(docstrings.std_docstring, join="\n", indents=1)
def std(self: Stairs) -> float:
    return np.sqrt(var(self))


@Appender(docstrings.values_in_range_docstring, join="\n", indents=1)
def values_in_range(
    self: Stairs,
    where: Interval = (-inf, inf),
    closed: IntervalClosed | None = None,
) -> np.ndarray:
    if len(where) != 2:
        raise ValueError(
            f"'where' must be a list or tuple of length 2, got length {len(where)}."
        )
    where = _parse_interval(where)
    if closed is None:
        closed = self._closed
    lower, upper = where
    lower_how, upper_how = _get_lims(self, closed)
    left_index, right_index = _get_slice_index(self, lower, upper, lower_how, upper_how)
    if right_index == -1:
        return np.array([self.initial_value])
    values: pd.Series | np.ndarray = self._get_values().iloc[
        max(0, left_index) : right_index
    ]
    if left_index < 0 and not np.isnan(self.initial_value):
        values = np.append([self.initial_value], values)
    unique = np.unique(values)
    return unique[~np.isnan(unique)]


def _min(
    self,
    where=(-inf, inf),
    closed=None,
):
    where = _parse_interval(where)
    if closed is None:
        closed = self._closed
    return min(self.values_in_range(where, closed))


def _max(
    self,
    where=(-inf, inf),
    closed=None,
):
    where = _parse_interval(where)
    if closed is None:
        closed = self._closed
    return max(self.values_in_range(where, closed))


@Appender(docstrings.agg_docstring, join="\n", indents=1)
def agg(
    self: Stairs,
    name: str | Callable | Sequence[str | Callable],
    where: Interval = (-inf, inf),
    closed: IntervalClosed | None = None,
) -> Any:

    where = _parse_interval(where)
    stairs = self if where == (-inf, inf) else self.clip(*where)

    def apply(func):
        if isinstance(func, str):
            name = func
            func = _get_stairs_method(name)
        else:
            name = func.__name__
        if name in ("min", "max"):
            return name, func(self, where=where, closed=closed)
        else:
            return name, func(stairs)

    if is_list_like(name):
        return pd.Series(
            {func: calc for func, calc in map(apply, cast(Sequence, name))}
        )
    return apply(name)[1]


@Appender(examples.cov_example, join="\n", indents=1)
def cov(
    self: Stairs,
    other: Stairs,
    where: Interval = (-inf, inf),
    lag: Offset | None = 0,
    clip: Literal["pre", "post"] = "pre",
) -> float:
    """
    Calculates either covariance, autocovariance or cross-covariance.

    The calculation is between two step functions described by *self* and *other*.
    If lag is None or 0 then covariance is calculated, otherwise cross-covariance is calculated.
    Autocovariance is a special case of cross-covariance when *other* is equal to *self*.

    Parameters
    ----------
    other: :class:`Stairs`
        the stairs instance with which to compute the covariance
    where : tuple or list of length two, optional
    Indicates the domain interval over which to perform the calculation.
        Default is (-sc.inf, sc.inf) or equivalently (None, None).
        Strings are converted to :class:`pandas.Timestamp`.
    lag : int, float, pandas.Timedelta
        A pandas.Timedelta is only valid when domain is date-like.
    clip : {'pre', 'post'}, default 'pre'
        Only relevant when lag is non-zero.  Determines if the domain is applied before or
        after *other* is translated.  If 'pre' then the domain over which the calculation
        is performed is the overlap of the original domain and the translated domain.

    Returns
    -------
    float
        The covariance (or cross-covariance) between *self* and *other*

    See Also
    --------
    Stairs.corr, staircase.cov, staircase.corr
    """
    if lag is None:
        lag = 0
    # small integers could overflow when negated or subtracted
    lag = _widen_scalar(lag)
    limits: list[Any] = [_widen_scalar(x) for x in _parse_interval(where)]
    if lag != 0:
        if clip not in ("pre", "post"):
            raise ValueError(f"'clip' must be 'pre' or 'post', got {clip!r}.")
        if clip == "pre" and limits[1] not in (-inf, inf):
            limits[1] = limits[1] - lag
        other = other.shift(-lag)
    mask = self.isna() | other.isna()
    self = self.mask(mask)
    other = other.mask(mask)
    return (self * other).clip(*limits).mean() - self.clip(*limits).mean() * other.clip(
        *limits
    ).mean()


@Appender(examples.corr_example, join="\n", indents=1)
def corr(
    self: Stairs,
    other: Stairs,
    where: Interval = (-inf, inf),
    lag: Offset | None = 0,
    clip: Literal["pre", "post"] = "pre",
) -> float:
    """
    Calculates either correlation, autocorrelation or cross-correlation.

    All calculations are based off the `Pearson correlation coefficient <https://en.wikipedia.org/wiki/Pearson_correlation_coefficient>`_.

    The calculation is between two step functions described by *self* and *other*.
    If lag is None or 0 then correlation is calculated, otherwise cross-correlation is calculated.
    Autocorrelation is a special case of cross-correlation when *other* is equal to *self*.

    Parameters
    ----------
    other: :class:`Stairs`
        the stairs instance with which to compute the correlation
    where : tuple or list of length two, optional
        Indicates the domain interval over which to perform the calculation.
        Default is (-sc.inf, sc.inf) or equivalently (None, None).
        Strings are converted to :class:`pandas.Timestamp`.
    lag : int, float, pandas.Timedelta
        A pandas.Timedelta is only valid when domain is date-like.
    clip : {'pre', 'post'}, default 'pre'
        Only relevant when lag is non-zero.  Determines if the domain is applied before or
        after *other* is translated.  If 'pre' then the domain over which the calculation
        is performed is the overlap of the original domain and the translated domain.

    Returns
    -------
    float
        The correlation (or cross-correlation) between *self* and *other*

    See Also
    --------
    Stairs.cov, staircase.corr, staircase.cov
    """
    if lag is None:
        lag = 0
    # small integers could overflow when negated or subtracted
    lag = _widen_scalar(lag)
    limits: list[Any] = [_widen_scalar(x) for x in _parse_interval(where)]
    if lag != 0:
        if clip not in ("pre", "post"):
            raise ValueError(f"'clip' must be 'pre' or 'post', got {clip!r}.")
        if clip == "pre" and limits[1] not in (-inf, inf):
            limits[1] = limits[1] - lag
        other = other.shift(-lag)
    mask = self.isna() | other.isna()
    self = self.mask(mask)
    other = other.mask(mask)
    denominator = self.clip(*limits).std() * other.clip(*limits).std()
    if denominator == 0:
        return np.nan
    return self.cov(other, limits) / denominator


def _get_stairs_method(name):
    return {
        "integral": integral,
        "mean": mean,
        "median": median,
        "mode": mode,
        "max": _max,
        "min": _min,
        "_max": _max,
        "_min": _min,
        "std": std,
        "var": var,
    }[name]
