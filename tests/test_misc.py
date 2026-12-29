import numpy as np
import pandas as pd
import pytest

import staircase as sc


def test_typing():
    from staircase._typing import (
        IO,
        TYPE_CHECKING,
        Any,
        AnyStr,
        Callable,
        Collection,
        Dict,
        Hashable,
        List,
        Mapping,
        Optional,
        Sequence,
        Tuple,
        TypeVar,
        Union,
        type_t,
    )


@pytest.mark.parametrize(
    "dates",
    [True, False],
)
@pytest.mark.parametrize(
    "positive_only",
    [True, False],
)
@pytest.mark.parametrize(
    "groups",
    [(), ("a", "b")],
)
@pytest.mark.parametrize(
    "seed",
    [None, 42],
)
def test_make_test_data(dates, positive_only, groups, seed):
    sc.make_test_data(
        dates=dates, positive_only=positive_only, groups=groups, seed=seed
    )


def test_accessor_non_Stairs_dtype():
    with pytest.raises(AttributeError):
        pd.Series([1]).sc


def test_accessor_inspection():
    # GH158
    dir(pd.Series([1]))


@pytest.mark.parametrize("initial_value, expected", [(0, False), (np.nan, True)])
def test_has_na_without_step_points(initial_value, expected):
    # GH86
    assert sc.Stairs(initial_value=initial_value)._has_na() is expected
