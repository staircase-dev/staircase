import itertools
from decimal import Decimal

import numpy as np
import pandas as pd
import pytest

from staircase import Stairs


def _expand_interval_definition(start, end=None, value=1):
    return start, end, value


def _compare_iterables(it1, it2):
    it1 = [i for i in it1 if i is not None]
    it2 = [i for i in it2 if i is not None]
    if len(it2) != len(it1):
        return False
    for e1, e2 in zip(it1, it2):
        if e1 != e2:
            return False
    return True


def s1(closed="left"):
    int_seq1 = Stairs(initial_value=0, closed=closed)
    int_seq1.layer(1, 10, 2)
    int_seq1.layer(-4, 5, -1.75)
    int_seq1.layer(3, 5, 2.5)
    int_seq1.layer(6, 7, -2.5)
    int_seq1.layer(7, 10, -2.5)
    return int_seq1


def s2():
    int_seq2 = Stairs(initial_value=0)
    int_seq2.layer(1, 7, -2.5)
    int_seq2.layer(8, 10, 5)
    int_seq2.layer(2, 5, 4.5)
    int_seq2.layer(2.5, 4, -2.5)
    int_seq2.layer(-2, 1, -1.75)
    return int_seq2


def s3():  # boolean
    int_seq = Stairs(initial_value=0)
    int_seq.layer(-10, 10, 1)
    int_seq.layer(-8, -7, -1)
    int_seq.layer(-5, -2, -1)
    int_seq.layer(0.5, 1, -1)
    int_seq.layer(3, 3.5, -1)
    int_seq.layer(7, 9.5, -1)
    return int_seq


def s4():  # boolean
    int_seq = Stairs(initial_value=0)
    int_seq.layer(-11, 9, 1)
    int_seq.layer(-9.5, -8, -1)
    int_seq.layer(-7.5, -7, -1)
    int_seq.layer(0, 3, -1)
    int_seq.layer(6, 6.5, -1)
    int_seq.layer(7, 8.5, -1)
    return int_seq


@pytest.fixture
def s1_fix():
    return s1()


@pytest.fixture
def s2_fix():
    return s2()


@pytest.fixture
def s3_fix():
    return s3()


@pytest.fixture
def s4_fix():
    return s4()


def test_init():
    assert Stairs(initial_value=0).identical(Stairs())
    assert Stairs().identical(Stairs(initial_value=0))


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_init2(init_value):
    int_seq = Stairs(initial_value=init_value)
    assert (
        int_seq.number_of_steps == 0
    ), "Initialised Stairs should have exactly one interval"


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_init3(init_value):
    int_seq = Stairs(initial_value=init_value)
    assert (
        len(int_seq.step_points) == 0
    ), "Initialised Stairs should not have any finite interval endpoints"


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_init4(init_value):
    int_seq = Stairs(initial_value=init_value)
    assert (
        int_seq(-1) == init_value
    ), "Initialised Stairs should have initial value everywhere"
    assert (
        int_seq(0) == init_value
    ), "Initialised Stairs should have initial value everywhere"
    assert (
        int_seq(1) == init_value
    ), "Initialised Stairs should have initial value everywhere"


@pytest.mark.parametrize(
    "init_value, added_interval",
    itertools.product(
        [0, 1.25, -1.25],
        [(-2, 1), (3, 5, 2), (1, 5, -1), (-5, -3, 3), (3,), (2, None, 2)],
    ),
)
def test_one_finite_interval(init_value, added_interval):
    e = 0.0001
    int_seq = Stairs(initial_value=init_value)
    int_seq.layer(*added_interval)
    start, end, value = _expand_interval_definition(*added_interval)
    assert int_seq.number_of_steps == 2 - (
        end is None
    ), "One finite interval added to initial infinite interval should result in 3 intervals"
    assert _compare_iterables(
        int_seq.step_points, (start, end)
    ), "Finite endpoints are not what is expected"
    assert (
        int_seq(float("-inf")) == init_value
    ), "Adding finite interval should not change initial value"
    assert int_seq(float("inf")) == init_value + value * (
        end is None
    ), "Adding finite interval should not change final value"
    assert int_seq(start - e) == init_value
    assert int_seq(start) == init_value + value
    assert int_seq(start + e) == init_value + value
    if end is not None:
        assert int_seq(end - e) == init_value + value
        assert int_seq(end) == init_value


