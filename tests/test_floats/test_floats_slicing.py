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
            {"aggfunc": "mean", "window": (-0.5, 0.5)},
            np.array([-0.875, -1.75, -0.75, 1.5]),
        ),
        (
            [-4, -2, 1, 3],
            {"aggfunc": "mean", "window": (-1, 0)},
            np.array([0.0, -1.75, -1.75, 0.25]),
        ),
        (
            [-4, -2, 1, 3],
            {"aggfunc": "mean", "window": (0, 1)},
            np.array([-1.75, -1.75, 0.25, 2.75]),
        ),
    ],
)
def test_s1_agg_mean(s1_fix, x, kwargs, expected_val):
    window = kwargs["window"]
    x = np.array(x)
    ii = pd.IntervalIndex.from_arrays(x + window[0], x + window[1])
    assert np.array_equal(s1_fix.slice(ii).mean().values, expected_val)


@pytest.mark.parametrize(
    "closed, x, kwargs, expected_val",
    [
        (
            "left",
            [0, 2, 7],
            {"aggfunc": "max", "window": (-1, 1)},
            np.array([-1.75, 0.25, -0.5]),
        ),
        (
            "right",
            [0, 2, 7],
            {"aggfunc": "max", "window": (-1, 1), "closed": "left"},
            np.array([-1.75, 0.25, 2.0]),
        ),
        (
            "left",
            [0, 2, 7],
            {"aggfunc": "max", "window": (-1, 1), "closed": "right"},
            np.array([0.25, 2.75, -0.5]),
        ),
        (
            "right",
            [0, 2, 7],
            {"aggfunc": "max", "window": (-1, 1), "closed": "right"},
            np.array([-1.75, 0.25, -0.5]),
        ),
    ],
)
def test_s1_agg_max(closed, x, kwargs, expected_val):
    window = kwargs["window"]
    x = np.array(x)
    ii = pd.IntervalIndex.from_arrays(
        x + window[0], x + window[1], closed=kwargs.get("closed", "left")
    )
    assert np.array_equal(s1(closed=closed).slice(ii).max().values, expected_val)


def test_slicing_mean(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.slice(range(-4, 11, 2)).mean(),
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): -0.75,
                pd.Interval(2, 4, closed="left"): 1.5,
                pd.Interval(4, 6, closed="left"): 2.375,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )


def test_slicing_max(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.slice(range(-4, 11, 2)).max(),
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): 0.25,
                pd.Interval(2, 4, closed="left"): 2.75,
                pd.Interval(4, 6, closed="left"): 2.75,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )


def test_slicing_min(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.slice(range(-4, 11, 2)).min(),
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): -1.75,
                pd.Interval(2, 4, closed="left"): 0.25,
                pd.Interval(4, 6, closed="left"): 2.0,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )


def test_slicing_mode(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.slice(range(-4, 11, 2)).mode(),
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): -1.75,
                pd.Interval(2, 4, closed="left"): 0.25,
                pd.Interval(4, 6, closed="left"): 2.0,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )


def test_slicing_median(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.slice(range(-4, 11, 2)).median(),
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): -0.75,
                pd.Interval(2, 4, closed="left"): 1.5,
                pd.Interval(4, 6, closed="left"): 2.375,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )


def test_slicing_agg_min(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.slice(range(-4, 11, 2)).agg("min")["min"],
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): -1.75,
                pd.Interval(2, 4, closed="left"): 0.25,
                pd.Interval(4, 6, closed="left"): 2.0,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )


def test_slicing_apply_min(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.slice(range(-4, 11, 2)).apply(Stairs.min),
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): -1.75,
                pd.Interval(2, 4, closed="left"): 0.25,
                pd.Interval(4, 6, closed="left"): 2.0,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )


def test_slicing_agg_min_max(s1_fix):
    result = s1_fix.slice(range(-4, 11, 2)).agg(["min", "max"])
    pd.testing.assert_series_equal(
        result["min"],
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): -1.75,
                pd.Interval(2, 4, closed="left"): 0.25,
                pd.Interval(4, 6, closed="left"): 2.0,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )
    pd.testing.assert_series_equal(
        result["max"],
        pd.Series(
            {
                pd.Interval(-4, -2, closed="left"): -1.75,
                pd.Interval(-2, 0, closed="left"): -1.75,
                pd.Interval(0, 2, closed="left"): 0.25,
                pd.Interval(2, 4, closed="left"): 2.75,
                pd.Interval(4, 6, closed="left"): 2.75,
                pd.Interval(6, 8, closed="left"): -0.5,
                pd.Interval(8, 10, closed="left"): -0.5,
            }
        ),
        check_names=False,
        check_index_type=False,
    )


