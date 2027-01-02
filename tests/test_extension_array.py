import io
import numbers
import operator

import numpy as np
import pandas as pd
import pytest

import staircase as sc
from staircase.core.exceptions import ClosedMismatchError

PANDAS_VERSION = tuple(int(x) for x in pd.__version__.split(".")[:2])


@pytest.fixture
def dtype():
    """A fixture providing the ExtensionDtype to validate."""
    return sc.core.arrays.extension.StairsDtype()


@pytest.fixture
def data():
    """
    Length-100 array for this type.
    * data[0] and data[1] should both be non missing
    * data[0] and data[1] should not be equal
    """
    return sc.StairsArray([sc.Stairs().layer(0, i + 1) for i in range(100)])


@pytest.fixture
def data_for_twos():
    """Length-100 array in which all the elements are two."""
    raise NotImplementedError


@pytest.fixture
def data_missing():
    """Length-2 array with [NA, Valid]"""
    return sc.StairsArray([None, sc.Stairs()])


@pytest.fixture(params=["data", "data_missing"])
def all_data(request, data, data_missing):
    """Parametrized fixture giving 'data' and 'data_missing'"""
    if request.param == "data":
        return data
    elif request.param == "data_missing":
        return data_missing


@pytest.fixture
def data_repeated(data):
    """
    Generate many datasets.
    Parameters
    ----------
    data : fixture implementing `data`
    Returns
    -------
    Callable[[int], Generator]:
        A callable that takes a `count` argument and
        returns a generator yielding `count` datasets.
    """

    def gen(count):
        for _ in range(count):
            yield data

    return gen


@pytest.fixture
def data_for_sorting():
    """
    Length-3 array with a known sort order.
    This should be three items [B, C, A] with
    A < B < C
    """
    raise NotImplementedError


@pytest.fixture
def data_missing_for_sorting():
    """
    Length-3 array with a known sort order.
    This should be three items [B, NA, A] with
    A < B and NA missing.
    """
    raise NotImplementedError


@pytest.fixture
def na_cmp():
    """
    Binary operator for comparing NA values.
    Should return a function of two arguments that returns
    True if both arguments are (scalar) NA for your type.
    By default, uses ``operator.is_``
    """
    return lambda x, y: x is None and y is None


@pytest.fixture
def na_value():
    """The scalar missing value for this type. Default 'None'"""
    return pd.NA


@pytest.fixture
def data_for_grouping():
    """
    Data for factorization, grouping, and unique tests.
    Expected to be like [B, B, NA, NA, A, A, B, C]
    Where A < B < C and NA is missing
    """
    return sc.StairsArray(
        [
            sc.Stairs().layer(1, 3),
            sc.Stairs().layer(1, 3),
            None,
            None,
            sc.Stairs().layer(2, 4),
            sc.Stairs().layer(2, 4),
            sc.Stairs().layer(1, 3),
            sc.Stairs().layer(1, 4),
        ]
    )


@pytest.fixture(params=[True, False])
def box_in_series(request):
    """Whether to box the data in a Series"""
    return request.param


@pytest.fixture(
    params=[
        lambda x: 1,
        lambda x: [1] * len(x),
        lambda x: pd.Series([1] * len(x)),
        lambda x: x,
    ],
    ids=["scalar", "list", "series", "object"],
)
def groupby_apply_op(request):
    """
    Functions to test groupby.apply().
    """
    return request.param


@pytest.fixture(params=[True, False])
def as_frame(request):
    """
    Boolean fixture to support Series and Series.to_frame() comparison testing.
    """
    return request.param


@pytest.fixture(params=[True, False])
def as_series(request):
    """
    Boolean fixture to support arr and Series(arr) comparison testing.
    """
    return request.param


@pytest.fixture(params=[True, False])
def use_numpy(request):
    """
    Boolean fixture to support comparison testing of ExtensionDtype array
    and numpy array.
    """
    return request.param


@pytest.fixture(params=["ffill", "bfill"])
def fillna_method(request):
    """
    Parametrized fixture giving method parameters 'ffill' and 'bfill' for
    Series.fillna(method=<method>) testing.
    """
    return request.param


@pytest.fixture(params=[True, False])
def as_array(request):
    """
    Boolean fixture to support ExtensionDtype _from_sequence method testing.
    """
    return request.param


@pytest.fixture
def invalid_scalar(data):
    """
    A scalar that *cannot* be held by this ExtensionArray.
    The default should work for most subclasses, but is not guaranteed.
    If the array can hold any item (i.e. object dtype), then use pytest.skip.
    """
    return object.__new__(object)


from pandas.tests.extension import base


class TestConstructors(base.BaseConstructorsTests):
    def test_construct_empty_dataframe(self, dtype):
        pass  # empty DataFrame construction only seems to work on pandas 1.4


# ------------------------


def s1(closed="left"):
    int_seq1 = sc.Stairs(initial_value=0, closed=closed)
    int_seq1.layer(1, 10, 2)
    int_seq1.layer(-4, 5, -1.75)
    int_seq1.layer(3, 5, 2.5)
    int_seq1.layer(6, 7, -2.5)
    int_seq1.layer(7, 10, -2.5)
    return int_seq1


def s2(closed="left"):
    int_seq2 = sc.Stairs(initial_value=0, closed=closed)
    int_seq2.layer(1, 7, -2.5)
    int_seq2.layer(8, 10, 5)
    int_seq2.layer(2, 5, 4.5)
    int_seq2.layer(2.5, 4, -2.5)
    int_seq2.layer(-2, 1, -1.75)
    return int_seq2


def s3(closed="left"):  # boolean
    int_seq = sc.Stairs(initial_value=0, closed=closed)
    int_seq.layer(-10, 10, 1)
    int_seq.layer(-8, -7, -1)
    int_seq.layer(-5, -2, -1)
    int_seq.layer(0.5, 1, -1)
    int_seq.layer(3, 3.5, -1)
    int_seq.layer(7, 9.5, -1)
    return int_seq


def s4(closed="left"):  # boolean
    int_seq = sc.Stairs(initial_value=0, closed=closed)
    int_seq.layer(-11, 9, 1)
    int_seq.layer(-9.5, -8, -1)
    int_seq.layer(-7.5, -7, -1)
    int_seq.layer(0, 3, -1)
    int_seq.layer(6, 6.5, -1)
    int_seq.layer(7, 8.5, -1)
    return int_seq


