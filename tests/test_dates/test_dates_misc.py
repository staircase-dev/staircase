from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import pytest
import pytz

import staircase as sc
import staircase.test_data as test_data
from staircase import Stairs
from staircase.constants import inf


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


def test_plot(date_func):
    temp = timestamp(
        2020, 1, 1, date_func=date_func
    )  # hack to avoid plotting with timedeltas
    if not isinstance(temp, (pd.Timedelta, timedelta, np.timedelta64)):
        s1(date_func).plot()


def test_step_changes_dates(date_func):
    expected_step_changes = pd.Series(
        [2, 2.5, -2.5, -2.5, 0.5],
        index=[
            timestamp("2020-1-1", date_func=date_func),
            timestamp("2020-1-3", date_func=date_func),
            timestamp("2020-1-5", date_func=date_func),
            timestamp("2020-1-6", date_func=date_func),
            timestamp("2020-1-10", date_func=date_func),
        ],
    )
    pd.testing.assert_series_equal(
        s1(date_func).step_changes,
        expected_step_changes,
        check_names=False,
        check_index_type=False,
    )


def test_dataframe_dates(date_func):
    ans = pd.DataFrame(
        {
            "start": [
                -inf,
                timestamp("2020-01-01", date_func=date_func),
                timestamp("2020-01-03", date_func=date_func),
                timestamp("2020-01-05", date_func=date_func),
                timestamp("2020-01-06", date_func=date_func),
                timestamp("2020-01-10", date_func=date_func),
            ],
            "end": [
                timestamp("2020-01-01", date_func=date_func),
                timestamp("2020-01-03", date_func=date_func),
                timestamp("2020-01-05", date_func=date_func),
                timestamp("2020-01-06", date_func=date_func),
                timestamp("2020-01-10", date_func=date_func),
                inf,
            ],
            "value": [0, 2, 4.5, 2, -0.5, 0],
        }
    )
    pd.testing.assert_frame_equal(s1(date_func).to_frame(), ans)


def test_shift(date_func):
    ans = Stairs(initial_value=0)
    ans.layer(
        timestamp(2020, 1, 2, date_func=date_func),
        timestamp(2020, 1, 11, date_func=date_func),
        2,
    )
    ans.layer(
        timestamp(2020, 1, 4, date_func=date_func),
        timestamp(2020, 1, 6, date_func=date_func),
        2.5,
    )
    ans.layer(
        timestamp(2020, 1, 7, date_func=date_func),
        timestamp(2020, 1, 8, date_func=date_func),
        -2.5,
    )
    ans.layer(
        timestamp(2020, 1, 8, date_func=date_func),
        timestamp(2020, 1, 11, date_func=date_func),
        -2.5,
    )
    result = s1(date_func).shift(pd.Timedelta(24, unit="h"))
    assert bool(result == ans)
    assert_expected_type(result, date_func)


def test_make_test_data():
    assert isinstance(test_data.make_test_data(dates=True), pd.DataFrame)


@pytest.mark.parametrize(
    "kwargs",
    [
        {
            "lower": (2020, 1, 1),
        },
        {
            "lower": (2020, 1, 1),
            "upper": (2020, 1, 8),
        },
        {
            "upper": (2020, 1, 8),
        },
    ],
)
def test_clip_expected_type(date_func, kwargs):
    kwargs = kwargs.copy()
    kwargs = {key: timestamp(*val, date_func=date_func) for key, val in kwargs.items()}
    result = s1(date_func).clip(**kwargs)
    assert_expected_type(result, date_func)


def test_from_values(date_func):
    # this corresponds to the step function produced by S1 method
    values = pd.Series(
        [2, 4.5, 2, -0.5, 0],
        index=[
            timestamp(2020, 1, 1, date_func=date_func),
            timestamp(2020, 1, 3, date_func=date_func),
            timestamp(2020, 1, 5, date_func=date_func),
            timestamp(2020, 1, 6, date_func=date_func),
            timestamp(2020, 1, 10, date_func=date_func),
        ],
    )

    sf = Stairs.from_values(
        initial_value=0,
        values=values,
    )

    print(sf._data)
    print(s1(date_func)._data)
    assert sf.identical(s1(date_func))