@pytest.mark.parametrize(
    "init_value, endpoints, value",
    itertools.product(
        [0, 1.25, -1.25, 2, -2],
        [(-2, 1, 3), (-2, -1, 3), (-3, -2, -1), (1, 2, 3)],
        [-1, 2, 3],
    ),
)
def test_two_adjacent_finite_interval_same_value(init_value, endpoints, value):
    e = 0.0001
    int_seq = Stairs(initial_value=init_value)
    point1, point2, point3 = endpoints
    int_seq.layer(point1, point2, value)
    int_seq.layer(point2, point3, value)
    assert int_seq.number_of_steps == 2, "Expected result to be 3 intervals"
    assert _compare_iterables(
        int_seq.step_points, (point1, point3)
    ), "Finite endpoints are not what is expected"
    assert (
        int_seq(float("-inf")) == init_value
    ), "Adding finite interval should not change initial value"
    assert (
        int_seq(float("inf")) == init_value
    ), "Adding finite interval should not change final value"
    assert int_seq(point1 - e) == init_value
    assert int_seq(point1) == init_value + value
    assert int_seq(point2) == init_value + value
    assert int_seq(point3 - e) == init_value + value
    assert int_seq(point3) == init_value


@pytest.mark.parametrize(
    "init_value, endpoints, value, delta",
    itertools.product(
        [0, 1.25, -1.25, 2, -2],
        [(-2, 1, 3), (-2, -1, 3), (-3, -2, -1), (1, 2, 3)],
        [-1, 2, 4],
        [3, -3, 1.5, -1.5],
    ),
)
def test_two_adjacent_finite_interval_different_value(
    init_value, endpoints, value, delta
):
    e = 0.0001
    int_seq = Stairs(initial_value=init_value)
    point1, point2, point3 = endpoints
    int_seq.layer(point1, point2, value)
    int_seq.layer(point2, point3, value + delta)
    assert int_seq.number_of_steps == 3, "Expected result to be 4 intervals"
    assert _compare_iterables(
        int_seq.step_points, (point1, point2, point3)
    ), "Finite endpoints are not what is expected"
    assert (
        int_seq(float("-inf")) == init_value
    ), "Adding finite interval should not change initial value"
    assert (
        int_seq(float("inf")) == init_value
    ), "Adding finite interval should not change final value"
    assert int_seq(point1 - e) == init_value
    assert int_seq(point1) == init_value + value
    assert int_seq(point2) == init_value + value + delta
    assert int_seq(point3 - e) == init_value + value + delta
    assert int_seq(point3) == init_value


@pytest.mark.parametrize(
    "init_value, endpoints, value, delta",
    itertools.product(
        [0, 1.25, -1.25, 2, -2],
        [(-2, 1, 2, 3), (-3, -2, -1, 3), (-4, -3, -2, -1), (0, 1, 2, 3)],
        [-1, 2, 4],
        [3, -3, 1.5, -1.5],
    ),
)
def test_two_overlapping_finite_interval(init_value, endpoints, value, delta):
    e = 0.0001
    int_seq = Stairs(initial_value=init_value)
    point1, point2, point3, point4 = endpoints
    int_seq.layer(point1, point3, value)
    int_seq.layer(point2, point4, value + delta)
    assert int_seq.number_of_steps == 4, "Expected result to be 5 intervals"
    assert _compare_iterables(
        int_seq.step_points, (point1, point2, point3, point4)
    ), "Finite endpoints are not what is expected"
    assert (
        int_seq(float("-inf")) == init_value
    ), "Adding finite interval should not change initial value"
    assert (
        int_seq(float("inf")) == init_value
    ), "Adding finite interval should not change final value"
    assert int_seq(point1 - e) == init_value
    assert int_seq(point1) == init_value + value
    assert int_seq(point2) == init_value + 2 * value + delta
    assert int_seq(point3 - e) == init_value + 2 * value + delta
    assert int_seq(point3) == init_value + value + delta
    assert int_seq(point4 - e) == init_value + value + delta
    assert int_seq(point4) == init_value