@pytest.mark.parametrize(
    "closed",
    ["left", "right"],
)
@pytest.mark.parametrize(
    "operand",
    ["scalar", "Stairs", "array"],
)
@pytest.mark.parametrize(
    "array_type",
    ["StairsArray", "Series"],
)
@pytest.mark.parametrize(
    "func",
    [
        operator.gt,
        operator.ge,
        operator.lt,
        operator.le,
        operator.eq,
        operator.ne,
        operator.add,
        operator.sub,
        operator.mul,
        operator.truediv,
    ],
)
def test_binop(closed, operand, array_type, func):
    arr = sc.StairsArray([s1(closed), s2(closed)])
    other = {
        "scalar": 2.5,
        "Stairs": s3(closed),
        "array": sc.StairsArray([s3(closed), s4(closed)]),
    }[operand]
    if operand == "array":
        expected = sc.StairsArray(
            [func(s1(closed), s3(closed)), func(s2(closed), s4(closed))]
        )
    else:
        expected = sc.StairsArray([func(s1(closed), other), func(s2(closed), other)])
    if array_type == "Series":
        arr = pd.Series(arr)
        if operand == "array":
            other = pd.Series(other)
        expected = pd.Series(expected)
    result = func(arr, other)
    assert type(result) is type(expected)
    if array_type == "Series":
        assert str(result.dtype) == "Stairs"
    assert all([a.identical(b) for a, b in zip(result, expected)])
    assert all([a.closed == closed for a in result])


# the names of the methods, and the equivalent operators
BINARY_FUNCS = {
    "gt": operator.gt,
    "ge": operator.ge,
    "lt": operator.lt,
    "le": operator.le,
    "eq": operator.eq,
    "ne": operator.ne,
    "add": operator.add,
    "subtract": operator.sub,
    "multiply": operator.mul,
    "divide": operator.truediv,
    "radd": lambda x, y: y + x,
    "rsubtract": lambda x, y: y - x,
    "rmultiply": lambda x, y: y * x,
    "rdivide": lambda x, y: y / x,
}


@pytest.mark.parametrize("name", BINARY_FUNCS)
@pytest.mark.parametrize(
    "box, operator_result_type",
    [
        (list, sc.StairsArray),
        (tuple, sc.StairsArray),
        (np.array, sc.StairsArray),
        (sc.StairsArray, sc.StairsArray),
        (pd.Series, pd.Series),  # object dtype
        (lambda x: pd.Series(x, dtype="Stairs"), pd.Series),
        (pd.Index, pd.Index),
    ],
    ids=["list", "tuple", "ndarray", "StairsArray", "object", "Series", "Index"],
)
def test_binop_array_like(name, box, operator_result_type):
    # GH214
    func = BINARY_FUNCS[name]
    arr = sc.StairsArray([s1(), s2()])
    other = box([s3(), s4()])
    expected = [func(s1(), s3()), func(s2(), s4())]
    if box is pd.Index and name in ("gt", "ge", "lt", "le", "eq", "ne"):
        operator_result_type = sc.StairsArray  # pandas returns arrays for these
    for result, result_type in (
        (getattr(arr, name)(other), sc.StairsArray),
        (func(arr, other), operator_result_type),
    ):
        assert isinstance(result, result_type)
        assert str(result.dtype) == "Stairs"
        assert len(result) == 2
        assert all(a.identical(b) for a, b in zip(result, expected))


@pytest.mark.parametrize("box", [list, np.array, pd.Series])
def test_binop_array_like_of_numbers(box):
    # GH214
    result = sc.StairsArray([s1(), s2()]).add(box([1, 2.5]))
    assert result[0].identical(s1() + 1)
    assert result[1].identical(s2() + 2.5)


@pytest.mark.parametrize("scalar", [np.int64(2), np.float32(2), np.float64(2)])
@pytest.mark.parametrize("name", BINARY_FUNCS)
def test_binop_numpy_scalar(name, scalar):
    # GH214
    func = BINARY_FUNCS[name]
    arr = sc.StairsArray([s1(), s2()])
    for result in (getattr(arr, name)(scalar), func(arr, scalar)):
        assert isinstance(result, sc.StairsArray)
        assert all(a.identical(func(b, 2)) for a, b in zip(result, [s1(), s2()]))


@pytest.mark.parametrize("name", BINARY_FUNCS)
@pytest.mark.parametrize("box", [list, np.array, sc.StairsArray, pd.Series])
def test_binop_different_lengths(name, box):
    # GH214
    arr = sc.StairsArray([s1(), s2()])
    with pytest.raises(ValueError, match="Arrays have different lengths"):
        getattr(arr, name)(box([s3()]))
    with pytest.raises(ValueError, match="[Ll]engths"):
        BINARY_FUNCS[name](arr, box([s3()]))


@pytest.mark.parametrize("other", ["x", None, {0: s1(), 1: s2()}, {1, 2}])
def test_binop_invalid_type(other):
    # GH214
    arr = sc.StairsArray([s1(), s2()])
    with pytest.raises(TypeError, match="'other' must be a number, a Stairs instance"):
        arr.add(other)
    with pytest.raises(TypeError, match="unsupported operand"):
        arr + other


# the operators which StairsArray doesn't have
LOGICAL_FUNCS = {
    "logical_and": operator.and_,
    "logical_or": operator.or_,
    "logical_xor": operator.xor,
    "logical_rand": lambda x, y: y & x,
    "logical_ror": lambda x, y: y | x,
    "logical_rxor": lambda x, y: y ^ x,
}


@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("box", [sc.StairsArray, pd.Series, pd.DataFrame])
@pytest.mark.parametrize("name", BINARY_FUNCS)
def test_binop_stairs_on_left(name, box, closed):
    # GH223
    func = BINARY_FUNCS[name]
    arr = sc.StairsArray([s1(closed), None, s2(closed)])
    expected = [func(s3(closed), s1(closed)), None, func(s3(closed), s2(closed))]
    result = func(s3(closed), box({"a": arr}) if box is pd.DataFrame else box(arr))
    assert type(result) is box
    result = result["a"] if box is pd.DataFrame else result
    assert_elements(result, expected)
    assert all(s.closed == closed for s in result[~result.isna()])


def test_binop_stairs_on_left_keeps_index_and_name():
    # GH223
    series = pd.Series([s1(), s2()], index=["a", "b"], name="x", dtype="Stairs")
    result = s3() - series
    assert list(result.index) == ["a", "b"]
    assert result.name == "x"
    assert_elements(result, [s3() - s1(), s3() - s2()])


@pytest.mark.parametrize("box", [np.array, pd.Series])
@pytest.mark.parametrize(
    "func", [operator.add, operator.sub, operator.mul, operator.truediv]
)
def test_binop_stairs_on_left_of_numbers(func, box):
    # GH223
    result = func(s1(), box([2, 2.5]))
    assert type(result) is type(box([]))
    assert result[0].identical(func(s1(), 2))
    assert result[1].identical(func(s1(), 2.5))