def test_layering_with_nulls(date_func):
    # GH47 - nulls in start and end mean -inf and inf respectively, and are
    # ignored when checking that start and end are in the same domain
    result = s1(date_func).layer(
        [timestamp(2020, 1, 2, date_func=date_func), None, np.nan],
        [None, timestamp(2020, 1, 8, date_func=date_func), None],
    )
    expected = (
        s1(date_func)
        .layer(timestamp(2020, 1, 2, date_func=date_func), None)
        .layer(None, timestamp(2020, 1, 8, date_func=date_func))
        .layer(None, None)
    )
    assert result.identical(expected)
    assert_expected_type(result, date_func)


@pytest.mark.parametrize("null", [None, np.nan, pd.NaT])
def test_layering_scalar_null_start_end(date_func, null):
    # GH47 - a null scalar start or end means -inf or inf, as it does for vectors
    ts = timestamp(2020, 1, 2, date_func=date_func)
    assert s1(date_func).layer(null, ts).identical(s1(date_func).layer([null], [ts]))
    assert s1(date_func).layer(ts, null).identical(s1(date_func).layer([ts], [null]))
    assert s1(date_func).layer(null, ts).identical(s1(date_func).layer(None, ts))


@pytest.mark.parametrize(
    "start, end",
    [(1, 2), ([1], [2]), (1.5, None), (None, [2.5]), (np.inf, None)],
)
def test_layering_numeric_onto_dates_raises(date_func, start, end):
    # GH47
    with pytest.raises(
        TypeError,
        match=(
            "Cannot layer intervals with numeric start/end onto a step function "
            "whose step points are (datetime64|timedelta64)"
        ),
    ):
        s1(date_func).layer(start, end)


@pytest.mark.parametrize("vector", [True, False])
@pytest.mark.parametrize(
    "existing_tz, new_tz",
    [(None, "UTC"), ("UTC", None), (None, "Australia/Sydney")],
)
def test_layering_tz_aware_naive_mismatch_raises(vector, existing_tz, new_tz):
    # GH47
    sf = Stairs().layer(pd.Timestamp("2020", tz=existing_tz), None)
    start = pd.Timestamp("2021", tz=new_tz)
    if vector:
        start = [start]
    new_description = (
        "tz-naive" if new_tz is None else rf"tz-aware datetime \({new_tz}\)"
    )
    with pytest.raises(
        TypeError,
        match=(
            rf"Cannot layer intervals with {new_description}.* start/end onto a step "
            rf"function whose step points are datetime64\[.*\].  Datetimes must "
            "either all be tz-aware or all be tz-naive."
        ),
    ):
        sf.layer(start, None)


@pytest.mark.parametrize("vector", [True, False])
def test_layering_timedelta_onto_datetime_raises(vector):
    # GH47
    sf = Stairs().layer(pd.Timestamp("2020"), pd.Timestamp("2021"))
    start = pd.Timedelta("1D")
    if vector:
        start = [start]
    with pytest.raises(
        TypeError,
        match=(
            "Cannot layer intervals with timedelta start/end onto a step function "
            r"whose step points are datetime64\["
        ),
    ):
        sf.layer(start)


@pytest.mark.filterwarnings("ignore:An argument supplied has dtype object")
@pytest.mark.parametrize(
    "start, description",
    [
        (pd.Series([1, None], dtype=object), "numeric"),
        (pd.Series([pd.Timedelta("1D"), None], dtype=object), "timedelta"),
        (
            pd.Series(
                [
                    pd.Timestamp("2020-06-01", tz="UTC"),
                    pd.Timestamp("2020-07-01", tz="Australia/Sydney"),
                ],
                dtype=object,
            ),
            r"tz-aware datetime \(UTC\)",
        ),
    ],
)
def test_layering_object_dtype_onto_datetime_raises(start, description):
    # GH47 - the domain of object dtype vectors is inferred from their values
    sf = Stairs().layer(pd.Timestamp("2020"), pd.Timestamp("2021"))
    with pytest.raises(
        TypeError, match=f"Cannot layer intervals with {description} start/end"
    ):
        sf.layer(start)


@pytest.mark.filterwarnings("ignore:An argument supplied has dtype object")
def test_layering_object_dtype_unknown_domain_not_checked():
    # GH47 - if the domain of an object dtype vector cannot be determined, e.g.
    # datetime.date, then no domain check is made, and the existing behaviour
    # (an "experimental" warning) is kept
    sf = Stairs()
    sf.layer([date(2020, 1, 1), date(2020, 1, 3)], [date(2020, 1, 2), None])
    assert len(sf.step_points) == 3


