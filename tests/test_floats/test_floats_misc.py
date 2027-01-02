import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import same_color

import staircase as sc
import staircase.test_data as test_data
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
def test_copy_and_equality(init_value):
    int_seq = Stairs(initial_value=init_value)
    int_seq_copy = int_seq.copy()
    assert int_seq.identical(int_seq_copy)
    assert int_seq_copy.identical(int_seq)


@pytest.mark.parametrize("init_value", [0, 1.25, -1.25, 2, -2])
def test_deepcopy(init_value):
    int_seq = Stairs(initial_value=init_value)
    int_seq_copy = int_seq.copy()
    int_seq_copy.layer(1, 2)
    assert not int_seq.identical(int_seq_copy)
    assert not int_seq_copy.identical(int_seq)


@pytest.mark.parametrize(
    "closed",
    ["left", "right"],
)
def test_copy_correct_closed_value(closed):
    result = Stairs(closed=closed).copy()
    assert result.closed == closed


def test_to_dataframe(s1_fix):
    s1_fix.to_frame()


@pytest.mark.parametrize(
    "kwargs, expected_index, expected_vals",
    [
        (
            {"window": (-1, 1)},
            [-5, -3, 0, 2, 4, 5, 6, 7, 9, 11],
            [0.0, -1.75, -1.75, 0.25, 2.75, 2.375, 0.75, -0.5, -0.5, 0.0],
        ),
        (
            {"window": (-2, 0)},
            [-4, -2, 1, 3, 5, 6, 7, 8, 10, 12],
            [0.0, -1.75, -1.75, 0.25, 2.75, 2.375, 0.75, -0.5, -0.5, 0.0],
        ),
        (
            {"window": (-1, 1), "where": (0, 8)},
            [1, 2, 4, 5, 6, 7],
            [-0.75, 0.25, 2.75, 2.375, 0.75, -0.5],
        ),
    ],
)
def test_s1_rolling_mean(s1_fix, kwargs, expected_index, expected_vals):
    rm = s1_fix.rolling_mean(**kwargs)
    assert list(rm.values) == expected_vals
    assert list(rm.index) == expected_index


@pytest.mark.parametrize("window", [(-1,), (-1, 0, 1)])
def test_rolling_mean_invalid_window(s1_fix, window):
    with pytest.raises(
        ValueError, match="'window' must be a list-like object of length 2"
    ):
        s1_fix.rolling_mean(window=window)


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"arrows": True, "style": "hlines"},
        {"arrows": False, "style": "hlines"},
        {"arrows": True, "style": "step"},
        {"arrows": False, "style": "step"},
    ],
)
def test_plot(s1_fix, kwargs):
    s1_fix.plot(**kwargs)


def test_plot_trivial_1():
    Stairs().plot()


def test_plot_trivial_2():
    Stairs(initial_value=np.nan).plot()


@pytest.mark.parametrize("style", ["step", "hlines"])
@pytest.mark.parametrize(
    "kwargs, color, linewidth",
    [
        ({}, "C0", 1),
        ({"color": "red"}, "red", 1),
        ({"color": None}, "C0", 1),
        ({"c": "red"}, "red", 1),
        ({"linewidth": 4}, "C0", 4),
        ({"lw": 4}, "C0", 4),
        ({"color": "red", "linewidth": 4}, "red", 4),
    ],
)
def test_plot_constant(style, kwargs, color, linewidth):
    # GH277
    ax = Stairs(initial_value=2).plot(style=style, **kwargs)
    (line,) = ax.lines
    assert list(line.get_ydata()) == [2, 2]
    assert same_color(line.get_color(), color)
    assert line.get_linewidth() == linewidth
    plt.close(ax.figure)


@pytest.mark.parametrize("style", ["step", "hlines"])
def test_plot_constant_arrows(style):
    # GH277
    s = Stairs(initial_value=2)
    ax = s.plot(style=style, arrows=True, color="red", linewidth=4)
    assert len(ax.lines) == 0
    assert len(ax.patches) == 2
    for arrow in ax.patches:
        assert same_color(arrow.get_facecolor(), "red")
        assert arrow.get_linewidth() == 4
    plt.close(ax.figure)