def test_slicing_resample_mean(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.slice(range(0, 7, 2)).resample("mean").step_values,
        pd.Series({-4: -1.75, 0: -0.75, 2: 1.5, 4: 2.375, 6: -0.5, 10: 0.0}),
        check_names=False,
        check_index_type=False,
    )


@pytest.mark.parametrize("closed", ["left", "right"])
def test_slicing_statistics_undefined_slice(closed):
    # GH241
    s = Stairs(closed=closed).layer(1, 3, 2).clip(0, 3)
    result = s.slice([0, 2, 4, 6]).agg(["mean", "median", "mode"])
    expected = pd.DataFrame(
        {
            "mean": [1, 2, np.nan],
            "median": [1, 2, np.nan],
            "mode": [0, 2, np.nan],
        },
        index=pd.IntervalIndex.from_breaks([0, 2, 4, 6], closed="left"),
    )
    pd.testing.assert_frame_equal(result, expected)


@pytest.mark.parametrize(
    "stat, expected",
    [
        ("sum", [[1, 1], [0, 1], [0, 0]]),
        ("frequency", [[1, 0.5], [0, 0.5], [0, 0]]),
        ("density", [[1 / 3, 1 / 3], [0, 0.5], [0, 0]]),
        ("probability", [[0.5, 0.5], [0, 1], [0, 0]]),
    ],
)
@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.filterwarnings("error")
def test_slicing_hist_undefined_slice(closed, stat, expected):
    # GH241
    s = Stairs(closed=closed).layer(1, 3, 2).clip(0, 3)
    result = s.slice([0, 2, 4, 6]).hist(bins=[0, 1, 3], stat=stat)
    expected = pd.DataFrame(
        expected,
        index=pd.IntervalIndex.from_breaks([0, 2, 4, 6], closed="left"),
        columns=pd.IntervalIndex.from_breaks([0, 1, 3], closed="left"),
        dtype="float64",
    )
    pd.testing.assert_frame_equal(result, expected)


def test_slicing_hist_undefined_slice_unit_bins():
    # GH241
    result = Stairs().layer(1, 3).clip(0, 3).slice([0, 2, 4, 6]).hist()
    expected = pd.DataFrame(
        [[1.0, 1.0], [0.0, 1.0], [0.0, 0.0]],
        index=pd.IntervalIndex.from_breaks([0, 2, 4, 6], closed="left"),
        columns=pd.IntervalIndex.from_breaks([0, 1, 2], closed="left"),
    )
    pd.testing.assert_frame_equal(result, expected)


@pytest.mark.parametrize("initial_value, expected", [(4, 1.0), (np.nan, 0.0)])
@pytest.mark.parametrize("closed", ["left", "right"])
def test_slicing_hist_no_step_points(closed, initial_value, expected):
    # GH241
    s = Stairs(initial_value=initial_value, closed=closed)
    result = s.slice([1, 2, 3]).hist(bins=[0, 5])
    expected = pd.DataFrame(
        expected,
        index=pd.IntervalIndex.from_breaks([1, 2, 3], closed="left"),
        columns=pd.IntervalIndex.from_breaks([0, 5], closed="left"),
    )
    pd.testing.assert_frame_equal(result, expected)


RESAMPLE_FUNCS = ["min", "max", "mean", "median", "mode", "integral"]


@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("func", RESAMPLE_FUNCS)
@pytest.mark.parametrize("cuts", [[0, 2, 4, 6, 8], [4, 6], [-4, -2, 4, 6, 12, 14]])
def test_slicing_resample_undefined_slice(cuts, func, closed):
    # GH255
    s = Stairs(closed=closed).layer(0, 10, 2).layer(3, 5).mask((4, 6)).clip(0, 10)
    # with a different closed, slices could include an endpoint which is defined
    slicer = s.slice(cuts, closed=closed)
    result = slicer.resample(func)
    midpoints = pd.IntervalIndex.from_breaks(cuts).mid
    expected = getattr(slicer, func)()
    assert expected.isna().any()
    np.testing.assert_array_equal(result(midpoints), expected)
    assert result.closed == closed


