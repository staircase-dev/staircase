import operator
from datetime import datetime

import numpy as np
import pandas as pd
import pytest
import pytz

from staircase import Stairs
from staircase.constants import inf
from staircase.core.exceptions import ClosedMismatchError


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


def s1(date_func, closed="left"):
    int_seq1 = Stairs(initial_value=0, closed=closed)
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


def s2(date_func, closed="left"):
    int_seq2 = Stairs(initial_value=0, closed=closed)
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


def test_eq():
    assert Stairs(initial_value=3) == 3


def test_ne(date_func):
    assert s1(date_func) != 3


# Values of the step functions, writing day n for 2020-01-n:
#
#   interval       s1     s2     s1 vs s2
#   < 1            0      0      ==
#   [1, 2)         2     -2.5    >
#   [2, 2.5)       2      2      ==
#   [2.5, 3)       2     -0.5    >
#   [3, 4)         4.5   -0.5    >
#   [4, 5)         4.5    2      >
#   [5, 6)         2     -2.5    >
#   [6, 7)        -0.5   -2.5    >
#   [7, 8)        -0.5    0      <
#   [8, 10)       -0.5    5      <
#   >= 10          0      0      ==


def assert_relational_result(result, initial_value, step_changes, date_func):
    expected_step_changes = pd.Series(
        {
            timestamp(ts, date_func=date_func): delta
            for ts, delta in step_changes.items()
        },
        dtype="float64",
    )
    assert result.initial_value == initial_value
    pd.testing.assert_series_equal(
        result.step_changes,
        expected_step_changes,
        check_names=False,
        check_index_type=False,
    )
    assert_expected_type(result, date_func)


@pytest.mark.parametrize("use_method", [False, True])
def test_lt(date_func, use_method):
    if use_method:
        result = s1(date_func).lt(s2(date_func))
    else:
        result = s1(date_func) < s2(date_func)
    assert_relational_result(
        result,
        0,
        {
            "2020-01-07 00:00:00": 1,
            "2020-01-10 00:00:00": -1,
        },
        date_func,
    )


@pytest.mark.parametrize("use_method", [False, True])
def test_gt(date_func, use_method):
    if use_method:
        result = s1(date_func).gt(s2(date_func))
    else:
        result = s1(date_func) > s2(date_func)
    assert_relational_result(
        result,
        0,
        {
            "2020-01-01 00:00:00": 1,
            "2020-01-02 00:00:00": -1,
            "2020-01-02 12:00:00": 1,
            "2020-01-07 00:00:00": -1,
        },
        date_func,
    )


@pytest.mark.parametrize("use_method", [False, True])
def test_le(date_func, use_method):
    if use_method:
        result = s1(date_func).le(s2(date_func))
    else:
        result = s1(date_func) <= s2(date_func)
    assert_relational_result(
        result,
        1,
        {
            "2020-01-01 00:00:00": -1,
            "2020-01-02 00:00:00": 1,
            "2020-01-02 12:00:00": -1,
            "2020-01-07 00:00:00": 1,
        },
        date_func,
    )


@pytest.mark.parametrize("use_method", [False, True])
def test_ge(date_func, use_method):
    if use_method:
        result = s1(date_func).ge(s2(date_func))
    else:
        result = s1(date_func) >= s2(date_func)
    assert_relational_result(
        result,
        1,
        {
            "2020-01-07 00:00:00": -1,
            "2020-01-10 00:00:00": 1,
        },
        date_func,
    )


@pytest.mark.parametrize("use_method", [False, True])
def test_eq_stairs(date_func, use_method):
    if use_method:
        result = s1(date_func).eq(s2(date_func))
    else:
        result = s1(date_func) == s2(date_func)
    assert_relational_result(
        result,
        1,
        {
            "2020-01-01 00:00:00": -1,
            "2020-01-02 00:00:00": 1,
            "2020-01-02 12:00:00": -1,
            "2020-01-10 00:00:00": 1,
        },
        date_func,
    )


