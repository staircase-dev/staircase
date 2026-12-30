from __future__ import annotations

import datetime
import warnings
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
from pandas.api.types import (
    is_datetime64_any_dtype,
    is_float_dtype,
    is_list_like,
    is_number,
    is_numeric_dtype,
    is_timedelta64_dtype,
)

from staircase.constants import Inf, NegInf, inf
from staircase.core.ops.common import _combine_step_series
from staircase.docstrings import examples
from staircase.util import _make_insertable, _parse_infinity
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from staircase._typing import Bound, Number, Numbers, Points
    from staircase.core.stairs import Stairs


def _check_args_dtypes(*vectors):
    approved_dtypes_checks = [
        is_datetime64_any_dtype,
        is_timedelta64_dtype,
        is_numeric_dtype,
    ]

    def _check_approved_dtype(vec: pd.Series):
        approved = any(map(lambda func: func(vec), approved_dtypes_checks))
        if not approved:
            warnings.warn(
                f"An argument supplied has dtype {vec.dtype}.  Only numerical, datetime-like, or timedelta dtypes have been tested.  Using other dtypes is considered experimental."
            )

    for vec in vectors:
        _check_approved_dtype(vec)


def _check_args_types(start, end):
    base_approved_types = [
        pd.Timedelta,
        pd.Timestamp,
        datetime.datetime,
        datetime.timedelta,
        np.datetime64,
        np.timedelta64,
    ]

    def _check_approved_type(arg, approved_types):
        approved = (
            arg is None
            or pd.api.types.is_number(arg)
            or isinstance(arg, approved_types)
        )
        if not approved:
            warnings.warn(
                f"An argument supplied for 'start' or 'end' has type '{type(arg)}'.  Only numerical, datetime-like, or timedelta types have been tested.  Using other types is considered experimental."
            )

    _check_approved_type(start, tuple(base_approved_types + [Inf]))
    _check_approved_type(end, tuple(base_approved_types + [NegInf]))


_NUMERIC = "numeric"
_DATETIME = "datetime"
_TIMEDELTA = "timedelta"

_INFERRED_DOMAINS = {
    "integer": _NUMERIC,
    "floating": _NUMERIC,
    "mixed-integer-float": _NUMERIC,
    "decimal": _NUMERIC,
    "boolean": _NUMERIC,
    "datetime": _DATETIME,
    "datetime64": _DATETIME,
    "timedelta": _TIMEDELTA,
    "timedelta64": _TIMEDELTA,
}


def _string_error(param: str, example: Any) -> TypeError:
    return TypeError(
        f"Strings are not accepted as values for '{param}' (got {example!r}).  "
        "Convert them first, for example with pd.Timestamp(...) for a single "
        "value or pd.to_datetime(...) for a vector.  Strings are only accepted "
        "for 'start', 'end' and 'value' as column names, when a dataframe is "
        "given with the 'frame' parameter."
    )


def _check_scalar_not_string(arg: Any, param: str):
    if isinstance(arg, str):
        raise _string_error(param, arg)


def _check_vector_not_string(vec: pd.Series, param: str):
    if pd.api.types.infer_dtype(vec, skipna=True) == "string":
        raise _string_error(param, next(iter(vec.dropna())))


def _scalar_domain(arg: Any) -> tuple | None:
    # Returns (kind, tz) for a scalar start or end, or None if the domain cannot
    # be determined, or if the argument represents infinity (None, null, sc.inf)
    if arg is None or isinstance(arg, (Inf, NegInf)) or pd.isna(arg):
        return None
    if isinstance(arg, (datetime.datetime, np.datetime64)):
        return (_DATETIME, getattr(arg, "tzinfo", None))
    if isinstance(arg, (datetime.timedelta, np.timedelta64)):
        return (_TIMEDELTA, None)
    if is_number(arg):
        return (_NUMERIC, None)
    return None


