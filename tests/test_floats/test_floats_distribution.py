import itertools

import numpy as np
import pandas as pd
import pytest

import staircase as sc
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
    "stairs_instance, bounds, cuts",
    itertools.product(
        [s1(), s2(), s3(), s4()],
        [(3, 4), (0, 10), (-10, 30), (-5, -1)],
        ["unit", (0, 2.5, 4, 4.5, 7)],
    ),
)
def test_hist_left_closed(stairs_instance, bounds, cuts):
    def make_expected_result(interval_index, lower, upper):
        return pd.Series(
            [
                ((stairs_instance >= i.left) * (stairs_instance < i.right)).agg(
                    "mean", (lower, upper)
                )
                for i in interval_index
            ],
            index=interval_index,
            dtype="float64",
        )

    hist = stairs_instance.clip(*bounds).hist(bins=cuts, stat="probability")
    expected = make_expected_result(hist.index, *bounds)
    assert (
        hist.apply(round, args=(5,)) == expected.apply(round, args=(5,))
    ).all(), f"{bounds}, {cuts}"


@pytest.mark.parametrize(
    "stairs_instance, bounds, cuts",
    itertools.product(
        [s1(), s2(), s3(), s4()],
        [(3, 4), (0, 10), (-10, 30), (-5, -1)],
        ["unit", (0, 2.5, 4, 4.5, 7)],
    ),
)
def test_hist_right_closed(stairs_instance, bounds, cuts):
    def make_expected_result(interval_index, lower, upper):
        return pd.Series(
            [
                ((stairs_instance > i.left) * (stairs_instance <= i.right)).agg(
                    "mean", (lower, upper)
                )
                for i in interval_index
            ],
            index=interval_index,
            dtype="float64",
        )

    hist = stairs_instance.clip(*bounds).hist(
        bins=cuts, closed="right", stat="probability"
    )
    expected = make_expected_result(hist.index, *bounds)
    assert (
        hist.apply(round, args=(5,)) == expected.apply(round, args=(5,))
    ).all(), f"{bounds}, {cuts}"


@pytest.mark.parametrize(
    "stairs_instance, bounds, closed",
    itertools.product(
        [s1(), s2(), s3(), s4()],
        [(3, 4), (0, 10), (-10, 30), (-5, -1)],
        ["left", "right"],
    ),
)
def test_hist_default_bins(stairs_instance, bounds, closed):
    # really testing the default binning process here
    hist = stairs_instance.clip(*bounds).hist(closed=closed, stat="probability")
    assert abs(hist.sum() - 1) < 0.000001


def test_value_sums(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.value_sums(),
        pd.Series({-1.75: 5, -0.5: 4, 0.25: 2, 2.0: 1, 2.75: 2}),
        check_names=False,
        check_index_type=False,
    )


def test_hist_frequency(s1_fix):
    index = pd.IntervalIndex.from_breaks([-2, 0, 2, 3], closed="left")
    pd.testing.assert_series_equal(
        s1_fix.hist(bins=[-2, 0, 2, 3], stat="frequency"),
        pd.Series([4.5, 1, 3], index=index),
        check_names=False,
        check_index_type=False,
    )


def test_hist_density(s1_fix):
    index = pd.IntervalIndex.from_breaks([-2, 0, 2, 3], closed="left")
    pd.testing.assert_series_equal(
        s1_fix.hist(bins=[-2, 0, 2, 3], stat="density"),
        pd.Series([0.36, 0.08, 0.12], index=index),
        check_names=False,
        check_index_type=False,
    )


def test_hist_probability(s1_fix):
    index = pd.IntervalIndex.from_breaks([-2, 0, 2, 3], closed="left")
    pd.testing.assert_series_equal(
        s1_fix.hist(bins=[-2, 0, 2, 3], stat="probability"),
        pd.Series([0.642857, 0.142857, 0.214286], index=index),
        check_names=False,
        check_index_type=False,
    )


def test_quantiles(s1_fix):
    assert (s1_fix.quantiles(4) == np.array([-1.75, -0.5, 0.25])).all()


@pytest.mark.parametrize("q", [4.0, "4"])
def test_quantiles_non_int(s1_fix, q):
    with pytest.raises(TypeError, match="'q' must be an int"):
        s1_fix.quantiles(q)