@pytest.mark.parametrize("initial_value, steps", [(2, False), (0, True)])
@pytest.mark.parametrize("style", ["step", "hlines"])
@pytest.mark.parametrize(
    "arrow_kwargs, color, linewidth",
    [
        (None, "blue", 2),
        ({"color": "red"}, "red", 2),
        ({"linewidth": 4}, "blue", 4),
        ({"color": "red", "linewidth": 4}, "red", 4),
    ],
)
def test_plot_arrow_kwargs(initial_value, steps, style, arrow_kwargs, color, linewidth):
    # GH281
    s = Stairs(initial_value=initial_value)
    if steps:
        s.layer(1, 3)
    ax = s.plot(
        style=style, arrows=True, arrow_kwargs=arrow_kwargs, color="blue", linewidth=2
    )
    assert len(ax.patches) == 2
    for arrow in ax.patches:
        assert same_color(arrow.get_facecolor(), color)
        assert arrow.get_linewidth() == linewidth
    # the step function itself does not change
    for line in ax.lines:
        assert same_color(line.get_color(), "blue")
        assert line.get_linewidth() == 2
    plt.close(ax.figure)


@pytest.mark.parametrize("initial_value, steps", [(2, False), (0, True)])
@pytest.mark.parametrize("style", ["step", "hlines"])
def test_plot_lw_alias(initial_value, steps, style):
    # GH284
    s = Stairs(initial_value=initial_value)
    if steps:
        s.layer(1, 3)
    ax = s.plot(style=style, lw=4)
    if style == "hlines" and steps:
        assert len(ax.collections) == 1
        for linewidth in ax.collections[0].get_linewidths():
            assert linewidth == 4
    else:
        assert len(ax.lines) == 1
        assert ax.lines[0].get_linewidth() == 4
    if style == "hlines" and steps:
        assert len(ax.patches) == 2
        for arrow in ax.patches:
            assert arrow.get_linewidth() == 4
    plt.close(ax.figure)


@pytest.mark.parametrize("initial_value, steps", [(2, False), (0, True)])
@pytest.mark.parametrize("style", ["step", "hlines"])
def test_plot_lw_alias_arrows(initial_value, steps, style):
    # GH284
    s = Stairs(initial_value=initial_value)
    if steps:
        s.layer(1, 3)
    ax = s.plot(style=style, arrows=True, lw=4)
    assert len(ax.patches) == 2
    for arrow in ax.patches:
        assert arrow.get_linewidth() == 4
    plt.close(ax.figure)


def test_plot_lw_alias_arrow_kwargs():
    # GH284: an explicit `lw` in arrow_kwargs still wins for the arrows
    s = Stairs(initial_value=0)
    s.layer(1, 3)
    ax = s.plot(arrows=True, lw=4, arrow_kwargs={"lw": 3})
    assert len(ax.patches) == 2
    for arrow in ax.patches:
        assert arrow.get_linewidth() == 3
    plt.close(ax.figure)


@pytest.mark.parametrize("initial_value, steps", [(2, False), (0, True)])
@pytest.mark.parametrize("style", ["step", "hlines"])
@pytest.mark.parametrize("arrows", [True, False])
def test_plot_c_alias(initial_value, steps, style, arrows):
    # GH288
    s = Stairs(initial_value=initial_value)
    if steps:
        s.layer(1, 3)
    ax = s.plot(style=style, arrows=arrows, c="red")
    # step functions without step points are drawn as a line or as arrows
    has_arrows = arrows or (steps and style == "hlines")
    assert len(ax.lines) + len(ax.collections) == int(steps or not arrows)
    assert len(ax.patches) == (2 if has_arrows else 0)
    for line in ax.lines:
        assert same_color(line.get_color(), "red")
    for segments in ax.collections:
        assert same_color(segments.get_colors(), "red")
    for arrow in ax.patches:
        assert same_color(arrow.get_facecolor(), "red")
        assert same_color(arrow.get_edgecolor(), "red")
    plt.close(ax.figure)


def test_plot_ecdf(s1_fix):
    s1_fix.plot.ecdf()


def test_plot_bad_backend(s1_fix):
    with pytest.raises(ValueError):
        s1_fix.plot(backend="")


def test_plot_ecdf_bad_backend(s1_fix):
    with pytest.raises(ValueError):
        s1_fix.plot.ecdf(backend="")


def test_plot_bad_style(s1_fix):
    with pytest.raises(ValueError, match="'style' must be 'step' or 'hlines'"):
        s1_fix.plot(style="line")


def test_diff(s1_fix):
    assert pd.Series.equals(
        s1_fix.diff(1).step_changes,
        pd.Series(
            {
                -4: -1.75,
                -3: 1.75,
                1: 2,
                2: -2,
                3: 2.5,
                4: -2.5,
                5: -0.75,
                6: -1.75,
                7: 2.5,
                10: 0.5,
                11: -0.5,
            }
        ),
    )