@pytest.mark.parametrize("vector", [True, False])
def test_layering_tz_aware_different_tz(vector):
    # GH47 - tz-aware timestamps with different timezones are compatible, and the
    # step points keep the timezone of the step function
    sydney = pytz.timezone("Australia/Sydney")
    start = pd.Timestamp("2020-06-01", tz="UTC")
    end = pd.Timestamp("2020-07-01", tz="UTC")
    if vector:
        start, end = [start], [end]
    result = Stairs().layer(
        pd.Timestamp("2020", tz=sydney), pd.Timestamp("2021", tz=sydney)
    )
    result.layer(start, end)
    assert str(result._data.index.dtype.tz) == "Australia/Sydney"
    expected = pd.Series(
        [1, 2, 1, 0],
        index=pd.DatetimeIndex(
            [
                pd.Timestamp("2020", tz=sydney),
                pd.Timestamp("2020-06-01", tz="UTC").tz_convert(sydney),
                pd.Timestamp("2020-07-01", tz="UTC").tz_convert(sydney),
                pd.Timestamp("2021", tz=sydney),
            ]
        ),
    )
    pd.testing.assert_series_equal(
        result.step_values,
        expected,
        check_names=False,
        check_index_type=False,
        check_dtype=False,
        check_freq=False,
    )


@pytest.mark.parametrize("vector", [True, False])
def test_layering_different_datetime_resolution(vector):
    # GH47 - differences in datetime resolution are not a domain mismatch
    sf = Stairs().layer(
        pd.Timestamp("2020").as_unit("ns"), pd.Timestamp("2021").as_unit("ns")
    )
    start = pd.Timestamp("2020-06").as_unit("s")
    if vector:
        start = pd.Series([start]).astype("datetime64[s]")
    sf.layer(start)
    assert sf(pd.Timestamp("2020-07")) == 2


@pytest.mark.parametrize(
    "start, end",
    [
        (1, 2),
        (pd.Timestamp("2020"), pd.Timestamp("2021")),
        (pd.Timestamp("2020", tz="UTC"), pd.Timestamp("2021", tz="UTC")),
        (pd.Timedelta("1D"), pd.Timedelta("2D")),
    ],
)
@pytest.mark.parametrize(
    "existing",
    [
        lambda: Stairs(),
        lambda: Stairs(initial_value=2),
        lambda: Stairs().layer(None, None),
        lambda: Stairs()
        .layer(pd.Timestamp("2020"), pd.Timestamp("2021"))
        .layer(pd.Timestamp("2020"), pd.Timestamp("2021"), -1),
        lambda: Stairs().layer(1, 2).layer(1, 2, -1),
    ],
)
@pytest.mark.parametrize("vector", [True, False])
def test_layering_onto_step_function_without_step_points(existing, start, end, vector):
    # GH47 - any domain is valid when the step function has no step points
    sf = existing()
    initial_value = sf.initial_value
    if vector:
        start, end = [start], [end]
    sf.layer(start, end)
    assert sf.number_of_steps == 2
    assert sf.initial_value == initial_value


def test_identical_tolerance(date_func):
    # GH157
    sf1 = s1(date_func).layer(
        timestamp(2020, 1, 2, date_func=date_func),
        timestamp(2020, 1, 4, date_func=date_func),
        0.1 + 0.2,
    )
    sf2 = s1(date_func).layer(
        timestamp(2020, 1, 2, date_func=date_func),
        timestamp(2020, 1, 4, date_func=date_func),
        0.3,
    )
    assert not sf1.identical(sf2)
    assert sf1.identical(sf2, atol=1e-12)
    assert sf2.identical(sf1, rtol=1e-12)
    assert not sf1.identical(s1(date_func), atol=1e-12)
    sf3 = s1(date_func).layer(
        timestamp(2020, 1, 2, date_func=date_func),
        timestamp(2020, 1, 4, 1, date_func=date_func),
        0.3,
    )
    assert not sf1.identical(sf3, atol=1e-12)


