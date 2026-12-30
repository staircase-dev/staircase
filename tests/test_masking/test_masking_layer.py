import numpy as np
import pandas as pd
import pytest

import staircase as sc
from staircase import Stairs

ORIGIN = pd.Timestamp("2020-01-01")

DOMAINS = {
    "numeric": lambda x: x,
    "datetime": lambda x: ORIGIN + pd.Timedelta(x, "h"),
    "tz-aware": lambda x: ORIGIN.tz_localize("Australia/Sydney") + pd.Timedelta(x, "h"),
    "timedelta": lambda x: pd.Timedelta(x, "h"),
}


@pytest.fixture(params=DOMAINS)
def point(request):
    return DOMAINS[request.param]


def _undefined_outside(point, closed="left"):
    # undefined before 2, 1 on [2, 4), 3 on [4, 8), undefined after 8
    s = Stairs(closed=closed).layer(point(0), point(10)).layer(point(4), point(10), 2)
    return s.clip(point(2), point(8))


def _undefined_between(point, closed="left"):
    # 0 before 0, 1 on [0, 2), undefined on [2, 6), 1 on [6, 10), 0 after 10
    s = Stairs(closed=closed).layer(point(0), point(10))
    return s.mask((point(2), point(6)))


@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("vector", [False, True])
@pytest.mark.parametrize(
    "start, end",
    [
        (3, 5),  # over defined and maybe undefined parts
        (2, 8),  # the bounds of an undefined part
        (-2, 12),
        (3, 4),
        (9, 11),
        (None, 5),
        (5, None),
        (None, None),
    ],
)
@pytest.mark.parametrize("make", [_undefined_outside, _undefined_between])
def test_layer_undefined_parts(point, make, start, end, vector, closed):
    # GH253
    s = make(point, closed)
    start, end = (None if x is None else point(x) for x in (start, end))
    expected = s + Stairs(closed=closed).layer(start, end, 2)
    result = s.layer([start], [end], [2]) if vector else s.layer(start, end, 2)
    assert result is s
    assert result.identical(expected)
    assert result.closed == closed
    np.testing.assert_array_equal(result.step_points, expected.step_points)


@pytest.mark.parametrize("vector", [False, True])
def test_layer_undefined_parts_values(vector):
    # GH253
    s = Stairs().clip(0, 8)
    s = s.layer([-2], [5], [2]) if vector else s.layer(-2, 5, 2)
    expected = pd.Series([2.0, 0.0, np.nan], index=[0, 5, 8])
    pd.testing.assert_series_equal(
        s.step_values, expected, check_names=False, check_index_type=False
    )
    assert np.isnan(s.initial_value)


def test_layer_undefined_parts_several_intervals():
    # GH253
    s = _undefined_between(DOMAINS["numeric"])
    expected = s + Stairs().layer([1, 3, 7], [4, 5, None], [1, 2, 3])
    assert s.layer([1, 3, 7], [4, 5, None], [1, 2, 3]).identical(expected)


def test_layer_undefined_parts_cancels_out():
    # GH253
    s = _undefined_outside(DOMAINS["numeric"])
    original = s.copy()
    s.layer(3, 5, 2).layer([3], [5], [-2])
    assert s.identical(original)
    np.testing.assert_array_equal(s.step_points, original.step_points)


def test_layer_undefined_parts_clears_cache():
    # GH253
    s = Stairs().layer(0, 4).clip(0, 4)
    assert s.mean() == 1
    assert s.max() == 1
    s.layer(0, 2, 2)
    assert s.mean() == 2
    assert s.max() == 3


def test_layer_undefined_parts_finer_points():
    # GH253, integers and timestamps with a coarser resolution than the new points
    s = Stairs().layer(0, 10).clip(0, 8).layer(0.5, 1.5)
    assert s([0, 1, 2, 9]).tolist()[:3] == [1, 2, 1]
    assert s.step_points.tolist() == [0, 0.5, 1.5, 8]
    start, end = pd.Timestamp("2020-01-01"), pd.Timestamp("2020-01-02")
    fine = start + pd.Timedelta(1, "ns")
    s = Stairs().layer(start, end).clip(start, end).layer(fine, end)
    assert s.limit([start, fine]).tolist() == [1, 2]


def test_layer_undefined_parts_different_timezone():
    # GH253
    point = DOMAINS["tz-aware"]
    s = _undefined_outside(point)
    expected = s.copy().layer(point(3), point(5))
    s.layer(point(3).tz_convert("UTC"), point(5).tz_convert("UTC"))
    assert s.identical(expected)
    assert s.step_values.index.dtype == expected.step_values.index.dtype


@pytest.mark.parametrize(
    "args, error",
    [
        ((pd.Timestamp("2020"), None), TypeError),
        (([pd.Timestamp("2020")], None), TypeError),
        ((1, 2, np.nan), ValueError),
        (([1], [2], [np.nan]), ValueError),
        (([1, 2], [3, 4], [1]), ValueError),
    ],
)
def test_layer_undefined_parts_invalid(args, error):
    # GH253, the step function shouldn't change
    s = _undefined_outside(DOMAINS["numeric"])
    original = s.copy()
    with pytest.raises(error):
        s.layer(*args)
    assert s.identical(original)


def test_resample_undefined_after_slices():
    # GH253
    s = Stairs().layer(0, 10, 2).clip(0, 8)
    assert s.slice([0, 4, 8]).resample("mean").identical(s)
    assert s.slice([2, 4, 6]).resample("mean").identical(s)


def test_layer_undefined_everywhere():
    s = Stairs(initial_value=np.nan)
    assert s.layer(1, 2).identical(sc.Stairs(initial_value=np.nan))
    assert s.layer([1], [2]).number_of_steps == 0
