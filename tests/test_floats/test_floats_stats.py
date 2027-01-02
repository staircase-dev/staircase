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


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_base_integral_0_2(init_value):
    int_seq = Stairs(initial_value=init_value)
    assert int_seq.agg("integral", (0, 2)) == 2 * init_value


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_base_integral_neg1_1(init_value):
    int_seq = Stairs(initial_value=init_value)
    assert int_seq.agg("integral", (-1, 1)) == 2 * init_value


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_base_integral_neg2_0(init_value):
    int_seq = Stairs(initial_value=init_value)
    assert int_seq.agg("integral", (-2, 0)) == 2 * init_value


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_base_integral_point5_1(init_value):
    int_seq = Stairs(initial_value=init_value)
    assert int_seq.agg("integral", (0.5, 1)) == 0.5 * init_value


def test_integral_integer_result_types():
    stairs = Stairs().layer([0, 2], [3, 5], [1, 2])
    assert stairs.integral() == 9
    assert isinstance(stairs.integral(), np.int64)
    assert isinstance(stairs.mean(), np.float64)


@pytest.mark.parametrize("sign", [-1, 1])
def test_integral_large_integer_sum(sign):
    values = pd.Series([sign * 2**61, sign * (2**61 + 1), 0], index=[0, 2, 5])
    stairs = Stairs.from_values(0, values)
    expected = sign * (5 * 2**61 + 3)
    assert stairs.integral() == expected
    assert isinstance(stairs.integral(), int)
    assert stairs.mean() == expected / 5
    assert isinstance(stairs.mean(), np.float64)


def test_mean_large_integer_duration():
    values = pd.Series([0, 1, 0], index=[-(2**62), 0, 2**62])
    stairs = Stairs.from_values(0, values)
    assert stairs.mean() == 0.5


def test_integral1(s1_fix, s2_fix):
    assert s1_fix.integral() == -2.75
    assert s2_fix.integral() == -0.5


def test_integral2(s1_fix, s2_fix):
    assert s1_fix.agg("integral", (-1, 5.5)) == 3.5
    assert s2_fix.agg("integral", (-1, 5.5)) == -5


def test_mean1(s1_fix, s2_fix):
    assert abs(s1_fix.mean() - -0.19642857) < 0.000001
    assert abs(s2_fix.mean() - -0.04166666) < 0.000001


def test_mean2(s1_fix, s2_fix):
    assert abs(s1_fix.agg("mean", (2, 8)) - 1.125) < 0.000001
    assert abs(s2_fix.agg("mean", (2, 8)) - -0.45833333) < 0.000001


def test_integral_0():
    assert Stairs(initial_value=0).layer(None, 0).integral() is np.nan


def test_mean_nan():
    assert Stairs(initial_value=0).layer(None, 0).mean() is np.nan


# np.var(st1(np.linspace(-4,10, 10000000))) = 2.501594244387741
# np.var(st1(np.linspace(-5,10, 10000000))) = 2.3372686165530117
# np.var(st1(np.linspace(1,12, 10000000))) = 1.5433884747933315


@pytest.mark.parametrize(
    "bounds, expected",
    [
        ((), 2.501594244387741),
        (((-5, 10),), 2.3372686165530117),
        (((1, 12),), 1.5433884747933315),
    ],
)
def test_s1_var(bounds, expected):
    assert np.isclose(s1().agg("var", *bounds), expected, atol=0.0001)


# np.var(st2(np.linspace(-2, 10, 10000000))) = 7.024303861110942
# np.var(st2(np.linspace(-3, 7.5, 10000000))) = 2.2678568437499633
# np.var(st2(np.linspace(0, 14, 10000000))) = 5.538902194132663


@pytest.mark.parametrize(
    "bounds, expected",
    [
        ((), 7.024303861110942),
        (((-3, 7.5),), 2.2678568437499633),
        (((0, 14),), 5.538902194132663),
    ],
)
def test_s2_var(bounds, expected):
    assert np.isclose(s2().agg("var", *bounds), expected, atol=0.0001)