@pytest.mark.parametrize("scalar", [2, True, np.int64(2), np.float32(2)])
@pytest.mark.parametrize("name", {**BINARY_FUNCS, **LOGICAL_FUNCS})
def test_stairs_binop_number(name, scalar):
    # GH223 - the operators and methods are separate functions
    expected = getattr(s1(), name)(float(scalar))
    func = {**BINARY_FUNCS, **LOGICAL_FUNCS}[name]
    for result in (getattr(s1(), name)(scalar), func(s1(), scalar)):
        assert isinstance(result, sc.Stairs)
        assert result.identical(expected)


def test_stairs_binop_zero_dimensional_array():
    # GH223 - this is a number, not an array
    for result, expected in (
        (s1() + np.array(2), s1() + 2),
        (s1() == np.array(2), s1() == 2),
    ):
        assert isinstance(result, sc.Stairs)
        assert result.identical(expected)


@pytest.mark.parametrize(
    "other",
    ["x", None, pd.NA, [1, 2], {0: 1}, sc.StairsArray([s1()]), pd.Series([1])],
    ids=lambda x: type(x).__name__,
)
@pytest.mark.parametrize("name", {**BINARY_FUNCS, **LOGICAL_FUNCS})
def test_stairs_method_invalid_type(name, other):
    # GH223
    match = f"must be a number or a Stairs instance, got {type(other).__name__}"
    with pytest.raises(TypeError, match=match):
        getattr(s1(), name)(other)


@pytest.mark.parametrize(
    "other", ["x", None, pd.NA, [1, 2], {0: 1}], ids=lambda x: type(x).__name__
)
@pytest.mark.parametrize("name", {**BINARY_FUNCS, **LOGICAL_FUNCS})
def test_stairs_operator_invalid_type(name, other):
    # GH223
    func = {**BINARY_FUNCS, **LOGICAL_FUNCS}[name]
    if name in ("eq", "ne"):
        # as for any other Python objects of unrelated types
        assert func(s1(), other) is (name == "ne")
    else:
        with pytest.raises(
            TypeError, match="unsupported|not supported|concatenate|multiply"
        ):
            func(s1(), other)


@pytest.mark.parametrize(
    "box", [sc.StairsArray, lambda x: pd.Series(x, dtype="Stairs")]
)
@pytest.mark.parametrize("name", LOGICAL_FUNCS)
def test_logical_operators_not_defined_for_array(name, box):
    # GH223
    with pytest.raises(TypeError, match="unsupported operand"):
        LOGICAL_FUNCS[name](s1(), box([s1(), s2()]))


def test_binop_two_dimensional():
    # GH214
    arr = sc.StairsArray([s1(), s2()])
    with pytest.raises(ValueError, match="must be 1-dimensional"):
        arr + np.array([[1, 2], [3, 4]])


def test_memory_usage():
    # GH214
    arr = sc.StairsArray([s1(), s2()])
    assert arr.nbytes == arr.data.nbytes > 0
    series = pd.Series(arr)
    assert series.memory_usage(index=False) == arr.nbytes
    buffer = io.StringIO()
    series.info(buf=buffer)
    assert "memory usage" in buffer.getvalue()


def assert_elements(result, expected):
    # None in expected is a missing value
    assert str(result.dtype) == "Stairs"
    assert list(result.isna()) == [e is None for e in expected]
    assert all(e is None or r.identical(e) for r, e in zip(result, expected))


@pytest.mark.parametrize("missing", [None, np.nan, pd.NA], ids=repr)
@pytest.mark.parametrize("name", BINARY_FUNCS)
def test_binop_missing_in_array(name, missing):
    # GH219
    func = BINARY_FUNCS[name]
    arr = sc.StairsArray([s1(), missing])
    for result in (getattr(arr, name)(2.5), func(arr, 2.5)):
        assert isinstance(result, sc.StairsArray)
        assert_elements(result, [func(s1(), 2.5), None])
    for result in (getattr(arr, name)(s3()), func(arr, s3())):
        assert isinstance(result, sc.StairsArray)
        assert_elements(result, [func(s1(), s3()), None])


@pytest.mark.parametrize("missing", [None, np.nan, pd.NA], ids=repr)
@pytest.mark.parametrize("box", [list, np.array, sc.StairsArray, pd.Series])
@pytest.mark.parametrize("name", BINARY_FUNCS)
def test_binop_missing_in_either(name, box, missing):
    # GH219
    func = BINARY_FUNCS[name]
    arr = sc.StairsArray([s1(), missing, s2(), missing])
    other = box([s3(), s4(), missing, missing])
    for result in (getattr(arr, name)(other), func(arr, other)):
        assert_elements(result, [func(s1(), s3()), None, None, None])


@pytest.mark.parametrize(
    "other",
    [[1, None], [1, np.nan], np.array([1, np.nan]), pd.array([1, None], dtype="Int64")],
    ids=["None", "nan", "ndarray", "Int64"],
)
def test_binop_missing_number(other):
    # GH219
    arr = sc.StairsArray([s1(), s2()])
    for result in (arr + other, arr.add(other), pd.Series(arr) + pd.Series(other)):
        assert_elements(result, [s1() + 1, None])


@pytest.mark.parametrize("missing", [np.nan, np.float64("nan"), pd.NA], ids=repr)
@pytest.mark.parametrize("name", BINARY_FUNCS)
def test_binop_missing_scalar(name, missing):
    # GH219
    func = BINARY_FUNCS[name]
    arr = sc.StairsArray([s1(), s2()])
    for result in (getattr(arr, name)(missing), func(arr, missing)):
        assert isinstance(result, sc.StairsArray)
        assert_elements(result, [None, None])


@pytest.mark.parametrize("dtype", ["Stairs", object])
@pytest.mark.parametrize(
    "func", [operator.add, operator.sub, operator.mul, operator.truediv]
)
def test_binop_series_different_indexes(func, dtype):
    # GH219
    left = pd.Series([s1(), s2()], index=["a", "b"], dtype="Stairs")
    right = pd.Series([s3(), s4()], index=["b", "c"], dtype=dtype)
    result = func(left, right)
    assert list(result.index) == ["a", "b", "c"]
    assert_elements(result, [None, func(s2(), s3()), None])
    result = func(right, left)
    assert_elements(result, [None, func(s3(), s2()), None])


def test_binop_series_different_indexes_numbers():
    # GH219
    left = pd.Series([s1(), s2()], index=["a", "b"], dtype="Stairs")
    right = pd.Series([1, 2], index=["b", "c"])
    assert_elements(left + right, [None, s2() + 1, None])
    assert_elements(right + left, [None, s2() + 1, None])