def test_identical_tolerance_incompatible_domains():
    # GH157
    naive = Stairs().layer(pd.Timestamp("2020"), pd.Timestamp("2021"))
    aware = Stairs().layer(
        pd.Timestamp("2020", tz="UTC"), pd.Timestamp("2021", tz="UTC")
    )
    timedeltas = Stairs().layer(pd.Timedelta(1, "D"), pd.Timedelta(2, "D"))
    for sf1, sf2 in [(naive, aware), (aware, naive), (naive, timedeltas)]:
        assert not sf1.identical(sf2)
        assert not sf1.identical(sf2, atol=1e-12)


@pytest.mark.parametrize("tz", [None, "UTC"])
@pytest.mark.parametrize("method", ["layer", "mask", "clip lower", "clip upper"])
def test_point_with_finer_resolution_than_step_points(method, tz):
    # GH215
    start, end = (pd.Timestamp(year, tz=tz).as_unit("s") for year in ("2020", "2021"))
    s = Stairs().layer(start, end)
    point = pd.Timestamp("2020-06-01 00:00:00.123456789", tz=tz)
    result = {
        "layer": lambda: s.copy().layer(point),
        "mask": lambda: s.mask((pd.Timestamp("2020-02", tz=tz), point)),
        "clip lower": lambda: s.clip(point, end),
        "clip upper": lambda: s.clip(start, point),
    }[method]()
    february = pd.Timestamp("2020-02", tz=tz)
    expected = {
        "layer": [start, point, end],
        "mask": [start, february, point, end],
        "clip lower": [point, end],
        "clip upper": [start, point],
    }[method]
    # not step_points, which are timezone-naive
    assert list(result.step_changes.index) == expected


def test_timedelta_with_finer_resolution_than_step_points():
    # GH215
    hour = pd.Timedelta(1, "h").as_unit("s")
    point = pd.Timedelta(hour.as_unit("ns").value + 1)
    result = Stairs().layer(hour, 2 * hour).layer(point)
    assert list(result.step_points) == [hour, point, 2 * hour]


def test_layering_keeps_resolution_if_possible():
    # GH215 - dates which are out of bounds for nanoseconds can be used
    start, end = pd.Timestamp("1000").as_unit("s"), pd.Timestamp("4000").as_unit("s")
    s = Stairs().layer(start, end).layer(pd.Timestamp("2020").as_unit("ns"))
    assert list(s.step_points) == [start, pd.Timestamp("2020"), end]


@pytest.mark.parametrize("method", ["clip", "where", "mask"])
def test_infinite_float_bounds(date_func, method):
    # GH259 - infinite floats are equivalent to None, also for dates
    def func(*bounds):
        stairs = s1(date_func)
        return (
            stairs.clip(*bounds)
            if method == "clip"
            else getattr(stairs, method)(bounds)
        )

    ts = timestamp(2020, 1, 2, date_func=date_func)
    assert func(ts, np.inf).identical(func(ts, None))
    assert func(-np.inf, ts).identical(func(None, ts))
    assert func(-np.inf, np.inf).identical(func(None, None))


def _daily_stairs(start, unit, domain, scale=1):
    # the index has a frequency
    if domain == "timedelta":
        points = pd.timedelta_range(f"{start}D", periods=4, freq="D", unit=unit)
    else:
        tz = None if domain == "date" else domain
        points = pd.date_range(f"2020-1-{start}", periods=4, tz=tz, unit=unit)
    assert points.freq is not None
    return Stairs.from_values(0, pd.Series([1, 3, 2, 0], index=points) * scale)


@pytest.mark.parametrize("domain", ["date", "UTC", "Australia/Sydney", "timedelta"])
@pytest.mark.parametrize("unit1", ["s", "us", "ns"])
@pytest.mark.parametrize("unit2", ["s", "us", "ns"])
@pytest.mark.parametrize("use_changes", [False, True], ids=["values", "changes"])
def test_combine_points_with_frequency(domain, unit1, unit2, use_changes):
    # GH294 - the union of the step points could be incorrect with pandas 2
    left = _daily_stairs(1, unit1, domain)
    right = _daily_stairs(3, unit2, domain, scale=10)
    points = list(_daily_stairs(1, "ns", domain).step_values.index)
    points += list(_daily_stairs(3, "ns", domain).step_values.index)[2:]
    if use_changes:
        # these are added instead of the values, if either has them
        assert len(left.step_changes) == len(right.step_changes) == 4
    result = left + right
    assert list(result.step_values.index) == points
    assert result.step_values.tolist() == [1, 3, 12, 30, 20, 0]
    assert result.step_values.index.dtype != object
    assert list((left > right).step_values.index) == [points[0], points[2]]
    assert list(left.mask(right).step_values.index) == points[:3] + points[5:]
    assert not left.identical(right, atol=0.5)
    assert left.identical(left + 0.1, atol=0.5)
    # the operands don't change
    assert left._data.index.freq is not None and right._data.index.freq is not None