# np.std(st1(np.linspace(-4,10, 10000000))) = 1.5816428940780978
# np.std(st1(np.linspace(-5,10, 10000000))) = 1.528797568034358
# np.std(st1(np.linspace(1,12, 10000000))) = 1.242331869829206


@pytest.mark.parametrize(
    "bounds, expected",
    [
        ((), 1.5816428940780978),
        (((-5, 10),), 1.528797568034358),
        (((1, 12),), 1.242331869829206),
    ],
)
def test_s1_std(bounds, expected):
    assert np.isclose(s1().agg("std", *bounds), expected, atol=0.0001)


# np.std(st2(np.linspace(-2, 10, 10000000))) = 2.650340329299417
# np.std(st2(np.linspace(-3, 7.5, 10000000))) = 1.5059405179986238
# np.std(st2(np.linspace(0, 14, 10000000))) = 2.3534872411238315


@pytest.mark.parametrize(
    "bounds, expected",
    [
        ((), 2.650340329299417),
        (((-3, 7.5),), 1.5059405179986238),
        (((0, 14),), 2.3534872411238315),
    ],
)
def test_s2_std(bounds, expected):
    assert np.isclose(s2().agg("std", *bounds), expected, atol=0.0001)


# # np.cov(st1(pts[:-100000]), st1(pts[100000:]))[0,1] = 1.9386094481108465
# # np.cov(st1(np.linspace(-4, 8, 12*100000 + 1)), st1(np.linspace(-2, 10, 12*100000 + 1)))[0,1] = 1.1184896017794723
# # np.cov(st1(np.linspace(-4, 8, 12*100000 + 1)), st1.shift(-2)(np.linspace(-4, 8, 12*100000 + 1)))[0,1] = 1.1184896017794723


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({"where": (-4, 10), "lag": 1}, 1.9386094481108465),
        ({"where": (-4, 10), "lag": 2}, 1.1184896017794723),
        ({"where": (-4, 8), "lag": 2, "clip": "post"}, 1.1184896017794723),
    ],
)
def test_s1_autocov(kwargs, expected):
    assert np.isclose(s1().cov(s1(), **kwargs), expected, atol=0.00001)


# # np.cov(st2(np.linspace(-2, 9, 11*100000 + 1)), st2(np.linspace(-1, 10, 11*100000 + 1)))[0,1 = 3.1022721590913256
# # np.cov(st2(np.linspace(0, 6, 12*100000 + 1)), st2(np.linspace(2, 8, 12*100000 + 1)))[0,1] = -0.7291746267294938
# # np.cov(st2(np.linspace(0, 6, 12*100000 + 1)), st2.shift(-2)(np.linspace(0, 6, 12*100000 + 1)))[0,1] = -0.7291746267294938


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({"where": (-2, 10), "lag": 1}, 3.1022721590913256),
        ({"where": (0, 8), "lag": 2}, -0.7291746267294938),
        ({"where": (0, 6), "lag": 2, "clip": "post"}, -0.7291746267294938),
    ],
)
def test_s2_autocov(kwargs, expected):
    assert np.isclose(s2().cov(s2(), **kwargs), expected, atol=0.00001)


# # np.cov(st1(np.linspace(-2, 9, 11*100000 + 1)), st2(np.linspace(-1, 10, 11*100000 + 1)))[0,1 = -0.08677679611199672
# # np.cov(st1(np.linspace(0, 6, 12*100000 + 1)), st2(np.linspace(2, 8, 12*100000 + 1)))[0,1] = -1.970493123547197
# # np.cov(st1(np.linspace(0, 6, 12*100000 + 1)), st2.shift(-2)(np.linspace(0, 6, 12*100000 + 1)))[0,1] = -1.970493123547197


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({"where": (-2, 10), "lag": 1}, -0.08677679611199672),
        ({"where": (0, 8), "lag": 2}, -1.970493123547197),
        ({"where": (0, 6), "lag": 2, "clip": "post"}, -1.970493123547197),
    ],
)
def test_crosscov(kwargs, expected):
    assert np.isclose(s1().cov(s2(), **kwargs), expected, atol=0.00001)