@pytest.mark.parametrize(
    "init_value, endpoints, value, delta",
    itertools.product(
        [0, 1.25, -1.25, 2, -2],
        [(-2, 1, 2, 3), (-3, -2, -1, 3), (-4, -3, -2, -1), (0, 1, 2, 3)],
        [-1, 2, 4],
        [3, -3, 1.5, -1.5],
    ),
)
def test_two_finite_interval_one_subinterval(init_value, endpoints, value, delta):
    e = 0.0001
    int_seq = Stairs(initial_value=init_value)
    point1, point2, point3, point4 = endpoints
    int_seq.layer(point1, point4, value)
    int_seq.layer(point2, point3, value + delta)
    assert int_seq.number_of_steps == 4, "Expected result to be 5 intervals"
    assert _compare_iterables(
        int_seq.step_points, (point1, point2, point3, point4)
    ), "Finite endpoints are not what is expected"
    assert (
        int_seq.initial_value == init_value
    ), "Adding finite interval should not change initial value"
    assert (
        int_seq(float("inf")) == init_value
    ), "Adding finite interval should not change final value"
    assert int_seq(point1 - e) == init_value
    assert int_seq(point1) == init_value + value
    assert int_seq(point2) == init_value + 2 * value + delta
    assert int_seq(point3 - e) == init_value + 2 * value + delta
    assert int_seq(point3) == init_value + value
    assert int_seq(point4 - e) == init_value + value
    assert int_seq(point4) == init_value


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_layer1(init_value):
    intervals_to_add = [(-2, 1), (3, 5), (1, 5), (-5, -3), (None, 0), (0, None)]
    int_seq = Stairs(initial_value=init_value)
    int_seq2 = Stairs(initial_value=init_value)
    for start, end in intervals_to_add:
        int_seq.layer(start, end)
    starts, ends = list(zip(*intervals_to_add))
    starts = [{None: np.nan}.get(x, x) for x in starts]
    ends = [{None: np.nan}.get(x, x) for x in ends]
    int_seq2.layer(starts, ends)
    assert int_seq.identical(int_seq2)
    assert int_seq2.identical(int_seq)


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_layer2(init_value):
    intervals_to_add = [(-2, 1, 1), (3, 5, 2), (1, 5, -1), (-5, -3, 3)]
    int_seq = Stairs(initial_value=init_value)
    int_seq2 = Stairs(initial_value=init_value)
    for interval in intervals_to_add:
        int_seq.layer(*interval)
    starts, ends, values = list(zip(*intervals_to_add))
    int_seq2.layer(starts, ends, values)
    assert int_seq.identical(int_seq2)
    assert int_seq2.identical(int_seq)


def test_layering_index(s1_fix):
    result = Stairs(
        start=pd.Index([1, -4, 3, 6, 7]),
        end=pd.Index([10, 5, 5, 7, 10]),
        value=pd.Index([2, -1.75, 2.5, -2.5, -2.5]),
    )
    assert result.identical(s1_fix)


def test_layering_frame(s1_fix):
    df = pd.DataFrame(
        {
            "start": [1, -4, 3, 6, 7],
            "end": [10, 5, 5, 7, 10],
            "value": [2, -1.75, 2.5, -2.5, -2.5],
        }
    )
    assert Stairs(df, "start", "end", "value").identical(s1_fix)


@pytest.mark.parametrize(
    "start",
    [
        (1, 2),
        (pd.Timestamp("2020-1-1"), pd.Timestamp("2020-1-2")),
        (pd.Timedelta("1hr"), pd.Timedelta("2hr")),
    ],
)
@pytest.mark.parametrize(
    "end",
    [None, []],
)
def test_layering_empty_end(start, end):
    result = Stairs(start=start, end=end)
    expected = pd.Series([1, 2], index=start)
    pd.testing.assert_series_equal(
        result.step_values,
        expected,
        check_names=False,
        check_index_type=False,
        check_dtype=False,
    )
    assert result.initial_value == 0


@pytest.mark.parametrize(
    "end",
    [
        (1, 2),
        (pd.Timestamp("2020-1-1"), pd.Timestamp("2020-1-2")),
        (pd.Timedelta("1hr"), pd.Timedelta("2hr")),
    ],
)
@pytest.mark.parametrize(
    "start",
    [None, []],
)
def test_layering_empty_start(start, end):
    result = Stairs(start=start, end=end)
    expected = pd.Series([1, 0], index=end)
    pd.testing.assert_series_equal(
        result.step_values,
        expected,
        check_names=False,
        check_index_type=False,
        check_dtype=False,
    )
    assert result.initial_value == 2


@pytest.mark.parametrize(
    "closed",
    ["left", "right"],
)
@pytest.mark.parametrize(
    "initial_value",
    [0, -1, 1],
)
def test_from_values(initial_value, closed):
    # this corresponds to the step function produced by S1 method
    values = pd.Series([-1.75, 0.25, 2.75, 2.00, -0.5, 0], index=[-4, 1, 3, 5, 6, 10])
    sf = Stairs.from_values(
        initial_value=initial_value,
        values=values + initial_value,
        closed=closed,
    )
    assert sf.identical(s1(closed) + initial_value)


