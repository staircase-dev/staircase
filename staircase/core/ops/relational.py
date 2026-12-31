from __future__ import annotations

import operator
from typing import TYPE_CHECKING, Callable

import numpy as np
import pandas as pd

import staircase as sc
from staircase.core.ops import docstrings
from staircase.core.ops.common import (
    _combine_stairs_via_values,
    requires_closed_match,
    requires_valid_operands,
)
from staircase.util import (
    _match_points,
    _sanitize_binary_operands,
    _search_points,
    _values,
)
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from staircase._typing import Number
    from staircase.core.stairs import Stairs


def _make_relational_func(
    docstring: str,
    numpy_relational: Callable,
    series_relational: Callable,
    float_relational: Callable,
) -> Callable[[Stairs, Stairs | Number], Stairs]:
    @Appender(docstring, join="\n", indents=1)
    @requires_valid_operands
    @requires_closed_match
    def func(self: Stairs, other: Stairs | Number) -> Stairs:
        self, other = _sanitize_binary_operands(
            self, other
        )  # converts other to Stairs if not already
        if np.isnan(self.initial_value) or np.isnan(other.initial_value):
            initial_value = np.nan
        else:
            initial_value = (
                float_relational(self.initial_value, other.initial_value) * 1
            )

        if (
            (self._data is None and other._data is None)
            or (np.isnan(other.initial_value) and other._data is None)
            or (np.isnan(self.initial_value) and self._data is None)
        ):
            return sc.Stairs._new(
                initial_value=initial_value,
                data=None,
                closed=other.closed if np.isnan(self.initial_value) else self.closed,
            )
        elif self._data is None or other._data is None:
            if other._data is None:  # self._data exists
                assert self._data is not None
                values = self._get_values()
                new_values = numpy_relational(values, other.initial_value) * 1
                # new_values[values.isna()] = np.nan  # *1 converts bool to nan where applicable
                new_index = self._data.index
                closed = self.closed
            else:  # other._data exists
                values = other._get_values()
                new_values = numpy_relational(self.initial_value, values)
                # new_values[values.isna()] = np.nan  # *1 converts bool to nan where applicable
                new_index = other._data.index
                closed = other.closed

            new_instance = sc.Stairs._new(
                initial_value=initial_value,
                data=pd.DataFrame(
                    {"value": new_values},
                    index=new_index,
                ),
                closed=closed,
            )
            new_instance._remove_redundant_step_points()
            return new_instance
        else:
            return _combine_stairs_via_values(
                self, other, series_relational, float_relational
            )

    return func


def _is_series_equal(s1: pd.Series, s2: pd.Series) -> bool:
    try:
        index1, index2 = _match_points(s1.index, s2.index)
    except (pd.errors.OutOfBoundsDatetime, pd.errors.OutOfBoundsTimedelta):
        # one has a point which can't be represented in the resolution of the other
        return False
    # The indexes are replaced in new Series, because with pandas 2 the originals are
    # cached by the step functions' dataframes.
    s1, s2 = s1.set_axis(index1), s2.set_axis(index2)
    if not pd.api.types.is_float_dtype(s1):
        s1 = s1.astype("float64")
    if not pd.api.types.is_float_dtype(s2):
        s2 = s2.astype("float64")
    if pd.api.types.is_numeric_dtype(s1.index) and not pd.api.types.is_float_dtype(
        s1.index
    ):
        s1.index = s1.index.astype("float64")
    if pd.api.types.is_numeric_dtype(s2.index) and not pd.api.types.is_float_dtype(
        s2.index
    ):
        s2.index = s2.index.astype("float64")
    return pd.Series.equals(s1, s2)


def _index_domain(index: pd.Index) -> tuple[str | None, ...]:
    # Describes the domain of a step function's step points, for checking that
    # two step functions are comparable.  Mirrors pandas.Index.equals, which
    # is used by the exact comparison, in treating integer and float domains
    # as equivalent, and datetime domains with different units as equivalent,
    # but not timezone-naive and timezone-aware domains (or differing timezones).
    dtype = index.dtype
    if isinstance(dtype, pd.DatetimeTZDtype):
        return ("datetime", str(dtype.tz))
    if pd.api.types.is_datetime64_dtype(dtype):
        return ("datetime", None)
    if pd.api.types.is_timedelta64_dtype(dtype):
        return ("timedelta",)
    return ("numeric",) if pd.api.types.is_numeric_dtype(dtype) else (str(dtype),)


def _is_close(
    a: float | np.ndarray, b: float | np.ndarray, rtol: float, atol: float
) -> bool:
    return bool(np.all(np.isclose(a, b, rtol=rtol, atol=atol, equal_nan=True)))


