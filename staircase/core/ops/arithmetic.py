from __future__ import annotations

import operator
import warnings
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
from staircase.util import _match_points, _sanitize_binary_operands
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from staircase._typing import Number
    from staircase.core.stairs import Stairs


@Appender(docstrings.negate_docstring, join="\n", indents=1)
def negate(self: Stairs) -> Stairs:
    data = -self._data if self._data is not None else None
    return sc.Stairs._new(
        initial_value=-self.initial_value,
        data=data,
        closed=self.closed,
    )


def _add_or_sub_deltas_no_mask(
    self: Stairs, other: Stairs, series_op: Callable, float_op: Callable
) -> Stairs:
    # assume self and other have ._data, and at least one has valid _deltas
    # if not other._valid_deltas:
    #     other._create_deltas()
    # if not self._valid_deltas:
    #     self._create_deltas()

    left, right = self._get_deltas(), other._get_deltas()
    left_index, right_index = _match_points(left.index, right.index)
    deltas = series_op(
        left.set_axis(left_index), right.set_axis(right_index), fill_value=0
    )

    new_instance = sc.Stairs._new(
        initial_value=float_op(self.initial_value, other.initial_value),
        data=pd.DataFrame({"delta": deltas}),
        closed=self.closed,
    )
    new_instance._remove_redundant_step_points()
    return new_instance


def _make_add_or_sub_func(
    docstring: str, series_op: Callable, float_op: Callable, series_rop: Callable
) -> Callable[[Stairs | Number, Stairs | Number], Stairs]:
    @Appender(docstring, join="\n", indents=1)
    @requires_valid_operands
    @requires_closed_match
    def func(self: Stairs | Number, other: Stairs | Number) -> Stairs:
        self, other = _sanitize_binary_operands(self, other)
        if self._data is None and other._data is None:
            return sc.Stairs._new(
                initial_value=float_op(self.initial_value, other.initial_value),
                data=None,
                closed=self.closed,
            )
        elif other._data is None:  # means self._data is not None
            if np.isnan(other.initial_value):
                data = None
            else:
                assert self._data is not None
                data = self._data.copy()
                if self._valid_values:
                    data["value"] = series_op(data["value"], other.initial_value)
            return sc.Stairs._new(
                initial_value=float_op(self.initial_value, other.initial_value),
                data=data,
                closed=self.closed,
            )
        elif self._data is None:  # means other._data is not None
            if np.isnan(self.initial_value):
                data = None
            else:
                data = other._data.copy()
                if other._valid_values:
                    data["value"] = series_rop(data["value"], self.initial_value)
                if other._valid_deltas:
                    data["delta"] = series_rop(data["delta"], 0)
            return sc.Stairs._new(
                initial_value=float_op(self.initial_value, other.initial_value),
                data=data,
                closed=other.closed,
            )
        # self._data or other._data exists
        elif self._has_na() or other._has_na():
            return _combine_stairs_via_values(self, other, series_op, float_op)
        elif self._valid_deltas or other._valid_deltas:
            return _add_or_sub_deltas_no_mask(self, other, series_op, float_op)
        elif self._valid_values and other._valid_values:
            return _combine_stairs_via_values(self, other, series_op, float_op)
        else:
            raise RuntimeError("This code should not execute")

    return func


add = _make_add_or_sub_func(
    docstrings.add_docstring,
    pd.Series.add,
    operator.add,
    pd.Series.radd,
)

subtract = _make_add_or_sub_func(
    docstrings.subtract_docstring,
    pd.Series.sub,
    operator.sub,
    pd.Series.rsub,
)


def _make_mul_div_func(
    docstring: str,
    series_op: Callable,
    float_op: Callable,
    series_rop: Callable,
    float_rop: Callable,
) -> Callable[[Stairs | Number, Stairs | Number], Stairs]:
    @Appender(docstring, join="\n", indents=1)
    @requires_valid_operands
    @requires_closed_match
    def func(self: Stairs | Number, other: Stairs | Number) -> Stairs:
        def op_with_scalar(
            self: Stairs, other: float, series_op: Callable, float_op: Callable
        ) -> Stairs:
            if other == 0 and series_op == pd.Series.div:
                return sc.Stairs._new(np.nan, None, closed=self.closed)
            if self._data is None or np.isnan(other):
                data = None
            else:
                data = pd.DataFrame({"value": series_op(self._get_values(), other)})
                if series_op in (pd.Series.div, pd.Series.rdiv):
                    data = data.replace(np.inf, np.nan)
            initial_value = float_op(self.initial_value, other)
            initial_value = initial_value if np.isfinite(initial_value) else np.nan
            return sc.Stairs._new(
                initial_value=initial_value,
                data=data,
                closed=self.closed,
            )

        self, other = _sanitize_binary_operands(self, other)
        if other._data is None:
            return op_with_scalar(self, other.initial_value, series_op, float_op)
        elif self._data is None:
            return op_with_scalar(other, self.initial_value, series_rop, float_rop)
        else:
            return _combine_stairs_via_values(self, other, series_op, float_op)

    return func


def float_rdiv(a: float, b: float) -> float:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.divide(b, a)


multiply = _make_mul_div_func(
    docstrings.multiply_docstring,
    pd.Series.mul,
    operator.mul,
    pd.Series.rmul,
    operator.mul,
)

divide = _make_mul_div_func(
    docstrings.divide_docstring,
    pd.Series.div,
    np.divide,
    pd.Series.rdiv,
    float_rdiv,
)