@pytest.mark.parametrize(
    "index, values",
    [
        ([-np.inf], [0]),
        ([np.inf], [0]),
        ([1, 0], [10, 20]),
        ([0], ["1"]),
        ([], []),
    ],
)
def test_from_values_exception(index, values):
    with pytest.raises(ValueError):
        kwargs = {"dtype": "float64"} if values == [] else {}
        Stairs.from_values(
            initial_value=0,
            values=pd.Series(values, index=index, **kwargs),
            closed="left",
        )


def test_layering_trivial_1(s1_fix):
    assert s1_fix.copy().layer(1, 1).identical(s1_fix)


@pytest.mark.parametrize(
    "start, end",
    [(1, 2), (1, None), (None, 2)],
)
def test_layering_cancels_to_empty(start, end):
    # layering which cancels out all step changes should result in a step function
    # with no step points, and the same values as Stairs()
    s = Stairs().layer(start, end).layer(start, end, -1)
    assert s.identical(Stairs())
    assert s(1.5) == 0
    assert len(s.step_points) == 0


def test_layering_series_with_different_index():
    # GH112
    result = Stairs(
        start=pd.Series([0, 2, 4], index=[0, 2, 4]),
        end=pd.Series([1, 3, 5], index=[1, 3, 5]),
    )
    expected = pd.Series([1, 0, 1, 0, 1, 0])
    pd.testing.assert_series_equal(
        result.step_values,
        expected,
        check_names=False,
        check_index_type=False,
        check_dtype=False,
    )
    assert result.initial_value == 0


@pytest.mark.parametrize(
    "start, end, value, expected_length, longest",
    [
        ([1, 2], [3, 4], [1, 2, 3], 3, 2),
        ([1, 2], [3, 4], [1], 1, 2),
        ([1, 2, 3], [4], [1, 2], 2, 3),
        (1, 2, [1, 2], 2, 1),
        ([1, 2], None, [], 0, 2),
    ],
)
def test_layering_value_length_mismatch(start, end, value, expected_length, longest):
    # GH47
    with pytest.raises(
        ValueError,
        match=(
            rf"Length of 'value' \({expected_length}\) does not match the length of "
            rf"the longest of 'start' and 'end' \({longest}\)"
        ),
    ):
        Stairs().layer(start, end, value)


def test_layering_value_length_padded():
    # GH47 - value must match the longest of start and end, which are padded
    result = Stairs().layer([1, 2], 3, [1, 2])
    assert result.identical(Stairs().layer([1, 2], [3, None], [1, 2]))


@pytest.mark.parametrize("value", [[1, np.nan], [None, 1], pd.Series([1, pd.NA])])
def test_layering_null_value_vector(value):
    # GH47, GH62
    with pytest.raises(
        ValueError, match="The 'value' parameter cannot contain null values."
    ):
        Stairs().layer([1, 2], [3, 4], value)


@pytest.mark.parametrize("value", [np.nan, pd.NA])
@pytest.mark.parametrize("start, end", [(1, 2), (None, 2), (1, None)])
def test_layering_null_value_scalar(start, end, value):
    # GH47 - previously a null value would make the step function null beyond end
    with pytest.raises(ValueError, match="The 'value' parameter cannot be null."):
        Stairs().layer(0, 3).layer(start, end, value)


@pytest.mark.parametrize("null", [np.nan, pd.NA, pd.NaT])
def test_layering_null_scalar_start_end(s1_fix, null):
    # GH47 - null start means -inf, null end means inf
    assert s1_fix.copy().layer(null, 2).identical(s1_fix.copy().layer(None, 2))
    assert s1_fix.copy().layer(2, null).identical(s1_fix.copy().layer(2, None))
    assert Stairs().layer(null, 2).identical(Stairs().layer(None, 2))


def test_layering_null_vector_start_end(s1_fix):
    # GH47 - nulls are ignored when checking the domain of start and end
    result = s1_fix.copy().layer([2, None, np.nan], [None, 8.5, None], [1, 2, 3])
    expected = s1_fix.copy().layer(2, None, 1).layer(None, 8.5, 2).layer(None, None, 3)
    assert result.identical(expected)


@pytest.mark.parametrize(
    "start, end",
    [(1.5, 2), ([1.5], [2]), (np.int64(1), 2.5), ([1, 2.5], [np.float32(3), 4])],
)
def test_layering_int_and_float(s1_fix, start, end):
    # GH47 - int and float are the same domain
    result = s1_fix.copy().layer(start, end)
    assert result(1.75) == s1_fix(1.75) + 1