@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("func", RESAMPLE_FUNCS)
@pytest.mark.parametrize("descending", [False, True])
def test_slicing_resample_gaps(descending, func, closed):
    # GH255, the values between the slices shouldn't change
    s = Stairs(closed=closed).layer(0, 10, 0.1).layer(3, 6, 0.7).mask((7, 8))
    intervals = [(1, 2), (4, 5), (9, 12)]
    if descending:
        intervals = intervals[::-1]
    slicer = s.slice(pd.IntervalIndex.from_tuples(intervals))
    result = slicer.resample(func)
    outside = [-1, 0.5, 2.5, 3.5, 5.5, 6.5, 7.5, 8.5, 13]
    np.testing.assert_array_equal(result(outside), s(outside))
    np.testing.assert_array_equal(
        result([(left + right) / 2 for left, right in intervals]),
        getattr(slicer, func)(),
    )
    assert result.closed == closed


def test_slicing_resample_gaps_step_points():
    # GH255
    s = Stairs().layer(0, 10).layer(3, 6, 2)
    original = s.copy()
    ii = pd.IntervalIndex.from_tuples([(0, 2), (5, 7)])
    expected = Stairs.from_values(values=pd.Series({0: 1, 3: 3, 5: 2, 7: 1, 10: 0}))
    assert s.slice(ii).resample("mean").identical(expected)
    assert s.identical(original)


def test_slicing_resample_partially_undefined_slice():
    s = Stairs().layer(0, 10).mask((2, 3))
    expected = Stairs().layer(0, 10)
    assert s.slice([0, 4, 8]).resample("mean").identical(expected)


@pytest.mark.parametrize("initial_value", [3, np.nan])
def test_slicing_resample_no_step_points(initial_value):
    s = Stairs(initial_value=initial_value)
    assert s.slice([0, 1, 2]).resample("max").identical(s)


def test_slicing_resample_no_slices():
    # GH255
    s = Stairs().layer(0, 10)
    result = s.slice(pd.IntervalIndex.from_tuples([])).resample("mean")
    assert result.identical(s)
    assert result is not s


def test_slicing_resample_overlapping_slices():
    ii = pd.IntervalIndex.from_tuples([(0, 3), (2, 5)])
    with pytest.raises(ValueError, match="not overlapping"):
        Stairs().layer(0, 10).slice(ii).resample("mean")


@pytest.mark.parametrize("func", ["min", "max"])
@pytest.mark.parametrize("slices_closed", ["left", "right", "both", "neither"])
@pytest.mark.parametrize("closed", ["left", "right"])
def test_slicing_min_max_undefined_endpoint(closed, slices_closed, func):
    # GH257
    s = Stairs(closed=closed).layer(0, 4).layer(4, 8, 3).layer(8, 12, 5)
    s = s.mask((2, 3)).mask((8, 9)).clip(0, 11)
    # defined inside, undefined inside, a step at an endpoint, and undefined everywhere
    intervals = [(0, 2), (2, 3), (3, 4), (5, 8), (8, 9), (9, 11), (12, 13)]
    ii = pd.IntervalIndex.from_tuples(intervals, closed=slices_closed)
    result = getattr(s.slice(ii), func)()
    values = [s.values_in_range(i, closed=slices_closed) for i in intervals]
    expected = [getattr(np, func)(v) if len(v) else np.nan for v in values]
    pd.testing.assert_series_equal(result, pd.Series(expected, index=ii))


@pytest.mark.parametrize("func", ["min", "max"])
@pytest.mark.parametrize(
    "closed, slices_closed", [("left", "right"), ("right", "left")]
)
def test_slicing_resample_undefined_endpoint(closed, slices_closed, func):
    # GH257
    s = Stairs(closed=closed).layer(0, 10).clip(0, 8)
    ii = pd.IntervalIndex.from_breaks([0, 4, 8], closed=slices_closed)
    assert s.slice(ii).resample(func).identical(s)


@pytest.mark.parametrize(
    "cuts, name",
    [
        (5, "int"),
        (None, "NoneType"),
        ("2020", "str"),
        (pd.Timestamp("2020"), "Timestamp"),
        (pd.Interval(0, 1), "Interval"),
        (Stairs(), "Stairs"),
    ],
)
def test_slice_invalid_cuts(cuts, name):
    # GH278
    with pytest.raises(TypeError, match=f"'cuts' must be a sequence.* got {name}"):
        Stairs(start=0, end=4).slice(cuts)
