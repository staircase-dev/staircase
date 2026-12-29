import operator
from datetime import datetime

import numpy as np
import pandas as pd
import pytest
import pytz

from staircase import Stairs
from staircase.core.ops.common import ClosedMismatchError


def pytest_generate_tests(metafunc):
    if "date_func" in metafunc.fixturenames:
        metafunc.parametrize(
            "date_func",
            [
                "pandas",
                "pydatetime",
                "numpy",
                "pandas_tz",
                "pydatetime_tz",
                "pandas_timedelta",
                "pytimedelta",
                "numpy_timedelta",
            ],
            indirect=True,
        )


@pytest.fixture
def date_func(request):
    # returns a func which takes a pandas timestamp
    if request.param == "pandas":
        return lambda x: x
    elif request.param == "pydatetime":
        return pd.Timestamp.to_pydatetime
    elif request.param == "numpy":
        return pd.Timestamp.to_datetime64
    elif request.param == "pandas_tz":
        return lambda ts: pd.Timestamp.tz_localize(
            ts, pytz.timezone("Australia/Sydney")
        )
    elif request.param == "pydatetime_tz":
        return lambda ts: (
            pd.Timestamp.tz_localize(
                ts, pytz.timezone("Australia/Sydney")
            ).to_pydatetime()
        )
    elif request.param == "pandas_timedelta":
        return lambda ts: ts - pd.Timestamp(2019, 12, 31)
    elif request.param == "pytimedelta":
        return lambda ts: (ts - pd.Timestamp(2019, 12, 31)).to_pytimedelta()
    elif request.param == "numpy_timedelta":
        return lambda ts: (ts - pd.Timestamp(2019, 12, 31)).to_timedelta64()
    else:
        assert False, "should not happen"


def timestamp(*args, date_func, **kwargs):
    ts = pd.Timestamp(*args, **kwargs)
    return date_func(ts)


def assert_expected_type(stairs, date_func):
    if stairs._data is None:
        return
    example_type = timestamp(2020, 1, 1, date_func=date_func)
    try:  # TODO this is a hack
        example_type = pd.Timedelta(example_type)
    except:  # noqa
        example_type = pd.Timestamp(
            example_type
        )  # pandas natively converts datetimes to timestamps
    assert all(
        [type(example_type) is type(x) for x in stairs._data.index]
    ), "Unexpected type in step points"
    if isinstance(example_type, (pd.Timestamp, datetime)):
        assert all(
            [example_type.tzinfo == x.tzinfo for x in stairs._data.index]
        ), "Unexpected timezone in step points"


def _compare_iterables(it1, it2):
    it1 = [i for i in it1 if i is not None]
    it2 = [i for i in it2 if i is not None]
    for e1, e2 in zip(it1, it2):
        if e1 != e2:
            return False
    return True


def s1(date_func):
    int_seq1 = Stairs(initial_value=0)
    int_seq1.layer(
        timestamp(2020, 1, 1, date_func=date_func),
        timestamp(2020, 1, 10, date_func=date_func),
        2,
    )
    int_seq1.layer(
        timestamp(2020, 1, 3, date_func=date_func),
        timestamp(2020, 1, 5, date_func=date_func),
        2.5,
    )
    int_seq1.layer(
        timestamp(2020, 1, 6, date_func=date_func),
        timestamp(2020, 1, 7, date_func=date_func),
        -2.5,
    )
    int_seq1.layer(
        timestamp(2020, 1, 7, date_func=date_func),
        timestamp(2020, 1, 10, date_func=date_func),
        -2.5,
    )
    return int_seq1


def s2(date_func):
    int_seq2 = Stairs(initial_value=0)
    int_seq2.layer(
        timestamp(2020, 1, 1, date_func=date_func),
        timestamp(2020, 1, 7, date_func=date_func),
        -2.5,
    )
    int_seq2.layer(
        timestamp(2020, 1, 8, date_func=date_func),
        timestamp(2020, 1, 10, date_func=date_func),
        5,
    )
    int_seq2.layer(
        timestamp(2020, 1, 2, date_func=date_func),
        timestamp(2020, 1, 5, date_func=date_func),
        4.5,
    )
    int_seq2.layer(
        timestamp(2020, 1, 2, 12, date_func=date_func),
        timestamp(2020, 1, 4, date_func=date_func),
        -2.5,
    )
    return int_seq2


