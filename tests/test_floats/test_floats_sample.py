import numpy as np
import pandas as pd
import pytest

from staircase import Stairs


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


@pytest.mark.parametrize(
    "x, kwargs, expected_val",
    [
        (
            [-4, -2, 1, 3],
            {"side": "right"},
            np.array([-1.75, -1.75, 0.25, 2.75]),
        ),
        (
            [-4, -2, 1, 3],
            {"side": "right"},
            np.array([-1.75, -1.75, 0.25, 2.75]),
        ),
        (
            [-4, -2, 1, 3],
            {"side": "left"},
            np.array([0.0, -1.75, -1.75, 0.25]),
        ),
    ],
)
def test_s1_limit(s1_fix, x, kwargs, expected_val):
    assert np.array_equal(s1_fix.limit(x, **kwargs), expected_val)


def test_limit_side_defaults_to_right(s1_fix):
    # GH204
    x = [-4, 1, 3, 5, 6]
    assert np.array_equal(s1_fix.limit(x), s1_fix.limit(x, side="right"))
    assert not np.array_equal(s1_fix.limit(x), s1_fix.limit(x, side="left"))


def test_limit_invalid_side(s1_fix):
    with pytest.raises(ValueError, match="'side' must be 'left' or 'right', got 'up'"):
        s1_fix.limit(1, side="up")


@pytest.mark.parametrize("method", ["limit", "sample"])
@pytest.mark.parametrize(
    "x, index",
    [
        (2, [2]),
        ([2], [2]),
        ([2, 4], [2, 4]),
        (np.array([2, 4]), [2, 4]),
        (pd.Series([2, 4], index=[7, 8]), [2, 4]),
        (pd.Index([2, 4]), [2, 4]),
    ],
)
@pytest.mark.parametrize(
    "stairs, value",
    [
        (Stairs().layer(1, 5, 3), 3),
        (Stairs(initial_value=1.5), 1.5),
        (Stairs(initial_value=np.nan), np.nan),
    ],
)
def test_include_index(method, x, index, stairs, value):
    # GH204
    kwargs = {"side": "right"} if method == "limit" else {}
    result = getattr(stairs, method)(x, include_index=True, **kwargs)
    expected = pd.Series([value] * len(index), index=index)
    pd.testing.assert_series_equal(result, expected, check_dtype=False)


@pytest.mark.parametrize("method", ["limit", "sample"])
@pytest.mark.parametrize("x", [[], (), np.array([]), pd.Series([], dtype="float64")])
@pytest.mark.parametrize(
    "stairs",
    [
        Stairs(),
        Stairs().layer(1, 3),
        Stairs().layer(pd.Timestamp("2020"), pd.Timestamp("2021")),
        Stairs().layer(pd.Timestamp("2020", tz="UTC")),
        Stairs().layer(pd.Timedelta(1, "h")),
    ],
)
def test_no_points(method, x, stairs):
    # GH209
    result = getattr(stairs, method)(x)
    assert isinstance(result, np.ndarray)
    assert result.shape == (0,)
    assert result.dtype == "float64"
    result = getattr(stairs, method)(x, include_index=True)
    assert isinstance(result, pd.Series)
    assert result.empty