def _vector_domain(vec: pd.Series | pd.Index) -> tuple | None:
    # Returns (kind, tz) for a vector of start or end values, or the step points
    # of a step function.  Null values (which represent infinity) are ignored, and
    # None is returned if the domain cannot be determined.
    if not vec.notna().any():
        return None
    dtype = vec.dtype
    if is_datetime64_any_dtype(dtype):
        return (_DATETIME, getattr(dtype, "tz", None))
    if is_timedelta64_dtype(dtype):
        return (_TIMEDELTA, None)
    if is_numeric_dtype(dtype):
        return (_NUMERIC, None)
    kind = _INFERRED_DOMAINS.get(pd.api.types.infer_dtype(vec, skipna=True))
    if kind == _DATETIME:
        # object dtype, e.g. timestamps with differing timezones
        return (_DATETIME, getattr(next(iter(vec.dropna())), "tzinfo", None))
    if kind is not None:
        return (kind, None)
    return None


def _domains_compatible(domain1: tuple, domain2: tuple) -> bool:
    kind1, tz1 = domain1
    kind2, tz2 = domain2
    # timestamps with different timezones can be compared, but tz-aware and
    # tz-naive timestamps cannot
    return kind1 == kind2 and (tz1 is None) == (tz2 is None)


def _describe_domain(domain: tuple) -> str:
    kind, tz = domain
    if kind == _DATETIME:
        return "tz-naive datetime" if tz is None else f"tz-aware datetime ({tz})"
    return kind


def _check_domains(index: pd.Index | None, start_domain, end_domain):
    if start_domain is not None and end_domain is not None:
        if not _domains_compatible(start_domain, end_domain):
            raise TypeError(
                "The values of 'start' and 'end' must be in the same domain, but "
                f"'start' is {_describe_domain(start_domain)} and 'end' is "
                f"{_describe_domain(end_domain)}."
            )
    new_domain = start_domain if start_domain is not None else end_domain
    if index is None or new_domain is None:
        return
    index_domain = _vector_domain(index)
    if index_domain is None or _domains_compatible(new_domain, index_domain):
        return
    index_description = (
        f"numeric ({index.dtype})" if index_domain[0] == _NUMERIC else str(index.dtype)
    )
    message = (
        f"Cannot layer intervals with {_describe_domain(new_domain)} start/end "
        f"onto a step function whose step points are {index_description}."
    )
    if new_domain[0] == index_domain[0] == _DATETIME:
        message += "  Datetimes must either all be tz-aware or all be tz-naive."
    raise TypeError(message)


def _tz_convert(vec: pd.Series, tz) -> pd.Series:
    vec_tz = getattr(vec.dtype, "tz", None)
    if tz is not None and vec_tz is not None and vec_tz != tz:
        return vec.dt.tz_convert(tz)
    return vec


def _check_value_length(value: np.ndarray, start: pd.Series, end: pd.Series):
    if value.ndim == 0:
        return
    length = max(len(start), len(end))
    if len(value) != length:
        raise ValueError(
            f"Length of 'value' ({len(value)}) does not match the length of the "
            f"longest of 'start' and 'end' ({length}).  'value' must be a scalar, "
            "or a vector with the same length as the longest of 'start' and 'end'."
        )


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


def _convert_to_series(vec: Any) -> pd.Series:
    if not isinstance(vec, pd.Series):
        if vec is None or (isinstance(vec, (tuple, list)) and not len(vec)):
            vec = pd.Series(vec, dtype="float64")
        else:
            vec = pd.Series(vec)
    else:
        vec = vec.reset_index(drop=True)
    return vec


def _preprocess_layer_args(frame, start, end, value):
    if isinstance(start, NegInf):
        start = None
    if isinstance(end, Inf):
        end = None
    if frame is not None:
        start, end, value = _extract_from_frame(frame, start, end, value)
    if value is None:
        value = 1
    return start, end, value


def _extract_from_frame(frame=None, start=None, end=None, value=None):
    if frame is not None:
        frame = frame.copy()
    if isinstance(start, str):
        start = frame[start]
    if isinstance(end, str):
        end = frame[end]
    if isinstance(value, str):
        value = frame[value]

    return start, end, value


def _add_delta(deltas: pd.Series, point: Any, delta: float) -> pd.Series:
    # deltas must have a float dtype
    if point in deltas.index:
        deltas.loc[point] += delta
    else:
        deltas.index = _make_insertable(deltas.index, point)
        deltas.loc[point] = delta
    if deltas.loc[point] == 0:
        deltas = deltas.drop(point)
    return deltas