def test_str(s1_fix):
    assert str(s1_fix) is not None
    assert str(s1_fix) != ""


def test_repr(s1_fix):
    assert repr(s1_fix) is not None
    assert repr(s1_fix) != ""


def test_make_test_data():
    assert type(test_data.make_test_data()) == pd.DataFrame


def test_pipe(s1_fix):
    def is_stairs(s):
        return isinstance(s, Stairs)

    assert s1().pipe(is_stairs)


def test_step_changes(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.step_changes,
        pd.Series({-4: -1.75, 1: 2.0, 3: 2.5, 5: -0.75, 6: -2.5, 10: 0.5}),
        check_names=False,
        check_index_type=False,
    )


def test_step_values(s1_fix):
    pd.testing.assert_series_equal(
        s1_fix.step_values,
        pd.Series({-4: -1.75, 1: 0.25, 3: 2.75, 5: 2.0, 6: -0.5, 10: 0.0}),
        check_names=False,
        check_index_type=False,
    )


def test_step_points(s1_fix):
    assert list(s1_fix.step_points) == [-4, 1, 3, 5, 6, 10]


def test_step_changes_stepless():
    pd.testing.assert_series_equal(
        Stairs().step_changes,
        pd.Series([], dtype="float64"),
        check_names=False,
        check_index_type=False,
    )


def test_step_values_stepless():
    pd.testing.assert_series_equal(
        Stairs().step_values,
        pd.Series([], dtype="float64"),
        check_names=False,
        check_index_type=False,
    )


def test_step_points_stepless():
    assert list(Stairs().step_points) == []


@pytest.mark.parametrize(
    "closed",
    ["left", "right"],
)
def test_shift_correct_closed_value(closed):
    result = Stairs(start=1, end=2, closed=closed).shift(1)
    assert result.closed == closed


@pytest.mark.parametrize("closed, expected", [("left", [2, 1]), ("right", [1, 2])])
def test_shift_closed_without_step_points(closed, expected):
    # GH239
    result = Stairs(initial_value=1, closed=closed).shift(1)
    assert result.closed == closed
    assert result.identical(1)
    assert list(result.layer(1, 2).sample([1, 2])) == expected


def test_remove_redundant_step_points_invalid_state(s1_fix):
    # internal state that should never occur, but must not pass silently
    s1_fix._valid_deltas = False
    s1_fix._valid_values = False
    with pytest.raises(RuntimeError, match="neither deltas nor values are valid"):
        s1_fix._remove_redundant_step_points()


def _overlapping():
    return Stairs().layer(1, 3).layer(2, 5, 2)


def _partly_undefined():
    return _overlapping().mask((3, 4))


INFINITE_BOUNDS = [
    ((2, np.inf), (2, None)),
    ((-np.inf, 2), (None, 2)),
    ((-np.inf, np.inf), (None, None)),
    ((np.float32(-np.inf), np.float32(np.inf)), (None, None)),
]


@pytest.mark.parametrize("stairs", [_overlapping, _partly_undefined, Stairs])
@pytest.mark.parametrize("bounds, expected", INFINITE_BOUNDS)
@pytest.mark.parametrize(
    "func",
    [
        lambda s, bounds: s.clip(*bounds),
        lambda s, bounds: s.where(bounds),
        lambda s, bounds: s.mask(bounds),
        lambda s, bounds: s.layer(*bounds, 3),
        lambda s, bounds: s.layer([bounds[0], 1], [bounds[1], 4], [3, 2]),
    ],
    ids=["clip", "where", "mask", "layer", "layer_vector"],
)
def test_infinite_bounds(stairs, bounds, expected, func):
    # GH259 - infinite floats are equivalent to None, and don't add step points
    result = func(stairs(), bounds)
    assert np.isfinite(result.step_points).all()
    assert result.identical(func(stairs(), expected))


@pytest.mark.parametrize("stairs", [_overlapping, _partly_undefined])
@pytest.mark.parametrize("bounds, expected", INFINITE_BOUNDS)
@pytest.mark.parametrize(
    "func",
    [
        lambda s, where: s.agg(["mean", "integral", "std", "median", "max"], where),
        lambda s, where: s.describe(where),
        lambda s, where: s.cov(s, where),
        lambda s, where: s.cov(s, where, lag=1),
        lambda s, where: s.corr(s + s.shift(1), where),
        lambda s, where: s.rolling_mean((-1, 1), where),
    ],
    ids=["agg", "describe", "cov", "cov_lag", "corr", "rolling_mean"],
)
def test_statistics_infinite_bounds(stairs, bounds, expected, func):
    # GH259
    result, expected = (pd.Series(func(stairs(), x)) for x in (bounds, expected))
    pd.testing.assert_series_equal(result, expected)


