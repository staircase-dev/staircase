from __future__ import annotations

import bisect
import operator
from typing import TYPE_CHECKING, Any, Callable, Literal

import numpy as np
import pandas as pd

import staircase as sc
from staircase.constants import inf
from staircase.core.ops import docstrings
from staircase.core.ops.common import (
    convert_string_args_to_timestamp,
    requires_closed_match,
)
from staircase.util import (
    _is_datetime_like,
    _make_insertable,
    _parse_interval,
    _search_points,
    _values,
    _widen_scalar,
)
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from staircase._typing import Bound, Number, Side
    from staircase.core.stairs import Stairs


def _get_slice_index(
    self: Stairs, lower: Any, upper: Any, lower_how: Side, upper_how: Side
) -> tuple[int, int]:
    if self._data is None:
        return -1, -1
    bisect_funcs = {
        "right": bisect.bisect_right,
        "left": bisect.bisect_left,
    }
    index = self._data.index

    def search(point: Any, how: Side) -> int:
        point = _values(pd.Series([point]))[0]
        if index.dtype.kind in "mM" and _is_datetime_like(point):
            return int(_search_points(index, point, how))
        return bisect_funcs[how](_values(index), point)

    return search(lower, lower_how) - 1, search(upper, upper_how)


@Appender(docstrings.clip_docstring, join="\n", indents=1)
@convert_string_args_to_timestamp
def clip(self: Stairs, lower: Bound | str = -inf, upper: Bound | str = inf) -> Stairs:
    left, right = _parse_interval((lower, upper))
    # infinities of the same sign cannot be compared
    if left == inf or right == -inf or not left < right:
        raise ValueError("'lower' must be strictly less than 'upper'.")
    if left == -inf and right == inf:
        return self
    left_index, right_index = _get_slice_index(
        self, left, right, lower_how="right", upper_how="left"
    )

    if right_index == -1:
        sliced_values = pd.Series(dtype="float64")
    else:
        sliced_values = self._get_values().iloc[max(0, left_index) : right_index]
    if right != inf:
        sliced_values.index = _make_insertable(sliced_values.index, right)
        sliced_values.loc[right] = np.nan
    if left != -inf and left_index < 0:
        sliced_values = pd.concat(
            [pd.Series([self.initial_value], index=[left]), sliced_values]
        )
    elif sliced_values.index[0] < left:
        index = _make_insertable(sliced_values.index, left)
        sliced_values.index = index.insert(0, left).delete(1)

    data = pd.DataFrame({"value": sliced_values})

    initial_value = self.initial_value if left == -inf else np.nan

    result = sc.Stairs._new(
        initial_value=initial_value,
        data=data,
        closed=self.closed,
    )
    result._remove_redundant_step_points()
    return result


def _maskify(self: Stairs, inverse: bool = False) -> Stairs:
    func = np.array(0).__eq__ if not inverse else np.array(0).__ne__
    op = operator.ne if not inverse else operator.eq

    if self._data is None:
        data = None
    else:
        data = pd.DataFrame(
            {"value": self._get_values().where(func, np.nan).where(np.isnan, 0)}
        )

    return sc.Stairs._new(
        initial_value=np.nan if op(self.initial_value, 0) else 0,
        data=data,
        closed=self.closed,
    )


def _mask_stairs(self: Stairs, other: Stairs, inverse: bool) -> Stairs:
    def is_full_inverse_mask(initial_value: float) -> bool:
        return initial_value == 0 or bool(np.isnan(initial_value))

    full_mask_comparator = is_full_inverse_mask if inverse else float(0).__ne__
    if other._data is None:
        if full_mask_comparator(other.initial_value):
            return sc.Stairs(initial_value=np.nan, closed=self.closed)
        else:
            return self.copy()
    return _maskify(other, inverse=inverse) + self