@pytest.mark.parametrize("q", [0, -1])
def test_quantiles_non_positive(s1_fix, q):
    with pytest.raises(ValueError, match="'q' must be a positive integer"):
        s1_fix.quantiles(q)


def test_fractile(s1_fix):
    assert list(map(s1().fractile, (0.25, 0.5, 0.75))) == [
        -1.75,
        -0.5,
        0.25,
    ]


def _xtiles_with_expected(name):
    # there are step points at the first two values of x
    xtiles = getattr(Stairs().layer([0, 1, 2, 3, 4], [6, 7, 8, 9, 10]), name)
    x = np.multiply([20, 80, 50], 0.01 if name == "fractile" else 1)
    return xtiles, x, [1.5, 4.5, 3.0]


@pytest.mark.parametrize("name", ["percentile", "fractile"])
@pytest.mark.parametrize(
    "func",
    [
        lambda xtiles, x: sc.sample([xtiles], x),
        lambda xtiles, x: sc.sample(pd.Series([xtiles], dtype="Stairs"), x),
        lambda xtiles, x: pd.Series([xtiles], dtype="Stairs").sc.sample(x),
        lambda xtiles, x: sc.StairsArray([xtiles]).sample(x),
    ],
)
def test_xtiles_sample_array(name, func):
    # GH247
    xtiles, x, expected = _xtiles_with_expected(name)
    result = func(xtiles, x)
    pd.testing.assert_frame_equal(
        result, pd.DataFrame([expected], columns=x), check_column_type=False
    )
    result = func(xtiles, x[0])
    pd.testing.assert_frame_equal(
        result, pd.DataFrame([expected[:1]], columns=x[:1]), check_column_type=False
    )


def test_xtiles_sample_array_mixed():
    # GH247
    s = Stairs().layer([0, 1, 2, 3, 4], [6, 7, 8, 9, 10])
    result = sc.sample([s.percentile, None, Stairs().layer(20)], [20, 50])
    assert result.iloc[0].tolist() == [1.5, 3]
    assert result.iloc[1].isna().all()
    assert result.iloc[2].tolist() == [1, 1]


@pytest.mark.parametrize("name", ["percentile", "fractile"])
def test_xtiles_copy(name):
    # GH247
    xtiles, x, expected = _xtiles_with_expected(name)
    result = xtiles.copy()
    assert type(result) is type(xtiles)
    assert result(x).tolist() == expected
    result.layer(0, 1)
    assert not result.identical(xtiles)
    assert xtiles(x).tolist() == expected


def test_fractile_copy_to_percentiles():
    # GH247
    xtiles, x, expected = _xtiles_with_expected("fractile")
    assert xtiles.copy().to_percentiles()(x * 100).tolist() == expected


@pytest.mark.parametrize("stat", ["sum", "frequency", "density", "probability"])
def test_ecdf_copy(stat):
    # GH247
    ecdf = Stairs().layer([0, 1, 2, 3, 4], [6, 7, 8, 9, 10]).ecdf
    result = ecdf.copy()
    assert type(result) is type(ecdf)
    pd.testing.assert_series_equal(result.hist(stat=stat), ecdf.hist(stat=stat))


# step functions with no defined values between their first and last step points
no_values = pytest.mark.parametrize(
    "s",
    [
        Stairs(initial_value=4),
        Stairs(initial_value=np.nan),
        Stairs(initial_value=4, closed="right"),
        Stairs().layer(1),
        Stairs().layer(1, 4).mask((1, 4)),
    ],
)


@no_values
def test_percentiles_no_values(s):
    # GH241
    assert np.isnan(s.percentile(50))
    assert np.isnan(s.fractile(0.5))
    assert np.isnan(s.fractile.to_percentiles()(50))
    assert np.array_equal(s.percentile([0, 50, 100]), [np.nan] * 3, equal_nan=True)
    assert np.array_equal(s.fractile([0, 0.5, 1]), [np.nan] * 3, equal_nan=True)
    assert np.array_equal(s.quantiles(4), [np.nan] * 3, equal_nan=True)