@pytest.mark.parametrize("closed", ["left", "right"])
def test_slice_infinite_bounds(closed):
    # GH259
    ii = pd.IntervalIndex.from_breaks([-np.inf, 2, 4, np.inf], closed=closed)
    slices = _overlapping().slice(ii)
    assert slices.mean().to_list() == [1, 2.5, 2]
    assert slices.integral().to_list() == [1, 5, 2]
    expected = Stairs(initial_value=1).layer(2, 4, 1.5).layer(4, None)
    assert slices.resample("mean").identical(expected)


@pytest.mark.parametrize("stairs", [_overlapping, _partly_undefined])
@pytest.mark.parametrize("as_vector", [True, False])
@pytest.mark.parametrize(
    "start, end, change",
    [
        # equivalent to subtracting the interval from end to start
        (2, -np.inf, lambda s: s - Stairs().layer(None, 2)),
        (np.inf, 2, lambda s: s - Stairs().layer(2, None)),
        (np.inf, -np.inf, lambda s: s - 1),
        # empty intervals
        (np.inf, None, lambda s: s),
        (np.inf, np.inf, lambda s: s),
        (None, -np.inf, lambda s: s),
        (-np.inf, -np.inf, lambda s: s),
    ],
)
def test_layer_reversed_infinite_bounds(stairs, as_vector, start, end, change):
    # GH259 - as with finite points, where start can be larger than end
    expected = change(stairs())
    if as_vector:
        start, end = [start], [end]
    result = stairs().layer(start, end)
    assert np.isfinite(result.step_points).all()
    assert result.identical(expected)


@pytest.mark.parametrize(
    "bounds",
    [
        (np.inf, None),
        (None, -np.inf),
        (np.inf, np.inf),
        (np.inf, -np.inf),
        (2, -np.inf),
        (sc.inf, None),
        (None, -sc.inf),
    ],
)
def test_clip_empty_infinite_bounds(bounds):
    # GH259
    with pytest.raises(ValueError, match="'lower' must be strictly less than"):
        _overlapping().clip(*bounds)
    with pytest.raises(ValueError, match="'lower' must be strictly less than"):
        _overlapping().cov(_overlapping(), bounds, lag=1)


@pytest.mark.parametrize("method, func", [("cummax", np.fmax), ("cummin", np.fmin)])
@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("initial_value", [-1, 0, 1.5, np.nan])
@pytest.mark.parametrize(
    "values",
    [
        [1, 3, 2, -2, 0],
        [-1, -3, -2, -4, 0],
        [np.nan, 1, np.nan, 2, -2],
        [2, np.nan, 1, -5, np.nan],
        [np.nan, np.nan, 0, 0, 1],
    ],
)
def test_cummax_cummin(method, func, closed, initial_value, values):
    # GH89, GH90
    stairs = Stairs.from_values(
        initial_value, pd.Series(values, index=range(5)), closed=closed
    )
    original = stairs.copy()
    result = getattr(stairs, method)()
    points = np.arange(-1, 6, 0.5)
    sampled = stairs.sample(points)
    expected = np.where(np.isnan(sampled), np.nan, func.accumulate(sampled))
    np.testing.assert_array_equal(result.sample(points), expected)
    assert result.closed == closed
    assert stairs.identical(original)
    # there are no redundant step points
    steps = np.append([result.initial_value], result.step_values)
    assert not np.isclose(steps[1:], steps[:-1], equal_nan=True).any()


@pytest.mark.parametrize("method", ["cummax", "cummin"])
@pytest.mark.parametrize("closed", ["left", "right"])
@pytest.mark.parametrize("initial_value", [2, np.nan])
def test_cummax_cummin_without_step_points(method, closed, initial_value):
    # GH89, GH90
    stairs = Stairs(initial_value=initial_value, closed=closed)
    result = getattr(stairs, method)()
    assert result is not stairs
    assert result.identical(initial_value)
    assert result.closed == closed


def test_cummax_cummin_initial_value():
    # GH89, GH90 - the initial value is larger, or smaller, than every other value
    assert Stairs(start=1, end=3, value=-2).cummax().identical(0)
    assert Stairs(start=1, end=3, value=2).cummin().identical(0)