@pytest.mark.parametrize("start, end", [(0.5, 2), (0, 0.5), (0.5, None), (None, 0.5)])
def test_layering_midpoint_of_consecutive_integers(start, end):
    # GH215 - the step points, 0 and 1, may be stored in a pandas.RangeIndex
    result = Stairs().layer(0, 1).layer(start, end)
    assert result.identical(Stairs().layer([0, start], [1, end]))
    assert result(0.5) == 1 + (end != 0.5)


@pytest.mark.parametrize("stop", [3, 4])
def test_layering_midpoint_of_range_index(stop):
    # GH215
    values = pd.Series([1, 0], index=pd.RangeIndex(0, stop, 2))
    result = Stairs.from_values(0, values).layer(1, None, 5)
    pd.testing.assert_series_equal(
        result.step_changes, pd.Series({0: 1.0, 1: 5.0, 2: -1.0}), check_names=False
    )


def test_layering_after_removing_middle_step_point():
    # GH215
    result = Stairs().layer(0, 1).layer(1, 2, 2).layer(1, None, -1).layer(1, None, 7)
    assert result.step_changes.to_dict() == {0: 1, 1: 7, 2: -2}


@pytest.mark.parametrize(
    "stairs",
    [Stairs().layer([1, 2], [3, 4]), Stairs().layer(None, 3).layer(None, 1)],
)
def test_layering_fractional_value_onto_integer_values(stairs):
    # GH215
    result = stairs.copy().layer(1, 3, 0.5)
    assert result.identical(stairs + Stairs().layer(1, 3, 0.5))


@pytest.mark.parametrize(
    "start, end, start_desc, end_desc",
    [
        (1, pd.Timestamp("2020"), "numeric", "tz-naive datetime"),
        ([1], [pd.Timestamp("2020")], "numeric", "tz-naive datetime"),
        (pd.Timedelta(1), 2, "timedelta", "numeric"),
        (
            pd.Timestamp("2020"),
            [pd.Timestamp("2021", tz="UTC")],
            "tz-naive datetime",
            r"tz-aware datetime \(UTC\)",
        ),
    ],
)
def test_layering_start_end_domain_mismatch(start, end, start_desc, end_desc):
    # GH47
    with pytest.raises(
        TypeError,
        match=(
            "The values of 'start' and 'end' must be in the same domain, but "
            f"'start' is {start_desc} and 'end' is {end_desc}"
        ),
    ):
        Stairs().layer(start, end)


@pytest.mark.parametrize(
    "start, end",
    [
        (pd.Timestamp("2020"), None),
        ([pd.Timestamp("2020")], [pd.Timestamp("2021")]),
        (pd.Timestamp("2020", tz="UTC"), None),
        (None, [pd.Timestamp("2020", tz="UTC")]),
        (pd.Timedelta("1h"), None),
        ([pd.Timedelta("1h")], None),
    ],
)
def test_layering_dates_onto_numeric_raises(s1_fix, start, end):
    # GH47
    with pytest.raises(
        TypeError,
        match=(
            "Cannot layer intervals with .* start/end onto a step function whose "
            r"step points are numeric \(.*\)"
        ),
    ):
        s1_fix.layer(start, end)


def test_layering_frame_column_names(s1_fix):
    # GH47 - strings are accepted as column names when frame is given
    df = pd.DataFrame({"start": [1, 2], "end": [3, None], "value": [1, -1]})
    result = s1_fix.copy().layer("start", "end", "value", frame=df)
    expected = s1_fix.copy().layer([1, 2], [3, None], [1, -1])
    assert result.identical(expected)


_SMALL_DTYPES = ["uint8", "uint16", "uint32", "uint64", "int8", "int16", "int32"]
_NULLABLE_DTYPES = ["UInt8", "UInt64", "Int8"]


def _extreme_values(dtype):
    # the smallest and largest values, except that those of uint64 don't fit in int64
    info = np.iinfo(dtype.lower())
    return [int(info.min), min(int(info.max), 2**40)]