def test_series_add_fill_value():
    # GH219
    left = pd.Series([s1(), s2()], index=["a", "b"], dtype="Stairs")
    right = pd.Series([s3(), s4()], index=["b", "c"], dtype="Stairs")
    result = left.add(right, fill_value=sc.Stairs())
    assert_elements(result, [s1(), s2() + s3(), s4()])
    with pytest.raises(TypeError, match="Only Stairs instances and missing values"):
        left.add(right, fill_value=0)


def test_negate_missing():
    # GH219
    arr = sc.StairsArray([s1(), None, pd.NA])
    assert_elements(-arr, [-s1(), None, None])
    assert_elements(-pd.Series(arr), [-s1(), None, None])


def test_isna():
    # GH219
    arr = sc.StairsArray([s1(), None, np.nan, pd.NA])
    assert arr.isna().dtype == bool
    assert list(arr.isna()) == [False, True, True, True]
    series = pd.Series([s1()], dtype="Stairs").reindex([0, 1])
    assert list(series.isna()) == [False, True]


@pytest.mark.parametrize("value", [0, "x"])
def test_setitem_invalid_scalar(value):
    # GH219
    arr = sc.StairsArray([s1(), s2()])
    with pytest.raises(TypeError, match="Only Stairs instances and missing values"):
        arr[0] = value


def same_elements(result, expected):
    # the elements are the same objects, where None is any missing value
    return len(result) == len(expected) and all(
        r is e or (e is None and r is not e and pd.isna(r))
        for r, e in zip(result, expected)
    )


SETITEM_BOXES = {
    "list": list,
    "tuple": tuple,
    "ndarray": lambda x: np.array(x, dtype=object),
    "StairsArray": sc.StairsArray,
    "Series": lambda x: pd.Series(x, dtype="Stairs", index=range(5, 5 + len(x))),
    "object": lambda x: pd.Series(x, dtype=object),
}


@pytest.mark.parametrize("box", SETITEM_BOXES.values(), ids=SETITEM_BOXES)
@pytest.mark.parametrize(
    "key",
    [
        slice(0, 3, 2),
        [0, 2],
        [-3, -1],
        np.array([0, 2]),
        [True, False, True],
        np.array([True, False, True]),
        pd.Series([True, False, True]),
        pd.array([True, None, True], dtype="boolean"),
    ],
    ids=lambda x: f"{type(x).__name__}-{getattr(x, 'dtype', '')}",
)
def test_setitem_array_like(key, box):
    # GH225
    a, b, c, d, e = s1(), s2(), s1(), s3(), s4()
    for values in ([d, e], [d, None], [pd.NA, np.nan]):
        arr = sc.StairsArray([a, b, c])
        arr[key] = box(values)
        expected = [None if pd.isna(value) else value for value in values]
        assert same_elements(arr, [expected[0], b, expected[1]])
        # only None is used internally
        assert all(value is None for value in arr.data[arr.isna()])


@pytest.mark.parametrize("box", SETITEM_BOXES.values(), ids=SETITEM_BOXES)
@pytest.mark.parametrize("key", [slice(0, 2), [0, 1], [True, True, False]], ids=str)
def test_setitem_single_element_is_repeated(key, box):
    # GH225 - as in numpy and pandas
    a, d = s1(), s3()
    arr = sc.StairsArray([s1(), s2(), a])
    arr[key] = box([d])
    assert same_elements(arr, [d, d, a])


@pytest.mark.parametrize("key", [slice(0, 2), [0, 1], [True, True, False]], ids=str)
@pytest.mark.parametrize("length", [0, 3])
def test_setitem_different_length(length, key):
    # GH225
    elements = [s1(), s2(), s1()]
    arr = sc.StairsArray(elements)
    with pytest.raises(ValueError):
        arr[key] = [s3()] * length
    assert same_elements(arr, elements)


@pytest.mark.parametrize("key", [slice(0, 0), [], [False, False, False]], ids=str)
def test_setitem_nothing(key):
    # GH225
    elements = [s1(), s2(), s1()]
    arr = sc.StairsArray(elements)
    arr[key] = []
    assert same_elements(arr, elements)


@pytest.mark.parametrize("key", [0, -1, np.int64(1)])
def test_setitem_sequence_to_single_element(key):
    # GH225
    elements = [s1(), s2()]
    arr = sc.StairsArray(elements)
    with pytest.raises(ValueError, match="Cannot assign a sequence to a single"):
        arr[key] = [s3()]
    assert same_elements(arr, elements)


@pytest.mark.parametrize(
    "value",
    [[None, 5], ["x", None], np.array([1, 2]), [[None], [None]], {0: None, 1: None}],
    ids=str,
)
def test_setitem_invalid_elements(value):
    # GH225
    elements = [s1(), s2()]
    arr = sc.StairsArray(elements)
    with pytest.raises(TypeError, match="Only Stairs instances and missing values"):
        arr[:] = value
    assert same_elements(arr, elements)


def test_setitem_overlapping():
    # GH225
    a, b, c = s1(), s2(), s3()
    arr = sc.StairsArray([a, b, c])
    arr[1:] = arr[:-1]
    assert same_elements(arr, [a, a, b])


def test_setitem_series():
    # GH225
    a, b, c, d, e = s1(), s2(), s1(), s3(), s4()
    for indexer, key in (
        ("iloc", slice(0, 2)),
        ("iloc", [0, 1]),
        ("loc", ["x", "y"]),
        ("loc", [True, True, False]),
    ):
        series = pd.Series([a, b, c], index=["x", "y", "z"], dtype="Stairs")
        getattr(series, indexer)[key] = [d, e]
        assert same_elements(series, [d, e, c])


def test_pandas_methods_which_assign():
    # GH225 - pandas uses __setitem__ in these
    a, b, d, e = s1(), s2(), s3(), s4()
    series = pd.Series([a, b], dtype="Stairs")
    other = pd.Series([d, e], dtype="Stairs")
    assert same_elements(series.where([True, False], other), [a, e])
    assert same_elements(series.mask([True, False], other), [d, b])
    assert same_elements(series.mask([True, True], other), [d, e])
    missing = pd.Series([a, None], dtype="Stairs")
    assert same_elements(missing.fillna(other), [a, e])
    assert same_elements(missing.combine_first(other), [a, e])
    result = series.copy()
    result.update(pd.Series([None, e], dtype="Stairs"))
    assert same_elements(result, [a, e])
    frame, frame_other = pd.DataFrame({"x": series}), pd.DataFrame({"x": other})
    result = frame.where(pd.DataFrame({"x": [True, False]}), frame_other)
    assert same_elements(result["x"], [a, e])
    assert same_elements(series, [a, b])