# # np.corrcoef(st1(pts[:-100000]), st1(pts[100000:]))[0,1] = 0.6927353407369307
# # np.corrcoef(st1(np.linspace(-4, 8, 12*100000 + 1)), st1(np.linspace(-2, 10, 12*100000 + 1)))[0,1] = -0.2147502741669856
# # np.corrcoef(st1(np.linspace(-4, 8, 12*100000 + 1)), st1.shift(-2)(np.linspace(-4, 8, 12*100000 + 1)))[0,1] = -0.2147502741669856


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({"where": (-2, 10), "lag": 1}, 0.6927353407369307),
        ({"where": (0, 8), "lag": 2}, -0.2147502741669856),
        ({"where": (0, 6), "lag": 2, "clip": "post"}, -0.2147502741669856),
    ],
)
def test_s1_autocorr(kwargs, expected):
    assert np.isclose(s1().corr(s1(), **kwargs), expected, atol=0.00001)


# # np.corrcoef(st2(pts[:-100000]), st2(pts[100000:]))[0,1] = 0.5038199912440895
# # np.corrcoef(st2(np.linspace(-4, 8, 12*100000 + 1)), st2(np.linspace(-2, 10, 12*100000 + 1)))[0,1] = -0.2419504099129966
# # np.corrcoef(st2(np.linspace(-4, 8, 12*100000 + 1)), st2.shift(-2)(np.linspace(-4, 8, 12*100000 + 1)))[0,1] = -0.2419504099129966


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({"where": (-2, 10), "lag": 1}, 0.5038199912440895),
        ({"where": (0, 8), "lag": 2}, -0.2419504099129966),
        ({"where": (0, 6), "lag": 2, "clip": "post"}, -0.2419504099129966),
    ],
)
def test_s2_autocorr(kwargs, expected):
    assert np.isclose(s2().corr(s2(), **kwargs), expected, atol=0.00001)


# # np.corrcoef(st1(pts[:-100000]), st2(pts[100000:]))[0,1] = -0.01966642657198049
# # np.corrcoef(st1(np.linspace(-4, 8, 12*100000 + 1)), st2(np.linspace(-2, 10, 12*100000 + 1)))[0,1] = -0.7086484036832666
# # np.corrcoef(st1(np.linspace(-4, 8, 12*100000 + 1)), st2.shift(-2)(np.linspace(-4, 8, 12*100000 + 1)))[0,1] = -0.7086484036832666


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({"where": (-2, 10), "lag": 1}, -0.01966642657198049),
        ({"where": (0, 8), "lag": 2}, -0.7086484036832666),
        ({"where": (0, 6), "lag": 2, "clip": "post"}, -0.7086484036832666),
    ],
)
def test_crosscorr(kwargs, expected):
    assert np.isclose(s1().corr(s2(), **kwargs), expected, atol=0.00001)


@pytest.mark.parametrize("method", ["cov", "corr"])
def test_cov_corr_invalid_clip(method):
    with pytest.raises(ValueError, match="'clip' must be 'pre' or 'post', got 'mid'"):
        getattr(s1(), method)(s2(), lag=1, clip="mid")


@pytest.mark.parametrize(
    "closed, kwargs, expected_val",
    [
        (
            "left",
            {},
            -1.75,
        ),
        (
            "left",
            {"where": (1, 6)},
            0.25,
        ),
        (
            "right",
            {"where": (1, 6), "closed": "left"},
            -1.75,
        ),
        (
            "left",
            {"where": (1, 6), "closed": "right"},
            -0.5,
        ),
    ],
)
def test_s1_min(closed, kwargs, expected_val):
    from staircase.core import stats

    assert stats.min(s1(closed=closed), **kwargs) == expected_val