@pytest.mark.parametrize("dtype", _SMALL_DTYPES + _NULLABLE_DTYPES + ["object"])
@pytest.mark.parametrize("start", [[1, 2], [None, 2], None])
@pytest.mark.parametrize(
    "existing",
    [Stairs(), Stairs().layer(0, 9, 3), Stairs().layer(0, 9, 3).mask((5, 6))],
)
def test_layering_small_integer_values(dtype, start, existing):
    # GH261
    if dtype == "object":
        values = [0, 255]
        value = pd.Series([np.uint8(x) for x in values], dtype=object)
    else:
        values = _extreme_values(dtype)
        value = pd.Series(values, dtype=dtype)
    end = [3, 4]
    expected = existing.copy().layer(start, end, values)
    result = existing.copy().layer(start, end, value)
    assert result.identical(expected)
    # later calculations don't overflow either
    assert (-result).identical(-expected)
    assert (result * 300 - 1).identical(expected * 300 - 1)
    assert result.layer(start, end, value).identical(expected.layer(start, end, values))


@pytest.mark.parametrize("dtype", _SMALL_DTYPES)
@pytest.mark.parametrize("start, end", [(1, 3), (None, 3), (1, None), (None, None)])
@pytest.mark.parametrize("vector", [True, False])
def test_layering_small_integer_scalar_value(dtype, start, end, vector):
    # GH261
    if vector:
        start = [start]
    for x in _extreme_values(dtype):
        value = np.dtype(dtype).type(x)
        result = Stairs().layer(start, end, value).layer(start, end, value)
        expected = Stairs().layer(start, end, 2 * x)
        assert result.identical(expected)
        assert (-result).identical(-expected)


def test_layering_unsigned_values_too_large_for_int64():
    # GH261
    result = Stairs().layer([1], [3], np.array([2**63], dtype="uint64"))
    assert result.limit([0, 1, 3]).tolist() == [0, 2.0**63, 0]
    assert (-result).limit([0, 1, 3]).tolist() == [0, -(2.0**63), 0]


@pytest.mark.parametrize(
    "value",
    [
        [True, False],
        np.array([True, False]),
        pd.Series([True, False], dtype="boolean"),
        pd.Series([True, False], dtype=object),
        pd.Series([np.True_, np.False_], dtype=object),
    ],
)
def test_layering_boolean_values(value):
    # GH261
    result = Stairs().layer([1, 2], [3, 4], value)
    assert result.identical(Stairs().layer(1, 3))


@pytest.mark.parametrize("value", [True, np.True_])
@pytest.mark.parametrize("start, end", [(1, 3), ([1, 2], [3, 4]), (None, 3)])
def test_layering_boolean_scalar_value(value, start, end):
    # GH261
    result = Stairs().layer(start, end, value)
    assert result.identical(Stairs().layer(start, end))


@pytest.mark.parametrize("dtype", ["uint8", "bool"])
def test_layering_small_values_from_frame(dtype):
    # GH261
    df = pd.DataFrame({"start": [1, 2], "end": [3, 4], "value": [1, 0]})
    df = df.astype({"value": dtype})
    assert Stairs(df, "start", "end", "value").identical(Stairs().layer(1, 3))


def test_layering_decimal_values():
    # GH261 - objects which aren't integers, floats or booleans don't change
    result = Stairs().layer([1], [2], [Decimal("0.1")])
    assert result.limit([1, 2]).tolist() == [Decimal("0.1"), 0]


def _assert_same_calculations(result, expected):
    def check(func):
        assert func(result).identical(func(expected))

    check(lambda s: s)
    check(lambda s: -s)
    check(lambda s: s * 300 - 1)
    check(lambda s: 1 - s)
    check(lambda s: s + s * 85)
    check(lambda s: s > 1)
    check(lambda s: s == 1)
    check(lambda s: ~s)
    check(lambda s: s.clip(1, 3))
    check(lambda s: s.mask((1, 2)))
    check(lambda s: s.fillna(7))
    check(lambda s: s.copy().layer(1, 3, 0.5))
    for method in ("mean", "integral", "min", "max", "var"):
        assert getattr(result, method)() == getattr(expected, method)()


@pytest.mark.parametrize(
    "dtype",
    _SMALL_DTYPES + ["UInt8", "UInt64", "Int8", "Int64", "Float32", "Float64"],
)
@pytest.mark.parametrize("initial_value", [0, 5, np.nan])
@pytest.mark.parametrize("closed", ["left", "right"])
def test_from_values_dtypes(dtype, initial_value, closed):
    # GH263
    values = pd.Series([3, 1, 100, 0], index=[1, 2, 3, 5])
    result = Stairs.from_values(initial_value, values.astype(dtype), closed=closed)
    expected = Stairs.from_values(initial_value, values, closed=closed)
    _assert_same_calculations(result, expected)