AGGREGATIONS = ["sum", "mean", "median", "min", "max", "logical_or", "logical_and"]


@pytest.fixture(params=[None, np.nan, pd.NA], ids=repr)
def with_missing(request):
    # the step functions are at positions 1 and 3
    return [request.param, s1(), request.param, s2()]


@pytest.mark.parametrize("name", AGGREGATIONS)
def test_aggregation_missing(name, with_missing):
    # GH221
    expected = getattr(sc, name)([s1(), s2()])
    assert getattr(sc, name)(with_missing).identical(expected)
    assert getattr(sc.StairsArray(with_missing), name)().identical(expected)
    series = pd.Series(with_missing, dtype="Stairs")
    obj = series.sc if name.startswith("logical") else series
    assert getattr(obj, name)().identical(expected)


def test_agg_missing(with_missing):
    # GH221
    result = sc.StairsArray(with_missing).agg(np.std)
    assert result.identical(sc.agg([s1(), s2()], np.std))


def test_aggregation_missing_first_keeps_closed():
    # GH221
    result = sc.StairsArray([None, s1("right"), s2("right")]).sum()
    assert result.closed == "right"


def aggregate(name, data):
    # the results of the function, and the StairsArray and Series methods
    series = pd.Series(data, dtype="Stairs")
    yield lambda: getattr(sc, name)(data)
    yield getattr(sc.StairsArray(data), name)
    yield getattr(series.sc if name.startswith("logical") else series, name)


@pytest.mark.parametrize("closed, other", [("left", "right"), ("right", "left")])
@pytest.mark.parametrize("name", AGGREGATIONS)
def test_aggregation_closed_ignores_step_functions_without_step_points(
    name, closed, other
):
    # GH230
    constant = sc.Stairs(initial_value=1, closed=other)
    s = sc.Stairs(closed=closed).layer(1, 2, 3)
    expected = getattr(sc, name)([s, sc.Stairs(initial_value=1, closed=closed)])
    for data in ([constant, s], [s, constant], [None, constant, s]):
        for func in aggregate(name, data):
            result = func()
            assert result.closed == closed
            assert result.identical(expected)
            assert result.sample([1, 2]).tolist() == expected.sample([1, 2]).tolist()


def test_sum_closed_same_as_operator():
    # GH230
    c = sc.Stairs(initial_value=1)
    r = sc.Stairs(closed="right").layer(1, 2)
    result = sc.sum([c, r])
    assert result.closed == (c + r).closed == "right"
    assert result.sample([1, 2]).tolist() == (c + r).sample([1, 2]).tolist() == [1, 2]


@pytest.mark.parametrize("name", AGGREGATIONS)
def test_aggregation_closed_without_step_points_uses_first(name):
    # GH230
    data = [sc.Stairs(closed="right"), sc.Stairs(closed="left")]
    for func in aggregate(name, data):
        assert func().closed == "right"
    for func in aggregate(name, data[::-1]):
        assert func().closed == "left"


@pytest.mark.parametrize("name", AGGREGATIONS)
def test_aggregation_closed_mismatch(name):
    # GH230
    left, right = s1("left"), s1("right")
    constant = sc.Stairs(initial_value=1)
    for data in ([left, right], [right, left], [None, constant, right, right, left]):
        for func in aggregate(name, data):
            with pytest.raises(ClosedMismatchError):
                func()


def test_agg_closed():
    # GH230
    constant, right = sc.Stairs(initial_value=1), s1("right")
    assert sc.agg([constant, right], np.std).closed == "right"
    with pytest.raises(ClosedMismatchError):
        sc.agg([s1("left"), right], np.std)


def is_number(value):
    # np.float64 and np.int64, but not np.bool_ or 0-dimensional arrays
    return isinstance(value, numbers.Number) and not isinstance(value, bool)


@pytest.mark.parametrize("name", AGGREGATIONS)
@pytest.mark.parametrize(
    "data",
    [
        [sc.Stairs(initial_value=1).layer(1, 2), sc.Stairs().layer(1, 2)],
        [sc.Stairs(initial_value=4), sc.Stairs(initial_value=1)],
        [sc.Stairs(initial_value=np.nan), sc.Stairs().layer(1, 2)],
    ],
    ids=["step points", "no step points", "undefined"],
)
def test_aggregation_initial_value_is_number(name, data):
    # GH231
    for func in aggregate(name, data):
        result = func()
        assert is_number(result.initial_value)
        assert is_number(result.sample(0))


@pytest.mark.parametrize("any_func", [np.any, lambda x, axis=0: bool(np.any(x))])
def test_agg_boolean_initial_value_is_number(any_func):
    # GH231
    data = [sc.Stairs(initial_value=1), sc.Stairs()]
    for result in (sc.agg(data, any_func), sc.StairsArray(data).agg(any_func)):
        assert is_number(result.initial_value)
        assert (result + result).identical(2)
        assert (-result).identical(-1)


def test_agg_boolean_with_step_points():
    # GH231
    data = [sc.Stairs(initial_value=1).layer(1, 2, -1), sc.Stairs()]
    result = sc.agg(data, np.any)
    assert is_number(result.initial_value)
    assert result.sample([0, 1, 2]).tolist() == [1, 0, 1]
    assert (result + result).sample([0, 1, 2]).tolist() == [2, 0, 2]
    assert (-result).sample([0, 1, 2]).tolist() == [-1, 0, -1]


def test_logical_or_without_step_points_can_be_used():
    # GH231
    result = sc.logical_or([sc.Stairs(initial_value=1), sc.Stairs()])
    s = sc.Stairs.from_values(0, pd.Series([1, 0], index=[1, 2]))
    assert (result + s).identical(s + 1)


def test_sum_after_adding_series_with_different_indexes():
    # GH221
    left = pd.Series([s1(), s2()], index=["a", "b"], dtype="Stairs")
    right = pd.Series([s3(), s4()], index=["b", "c"], dtype="Stairs")
    assert (left + right).sum().identical(s2() + s3())


@pytest.mark.parametrize("name", AGGREGATIONS)
@pytest.mark.parametrize("data", [[], [None, pd.NA]], ids=["empty", "missing"])
def test_aggregation_without_step_functions(name, data):
    # GH221
    with pytest.raises(ValueError, match="no step functions to aggregate"):
        getattr(sc.StairsArray(data), name)()