def _make_mask_or_where_func(
    docstring: str, which: Literal["mask", "where"]
) -> Callable[[Stairs, Stairs | tuple[Bound | str, Bound | str]], Stairs]:
    @convert_string_args_to_timestamp
    def handle_tuple_mask(self: Stairs, left: Any, right: Any) -> Stairs:
        left, right = _parse_interval((left, right))
        return _mask_stairs(
            self,
            sc.Stairs(closed=self.closed).layer(start=left, end=right),
            inverse=False,
        )

    @convert_string_args_to_timestamp
    def handle_tuple_where(self: Stairs, left: Any, right: Any) -> Stairs:
        left = -inf if left is None else left
        right = inf if right is None else right
        return clip(self, lower=left, upper=right)

    handle_tuple_func = {"mask": handle_tuple_mask, "where": handle_tuple_where}[which]
    inverse = which == "where"

    @Appender(docstring, join="\n", indents=1)
    def func(self: Stairs, other: Stairs | tuple[Bound | str, Bound | str]) -> Stairs:
        if not isinstance(other, (tuple, sc.Stairs)):
            raise TypeError(
                "'other' must be a Stairs instance or a tuple of length 2, "
                f"got {type(other).__name__}."
            )
        if isinstance(other, tuple):
            if len(other) != 2:
                raise ValueError(
                    f"'other' tuple has length {len(other)} but requires length 2."
                )
            return handle_tuple_func(self, *other)
        return _mask_stairs(self, other, inverse=inverse)

    return func


mask = _make_mask_or_where_func(docstrings.mask_docstring, "mask")

where = _make_mask_or_where_func(docstrings.where_docstring, "where")


def _make_null_comparison_func(
    docstring: str, comp_func: Callable
) -> Callable[[Stairs], Stairs]:
    @Appender(docstring, join="\n", indents=1)
    def func(self: Stairs) -> Stairs:
        initial_value = 1 if comp_func(self.initial_value) else 0
        if self._data is None:
            data = None
        else:
            data = pd.DataFrame(
                comp_func(self._get_values()) * 1, index=self._data.index
            )

        new_instance = sc.Stairs._new(
            initial_value=initial_value, data=data, closed=self.closed
        )
        new_instance._remove_redundant_step_points()
        return new_instance

    return func


# TODO: test
isna = _make_null_comparison_func(docstrings.isna_docstring, np.isnan)

# TODO: test
notna = _make_null_comparison_func(docstrings.notna_docstring, lambda x: ~np.isnan(x))


def _make_data_fillna_method(
    self: Stairs, value: str
) -> tuple[float, pd.DataFrame | None]:
    initial_value = self.initial_value
    if self._data is None:
        data = None
    else:
        values = self._get_values().copy()
        fillmethod = {
            "pad": pd.Series.ffill,
            "ffill": pd.Series.ffill,
            "backfill": pd.Series.bfill,
            "bfill": pd.Series.bfill,
        }[value]
        if value in ("pad", "ffill") and np.isnan(values.iloc[0]):
            values.iloc[0] = self.initial_value
        values = fillmethod(values)
        if value in ("backfill", "bfill") and np.isnan(self.initial_value):
            initial_value = values.iloc[0]
        data = pd.DataFrame({"value": values})
    return initial_value, data


def _make_data_fillna_scalar(
    self: Stairs, value: Any
) -> tuple[float, pd.DataFrame | None]:
    value = _widen_scalar(value)
    if np.isnan(self.initial_value):
        initial_value = value
    else:
        initial_value = self.initial_value

    if self._data is None:
        data = None
    else:
        values = self._get_values().copy().fillna(value=value)
        data = pd.DataFrame({"value": values})
    return initial_value, data


@requires_closed_match
def _fillna_with_stairs(self: Stairs, value: Stairs) -> Stairs:
    return self.fillna(0) + value * self.isna()


# TODO: test
@Appender(docstrings.fillna_docstring, join="\n", indents=1)
def fillna(
    self: Stairs,
    value: Stairs | Number | Literal["pad", "ffill", "backfill", "bfill"],
) -> Stairs:

    if isinstance(value, sc.Stairs):
        return _fillna_with_stairs(self, value)

    if isinstance(value, str):
        initial_value, data = _make_data_fillna_method(self, value)
    else:
        initial_value, data = _make_data_fillna_scalar(self, value)

    new_instance = sc.Stairs._new(
        initial_value=initial_value, data=data, closed=self.closed
    )
    new_instance._remove_redundant_step_points()
    return new_instance