@pytest.mark.parametrize(
    "closed, kwargs, expected_val",
    [
        (
            "left",
            {},
            2.75,
        ),
        (
            "left",
            {"where": (-4, 1)},
            -1.75,
        ),
        (
            "right",
            {"where": (-4, 1), "closed": "left"},
            0.0,
        ),
        (
            "left",
            {"where": (-4, 1), "closed": "right"},
            0.25,
        ),
    ],
)
def test_s1_max(closed, kwargs, expected_val):
    from staircase.core import stats

    assert stats.max(s1(closed=closed), **kwargs) == expected_val


@pytest.mark.parametrize(
    "closed, kwargs, expected_val",
    [
        (
            "left",
            {},
            np.array([-1.75, -0.5, 0.0, 0.25, 2.0, 2.75]),
        ),
        (
            "left",
            {"where": (-4, 10)},
            np.array([-1.75, -0.5, 0.25, 2.0, 2.75]),
        ),
        (
            "left",
            {"where": (1, 6)},
            np.array([0.25, 2.0, 2.75]),
        ),
        (
            "right",
            {"where": (1, 6), "closed": "left"},
            np.array([-1.75, 0.25, 2.0, 2.75]),
        ),
        (
            "left",
            {"where": (1, 6), "closed": "right"},
            np.array([-0.5, 0.25, 2.0, 2.75]),
        ),
    ],
)
def test_s1_values_in_range(closed, kwargs, expected_val):
    assert np.array_equal(s1(closed=closed).values_in_range(**kwargs), expected_val)


@pytest.mark.parametrize("where", [(0,), (0, 1, 2)])
def test_values_in_range_invalid_where(where):
    with pytest.raises(ValueError, match="'where' must be a list or tuple of length 2"):
        s1().values_in_range(where=where)


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({}, [3, -0.272727, 0.686349, -1, -1, 0, 0.5, 0.5]),
        (
            {"where": (0, 6), "percentiles": (0, 50, 100)},
            [3, -0.25, 0.661438, -1, -1, 0, 0.5, 0.5],
        ),
    ],
)
def test_describe(kwargs, expected):
    # the example in the docstring of Stairs.describe
    sf = Stairs().layer(0, 2, 0.5).layer(3, 4, -1).layer(4, 5.5, -1)
    result = sf.describe(**kwargs)
    percentiles = kwargs.get("percentiles", (25, 50, 75))
    assert list(result.index) == (
        ["unique", "mean", "std", "min"] + [f"{p}%" for p in percentiles] + ["max"]
    )
    assert result.dtype == "float64"
    assert np.allclose(result, expected, atol=1e-6)


@pytest.mark.parametrize("method", ["cov", "corr"])
def test_lag_none(method):
    # GH209
    func = getattr(s1(), method)
    assert func(s2(), (-2, 8), lag=None) == func(s2(), (-2, 8), lag=0)


def undefined_between_steps(closed):
    return Stairs(closed=closed).layer(1, 4).mask(Stairs(closed=closed).layer(1, 4))


# step functions with no defined values between their first and last step points
no_values = pytest.mark.parametrize(
    "stairs_func",
    [
        lambda closed: Stairs(initial_value=4, closed=closed),
        lambda closed: Stairs(initial_value=np.nan, closed=closed),
        lambda closed: Stairs(closed=closed).layer(1),
        undefined_between_steps,
    ],
    ids=["constant", "undefined", "one step", "undefined between steps"],
)


@no_values
@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("method", ["mean", "median", "mode", "std", "var"])
def test_statistics_no_values(stairs_func, closed, method):
    # GH241
    s = stairs_func(closed)
    assert np.isnan(getattr(s, method)())
    assert np.isnan(s.agg(method))
    assert s.agg([method]).isna().all()


@no_values
@pytest.mark.parametrize("closed", ["left", "right"])
def test_corr_no_values(stairs_func, closed):
    # GH241
    s = stairs_func(closed)
    assert np.isnan(s.corr(s))
    assert np.isnan(s.corr(s1(closed), (20, 30)))


