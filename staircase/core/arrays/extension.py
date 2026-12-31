from __future__ import annotations

import builtins
import numbers
from collections.abc import Iterable, Mapping
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Collection,
    Literal,
    Sequence,
    Type,
    cast,
    overload,
)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pandas.api.extensions import (
    ExtensionArray,
    ExtensionDtype,
    register_extension_dtype,
)
from pandas.api.indexers import check_array_indexer
from pandas.api.types import is_integer, is_number, is_numeric_dtype, is_scalar
from pandas.core.dtypes.inference import is_dict_like, is_list_like

from staircase.constants import inf
from staircase.core.arrays import docstrings
from staircase.core.exceptions import ClosedMismatchError
from staircase.core.stairs import Stairs
from staircase.core.stats.statistic import _fill_where
from staircase.core.stats.statistic import corr as _corr
from staircase.core.stats.statistic import cov as _cov
from staircase.util import _match_all_points, _parse_interval
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from matplotlib.axes import Axes

    from staircase._typing import (
        ArrayOperand,
        Interval,
        Point,
        Points,
        Side,
        StairsCollection,
    )


@register_extension_dtype
class StairsDtype(ExtensionDtype):

    type = Stairs
    name = "Stairs"
    na_value = pd.NA

    @classmethod
    def construct_from_string(cls, string: str) -> StairsDtype:
        if string == cls.name:
            return cls()
        else:
            raise TypeError("Cannot construct a '{}' from '{}'".format(cls, string))

    @classmethod
    def construct_array_type(cls) -> Type[StairsArray]:
        return StairsArray


def _isna(value: Any) -> Any:
    return pd.isna(value)


def _validate_element(value: Any) -> Stairs | None:
    if isinstance(value, Stairs):
        return value
    if is_scalar(value) and _isna(value):
        # internally only use None as missing value indicator but accept others
        return None
    raise TypeError(
        "Only Stairs instances and missing values can be assigned to a "
        f"StairsArray, got {type(value).__name__}."
    )


def _make_logical(func: np.ufunc) -> Callable:
    def logical_func(x: np.ndarray, axis: int = 0) -> np.ndarray:
        return np.where(
            np.logical_or.reduce(np.isnan(x), axis=axis),
            np.nan,
            func.reduce(x, axis=axis),
        )

    return logical_func


class _Key:
    # Stands in for a step function when pandas looks for duplicates.  Stairs has a
    # hash which depends on the object, but identical step functions need equal ones.
    # It isn't defined on Stairs, because the layer method changes the values.

    __slots__ = ("stairs", "closed", "hash")

    def __init__(self, stairs: Stairs) -> None:
        # once these are calculated, Stairs.identical compares them, not the deltas
        steps = stairs._get_values()
        index = steps.index
        if is_numeric_dtype(index.dtype):
            index = index.astype("float64")
        values = np.append(steps.to_numpy(dtype="float64"), stairs.initial_value)
        values += 0.0  # converts -0.0 to 0.0
        values[np.isnan(values)] = np.nan  # there are several NaN bit patterns
        self.stairs = stairs
        # like the operators, "closed" is only relevant if there are step points
        self.closed = stairs.closed if len(steps) else None
        self.hash = hash((self.closed, tuple(index), values.tobytes()))

    def __hash__(self) -> int:
        return self.hash

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, _Key)
            and self.hash == other.hash
            and self.closed == other.closed
            and (self.stairs is other.stairs or self.stairs.identical(other.stairs))
        )

    def __lt__(self, other: _Key) -> bool:
        # pandas sorts the keys in some cases, e.g. in an outer merge
        return bool(self.stairs < other.stairs)

    def __repr__(self) -> str:
        # used by pandas.util.hash_pandas_object
        return repr(self.stairs)


def _make_keys(values: Iterable[Any]) -> np.ndarray:
    # Elements which aren't step functions or missing are only expected in isin.
    elements = list(values)
    keys = np.empty(len(elements), dtype=object)
    for i, element in enumerate(elements):
        if isinstance(element, Stairs):
            keys[i] = _Key(element)
        elif not (is_scalar(element) and _isna(element)):
            keys[i] = element
    return keys