@pytest.mark.parametrize("use_method", [False, True])
def test_ne_stairs(date_func, use_method):
    if use_method:
        result = s1(date_func).ne(s2(date_func))
    else:
        result = s1(date_func) != s2(date_func)
    assert_relational_result(
        result,
        0,
        {
            "2020-01-01 00:00:00": 1,
            "2020-01-02 00:00:00": -1,
            "2020-01-02 12:00:00": 1,
            "2020-01-10 00:00:00": -1,
        },
        date_func,
    )


# s1 compared with the scalar 2.  s1 is 0 before day 1, 2 on [1, 3),
# 4.5 on [3, 5), 2 on [5, 6), -0.5 on [6, 10) and 0 from day 10.
@pytest.mark.parametrize(
    "op, reflected_op, initial_value, step_changes",
    [
        (
            operator.lt,
            operator.gt,
            1,
            {"2020-01-01": -1, "2020-01-06": 1},
        ),
        (
            operator.gt,
            operator.lt,
            0,
            {"2020-01-03": 1, "2020-01-05": -1},
        ),
        (
            operator.le,
            operator.ge,
            1,
            {"2020-01-03": -1, "2020-01-05": 1},
        ),
        (
            operator.ge,
            operator.le,
            0,
            {"2020-01-01": 1, "2020-01-06": -1},
        ),
        (
            operator.eq,
            operator.eq,
            0,
            {"2020-01-01": 1, "2020-01-03": -1, "2020-01-05": 1, "2020-01-06": -1},
        ),
        (
            operator.ne,
            operator.ne,
            1,
            {"2020-01-01": -1, "2020-01-03": 1, "2020-01-05": -1, "2020-01-06": 1},
        ),
    ],
)
@pytest.mark.parametrize("scalar_first", [False, True])
def test_relational_scalar(
    date_func, op, reflected_op, initial_value, step_changes, scalar_first
):
    if scalar_first:
        # e.g. 2 > s1 is equivalent to s1 < 2
        result = reflected_op(2, s1(date_func))
    else:
        result = op(s1(date_func), 2)
    assert_relational_result(result, initial_value, step_changes, date_func)


RELATIONAL_OPS = [
    operator.eq,
    operator.ne,
    operator.lt,
    operator.gt,
    operator.le,
    operator.ge,
]


@pytest.mark.parametrize("op", RELATIONAL_OPS)
@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize(
    "operands",
    [("stairs", "stairs"), ("stairs", "scalar"), ("scalar", "stairs")],
)
def test_closed_binary_ops(date_func, op, closed, operands):
    operand_dict = {
        "stairs": s1(date_func, closed=closed),
        "scalar": 1,
    }
    if operands == ("stairs", "stairs"):
        operand0, operand1 = operand_dict["stairs"], s2(date_func, closed=closed)
    else:
        operand0, operand1 = operand_dict[operands[0]], operand_dict[operands[1]]
    result = op(operand0, operand1)
    assert result.closed == closed
    assert_expected_type(result, date_func)


@pytest.mark.parametrize("op", RELATIONAL_OPS)
@pytest.mark.parametrize("closed", [("left", "right"), ("right", "left")])
def test_closed_binary_ops_mismatch(date_func, op, closed):
    stairs1 = s1(date_func, closed=closed[0])
    stairs2 = s2(date_func, closed=closed[1])
    with pytest.raises(ClosedMismatchError):
        op(stairs1, stairs2)


@pytest.mark.parametrize("op", RELATIONAL_OPS)
@pytest.mark.parametrize("nan_pos", ["first", "second"])
def test_binary_ops_with_nan(date_func, op, nan_pos):
    # GH109
    stairs = s1(date_func)
    operands = (np.nan, stairs) if nan_pos == "first" else (stairs, np.nan)
    result = op(*operands)
    assert result._data is None, "wrong internal representation in resulting Stairs"
    assert np.isnan(result.initial_value)
