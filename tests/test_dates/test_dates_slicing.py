import numpy as np
import pandas as pd
import pytest

import staircase as sc


# Not testing "W", it's a pain for period index
@pytest.mark.parametrize("freq_str", ["ns", "us", "ms", "s", "min", "h", "D", "M"])
def test_slice_month_period_range(freq_str):
    # GH108
    date_freq = "MS" if freq_str == "M" else freq_str
    pr = pd.period_range("2020", periods=100, freq=freq_str)
    dr = pd.date_range("2020", periods=100, freq=date_freq)
    slicer1 = sc.Stairs().slice(pr)
    slicer2 = sc.Stairs().slice(dr)
    slicer1._create_slices()
    slicer2._create_slices()
    assert all([s1.identical(s2) for s1, s2, in zip(slicer1._slices, slicer2._slices)])


@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("tz", [None, "Australia/Brisbane"])
@pytest.mark.parametrize("bins", ["unit", [2, 3, 4]])
@pytest.mark.parametrize(
    "stat, unit",
    [
        ("sum", pd.Timedelta(1, "D")),
        ("frequency", pd.Timedelta(1, "D")),
        ("density", 1.0),
        ("probability", 1.0),
    ],
)
@pytest.mark.filterwarnings("error")
def test_hist_undefined_slice(closed, tz, bins, stat, unit):
    # GH241
    cuts = pd.date_range("2020", periods=4, tz=tz)
    s = (
        sc.Stairs(initial_value=2, closed=closed)
        .layer(cuts[1], None, 1)
        .clip(cuts[0], cuts[2])
    )
    result = s.slice(cuts).hist(bins=bins, stat=stat)
    assert list(result.columns) == [
        pd.Interval(2, 3, closed="left"),
        pd.Interval(3, 4, closed="left"),
    ]
    assert result.iloc[:, 0].tolist() == [unit, unit * 0, unit * 0]
    assert result.iloc[:, 1].tolist() == [unit * 0, unit, unit * 0]
    kind = "f" if stat in ("density", "probability") else "m"
    assert [dtype.kind for dtype in result.dtypes] == [kind, kind]


@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("tz", [None, "Australia/Brisbane"])
@pytest.mark.parametrize("initial_value, days", [(4, 1), (np.nan, 0)])
def test_hist_no_step_points(closed, tz, initial_value, days):
    # GH241
    cuts = pd.date_range("2020", periods=3, tz=tz)
    s = sc.Stairs(initial_value=initial_value, closed=closed)
    result = s.slice(cuts).hist(bins=[4, 5])
    assert result.iloc[:, 0].tolist() == [pd.Timedelta(days, "D")] * 2


@pytest.mark.parametrize("tz", [None, "Australia/Brisbane"])
@pytest.mark.parametrize("method", ["mean", "median", "mode"])
def test_statistics_undefined_slice(tz, method):
    # GH241
    cuts = pd.date_range("2020", periods=4, tz=tz)
    s = sc.Stairs().layer(cuts[0], cuts[1], 2).clip(cuts[0], cuts[2])
    result = getattr(s.slice(cuts), method)()
    assert np.array_equal(result, [2, 0, np.nan], equal_nan=True)


@pytest.mark.parametrize("stat", ["density", "probability"])
def test_hist_normalised_zeros(stat):
    # GH241
    cuts = pd.date_range("2020", periods=3)
    s = sc.Stairs().layer(cuts[0], cuts[2]).layer(cuts[1], cuts[2])
    result = s.slice(cuts).hist(stat=stat)
    assert (result.dtypes == "float64").all()
    assert result.to_numpy().tolist() == [[1, 0], [0, 1]]


@pytest.mark.parametrize("stat", ["density", "probability"])
@pytest.mark.filterwarnings("error")
def test_hist_no_values_in_bins(stat):
    # GH273
    cuts = pd.date_range("2020", periods=3)
    s = sc.Stairs().layer(cuts[0], cuts[2]).layer(cuts[1], cuts[2], 4)
    result = s.hist(bins=[2, 3, 4], stat=stat)
    assert result.dtype == "float64"
    assert result.tolist() == [0, 0]
    result = s.slice(cuts).hist(bins=[0, 1, 2], stat=stat)
    assert (result.dtypes == "float64").all()
    assert result.to_numpy().tolist() == [[0, 1], [0, 0]]


@pytest.mark.parametrize("tz", [None, "Australia/Brisbane"])
@pytest.mark.parametrize("func", ["min", "max", "mean", "median", "mode"])
def test_slice_resample_undefined_slice_and_gap(func, tz):
    # GH255
    def day(n):
        return pd.Timestamp(2020, 1, n, tz=tz)

    s = sc.Stairs().layer(day(1), day(10)).clip(day(1), day(8))
    ii = pd.IntervalIndex.from_tuples(
        [(day(2), day(3)), (day(5), day(6)), (day(9), day(12))]
    )
    result = s.slice(ii).resample(func)
    assert result.identical(s)
    assert result.step_changes.index.tz == s.step_changes.index.tz


@pytest.mark.parametrize("unit", ["s", "ns"])
@pytest.mark.parametrize("periods", [2, 3])
def test_slice_resample_different_unit(periods, unit):
    s = sc.Stairs().layer(pd.Timestamp("2020-1-1"), pd.Timestamp("2020-1-5"))
    cuts = pd.date_range("2020-1-2", periods=periods, unit=unit)
    assert s.slice(cuts).resample("mean").identical(s)


def test_slice_resample_different_timezone():
    s = sc.Stairs().layer(
        pd.Timestamp("2020-1-1", tz="UTC"), pd.Timestamp("2020-1-5", tz="UTC")
    )
    cuts = pd.date_range("2020-1-2", periods=3, tz="Australia/Brisbane")
    result = s.slice(cuts).resample("mean")
    assert result.identical(s)
    assert result.step_changes.index.tz == s.step_changes.index.tz


def test_slice_resample_integral():
    # step function values can't be timedeltas
    s = sc.Stairs().layer(pd.Timestamp("2020-1-1"), pd.Timestamp("2020-1-5"))
    with pytest.raises(TypeError, match="integral"):
        s.slice(pd.date_range("2020-1-1", periods=3)).resample("integral")


@pytest.mark.parametrize("tz", [None, "Australia/Brisbane"])
@pytest.mark.parametrize("func", ["min", "max"])
@pytest.mark.parametrize("closed", ["right", "both"])
def test_slice_min_max_undefined_endpoint(closed, func, tz):
    # GH257
    dates = pd.date_range("2020", periods=3, tz=tz)
    s = sc.Stairs().layer(dates[0], None, 2).clip(dates[0], dates[2])
    result = getattr(s.slice(dates, closed=closed), func)()
    assert result.tolist() == [2, 2]