def _split_infinite(changes: pd.Series, null_is_neginf: bool) -> tuple[pd.Series, Any]:
    # changes are step changes, indexed by start or end points.  Returns these with
    # infinite points replaced by nulls, and the total change at negative infinity,
    # which is a change to the initial value.  Changes at positive infinity have no
    # effect.
    points = changes.index
    initial_change = changes[points.isna()].sum() if null_is_neginf else 0
    if is_float_dtype(points) or points.dtype == object:
        is_infinite = points.isin([-np.inf, np.inf])
        if is_infinite.any():
            initial_change += changes[points.isin([-np.inf])].sum()
            changes = changes.set_axis(points.where(~is_infinite, np.nan))
    return changes, initial_change


def _has_undefined_parts(self) -> bool:
    if np.isnan(self.initial_value):
        return True
    return self._data is not None and bool(self._data.isna().to_numpy().any())


def _layer_via_values(self, changes: list[pd.Series], initial_change: Any) -> Stairs:
    # changes are the step changes, indexed by start and end points.  Those at null
    # points are ignored, because initial_change includes them if they have an effect.
    # Adding these to the step changes of a step function with undefined parts gives
    # incorrect values, because the step changes are null where these parts start.
    # The values are added instead, as they are when adding step functions, so parts
    # which are undefined stay undefined.
    changes = [x[x.index.notna()] for x in changes]
    changes = [x for x in changes if len(x)]
    values = self._get_values().astype("float64")
    if changes:
        deltas = pd.concat(changes)
        deltas = deltas.groupby(deltas.index).sum()
        values = _combine_step_series(
            values,
            deltas.cumsum() + initial_change,
            self.initial_value,
            initial_change,
            pd.Series.add,
            "values",
        )
    else:
        values = values + initial_change

    self.initial_value += initial_change
    self._data = values.to_frame("value")
    self._valid_deltas = False
    self._valid_values = True
    self._remove_redundant_step_points()
    return self


def _layer_scalar(self, start, end, value):
    _check_scalar_not_string(start, "start")
    _check_scalar_not_string(end, "end")
    if pd.isna(value):
        raise ValueError("The 'value' parameter cannot be null.")
    if isinstance(value, np.generic):
        value = _widen_value(np.array(value))[()]
    # null values are interpreted as -infinity (start) and infinity (end), as they
    # are when layering vectors
    if start is not None and pd.isna(start):
        start = None
    if end is not None and pd.isna(end):
        end = None
    _check_args_types(start, end)
    _check_domains(
        None if self._data is None else self._data.index,
        _scalar_domain(start),
        _scalar_domain(end),
    )

    if start is not None and end is not None and start == end:
        return self

    # as in _split_infinite
    initial_change = 0
    changes = []
    for point, change in (
        (-inf if start is None else _parse_infinity(start), value),
        (inf if end is None else _parse_infinity(end), -float(value)),
    ):
        if isinstance(point, NegInf):
            initial_change += change
        elif not isinstance(point, Inf):
            changes.append((point, float(change)))

    if _has_undefined_parts(self):
        tz = getattr(self._data.index.dtype, "tz", None)
        return _layer_via_values(
            self,
            [
                pd.Series([change], index=_tz_convert(pd.Series([point]), tz))
                for point, change in changes
            ],
            initial_change,
        )

    if self._data is None:
        deltas = pd.Series(name="delta", dtype="float64")
    else:
        # vectors of integers give integer deltas, which value may not fit into
        deltas = self._get_deltas().astype("float64")

    self.initial_value += initial_change
    for point, change in changes:
        deltas = _add_delta(deltas, point, change)
    if len(deltas) > 0:
        self._data = deltas.sort_index().to_frame()
        self._valid_deltas = True
    else:
        # deltas is not guaranteed to be a view on self._data (it is a copy under
        # copy-on-write in pandas>=3, and no longer a view once a step point has
        # been dropped in pandas<3) so the absence of step points must be recorded
        self._data = None
        self._valid_deltas = False
    self._valid_values = False
    return self