@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize(
    "initial_values, expected",
    [
        ([4, 1], [5, 2.5, 2.5, 1, 4, 1, 1]),
        ([4, 0], [4, 2, 2, 0, 4, 1, 0]),
        ([4], [4, 4, 4, 4, 4, 1, 1]),
        ([4, np.nan], [np.nan] * 7),
    ],
    ids=str,
)
@pytest.mark.parametrize("name", AGGREGATIONS)
def test_aggregation_without_step_points(name, initial_values, expected, closed):
    # GH226
    data = [sc.Stairs(initial_value=x, closed=closed) for x in initial_values]
    series = pd.Series(data, dtype="Stairs")
    results = [
        getattr(sc, name)(data),
        getattr(sc.StairsArray(data), name)(),
        getattr(sc.StairsArray([None] + data), name)(),
        getattr(series.sc if name.startswith("logical") else series, name)(),
    ]
    for result in results:
        assert result.identical(expected[AGGREGATIONS.index(name)])
        assert result.number_of_steps == 0
        assert result.closed == closed


def test_agg_without_step_points():
    # GH226
    data = [sc.Stairs(initial_value=4), sc.Stairs(initial_value=1)]
    assert sc.agg(data, np.std).identical(1.5)
    assert sc.StairsArray(data).agg(np.std).identical(1.5)


def test_sum_without_step_points_can_be_used():
    # GH226
    s = sc.Stairs(initial_value=4)
    result = sc.sum([s, s])
    assert result.identical(s + s)
    assert result.sample([0, 1]).tolist() == [8, 8]
    assert (result + s1()).identical(s1() + 8)
    assert sc.sum([result, s1()]).identical(s1() + 8)


@pytest.mark.parametrize("name", ["sum", "mean", "median", "min", "max"])
def test_series_aggregation_skipna(name, with_missing):
    # GH221
    series = pd.Series(with_missing, dtype="Stairs")
    assert getattr(series, name)(skipna=False) is pd.NA
    result = getattr(series.dropna(), name)(skipna=False)
    assert result.identical(getattr(sc, name)([s1(), s2()]))


def test_series_sum_min_count(with_missing):
    # GH221
    series = pd.Series(with_missing, dtype="Stairs")
    assert series.sum(min_count=2).identical(s1() + s2())
    assert series.sum(min_count=3) is pd.NA


@pytest.fixture
def frame():
    constant = sc.Stairs(initial_value=4)
    columns = {"a": [s1(), s2()], "b": [None, s3()], "c": [constant, constant]}
    return pd.DataFrame(
        {name: pd.Series(data, dtype="Stairs") for name, data in columns.items()}
    )


# pandas 2.0 always gives object dtype when aggregating the columns of a dataframe
FRAME_RESULT_DTYPE = "Stairs" if PANDAS_VERSION >= (2, 1) else "object"


@pytest.mark.filterwarnings("error")
@pytest.mark.parametrize("use_agg", [False, True], ids=["method", "agg"])
@pytest.mark.parametrize("name", ["sum", "mean", "median", "min", "max"])
def test_dataframe_aggregation(name, use_agg, frame):
    # GH227
    result = frame.agg(name) if use_agg else getattr(frame, name)()
    assert result.dtype == FRAME_RESULT_DTYPE
    assert list(result.index) == ["a", "b", "c"]
    for column in frame:
        assert result[column].identical(getattr(frame[column], name)())


def test_dataframe_agg_list(frame):
    # GH227
    result = frame.agg(["sum", "max"])
    assert result.shape == (2, 3)
    for column in frame:
        assert result.loc["sum", column].identical(frame[column].sum())
        assert result.loc["max", column].identical(frame[column].max())


def test_dataframe_aggregation_with_numbers(frame):
    # GH227
    result = frame.assign(n=[1, 2]).sum()
    assert result["a"].identical(s1() + s2())
    assert result["n"] == 3


@pytest.mark.parametrize("kwargs", [{"skipna": False}, {"min_count": 2}], ids=str)
def test_dataframe_sum_missing_result(kwargs, frame):
    # GH227
    result = frame.sum(**kwargs)
    assert result.dtype == FRAME_RESULT_DTYPE
    assert result.isna().tolist() == [False, True, False]
    assert result["a"].identical(s1() + s2())


UNSUPPORTED = ["std", "var", "sem", "skew", "kurt", "prod", "any", "all"]


def unsupported_message(name):
    return f"^'StairsArray' with dtype Stairs does not support operation '{name}'$"


@pytest.mark.parametrize("use_agg", [False, True], ids=["method", "agg"])
@pytest.mark.parametrize("name", UNSUPPORTED)
def test_unsupported_aggregation(name, use_agg, frame):
    # GH243
    for data in (frame["a"], frame["b"], frame, frame.assign(n=[1, 2])):
        with pytest.raises(TypeError, match=unsupported_message(name)):
            data.agg(name) if use_agg else getattr(data, name)()


@pytest.mark.parametrize(
    "kwargs",
    [{}, {"skipna": False}, {"min_count": 5}, {"keepdims": True}],
    ids=str,
)
@pytest.mark.parametrize("data", [[], [None], [s1()], [s1(), None]], ids=len)
def test_unsupported_reduction_any_data_and_parameters(data, kwargs):
    # GH243
    array = pd.Series(data, dtype="Stairs").array
    with pytest.raises(TypeError, match=unsupported_message("prod")):
        array._reduce("prod", **kwargs)


@pytest.mark.parametrize("name", ["argmax", "argmin"])
def test_dataframe_idxmax_idxmin_unsupported(name, frame):
    # GH243
    with pytest.raises(TypeError, match=unsupported_message(name)):
        getattr(frame, name.replace("arg", "idx"))()


def test_dataframe_agg_list_unsupported(frame):
    # GH243
    with pytest.raises(TypeError, match=unsupported_message("std")):
        frame.agg(["sum", "std"])


@pytest.mark.parametrize("name", ["var", "prod"])
def test_groupby_unsupported_aggregation(name, frame):
    # GH243
    # pandas 2.0 doesn't replace the message
    new_message = PANDAS_VERSION >= (2, 1)
    message = "agg function failed" if new_message else unsupported_message(name)
    with pytest.raises(TypeError, match=message):
        getattr(frame.groupby([0, 0]), name)()


def test_unsupported_aggregation_numeric_only(frame):
    # GH243
    result = frame.assign(n=[1, 3]).prod(numeric_only=True)
    assert result.to_dict() == {"n": 3}


@pytest.mark.parametrize("name", ["sample", "limit"])
@pytest.mark.parametrize("x", [2, [2, 4.5], []], ids=["scalar", "list", "empty"])
def test_sample_limit_missing(name, x, with_missing):
    # GH221
    expected = getattr(sc, name)([s1(), s2()], x)
    expected.index = [1, 3]
    expected = expected.reindex(range(4))
    pd.testing.assert_frame_equal(
        getattr(sc.StairsArray(with_missing), name)(x), expected
    )
    pd.testing.assert_frame_equal(getattr(sc, name)(with_missing, x), expected)
    index = list("abcd")
    series = pd.Series(with_missing, index=index, dtype="Stairs")
    pd.testing.assert_frame_equal(
        getattr(series.sc, name)(x), expected.set_axis(index, axis=0)
    )