def _values_at(stairs: Stairs, index: pd.Index) -> np.ndarray:
    # The value of the step function on each interval which starts at a point in
    # *index*, i.e. the limit as each point is approached from the right.
    if stairs._data is None:
        return np.full(len(index), stairs.initial_value, dtype="float64")
    # the initial value is last, so that index -1 gives it for points before every step
    values = np.append(
        stairs._get_values().to_numpy(dtype="float64"), stairs.initial_value
    )
    return values[_search_points(stairs._data.index, _values(index), "right") - 1]


def _is_close_stairs(self: Stairs, other: Stairs, rtol: float, atol: float) -> bool:
    # Step functions are compared via their values on every interval between
    # consecutive points in the union of their step points, together with the
    # initial value.  This covers the whole domain, regardless of *closed*, and
    # is robust to one step function having a step point which the other does
    # not, for example if the change in value there is within tolerance.
    # The union itself isn't created, because the step points of one may be out of
    # bounds for the resolution of the other.
    if not _is_close(self.initial_value, other.initial_value, rtol, atol):
        return False
    indexes = [s._data.index for s in (self, other) if s._data is not None]
    if len({_index_domain(index) for index in indexes}) > 1:
        return False
    return all(
        _is_close(_values_at(self, index), _values_at(other, index), rtol, atol)
        for index in indexes
    )


def identical(
    self: Stairs, other: Stairs | Number, *, rtol: float = 0, atol: float = 0
) -> bool:
    """
    A boolean comparison for Stairs instances.

    Returns True if and only if *self* and *other* represent identical step functions.

    By default the comparison is exact.  If *rtol* or *atol* is positive, then the
    values of the step functions are compared with a tolerance, using the same
    criterion as :func:`numpy.isclose`: values *a* (of *self*) and *b* (of *other*)
    are considered equal if ``abs(a - b) <= atol + rtol * abs(b)``.  The tolerance
    applies to the values of the step functions only, not to the locations of step
    changes.  NaN values are considered equal to each other, but not to non-NaN values.

    Parameters
    ----------
    other :  int, float, or :class:`Stairs`
    rtol : float, default 0
        The relative tolerance for comparing values of the step functions.
        Must be non-negative.

        .. versionadded:: 2.9.0
    atol : float, default 0
        The absolute tolerance for comparing values of the step functions.
        Must be non-negative.

        .. versionadded:: 2.9.0

    Returns
    -------
    boolean

    Raises
    ------
    ValueError
        If *rtol* or *atol* is negative.

    Examples
    --------

    >>> s1.identical(s1)
    True

    >>> s1.identical(s1.copy())
    True

    >>> s1.identical(s1.copy().layer(1,2))
    False

    >>> sc.Stairs(initial_value = 3).identical(3)
    True

    >>> sc.Stairs(initial_value = np.nan).identical(np.nan)
    True

    >>> sc.Stairs().layer(0, 1, 0.1 + 0.2).identical(sc.Stairs().layer(0, 1, 0.3))
    False

    >>> sc.Stairs().layer(0, 1, 0.1 + 0.2).identical(sc.Stairs().layer(0, 1, 0.3), atol=1e-12)
    True
    """
    if not (rtol >= 0 and atol >= 0):
        raise ValueError("rtol and atol must be non-negative.")
    self, other = _sanitize_binary_operands(self, other)
    if rtol != 0 or atol != 0:
        return _is_close_stairs(self, other, rtol, atol)
    if (self.initial_value != other.initial_value) and not (
        np.isnan(self.initial_value) and np.isnan(other.initial_value)
    ):
        return False
    elif self._data is None and other._data is None:
        return True
    elif self._data is None or other._data is None:
        return False
    elif self._valid_values and other._valid_values:
        return _is_series_equal(self._data["value"], other._data["value"])
    else:
        return _is_series_equal(self._get_deltas(), other._get_deltas())


lt = _make_relational_func(
    docstrings.lt_docstring,
    np.less,
    pd.Series.lt,
    operator.lt,
)


gt = _make_relational_func(
    docstrings.gt_docstring,
    np.greater,
    pd.Series.gt,
    operator.gt,
)


le = _make_relational_func(
    docstrings.le_docstring,
    np.less_equal,
    pd.Series.le,
    operator.le,
)


ge = _make_relational_func(
    docstrings.ge_docstring,
    np.greater_equal,
    pd.Series.ge,
    operator.ge,
)


eq = _make_relational_func(
    docstrings.eq_docstring,
    np.equal,
    pd.Series.eq,
    operator.eq,
)


ne = _make_relational_func(
    docstrings.ne_docstring,
    np.not_equal,
    pd.Series.ne,
    operator.ne,
)
