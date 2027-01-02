import datetime
import operator

import numpy as np
import pandas as pd
import pytest

import staircase as sc
from staircase import Stairs
from staircase.core.ops.common import ClosedMismatchError


def s1(closed="left"):
    int_seq1 = Stairs(initial_value=0, closed=closed)
    int_seq1.layer(1, 10, 2)
    int_seq1.layer(-4, 5, -1.75)
    int_seq1.layer(3, 5, 2.5)
    int_seq1.layer(6, 7, -2.5)
    int_seq1.layer(7, 10, -2.5)
    return int_seq1


@pytest.mark.parametrize(
    ("left", "right", "ok"),
    [
        (Stairs(start=0, closed="left"), 1, True),
        (Stairs(start=0, closed="right"), 1, True),
        (1, Stairs(start=0, closed="left"), True),
        (1, Stairs(start=0, closed="right"), True),
        (Stairs(closed="left"), 1, True),
        (Stairs(closed="right"), 1, True),
        (1, Stairs(closed="left"), True),
        (1, Stairs(closed="right"), True),
        (s1(closed="left"), s1(closed="right"), False),
        (s1(closed="right"), s1(closed="left"), False),
    ],
)
@pytest.mark.parametrize(
    "op",
    [
        operator.add,
        operator.sub,
        operator.mul,
        operator.truediv,
        operator.eq,
        operator.ne,
        operator.lt,
        operator.gt,
        operator.le,
        operator.ge,
        operator.and_,
        operator.or_,
        operator.xor,
    ],
)
def test_binary_operation_closed_matching(left, right, op, ok):
    """
    A binary operation should throw a a `ClosedMismatchError` if:

    1. Both arguments are `Stairs` objects, and
    2. The arguments have different `closed` values, and
    3. Both arguments have a nonzero number of steps.

    For all our defined operations, test that the exception is thrown under the
    above conditions but not if the arguments are ok.
    """
    if ok:
        op(left, right)
    else:
        with pytest.raises(ClosedMismatchError):
            op(left, right)


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (datetime.date(2020, 1, 1), datetime.date(2020, 1, 2)),
        ([datetime.date(2020, 1, 1)], [datetime.date(2020, 1, 2)]),
    ],
)
def test_layering_args_warning(start, end):
    with pytest.warns(UserWarning, match="experimental"):
        Stairs(start=start, end=end)


@pytest.mark.parametrize(
    ("start", "end", "param"),
    [
        ("1", "2", "start"),
        ("2020", pd.Timestamp("2021"), "start"),
        (pd.Timestamp("2020"), "2021", "end"),
        (None, "2021", "end"),
        (["2020"], ["2021"], "start"),
        ([pd.Timestamp("2020")], ["2021"], "end"),
        (pd.Series(["2020", None], dtype=object), None, "start"),
        (pd.Series(["2020", "2021"], dtype="string"), None, "start"),
        (pd.Index(["2020"]), None, "start"),
        (np.array(["2020"]), None, "start"),
    ],
)
def test_layering_string_args_raises(start, end, param):
    # GH47 - strings are only accepted as column names when frame is given
    with pytest.raises(
        TypeError,
        match=(
            rf"Strings are not accepted as values for '{param}' \(got '[0-9]+'\)\."
            r".*pd\.Timestamp\(\.\.\.\).*pd\.to_datetime\(\.\.\.\).*"
            "only accepted .* as column names, when a dataframe is given with the "
            "'frame' parameter"
        ),
    ):
        Stairs().layer(start, end)


def test_layering_string_column_raises():
    # GH47 - columns of strings are not accepted either
    df = pd.DataFrame({"start": ["2020", "2021"], "end": ["2021", "2022"]})
    with pytest.raises(
        TypeError, match="Strings are not accepted as values for 'start'"
    ):
        Stairs(frame=df, start="start", end="end")


def test_layering_string_column_names():
    # GH47 - strings are accepted as column names when frame is given
    import warnings

    df = pd.DataFrame(
        {
            "start": pd.to_datetime(["2020", "2021"]),
            "end": pd.to_datetime(["2021", "2022"]),
        }
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = Stairs(frame=df, start="start", end="end")
    assert result.identical(Stairs().layer(df["start"], df["end"]))


@pytest.mark.parametrize(
    ("start", "end"),
    [(1, None), (None, 1), (1, sc.inf), (-sc.inf, 1)],
)
def test_layering_args_no_warning(start, end):
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        Stairs(start=start, end=end)