@pytest.mark.parametrize("tz", [None, "Australia/Brisbane"])
def test_sample_missing_dates(tz):
    # GH221
    start, x, end = pd.date_range("2020", periods=3, tz=tz)
    for data in ([sc.Stairs(start=start, end=end), None], [None, None]):
        result = sc.sample(data, [x])
        assert list(result.columns) == [x]
        assert result[x].isna().tolist() == [d is None for d in data]


@pytest.mark.parametrize("name", ["corr", "cov"])
def test_corr_cov_missing(name, with_missing):
    # GH221
    where = (-4, 10)
    func = getattr(sc, name)
    expected = func([s1(), s2()], where).set_axis([1, 3], axis=0)
    expected = expected.set_axis([1, 3], axis=1).reindex(range(4), columns=range(4))
    assert expected.notna().sum().sum() == 4
    pd.testing.assert_frame_equal(func(with_missing, where), expected)


def test_plot_missing(with_missing):
    # GH221
    ax = pd.Series(with_missing, index=list("abcd"), dtype="Stairs").sc.plot()
    assert ax.get_legend_handles_labels()[1] == ["b", "d"]


def test_bool_missing(with_missing):
    # GH221
    data = with_missing + [sc.Stairs(initial_value=1)]
    expected = [False] + [bool(s1()), False, bool(s2())] + [bool(data[-1])]
    assert sc.StairsArray(data).bool().tolist() == expected


@pytest.mark.parametrize("missing", [None, pd.NA, np.nan], ids=str)
def test_value_counts(missing):
    # GH249
    a, b = s1(), s2()
    series = pd.Series([b, a, missing, a], dtype="Stairs", name="x")
    result = series.value_counts()
    assert result.index.dtype == "Stairs"
    assert result.index.name == "x"
    assert result.index[0] is a and result.index[1] is b
    assert result.tolist() == [2, 1]
    assert series.array.value_counts().sum() == 3
    assert series.value_counts(normalize=True).tolist() == [2 / 3, 1 / 3]


def test_value_counts_missing_counted_together():
    # GH249
    a = s1()
    array = pd.Series([None, a, pd.NA, np.nan], dtype="Stairs").array
    result = array.value_counts(dropna=False)
    assert result[~result.index.isna()].tolist() == [1]
    assert result[result.index.isna()].tolist() == [3]
    # the array itself isn't changed
    assert array.data[2] is pd.NA


@pytest.mark.parametrize("data", [[], [None], [pd.NA, np.nan]], ids=len)
def test_value_counts_without_step_functions(data):
    # GH249
    series = pd.Series(data, dtype="Stairs")
    result = series.value_counts()
    assert len(result) == 0
    assert result.index.dtype == "Stairs"
    assert series.value_counts(dropna=False).tolist() == ([len(data)] if data else [])


def test_series_describe():
    # GH249
    a, b = s1(), s2()
    result = pd.Series([b, a, None, a], dtype="Stairs").describe()
    assert result.index.tolist() == ["count", "unique", "top", "freq"]
    assert result["top"] is a
    assert result.drop("top").tolist() == [3, 2, 2]


@pytest.mark.parametrize("data", [[], [None]], ids=len)
def test_series_describe_without_step_functions(data):
    # GH249
    result = pd.Series(data, dtype="Stairs").describe()
    assert result[["count", "unique"]].tolist() == [0, 0]
    assert result[["top", "freq"]].isna().all()


def test_dataframe_describe():
    # GH249
    a = s1()
    df = pd.DataFrame({"s": pd.Series([a, a], dtype="Stairs"), "n": [1, 3]})
    result = df.describe(include="all")
    assert result.loc["top", "s"] is a
    assert result.loc["freq", "s"] == 2
    assert result.loc["mean", "n"] == 2
    assert df[["s"]].describe().loc["count", "s"] == 2


def test_groupby_describe():
    # GH249
    a, b = s1(), s2()
    series = pd.Series([a, a, b], dtype="Stairs")
    result = series.groupby([0, 0, 1]).describe()
    assert result["freq"].tolist() == [2, 1]
    assert result["top"].tolist()[1] is b


def copies(*functions, n=30):
    # separate objects, e.g. a, b, a, b...
    return pd.Series([s.copy() for _ in range(n) for s in functions], dtype="Stairs")


def with_duplicated(series):
    # Series.duplicated and Series.drop_duplicates don't use StairsArray.duplicated
    # before pandas 2.2, so they only find some of the duplicates
    return [series.array, series] if PANDAS_VERSION >= (2, 2) else [series.array]


def test_duplicates_identical():
    # GH251
    series = copies(s1(), s2())
    unique = series.unique()
    assert unique.dtype == "Stairs"
    assert unique[0] is series[0] and unique[1] is series[1]
    assert len(unique) == series.nunique() == 2
    for data in with_duplicated(series):
        assert data.duplicated().tolist() == [False] * 2 + [True] * 58
        assert data.duplicated(keep="last").tolist() == [True] * 58 + [False] * 2
        assert data.duplicated(keep=False).all()
    if PANDAS_VERSION >= (2, 2):
        assert series.drop_duplicates().index.tolist() == [0, 1]


def test_factorize_identical():
    # GH251
    series = copies(s1(), s2())
    codes, uniques = pd.factorize(series)
    assert codes.tolist() == [0, 1] * 30
    assert uniques[0] is series[0] and uniques[1] is series[1]


def test_value_counts_describe_mode_identical():
    # GH251
    series = pd.concat([copies(s2(), n=20), copies(s1(), n=30)], ignore_index=True)
    counts = series.value_counts()
    assert counts.tolist() == [30, 20]
    assert counts.index[0] is series[20] and counts.index[1] is series[0]
    result = series.describe()
    assert result.drop("top").tolist() == [50, 2, 30]
    assert result["top"] is series[20]
    assert series.mode().tolist() == [series[20]]


def test_isin_identical():
    # GH251
    series = copies(s1(), s2())
    assert series.isin([s1()]).tolist() == [True, False] * 30
    assert series.isin(copies(s2(), s3())).tolist() == [False, True] * 30
    assert not series.isin([s3(), None, 1, "x"]).any()
    assert not series.isin([]).any()


@pytest.mark.parametrize("missing", [None, pd.NA, np.nan], ids=str)
def test_isin_missing(missing):
    # GH251
    series = pd.Series([s1(), None, pd.NA, np.nan], dtype="Stairs")
    assert series.isin([missing]).tolist() == [False, True, True, True]