@pytest.mark.parametrize(
    "s, minimum, maximum",
    [
        (Stairs(initial_value=4), 4, 4),
        (Stairs(initial_value=np.nan), np.nan, np.nan),
        (Stairs().layer(1), 0, 1),
        (undefined_between_steps("left"), 0, 0),
    ],
)
def test_describe_no_values(s, minimum, maximum):
    # GH241
    expected = [0, np.nan, np.nan, minimum, np.nan, np.nan, np.nan, maximum]
    assert np.array_equal(s.describe(), expected, equal_nan=True)


def test_describe_where_undefined():
    # GH241
    result = Stairs().layer(1, 4).clip(1, 4).describe(where=(5, 6))
    assert result["unique"] == 0
    assert result.drop("unique").isna().all()


def _expected_cov_corr(a, b, where, lag=0, clip="post"):
    # step points, bounds and lags are integers, so sampling between them is exact
    x = np.arange(*where) + 0.5
    if clip == "pre":
        x = x[(x + lag > where[0]) & (x + lag < where[1])]
    a, b = a.sample(x), b.sample(x + lag)
    defined = ~np.isnan(a) & ~np.isnan(b)
    a, b = a[defined], b[defined]
    if len(a) == 0:
        return np.nan, np.nan
    cov = np.mean(a * b) - np.mean(a) * np.mean(b)
    std = np.std(a) * np.std(b)
    return cov, cov / std if std > 0 else np.nan


def _cov_corr_pairs():
    s = Stairs(start=[10, 100], end=[20, 120])
    long = Stairs(start=15, end=300)
    return {
        "same": (s, s),
        "overlapping": (s, long),
        "disjoint": (s, Stairs(start=200, end=220)),
        "undefined parts": (s, long.mask((40, 105))),
        "nonzero ends": (s + 2, long.clip(5, 250)),
        "one step point": (s, Stairs(start=50)),
    }


@pytest.mark.parametrize("clip", ["pre", "post"])
@pytest.mark.parametrize("lag", [0, 5, -5, 90, -90, 1000, -1000])
@pytest.mark.parametrize("where", [(None, None), (0, None), (None, 110), (-2000, 2000)])
@pytest.mark.parametrize("pair", _cov_corr_pairs())
def test_cov_corr_range(pair, where, lag, clip):
    # GH268
    a, b = _cov_corr_pairs()[pair]
    points = np.concatenate([a.step_points, b.step_points])
    limits = (
        int(points.min()) if where[0] is None else where[0],
        int(points.max()) if where[1] is None else where[1],
    )
    cov, corr = _expected_cov_corr(a, b, limits, lag, clip)
    assert a.cov(b, where, lag, clip) == pytest.approx(cov, nan_ok=True)
    assert a.corr(b, where, lag, clip) == pytest.approx(corr, nan_ok=True)


@pytest.mark.parametrize("method", ["cov", "corr"])
def test_cov_corr_negative_lag(method):
    # GH268
    func = getattr(s1(), method)
    expected = getattr(s2(), method)(s1(), (-4, 10), lag=2)
    assert func(s2(), (-4, 10), lag=-2) == pytest.approx(expected)
    assert func(s2(), (-2, 10), lag=-2, clip="post") == pytest.approx(expected)


@pytest.mark.parametrize("method", ["cov", "corr"])
def test_cov_corr_empty_range(method):
    # GH268
    func = getattr(s1(), method)
    assert np.isnan(func(s1(), (50, None)))
    assert np.isnan(func(s1(), (None, -50)))
    assert np.isnan(getattr(Stairs(initial_value=1), method)(Stairs()))
    for where in [(5, 5), (6, 5), (np.inf, None), (None, -np.inf)]:
        with pytest.raises(ValueError, match="must be strictly less than"):
            func(s1(), where)
    with pytest.raises(ValueError, match="must be strictly less than"):
        func(s1(), (0, 5), lag=5)


def test_cov_corr_large_unsigned_points():
    # GH268
    low = 2**63 + 2**20
    points = pd.Series([low, low + 2**14], dtype="uint64")
    s = Stairs(start=points, end=points + 2**12)
    assert s.corr(s) == pytest.approx(1)
    assert s.cov(s) == pytest.approx(s.var())