@pytest.mark.parametrize("dtype", ["UInt8", "Int64", "Float64", "boolean"])
def test_from_values_nullable_missing_values(dtype):
    # GH263
    index = [1, 2, 3, 5]
    values = pd.Series([1, None, 1, 0], index=index, dtype="float64")
    result = Stairs.from_values(0, values.astype(dtype))
    _assert_same_calculations(result, Stairs.from_values(0, values))


@pytest.mark.parametrize("dtype", ["bool", "boolean"])
def test_from_values_booleans(dtype):
    # GH263
    values = pd.Series([1, 0, 1, 0], index=[1, 2, 3, 5])
    result = Stairs.from_values(0, values.astype(dtype))
    _assert_same_calculations(result, Stairs.from_values(0, values))


def test_from_values_unsigned_too_large_for_int64():
    # GH263
    result = -Stairs.from_values(
        0, pd.Series([2**63, 0], index=[1, 2], dtype="uint64")
    )
    assert result.limit([0, 1, 2]).tolist() == [0, -(2.0**63), 0]


@pytest.mark.parametrize("dtype", ["uint8", "Int64", "bool"])
def test_from_values_does_not_change_input(dtype):
    # GH263
    values = pd.Series([1, 0], index=[1, 2], dtype=dtype, name="x")
    original = values.copy()
    Stairs.from_values(0, values).layer(1, 2)
    pd.testing.assert_series_equal(values, original)


_SMALL_SCALARS = [
    np.uint8(200),
    np.uint16(65535),
    np.uint64(3),
    np.int8(-128),
    np.int16(-32768),
    np.array(200, dtype="uint8"),
]


@pytest.mark.parametrize("value", _SMALL_SCALARS)
def test_small_integer_initial_value(value):
    # GH263
    values = pd.Series([3, 1], index=[1, 2])
    for result, expected in [
        (Stairs(initial_value=value), Stairs(initial_value=int(value))),
        (Stairs.from_values(value[()], values), Stairs.from_values(int(value), values)),
    ]:
        assert (-result).identical(-expected)
        assert (result * 300).identical(expected * 300)
        assert (result + result).identical(expected + expected)


@pytest.mark.parametrize("value", _SMALL_SCALARS)
@pytest.mark.parametrize(
    "stairs",
    [
        Stairs(initial_value=200),
        Stairs().layer(None, 2, 200),
        Stairs().layer(None, 2, 200).mask((0, 1)),
    ],
)
@pytest.mark.parametrize(
    "func",
    [
        lambda s, x: s + x,
        lambda s, x: x + s,
        lambda s, x: s - x,
        lambda s, x: s.rsubtract(x),
        lambda s, x: s * x,
        lambda s, x: s / x,
        lambda s, x: s > x,
    ],
)
def test_small_integer_operand(value, stairs, func):
    # GH263
    assert func(stairs, value).identical(func(stairs, int(value)))


@pytest.mark.parametrize("value", _SMALL_SCALARS + [True, np.True_])
@pytest.mark.parametrize(
    "stairs",
    [
        Stairs(initial_value=np.nan),
        Stairs().layer(0, 5).mask((None, 2)),
        Stairs().layer(0, 5).mask((1, 2)),
    ],
)
def test_small_integer_fillna(value, stairs):
    # GH263
    result = stairs.fillna(value)
    expected = stairs.fillna(int(value))
    assert (-result).identical(-expected)
    assert (result * 300).identical(expected * 300)


def test_boolean_initial_value():
    # GH263 - np.True_ can't be negated
    assert (-Stairs(initial_value=np.True_)).identical(-1)


_POINT_DTYPES = _SMALL_DTYPES + ["UInt8", "UInt64", "Int8", "Int64", "Float64"]
_POINTS = [10, 20, 100, 120]


def _stairs_with_points(method, dtype, closed="left"):
    points = pd.Series(_POINTS, dtype=dtype)
    start, end = points[::2], points[1::2]
    if method == "layer":
        return Stairs(start=start, end=end, closed=closed)
    if method == "layer undefined":
        return Stairs(closed=closed).mask((50, 60)).layer(start, end)
    if method == "frame":
        df = pd.DataFrame({"start": start.array, "end": end.array})
        return Stairs(df, "start", "end", closed=closed)
    values = pd.Series([1, 0, 1, 0], index=pd.Index(points))
    return Stairs.from_values(0, values, closed=closed)