def test_groupby_identical():
    # GH251
    df = pd.DataFrame({"s": copies(s1(), s2()), "x": 1, "y": [1, 2] * 30})
    assert df.groupby("s", sort=False)["x"].sum().tolist() == [30, 30]
    assert df.groupby(["s", "y"], sort=False)["x"].sum().tolist() == [30, 30]
    assert df.duplicated().sum() == 58
    assert len(df.drop_duplicates()) == 2


@pytest.mark.parametrize("how", ["inner", "left", "right", "outer"])
def test_merge_identical(how):
    # GH251
    functions = [s1(), s2(), s3(), s4()]
    left = pd.DataFrame({"s": copies(*functions), "x": [1, 2, 3, 4] * 30})
    right = pd.DataFrame({"s": copies(*functions[::-1], n=1), "y": [4, 3, 2, 1]})
    result = left.merge(right, on="s", how=how)
    assert len(result) == 120
    assert (result["x"] == result["y"]).all()


def test_duplicates_missing():
    # GH251
    series = pd.Series([None, s1(), pd.NA, np.nan, s1()], dtype="Stairs")
    assert series.unique().isna().tolist() == [True, False]
    assert series.nunique() == 1
    for data in with_duplicated(series):
        assert data.duplicated().tolist() == [False, False, True, True, True]
    assert pd.factorize(series)[0].tolist() == [-1, 0, -1, -1, 0]
    assert pd.factorize(series, use_na_sentinel=False)[0].tolist() == [0, 1, 0, 0, 1]
    assert series.mode(dropna=False).isna().tolist() == [True]


def timestamps(tz, unit):
    index = pd.DatetimeIndex(["2020-1-1", "2020-1-2"], tz=tz)
    return sc.Stairs().layer(index.as_unit(unit)[:1], index.as_unit(unit)[1:])


@pytest.mark.parametrize(
    "s, other",
    [
        (sc.Stairs().layer(1, 4), sc.Stairs().layer(1.0, 4.0)),
        (sc.Stairs().layer(1, 4), sc.Stairs().layer(1, 4, 2)),
        (sc.Stairs().layer(1, 4), sc.Stairs().layer(1, 5)),
        (sc.Stairs().layer(1, 4), sc.Stairs().layer(1, 3).layer(3, 4)),
        (sc.Stairs().layer(1, 4), sc.Stairs(initial_value=1).layer(1, 4)),
        (sc.Stairs().layer(-0.0, 4), sc.Stairs(initial_value=-0.0).layer(0, 4)),
        (sc.Stairs().layer(1, 4).mask((2, 3)), sc.Stairs().layer(1, 4)),
        (sc.Stairs().layer(1, 4).mask((2, 3)), sc.Stairs().layer(1, 4).mask((2, 3))),
        (sc.Stairs(initial_value=np.nan), sc.Stairs(initial_value=-np.nan)),
        (sc.Stairs(initial_value=1), sc.Stairs(initial_value=1.0)),
        (sc.Stairs(), sc.Stairs().layer(1, 4)),
        (timestamps(None, "ns"), timestamps(None, "ns")),
        (timestamps(None, "ns"), timestamps(None, "us")),
        (timestamps("UTC", "ns"), timestamps("UTC", "ns")),
        (timestamps("UTC", "ns"), timestamps("Asia/Tokyo", "ns")),
        (timestamps("UTC", "ns"), timestamps(None, "ns")),
        (timestamps(None, "ns"), sc.Stairs().layer(1, 4)),
    ],
)
def test_duplicates_same_as_identical(s, other):
    # GH251
    expected = 1 if s.identical(other) else 2
    assert copies(s, other).nunique() == expected


def test_duplicates_closed():
    # GH251
    left, right = s1("left"), s1("right")
    assert left.identical(right)
    series = copies(left, right)
    assert series.nunique() == 2
    assert series.isin([s1("right")]).tolist() == [False, True] * 30
    # closed isn't relevant without step points
    assert copies(sc.Stairs(closed="left"), sc.Stairs(closed="right")).nunique() == 1


def test_duplicates_after_layer():
    # GH251
    a, b = s1(), s1()
    series = pd.Series([a, b], dtype="Stairs")
    assert series.nunique() == 1
    b.layer(1, 2)
    assert series.nunique() == 2
    a.layer(1, 2)
    assert series.nunique() == 1


@pytest.mark.parametrize("name", ["max", "min", "sum", "mean"])
@pytest.mark.parametrize("kwargs", [{}, {"axis": None}, {"axis": 0}, {"axis": -1}])
@pytest.mark.parametrize("missing", [False, True])
def test_numpy_reduction(name, kwargs, missing):
    # GH271
    stairs = [s1(), s2(), sc.Stairs(start=0, end=3)]
    array = sc.StairsArray(stairs + [None] * missing)
    result = getattr(np, name)(array, **kwargs)
    x = np.linspace(-6, 12, 100)
    expected = getattr(np, name)([s(x) for s in stairs], axis=0)
    np.testing.assert_allclose(result(x), expected)
    assert result.identical(getattr(array, name)())
    assert result.identical(getattr(np, name)(pd.Series(array)))


@pytest.mark.parametrize(
    "ufunc, name", [(np.maximum, "max"), (np.minimum, "min"), (np.add, "sum")]
)
def test_numpy_ufunc_reduce(ufunc, name):
    # GH271
    array = sc.StairsArray([s1(), s2()])
    assert ufunc.reduce(array).identical(getattr(array, name)())
    # like pandas, missing values are only skipped by the functions, not by ufuncs
    assert ufunc.reduce(sc.StairsArray([s1(), None])) is pd.NA


def test_numpy_ptp():
    # GH271
    array = sc.StairsArray([s1(), s2()])
    assert np.ptp(array).identical(array.max() - array.min())


@pytest.mark.parametrize("name", ["max", "min", "sum", "mean"])
def test_numpy_reduction_invalid(name):
    # GH271
    array = sc.StairsArray([s1(), s2()])
    func, method = getattr(np, name), getattr(array, name)
    for axis in (1, -2):
        with pytest.raises(ValueError, match="out of bounds"):
            func(array, axis=axis)
    with pytest.raises(ValueError, match="'out' parameter is not supported"):
        func(array, out=np.empty((), dtype=object))
    with pytest.raises(ValueError, match="'keepdims' parameter is not supported"):
        func(array, keepdims=True)
    assert func(array, keepdims=False).identical(method())
    with pytest.raises(TypeError, match="unexpected keyword argument 'other'"):
        method(other=1)
    with pytest.raises(ValueError, match="no step functions to aggregate"):
        func(sc.StairsArray([None]))