@Appender(examples.layer_example, join="\n", indents=1)
def layer(
    self: Stairs,
    start: Bound | Points | str = None,
    end: Bound | Points | str = None,
    value: Number | Numbers | str | None = None,
    frame: pd.DataFrame | None = None,
) -> Stairs:
    """
    Changes the values of the step function, in place, by 'layering' one or more intervals.

    The values of *start*, *end* and *value* parameters can be one of several types.
    If any of these is a string, then it is expected that *frame* is a :class:`pandas.DataFrame`
    and the string is the name of a column in the dataframe.  Strings are not otherwise
    accepted as values for *start* or *end*.  Convert them first, for example with
    :class:`pandas.Timestamp` or :func:`pandas.to_datetime`.

    If any of *start*, *end* or *value* is array-like then a scalar *start* or *end* is
    treated as a vector of length one, and:

    - if *start* and *end* have different lengths then the shorter one is padded with
      null values, which are interpreted as negative infinity for *start* and positive
      infinity for *end*.  For example, ``layer([1, 2], 3)`` is equivalent to
      ``layer([1, 2], [3, None])``, not ``layer([1, 2], [3, 3])``.
    - a scalar *value* is broadcast to the length of the longer of *start* and *end*.
    - an array-like *value* must have the same length as the longer of *start* and *end*.

    The values of *start* and *end* must be in the same domain (numeric, datetime or
    timedelta) as the step points of the step function, if it has any.  Datetimes must
    either all be tz-aware or all be tz-naive.

    Where the step function is undefined it stays undefined, as when adding step
    functions.  Use :meth:`Stairs.fillna` first to change this.

    See :ref:`user_guide.layering` for the full set of rules.

    Parameters
    ----------
    start : scalar, array-like or string, default None
        Start point(s) of the interval(s).
        A value of None is interpreted as negative infinity.
    end : scalar, array-like or string, default None
        End points(s) of the interval(s).
        A value of None is interpreted as positive infinity.
    value : float, array-like or string, default None
        Value(s) of the interval(s).
        A value of None is equivalent to a value of 1.  Booleans are equivalent to
        1 and 0.
    frame : :class:`pandas.DataFrame`, optional
        A dataframe containing named columns, whose names may appear as values
        for the other parameters.

    Returns
    -------
    :class:`Stairs`
        The current instance is returned to facilitate method chaining

    Raises
    ------
    TypeError
        If *start* or *end* contain strings (other than column names when *frame*
        is given), or are not in the same domain as each other or as the step points
        of the step function.
    ValueError
        If *value* contains null values, or is array-like with a length which does not
        match the longer of *start* and *end*.
    """
    if self._data is None and np.isnan(self.initial_value):
        return self
    self._clear_cache()
    start, end, value = _preprocess_layer_args(frame, start, end, value)
    if not any(list(map(is_list_like, (start, end, value)))):
        return _layer_scalar(self, start, end, value)
    value = np.array(value)
    if pd.isna(value).any():
        raise ValueError("The 'value' parameter cannot contain null values.")
    value = _widen_value(value)
    start = _convert_to_series(start)
    end = _convert_to_series(end)
    _check_value_length(value, start, end)
    # conversion to Series required before checking
    _check_vector_not_string(start, "start")
    _check_vector_not_string(end, "end")
    _check_args_dtypes(start, end)
    start_domain = _vector_domain(start)
    end_domain = _vector_domain(end)
    index = None if self._data is None else self._data.index
    _check_domains(index, start_domain, end_domain)
    # timestamps with different timezones are converted to a common timezone,
    # to avoid the step points ending up in an object dtype index
    if index is not None:
        target_tz = getattr(index.dtype, "tz", None)
    else:
        target_tz = getattr(start.dtype, "tz", None)
    start = _tz_convert(start, target_tz)
    end = _tz_convert(end, target_tz)
    df = pd.concat([start, end], axis=1, ignore_index=True)
    start_changes, start_initial_change = _split_infinite(
        pd.Series(value, index=df.iloc[:, 0]), null_is_neginf=True
    )
    end_changes, end_initial_change = _split_infinite(
        pd.Series(-value, index=df.iloc[:, 1]), null_is_neginf=False
    )
    initial_change = start_initial_change + end_initial_change
    if _has_undefined_parts(self):
        return _layer_via_values(self, [start_changes, end_changes], initial_change)

    self.initial_value += initial_change
    to_concat = [start_changes, end_changes]
    if self._data is not None:
        to_concat.append(self._get_deltas())
    deltas = pd.concat(to_concat)

    self._data = deltas.groupby(deltas.index).sum().rename("delta").to_frame()
    self._valid_deltas = True
    self._valid_values = False
    self._remove_redundant_step_points()
    return self


def add_methods(cls):
    cls.layer = layer
