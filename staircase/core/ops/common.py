from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any, Callable, Literal, TypeVar, cast

import numpy as np
import pandas as pd
from pandas.api.types import is_number

import staircase as sc
from staircase.core.exceptions import ClosedMismatchError
from staircase.util import _union_points

if TYPE_CHECKING:
    from staircase.core.stairs import Stairs

F = TypeVar("F", bound=Callable[..., Any])


def _not_arithmetic_op(series_op: Callable) -> bool:
    return series_op not in (
        pd.Series.add,
        pd.Series.sub,
        pd.Series.mul,
        pd.Series.div,
    )


def _reindex_deltas(
    new_index: pd.Index, deltas: pd.Series, initial_value: float
) -> pd.Series:
    mask = deltas.where(np.isnan(deltas.values), 0)
    deltas_reindexed = deltas.reindex(new_index, fill_value=0)
    mask_initial_value = np.nan if np.isnan(initial_value) else 0
    mask_reindexed = _reindex_values(new_index, mask, mask_initial_value)
    return deltas_reindexed + mask_reindexed


def _reindex_values(
    new_index: pd.Index, values: pd.Series, initial_value: float
) -> pd.Series:
    """
    Conform values to new index

    Parameters
    ----------
    new_index : pandas.Index
    values : pandas.Series
    initial_value : float

    Returns
    -------
    pandas.Series
    """
    first_step = values.index[0]
    new_values = values.reindex(new_index, method="ffill")
    new_values.loc[new_values.index < first_step] = initial_value
    return new_values


def _combine_step_series(
    series_1: pd.Series,
    series_2: pd.Series,
    initial_value_1: float,
    initial_value_2: float,
    series_op: Callable,
    kind: Literal["values", "deltas"],
) -> pd.Series:
    new_index = _union_points(series_1.index, series_2.index)

    reindex_method = _reindex_values if kind == "values" else _reindex_deltas
    reindexed_series_1 = reindex_method(new_index, series_1, initial_value_1)
    reindexed_series_2 = reindex_method(new_index, series_2, initial_value_2)

    new_series = series_op(
        reindexed_series_1,
        reindexed_series_2,
    ).astype(float)

    if series_op == pd.Series.div:
        new_series.replace(np.inf, np.nan, inplace=True)

    return new_series


def _combine_stairs_via_values(
    stairs1: Stairs, stairs2: Stairs, series_op: Callable, float_op: Callable
) -> Stairs:
    # self.values and other._values should be able to be created
    values = _combine_step_series(
        stairs1._get_values(),
        stairs2._get_values(),
        stairs1.initial_value,
        stairs2.initial_value,
        series_op,
        "values",
    )

    requires_manual_masking = _not_arithmetic_op(series_op)

    if requires_manual_masking and (stairs1._has_na() or stairs2._has_na()):
        mask = _combine_step_series(
            stairs1._get_values().isnull(),
            stairs2._get_values().isnull(),
            bool(np.isnan(stairs1.initial_value)),
            bool(np.isnan(stairs2.initial_value)),
            np.logical_or,
            "values",
        ).astype(bool)
        values.loc[mask] = np.nan

    if requires_manual_masking and (
        np.isnan(stairs1.initial_value) or np.isnan(stairs2.initial_value)
    ):
        initial_value = np.nan
    elif series_op == pd.Series.div and stairs2.initial_value == 0:
        initial_value = np.nan
    else:
        initial_value = float_op(stairs1.initial_value, stairs2.initial_value) * 1

    if series_op == pd.Series.div:
        values = values.replace(np.inf, np.nan).replace(-np.inf, np.nan)

    new_instance = sc.Stairs._new(
        initial_value=initial_value,
        data=pd.DataFrame({"value": values}),
        closed=stairs1.closed,
    )
    new_instance._remove_redundant_step_points()
    return new_instance


def _assert_closeds_equal(stairs1: Any, stairs2: Any) -> None:
    if (
        isinstance(stairs1, sc.Stairs)
        and isinstance(stairs2, sc.Stairs)
        and stairs1.number_of_steps != 0
        and stairs2.number_of_steps != 0
        and stairs1._closed != stairs2._closed
    ):
        raise ClosedMismatchError(stairs1, stairs2)


def requires_closed_match(func: F) -> F:
    @functools.wraps(func)
    def wrapper(stairs1: Any, stairs2: Any, *args: Any, **kwargs: Any) -> Any:
        _assert_closeds_equal(stairs1, stairs2)
        return func(stairs1, stairs2, *args, **kwargs)

    return cast(F, wrapper)


def _is_operand(value: Any) -> bool:
    if isinstance(value, np.ndarray) and value.ndim == 0:
        value = value[()]  # for example np.array(2)
    return isinstance(value, sc.Stairs) or is_number(value)


def requires_valid_operands(func: F) -> F:
    @functools.wraps(func)
    def wrapper(stairs1: Any, stairs2: Any) -> Any:
        for operand in (stairs1, stairs2):
            if not _is_operand(operand):
                raise TypeError(
                    "'other' must be a number or a Stairs instance, "
                    f"got {type(operand).__name__}."
                )
        return func(stairs1, stairs2)

    return cast(F, wrapper)


def make_operator(method: F) -> F:
    """
    Returns the function for an operator, e.g. __add__, given the method, e.g. add.

    The operator returns NotImplemented for operands which the method doesn't support,
    so that Python tries the operator of the other operand.  This is how a Stairs
    instance can be on the left of a StairsArray, pandas.Series or numpy array.
    """

    @functools.wraps(method)
    def operator(self: Stairs, other: Any) -> Any:
        return method(self, other) if _is_operand(other) else NotImplemented

    return cast(F, operator)


def convert_string_args_to_timestamp(func: F) -> F:
    def convert_str(arg: Any) -> Any:
        if isinstance(arg, str):
            return pd.Timestamp(arg)
        return arg

    @functools.wraps(func)
    def wrapper(self: Stairs, *args: Any, **kwargs: Any) -> Any:
        args = tuple(convert_str(arg) for arg in args)
        kwargs = {key: convert_str(val) for key, val in kwargs.items()}
        return func(self, *args, **kwargs)

    return cast(F, wrapper)