def s3(date_func):  # boolean
    int_seq = Stairs(initial_value=0)
    int_seq.layer(
        timestamp(2020, 1, 10, date_func=date_func),
        timestamp(2020, 1, 30, date_func=date_func),
        1,
    )
    int_seq.layer(
        timestamp(2020, 1, 12, date_func=date_func),
        timestamp(2020, 1, 13, date_func=date_func),
        -1,
    )
    int_seq.layer(
        timestamp(2020, 1, 15, date_func=date_func),
        timestamp(2020, 1, 18, date_func=date_func),
        -1,
    )
    int_seq.layer(
        timestamp(2020, 1, 20, 12, date_func=date_func),
        timestamp(2020, 1, 21, date_func=date_func),
        -1,
    )
    int_seq.layer(
        timestamp(2020, 1, 23, date_func=date_func),
        timestamp(2020, 1, 23, 12, date_func=date_func),
        -1,
    )
    int_seq.layer(
        timestamp(2020, 1, 27, date_func=date_func),
        timestamp(2020, 1, 29, 12, date_func=date_func),
        -1,
    )
    return int_seq


def s4(date_func):  # boolean
    int_seq = Stairs(initial_value=0)
    int_seq.layer(
        timestamp(2020, 1, 9, date_func=date_func),
        timestamp(2020, 1, 29, date_func=date_func),
        1,
    )
    int_seq.layer(
        timestamp(2020, 1, 10, 12, date_func=date_func),
        timestamp(2020, 1, 12, date_func=date_func),
        -1,
    )
    int_seq.layer(
        timestamp(2020, 1, 12, 12, date_func=date_func),
        timestamp(2020, 1, 13, date_func=date_func),
        -1,
    )
    int_seq.layer(
        timestamp(2020, 1, 20, date_func=date_func),
        timestamp(2020, 1, 23, date_func=date_func),
        -1,
    )
    int_seq.layer(
        timestamp(2020, 1, 26, date_func=date_func),
        timestamp(2020, 1, 26, 12, date_func=date_func),
        -1,
    )
    int_seq.layer(
        timestamp(2020, 1, 27, date_func=date_func),
        timestamp(2020, 1, 28, 12, date_func=date_func),
        -1,
    )
    return int_seq


@pytest.fixture
def s1_fix(date_func):
    return s1(date_func)


@pytest.fixture
def s2_fix(date_func):
    return s2(date_func)


@pytest.fixture
def s3_fix(date_func):
    return s3(date_func)


@pytest.fixture
def s4_fix(date_func):
    return s4(date_func)


def assert_step_values(result, expected_step_values, date_func, initial_value=0):
    # expected_step_values: dict of timestamp string -> value
    assert result.initial_value == initial_value
    expected = pd.Series(
        {
            timestamp(ts, date_func=date_func): value
            for ts, value in expected_step_values.items()
        },
        dtype="float64",
    )
    pd.testing.assert_series_equal(
        result.step_values,
        expected,
        check_names=False,
        check_index_type=False,
    )
    assert_expected_type(result, date_func)


@pytest.mark.parametrize(
    "op, scalar, expected",
    [
        (operator.and_, 1, "same"),
        (operator.and_, 0, 0),
        (operator.and_, np.nan, np.nan),
        (operator.or_, 1, 1),
        (operator.or_, 0, "same"),
        (operator.or_, np.nan, np.nan),
        (operator.xor, 1, "inverted"),
        (operator.xor, 0, "same"),
        (operator.xor, np.nan, np.nan),
    ],
)
@pytest.mark.parametrize(
    "reflected", [False, True], ids=["stairs_op_scalar", "scalar_op_stairs"]
)
def test_logical_ops_with_scalar(s3_fix, date_func, op, scalar, expected, reflected):
    operands = (scalar, s3_fix) if reflected else (s3_fix, scalar)
    result = op(*operands)
    if expected == "same":
        expected = s3_fix
    elif expected == "inverted":
        expected = ~s3_fix
    assert result.identical(expected)
    assert_expected_type(result, date_func)