@no_values
def test_ecdf_no_values(s):
    # GH241
    assert s.ecdf(4) == 0
    assert np.array_equal(s.ecdf([-1, 0, 4, 5]), [0, 0, 0, 0])


@no_values
@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("stat", ["sum", "frequency", "density", "probability"])
@pytest.mark.filterwarnings("error")
def test_hist_no_values(s, closed, stat):
    # GH241
    pd.testing.assert_series_equal(
        s.hist(bins=[0, 2, 5], closed=closed, stat=stat),
        pd.Series(0.0, index=pd.IntervalIndex.from_breaks([0, 2, 5], closed=closed)),
    )
    result = s.hist(closed=closed, stat=stat)
    assert result.empty
    assert isinstance(result.index, pd.IntervalIndex)
    assert result.index.closed == closed


@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("stat", ["sum", "frequency", "density", "probability"])
@pytest.mark.filterwarnings("error")
def test_hist_no_values_in_bins(closed, stat):
    # GH273
    s = Stairs().layer(0, 4, 5)
    pd.testing.assert_series_equal(
        s.hist(bins=[0, 2, 4], closed=closed, stat=stat),
        pd.Series(0.0, index=pd.IntervalIndex.from_breaks([0, 2, 4], closed=closed)),
    )
    assert s.hist(bins=[4, 6, 7], stat="density").tolist() == [0.5, 0]


@pytest.mark.parametrize(
    "bins",
    [
        [-np.inf, 0, np.inf],
        [-np.inf, 1, 5],
        [0, 2, np.inf],
        [10, 20, np.inf],  # no values in the bins
        pd.IntervalIndex.from_breaks([0, 2, np.inf], closed="right"),
    ],
)
@pytest.mark.parametrize("s", [Stairs().layer([0, 1], [3, 2]), Stairs(initial_value=1)])
def test_hist_density_infinite_bins(s, bins):
    # GH283
    with pytest.raises(ValueError, match="'bins' must have finite edges"):
        s.hist(bins=bins, stat="density")
    with pytest.raises(ValueError, match="'bins' must have finite edges"):
        s.slice([0, 2, 4]).hist(bins=bins, stat="density")


@pytest.mark.parametrize(
    "stat, expected",
    [("sum", [2, 1]), ("frequency", [1, 0]), ("probability", [2 / 3, 1 / 3])],
)
def test_hist_infinite_bins(stat, expected):
    # GH283
    s = Stairs().layer([0, 1], [3, 2])
    result = s.hist(bins=[0, 2, np.inf], stat=stat)
    assert result.tolist() == pytest.approx(expected)


@pytest.mark.parametrize("name, scale", [("percentile", 100), ("fractile", 1)])
@pytest.mark.parametrize("call", [True, False])
@pytest.mark.parametrize("positional", [True, False])
@pytest.mark.parametrize(
    "x, expected",
    [
        (0.5, [3]),
        ([0.5], [3]),
        ([0.2, 0.5], [1.5, 3]),  # there is a step point at 0.2
        ([0.75, 0.2, 0.2, 0.5], [4, 1.5, 1.5, 3]),
        ([], []),
    ],
)
def test_xtiles_include_index(name, scale, call, positional, x, expected):
    # GH242
    xtiles = getattr(Stairs().layer([0, 1, 2, 3, 4], [6, 7, 8, 9, 10]), name)
    func = xtiles if call else xtiles.sample
    x = np.multiply(x, scale)
    result = func(x, True) if positional else func(x, include_index=True)
    index = np.atleast_1d(x)
    expected = pd.Series(expected, index=index, dtype="float64")
    pd.testing.assert_series_equal(result, expected)


@pytest.mark.parametrize("name, x", [("percentile", 20), ("fractile", 0.2)])
def test_xtiles_without_include_index(name, x):
    # GH242
    xtiles = getattr(Stairs().layer([0, 1, 2, 3, 4], [6, 7, 8, 9, 10]), name)
    for result in (xtiles(x), xtiles.sample(x, include_index=False)):
        assert isinstance(result, float)
        assert result == 1.5
    for result in (xtiles([x, x]), xtiles.sample([x, x], include_index=False)):
        assert isinstance(result, np.ndarray)
        assert result.tolist() == [1.5, 1.5]