@pytest.mark.parametrize("tz", [None, "UTC", "Australia/Sydney"])
@pytest.mark.parametrize("units", [("s", "us"), ("us", "ns"), ("ns", "s")])
def test_combine_points_with_different_resolutions(tz, units):
    # GH294 - the step points had object dtype with pandas 2.0 and 2.1, and a timezone
    def func(unit1, unit2):
        points = pd.DatetimeIndex(["2020", "2021", "2022", "2023"], tz=tz)
        left = Stairs(start=points.as_unit(unit1)[:2], end=points.as_unit(unit1)[2:])
        right = Stairs(start=points.as_unit(unit2)[1:2], end=points.as_unit(unit2)[2:3])
        total = left + right
        assert total.step_values.index.dtype != object
        return [
            left.corr(total),
            total.clip(points[1], points[3]).mean(),
            total.sample(points[1]),
            total.slice(points).mean().tolist(),
            total.rolling_mean((-pd.Timedelta(1, "D"), pd.Timedelta(1, "D"))).tolist(),
        ]

    for result, expected in zip(func(*units), func("ns", "ns")):
        np.testing.assert_allclose(result, expected)


@pytest.mark.parametrize("domain", ["date", "UTC", "Australia/Sydney", "timedelta"])
@pytest.mark.parametrize("units", [("s", "us"), ("us", "ns"), ("ns", "s")])
@pytest.mark.parametrize("use_changes", [False, True], ids=["values", "changes"])
def test_identical_different_resolutions(domain, units, use_changes):
    # GH296 - this was False with pandas 2
    left, right = (_daily_stairs(1, unit, domain) for unit in units)
    if use_changes:
        # step functions made from step changes are compared without the values
        left, right = (
            Stairs(start=points[:2], end=points[2:], value=[1, 2])
            for points in (left._data.index, right._data.index)
        )
        assert not left._valid_values and not right._valid_values
    assert (left._data.index.unit, right._data.index.unit) == units
    assert left.identical(right) and right.identical(left)
    assert left.identical(right, atol=1e-12)
    assert pd.Series([left, right], dtype="Stairs").nunique() == 1
    for start, scale in [(2, 1), (1, 2)]:
        other = _daily_stairs(start, units[1], domain, scale)
        assert not left.identical(other) and not other.identical(left)


@pytest.mark.parametrize("dtype", ["datetime64", "timedelta64"])
def test_identical_out_of_bounds(dtype):
    # GH296 - 2 * 10**10 seconds is out of bounds for nanoseconds
    def func(points, unit):
        index = pd.Index(np.array(points, dtype=f"{dtype}[s]")).as_unit(unit)
        return Stairs.from_values(0, pd.Series([1, 0], index=index))

    far = func([1, 2 * 10**10], "s")
    assert far.identical(func([1, 2 * 10**10], "us"))
    assert not far.identical(func([1, 2], "ns"))
    assert not func([1, 2], "ns").identical(far)


def _mixed_resolution_stairs(kind):
    # The step points of the first are in nanoseconds, and the last step point of the
    # second is out of bounds for nanoseconds.
    day = 24 * 60 * 60
    start = {"M": 18262 * day, "m": 0}[kind]
    near = np.array([start, start + day], dtype=f"{kind}8[s]").astype(f"{kind}8[ns]")
    far = np.array([start, start + 175000 * day], dtype=f"{kind}8[s]")
    stairs = [
        Stairs.from_values(0, pd.Series([1, 2], index=pd.Index(points)))
        for points in (near, far.astype(f"{kind}8[us]"))
    ]
    return stairs[0], stairs[1]