def test_logical_xor_stairs_self(s3_fix):
    assert (s3_fix ^ s3_fix).identical(0)


def test_logical_xor_stairs_inverse(s3_fix):
    assert (s3_fix ^ ~s3_fix).identical(1)


def test_make_boolean(s2_fix, date_func):
    result = s2_fix.make_boolean()
    assert_step_values(
        result,
        {
            "2020-01-01": 1,
            "2020-01-07": 0,
            "2020-01-08": 1,
            "2020-01-10": 0,
        },
        date_func,
    )


def test_invert(s2_fix, date_func):
    result = ~s2_fix
    assert_step_values(
        result,
        {
            "2020-01-01": 0,
            "2020-01-07": 1,
            "2020-01-08": 0,
            "2020-01-10": 1,
        },
        date_func,
        initial_value=1,
    )
    assert s2_fix.invert().identical(result)


def test_and(s3_fix, s4_fix, date_func):
    result = s3_fix & s4_fix
    assert_step_values(
        result,
        {
            "2020-01-10": 1,
            "2020-01-10 12:00": 0,
            "2020-01-13": 1,
            "2020-01-15": 0,
            "2020-01-18": 1,
            "2020-01-20": 0,
            "2020-01-23 12:00": 1,
            "2020-01-26": 0,
            "2020-01-26 12:00": 1,
            "2020-01-27": 0,
        },
        date_func,
    )


def test_or(s3_fix, s4_fix, date_func):
    result = s3_fix | s4_fix
    assert_step_values(
        result,
        {
            "2020-01-09": 1,
            "2020-01-12 12:00": 0,
            "2020-01-13": 1,
            "2020-01-20 12:00": 0,
            "2020-01-21": 1,
            "2020-01-27": 0,
            "2020-01-28 12:00": 1,
            "2020-01-29": 0,
            "2020-01-29 12:00": 1,
            "2020-01-30": 0,
        },
        date_func,
    )


def test_xor(s3_fix, s4_fix, date_func):
    result = s3_fix ^ s4_fix
    assert_step_values(
        result,
        {
            "2020-01-09": 1,
            "2020-01-10": 0,
            "2020-01-10 12:00": 1,
            "2020-01-12 12:00": 0,
            "2020-01-15": 1,
            "2020-01-18": 0,
            "2020-01-20": 1,
            "2020-01-20 12:00": 0,
            "2020-01-21": 1,
            "2020-01-23 12:00": 0,
            "2020-01-26": 1,
            "2020-01-26 12:00": 0,
            "2020-01-28 12:00": 1,
            "2020-01-29": 0,
            "2020-01-29 12:00": 1,
            "2020-01-30": 0,
        },
        date_func,
    )


def _closed_stairs(closed, date_func):
    return Stairs(closed=closed).layer(
        timestamp(2020, 1, 1, date_func=date_func),
        timestamp(2020, 1, 2, date_func=date_func),
    )


@pytest.mark.parametrize("op", [operator.and_, operator.or_, operator.xor])
@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize(
    "operands",
    [("stairs", "stairs"), ("stairs", "scalar"), ("scalar", "stairs")],
)
def test_closed_binary_ops(date_func, op, closed, operands):
    operand_dict = {"stairs": _closed_stairs(closed, date_func), "scalar": 1}
    result = op(operand_dict[operands[0]], operand_dict[operands[1]])
    assert result.closed == closed


@pytest.mark.parametrize("op", [operator.and_, operator.or_, operator.xor])
def test_closed_mismatch_binary_ops(date_func, op):
    with pytest.raises(ClosedMismatchError):
        op(_closed_stairs("left", date_func), _closed_stairs("right", date_func))


@pytest.mark.parametrize("op", [operator.and_, operator.or_, operator.xor])
@pytest.mark.parametrize("nan_pos", ["first", "second"])
def test_binary_ops_with_nan(s1_fix, op, nan_pos):
    # GH109
    operands = (np.nan, s1_fix) if nan_pos == "first" else (s1_fix, np.nan)
    result = op(*operands)
    assert result._data is None, "wrong internal representation in resulting Stairs"
    assert np.isnan(result.initial_value)