@pytest.mark.parametrize("dtype", _POINT_DTYPES)
@pytest.mark.parametrize("method", ["layer", "layer undefined", "frame", "from_values"])
@pytest.mark.parametrize("closed", ["left", "right"])
def test_step_point_dtypes(dtype, method, closed):
    # GH265
    result = _stairs_with_points(method, dtype, closed)
    expected_dtype = "float64" if dtype == "Float64" else "int64"
    expected = _stairs_with_points(method, expected_dtype, closed)
    other = Stairs(start=15, end=300, value=2, closed=closed)
    for func in [
        lambda s: s,
        lambda s: s.shift(100),
        lambda s: s.shift(-15),
        lambda s: s.diff(100),
        lambda s: s + other,
        lambda s: s > other,
        lambda s: s & other,
        lambda s: s.mask((-5, 15)),
        lambda s: s.clip(-5, 300),
        lambda s: s.mask((12, 110)).fillna("ffill"),
        lambda s: s.copy().layer(-5, 300),
        lambda s: s.copy().layer([-5], [300]),
    ]:
        assert func(result).identical(func(expected))
    pd.testing.assert_series_equal(
        result.rolling_mean((-60, 60)), expected.rolling_mean((-60, 60))
    )
    for func in [
        lambda s: s.mean(),
        lambda s: s.integral(),
        lambda s: s.cov(other, where=(0, 400), lag=200),
        lambda s: s.corr(s, lag=100, clip="post"),
    ]:
        assert func(result) == func(expected)


@pytest.mark.parametrize("dtype", ["UInt8", "Int64", "Float64"])
def test_layering_nullable_missing_points(dtype):
    # GH265
    start = pd.Series([None, 100], dtype=dtype)
    end = pd.Series([20, None], dtype=dtype)
    result = Stairs().layer(start, end)
    expected = Stairs().layer([None, 100], [20, None])
    assert result.identical(expected)
    assert result.shift(-200).identical(expected.shift(-200))
    assert (result > 0.5).identical(expected > 0.5)


@pytest.mark.parametrize("dtype", ["uint64", "UInt64"])
def test_step_points_too_large_for_int64(dtype):
    # GH265 - these would be equal if converted to floats
    points = [2**63, 2**63 + 1]
    values = pd.Series([1, 0], index=pd.Index(points, dtype=dtype))
    for result in [
        Stairs.from_values(0, values),
        Stairs().layer(*(pd.Series([x], dtype=dtype) for x in points)),
    ]:
        assert result.step_points.tolist() == points


@pytest.mark.parametrize("dtype", ["uint8", "uint16", "int8"])
def test_small_integer_lag_and_window(dtype):
    # GH265
    def small(*args):
        return [np.dtype(dtype).type(x) for x in args]

    s1 = Stairs().layer([10, 100], [20, 120])
    s2 = Stairs().layer([5, 60], [30, 90], [1, 3])
    lag = -50 if dtype == "int8" else 50
    (small_lag,) = small(lag)
    for clip in ("pre", "post"):
        for where, small_where in [((0, 120), small(0, 120)), ((None, None),) * 2]:
            for method in ("cov", "corr"):
                result = getattr(s1, method)(s2, small_where, small_lag, clip)
                expected = getattr(s1, method)(s2, where, lag, clip)
                assert result == pytest.approx(expected, nan_ok=True)
    pd.testing.assert_series_equal(
        s1.rolling_mean(small(5, 120), where=small(0, 110)),
        s1.rolling_mean((5, 120), where=(0, 110)),
    )
    pd.testing.assert_series_equal(
        s1.rolling_mean((-60, 60), where=small(0, 110)),
        s1.rolling_mean((-60, 60), where=(0, 110)),
    )


@pytest.mark.parametrize("infinity", [np.inf, -np.inf])
def test_from_values_infinite_values(infinity):
    # GH265
    values = pd.Series([1, infinity, 2], index=[1, 2, 3])
    with pytest.warns(UserWarning, match="converted to NaN"):
        result = Stairs.from_values(0, values)
    assert result.identical(Stairs.from_values(0, values.where(np.isfinite(values))))
    assert values[2] == infinity


@pytest.mark.parametrize("dtype", ["int64", "float64"])
def test_from_values_series_changed_afterwards(dtype):
    # GH265
    values = pd.Series([1, 2], index=[1, 2], dtype=dtype)
    result = Stairs.from_values(0, values)
    values.iloc[0] = 9
    assert result.limit([1, 2]).tolist() == [1, 2]


@pytest.mark.parametrize("initial_value", [np.True_, np.False_])
def test_from_values_boolean_initial_value(initial_value):
    # GH265
    values = pd.Series([3, 1], index=[1, 2])
    result = Stairs.from_values(initial_value, values)
    assert (-result).identical(-Stairs.from_values(int(initial_value), values))