class StairsArray(ExtensionArray):

    data: np.ndarray
    _dtype = StairsDtype()
    ndim = 1

    if TYPE_CHECKING:
        # Attached to the class at runtime, at the bottom of this module.
        # tests/test_typing.py checks that the signatures match.

        # fmt: off
        def ge(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def gt(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def le(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def lt(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def eq(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def ne(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def add(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def subtract(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def multiply(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def divide(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def radd(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def rsubtract(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def rmultiply(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...
        def rdivide(self, other: ArrayOperand | pd.Series | pd.Index) -> StairsArray: ...

        def __ge__(self, other: ArrayOperand) -> StairsArray: ...
        def __gt__(self, other: ArrayOperand) -> StairsArray: ...
        def __le__(self, other: ArrayOperand) -> StairsArray: ...
        def __lt__(self, other: ArrayOperand) -> StairsArray: ...
        def __add__(self, other: ArrayOperand) -> StairsArray: ...
        def __sub__(self, other: ArrayOperand) -> StairsArray: ...
        def __mul__(self, other: ArrayOperand) -> StairsArray: ...
        def __truediv__(self, other: ArrayOperand) -> StairsArray: ...
        def __radd__(self, other: ArrayOperand) -> StairsArray: ...
        def __rsub__(self, other: ArrayOperand) -> StairsArray: ...
        def __rmul__(self, other: ArrayOperand) -> StairsArray: ...
        def __rtruediv__(self, other: ArrayOperand) -> StairsArray: ...

        # object.__eq__ and object.__ne__ return bool
        def __eq__(self, other: ArrayOperand) -> StairsArray: ...  # type: ignore[override]
        def __ne__(self, other: ArrayOperand) -> StairsArray: ...  # type: ignore[override]

        def corr(self, where: Interval = (-inf, inf)) -> np.ndarray: ...
        def cov(self, where: Interval = (-inf, inf)) -> np.ndarray: ...
        # fmt: on

    def __init__(
        self, data: StairsCollection | Sequence[Stairs | None] | Stairs
    ) -> None:
        if isinstance(data, self.__class__):
            self.data = data.data
        elif isinstance(data, np.ndarray):
            if not data.ndim == 1:
                raise ValueError(
                    "'data' should be a 1-dimensional array of Stairs objects."
                )
            self.data = data
        elif is_dict_like(data):
            mapping: Any = data
            self.data = np.array([mapping[k] for k in mapping.keys()])
        elif isinstance(data, Stairs) or is_list_like(data):
            self.data = np.array(data, ndmin=1)
        else:
            raise TypeError("'data' should be array of Stairs objects.")

    @property
    def dtype(self) -> StairsDtype:
        return self._dtype

    def __len__(self) -> int:
        return len(self.data)

    @overload
    def __getitem__(self, idx: int | np.integer) -> Stairs:
        ...

    @overload
    def __getitem__(self, idx: slice | Sequence[int] | np.ndarray) -> StairsArray:
        ...

    def __getitem__(self, idx: Any) -> Any:
        if isinstance(idx, numbers.Integral):
            return self.data[idx]
        elif isinstance(idx, (Iterable, slice)):
            return StairsArray(self.data[cast(Any, idx)])
        else:
            raise TypeError("Index type not supported", idx)

    def __setitem__(self, key: Any, value: Any) -> None:
        key = check_array_indexer(cast(Any, self), key)
        if is_list_like(value, allow_sets=False) and not isinstance(value, Mapping):
            if is_integer(key):
                raise ValueError("Cannot assign a sequence to a single element.")
            elements = list(value)
        else:
            elements = [value]
        # np.array(elements) would try to convert the elements
        values = np.empty(len(elements), dtype=object)
        for i, element in enumerate(elements):
            values[i] = _validate_element(element)
        # numpy checks the length, and repeats a single element
        self.data[key] = values[0] if is_integer(key) else values

    def copy(self) -> StairsArray:
        return StairsArray(self.data.copy())

    def take(
        self,
        indices: Sequence[int | np.integer] | np.ndarray,
        allow_fill: builtins.bool = False,
        fill_value: Any = None,
    ) -> StairsArray:
        from pandas.api.extensions import take

        result: Any = take(
            self.data, indices, allow_fill=allow_fill, fill_value=fill_value
        )
        if allow_fill and fill_value is None:
            result[pd.isna(result)] = None
        return StairsArray(result)

    def isna(self) -> np.ndarray:
        # None is used internally, but pandas uses pd.NA, e.g. when reindexing
        return _isna(self.data)

    # The following methods are used by pandas, e.g. in Series.unique, describe,
    # groupby and merge.  They treat identical step functions as duplicates.

    def _values_for_factorize(self) -> tuple[np.ndarray, Any]:
        return _make_keys(self.data), np.nan

    @classmethod
    def _from_factorized(cls, values: Any, original: StairsArray) -> StairsArray:
        data = np.empty(len(values), dtype=object)
        for i, value in enumerate(values):
            data[i] = value.stairs if isinstance(value, _Key) else None
        return cls(data)

    def unique(self) -> StairsArray:
        return self._from_factorized(pd.unique(_make_keys(self.data)), self)

    def duplicated(self, keep: Literal["first", "last", False] = "first") -> np.ndarray:
        keys = pd.Series(_make_keys(self.data), dtype=object)
        return keys.duplicated(keep=keep).to_numpy()

    def isin(self, values: Iterable[Any]) -> np.ndarray:
        keys = pd.Series(_make_keys(self.data), dtype=object)
        return keys.isin(_make_keys(values)).to_numpy()

    def value_counts(self, dropna: builtins.bool = True) -> pd.Series:
        # ExtensionArray only has this method from pandas 3
        keys = pd.Series(_make_keys(self.data), dtype=object)
        result = keys.value_counts(sort=False, dropna=dropna)
        result.index = pd.Index(self._from_factorized(result.index, self))
        return result

    def _mode(self, dropna: builtins.bool = True) -> StairsArray:
        keys = pd.Series(_make_keys(self.data), dtype=object)
        return self._from_factorized(keys.mode(dropna=dropna), self)

    def bool(self) -> np.ndarray:
        result = np.array([not _isna(s) and bool(s) for s in self.data])
        return result

    @classmethod
    def _from_sequence(
        cls, scalars: Any, dtype: Any = None, copy: builtins.bool = False
    ) -> StairsArray:
        if isinstance(scalars, Stairs):
            scalars = [scalars]
        return StairsArray(scalars)

    @property
    def nbytes(self) -> int:
        # like pandas, this doesn't include the size of the Stairs objects
        return self.data.nbytes

    @classmethod
    def _concat_same_type(cls, to_concat: Sequence[StairsArray]) -> StairsArray:
        return cls(np.concatenate([array.data for array in to_concat]))

    @Appender(docstrings.make_docstring("array", "mean"), join="\n", indents=1)
    def mean(
        self, *, axis: int | None = None, skipna: builtins.bool = True, **kwargs: Any
    ) -> Stairs:
        _validate_numpy_args("mean", axis, kwargs)
        return self._reduce("mean", skipna=skipna)

    @Appender(docstrings.make_docstring("array", "median"), join="\n", indents=1)
    def median(self) -> Stairs:
        return self.agg(np.median)

    @Appender(docstrings.make_docstring("array", "sum"), join="\n", indents=1)
    def sum(
        self, *, axis: int | None = None, skipna: builtins.bool = True, **kwargs: Any
    ) -> Stairs:
        _validate_numpy_args("sum", axis, kwargs)
        return self._reduce("sum", skipna=skipna)

    @Appender(docstrings.make_docstring("array", "min"), join="\n", indents=1)
    def min(
        self, *, axis: int | None = None, skipna: builtins.bool = True, **kwargs: Any
    ) -> Stairs:
        _validate_numpy_args("min", axis, kwargs)
        return self._reduce("min", skipna=skipna)

    @Appender(docstrings.make_docstring("array", "max"), join="\n", indents=1)
    def max(
        self, *, axis: int | None = None, skipna: builtins.bool = True, **kwargs: Any
    ) -> Stairs:
        _validate_numpy_args("max", axis, kwargs)
        return self._reduce("max", skipna=skipna)

    @Appender(docstrings.make_docstring("array", "agg"), join="\n", indents=1)
    def agg(self, func: Callable[..., Any]) -> Stairs:
        data = self.data[~self.isna()]
        if len(data) == 0:
            raise ValueError("There are no step functions to aggregate.")
        # like the operators, "closed" is only relevant if there are step points
        with_steps = [s for s in data if s.number_of_steps]
        reference = with_steps[0] if with_steps else data[0]
        for s in with_steps:
            if s.closed != reference.closed:
                raise ClosedMismatchError(reference, s)
        # multiplying converts booleans and 0-dimensional arrays to numbers
        initial_value = func([s.initial_value for s in data]) * 1
        if not with_steps:
            return Stairs._new(
                initial_value=initial_value, data=None, closed=reference.closed
            )
        # using .step_changes.index instead of .step_points to retain timezones
        indexes = _match_all_points([s.step_changes.index for s in with_steps])
        index = pd.Index(np.unique(np.concatenate(indexes)))
        new_values = func([s.limit(index, "right") for s in data], axis=0)
        if new_values.dtype == "bool":
            new_values = new_values.astype(int)

        return Stairs._new(
            initial_value=initial_value,
            data=pd.Series(
                new_values,
                index=index,
                name="value",
            ).to_frame(),
            closed=reference.closed,
        )._remove_redundant_step_points()

    def _fill_missing(self) -> pd.Series:
        # Missing values are replaced with a step function which is undefined
        # everywhere, so that evaluating it gives NaN.
        if not self.isna().any():
            return pd.Series(self.data)
        undefined = Stairs(initial_value=np.nan)
        return pd.Series([undefined if _isna(s) else s for s in self.data])

    @Appender(docstrings.make_docstring("array", "sample"), join="\n", indents=1)
    def sample(self, x: Point | Points) -> pd.DataFrame:
        array = self._fill_missing()
        # not Stairs.sample, because percentiles and fractiles have their own method
        return array.apply(lambda s: s.sample(x, include_index=True))

    @Appender(docstrings.make_docstring("array", "limit"), join="\n", indents=1)
    def limit(self, x: Point | Points, side: Side = "right") -> pd.DataFrame:
        array = self._fill_missing()
        return array.apply(Stairs.limit, x=x, side=side, include_index=True)

    @Appender(docstrings.make_docstring("array", "logical_or"), join="\n", indents=1)
    def logical_or(self) -> Stairs:
        return self.agg(_make_logical(np.logical_or))

    @Appender(docstrings.make_docstring("array", "logical_and"), join="\n", indents=1)
    def logical_and(self) -> Stairs:
        return self.agg(_make_logical(np.logical_and))

    @Appender(docstrings.make_docstring("array", "plot"), join="\n", indents=1)
    def plot(
        self,
        ax: Axes | None = None,
        labels: Collection[Any] | None = None,
        **kwargs: Any,
    ) -> Axes:
        if ax is None:
            _, ax = plt.subplots()
        if labels is None:
            labels = range(len(self))
        elif len(labels) != len(self):
            raise ValueError(
                f"Number of labels supplied: {len(labels)}  Required: {len(self)}."
            )
        for s, l in zip(self, labels):
            if not _isna(s):
                s.plot(ax=ax, label=l, style="step", **kwargs)
        return ax

    def _reduce(
        self,
        name: str,
        *,
        skipna: builtins.bool = True,
        keepdims: builtins.bool = False,
        **kwargs: Any,
    ) -> Any:
        reductions: dict[str, Callable[..., Any]] = {
            "sum": lambda: self.agg(np.sum),
            "mean": lambda: self.agg(np.mean),
            "min": lambda: self.agg(np.min),
            "max": lambda: self.agg(np.max),
            "median": self.median,
        }
        if name not in reductions:
            # the message is the same as in pandas 3
            raise TypeError(
                f"'{type(self).__name__}' with dtype {self.dtype} "
                f"does not support operation '{name}'"
            )
        reduction = reductions[name]
        missing = self.isna()
        if (not skipna and missing.any()) or (~missing).sum() < kwargs.get(
            "min_count", 0
        ):
            result: Any = self.dtype.na_value
        else:
            result = reduction()
        # DataFrame reductions expect an array with one element for each column
        return StairsArray([result]) if keepdims else result

    @Appender(docstrings.negate_docstring, join="\n", indents=1)
    def negate(self) -> StairsArray:
        return StairsArray([None if _isna(s) else -s for s in self.data])

    __neg__ = negate


def _validate_numpy_args(name: str, axis: Any, kwargs: dict[str, Any]) -> None:
    """
    Raises an error for arguments which aren't supported.

    Functions such as np.max call the method with the same name, with arguments which
    are only relevant for numpy arrays.
    """
    if axis not in (None, 0, -1):
        raise ValueError(f"axis {axis} is out of bounds for array of dimension 1")
    for key, value in kwargs.items():
        if key not in ("dtype", "out", "keepdims", "initial", "where"):
            raise TypeError(
                f"StairsArray.{name}() got an unexpected keyword argument '{key}'"
            )
        if value is not {"keepdims": False, "where": True}.get(key):
            raise ValueError(
                f"the '{key}' parameter is not supported by StairsArray.{name}()"
            )


def _make_binary_funcs(func_str: str) -> tuple[Callable, Callable]:
    # Returns the named method, e.g. add, and the operator, e.g. __add__.

    stairs_func = getattr(Stairs, func_str)
    docstring = docstrings.make_binop_docstring(func_str)

    def apply(s: Any, other: Any) -> Stairs | None:
        # the result is missing if either operand is
        return None if _isna(s) or _isna(other) else stairs_func(s, other)

    def calculate(self: StairsArray, other: Any) -> StairsArray:
        if is_number(other) or other is pd.NA or isinstance(other, Stairs):
            return StairsArray([apply(s, other) for s in self.data])
        if not is_list_like(other, allow_sets=False) or isinstance(other, Mapping):
            return NotImplemented
        if getattr(other, "ndim", 1) != 1:
            raise ValueError("'other' must be 1-dimensional.")
        if len(other) != len(self):
            raise ValueError("Arrays have different lengths.")
        values = other.data if isinstance(other, StairsArray) else other
        return StairsArray([apply(s1, s2) for s1, s2 in zip(self.data, values)])

    @Appender(docstring, join="\n", indents=1)
    def method(
        self: StairsArray, other: ArrayOperand | pd.Series | pd.Index
    ) -> StairsArray:
        result = calculate(self, other)
        if result is NotImplemented:
            raise TypeError(
                "'other' must be a number, a Stairs instance or array-like, "
                f"got {type(other).__name__}."
            )
        return result

    @Appender(docstring, join="\n", indents=1)
    def operator(self: StairsArray, other: ArrayOperand) -> StairsArray:
        if isinstance(other, (pd.Series, pd.Index, pd.DataFrame)):
            # pandas calls this function again, with the array in other, and wraps
            # the result, e.g. in a Series if other is a Series
            return NotImplemented
        return calculate(self, other)

    return method, operator


for funcstr in (
    "ge",
    "gt",
    "le",
    "lt",
    "eq",
    "ne",
    "add",
    "subtract",
    "multiply",
    "divide",
    "radd",
    "rsubtract",
    "rmultiply",
    "rdivide",
):
    method, operator = _make_binary_funcs(funcstr)
    setattr(StairsArray, funcstr, method)
    magic = {
        "subtract": "sub",
        "multiply": "mul",
        "divide": "truediv",
        "rsubtract": "rsub",
        "rmultiply": "rmul",
        "rdivide": "rtruediv",
    }.get(funcstr, funcstr)
    setattr(StairsArray, f"__{magic}__", operator)


def _make_corr_cov_func(
    docstring: str, stairs_method: Callable, assume_ones_diagonal: int
) -> Callable:
    @Appender(docstring, join="\n", indents=1)
    def func(self: StairsArray, where: Interval = (-inf, inf)) -> np.ndarray:
        size = len(self.data)
        missing = self.isna()
        vals = np.ones(shape=(size, size))
        vals[missing, :] = np.nan
        vals[:, missing] = np.nan
        # the same range for every pair, or the results are not a valid matrix
        filled = _fill_where(_parse_interval(where), self.data[~missing])
        if filled is not None:
            where = filled
        for i in range(size):
            for j in range(i + assume_ones_diagonal, size):
                if missing[i] or missing[j]:
                    continue
                vals[i, j] = stairs_method(self.data[i], self.data[j], where=where)
                vals[j, i] = vals[i, j]
        return vals

    return func


setattr(
    StairsArray,
    "corr",
    _make_corr_cov_func(
        docstrings.make_docstring("array", "corr"), _corr, assume_ones_diagonal=True
    ),
)
setattr(
    StairsArray,
    "cov",
    _make_corr_cov_func(
        docstrings.make_docstring("array", "cov"), _cov, assume_ones_diagonal=False
    ),
)
