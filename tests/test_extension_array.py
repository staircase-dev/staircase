import io
import operator

import numpy as np
import pandas as pd
import pytest

import staircase as sc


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
    assert_elements(getattr(arr, name)(s3()), [func(s1(), s3()), None])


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