@pytest.mark.parametrize("kind", ["M", "m"])
def test_sample_out_of_bounds_for_nanoseconds(kind):
    # GH299
    near, far = _mixed_resolution_stairs(kind)
    near_points, far_points = near.step_values.index, far.step_values.index
    assert far.sample(near_points[1]) == 1
    assert near.sample(far_points[1]) == 2
    assert list(far.sample(near_points)) == [1, 1]
    assert list(near.sample(far_points)) == [1, 2]
    assert list(far.limit(near_points, side="left")) == [0, 1]
    assert list(near.limit(far_points, side="left")) == [0, 2]
    # no resolution suits both points
    points = [near_points[0] + pd.Timedelta(1, "ns"), far_points[1]]
    for stairs in (near, far):
        assert list(stairs.sample(points)) == [1, 2]
        assert stairs.sample(points, include_index=True).tolist() == [1, 2]


@pytest.mark.parametrize("kind", ["M", "m"])
@pytest.mark.parametrize("func", [sc.sum, sc.max, sc.min, sc.mean])
def test_aggregate_out_of_bounds_for_nanoseconds(kind, func):
    # GH299 - as for near + far
    near, far = _mixed_resolution_stairs(kind)
    error = {"M": pd.errors.OutOfBoundsDatetime, "m": pd.errors.OutOfBoundsTimedelta}
    for stairs in ([near, far], [far, near]):
        with pytest.raises(error[kind]):
            func(stairs)


@pytest.mark.parametrize("kind", ["M", "m"])
def test_clip_out_of_bounds_for_nanoseconds(kind):
    # GH299
    near, far = _mixed_resolution_stairs(kind)
    lower, upper = near.step_values.index
    result = far.clip(lower, upper)
    assert list(result.step_values.index) == [lower, upper]
    assert result.step_values.iloc[0] == 1
    assert np.isnan(result.step_values.iloc[1])
    assert far.slice(pd.Index([lower, upper])).mean().tolist() == [1]


@pytest.mark.parametrize("side", ["left", "right"])
@pytest.mark.parametrize("date", ["2020-01-01", "1960-01-01"])
def test_limit_with_different_resolutions(side, date):
    # GH299 - points between two microseconds are not rounded to a step point
    point = pd.Timestamp(date)
    index = pd.DatetimeIndex([point]).as_unit("us")
    stairs = Stairs.from_values(0, pd.Series([1], index=index))
    nanosecond = pd.Timedelta(1, "ns")
    points = pd.DatetimeIndex([point]).as_unit("ns")
    assert stairs.limit(points - nanosecond, side=side)[0] == 0
    assert stairs.limit(points, side=side)[0] == (side == "right")
    assert stairs.limit(points + nanosecond, side=side)[0] == 1
    # and the other way around
    for offset, expected in [(-nanosecond, 1), (nanosecond, 0)]:
        values = pd.Series([1], index=points + offset)
        assert Stairs.from_values(0, values).limit(index, side=side)[0] == expected


@pytest.mark.parametrize("kind", ["M", "m"])
def test_identical_tolerance_out_of_bounds_for_nanoseconds(kind):
    # GH301 - the values differ by 1 between the last step points of each
    near, far = _mixed_resolution_stairs(kind)
    assert near.identical(far, atol=1) and far.identical(near, atol=1)
    assert not near.identical(far, atol=0.9) and not far.identical(near, atol=0.9)


@pytest.mark.parametrize("kind", ["M", "m"])
def test_identical_tolerance_step_out_of_bounds_for_nanoseconds(kind):
    # GH301 - the values only differ after a point which is out of bounds
    near, far = _mixed_resolution_stairs(kind)
    points = near.step_values.index.as_unit("us").append(far.step_values.index[1:])
    other = Stairs.from_values(0, pd.Series([1, 2, 2.5], index=points))
    assert near.identical(other, atol=0.5) and other.identical(near, rtol=0.25)
    assert not near.identical(other, atol=0.4) and not other.identical(near, rtol=0.2)


def test_cummax_cummin(date_func):
    # GH89, GH90
    def func(*days):
        return [timestamp(2020, 1, day, date_func=date_func) for day in days]

    stairs = Stairs.from_values(0, pd.Series([1, -1, 2, 0], index=func(1, 2, 3, 4)))
    cummax = Stairs.from_values(0, pd.Series([1, 2], index=func(1, 3)))
    cummin = Stairs.from_values(0, pd.Series([-1], index=func(2)))
    assert stairs.cummax().identical(cummax)
    assert stairs.cummin().identical(cummin)
