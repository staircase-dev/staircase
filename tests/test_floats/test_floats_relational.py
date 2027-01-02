import operator

import numpy as np
import pandas as pd
import pytest

from staircase import Stairs, StairsArray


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


def test_lt(s1_fix, s2_fix):
    calc = s1_fix < s2_fix
    expected = Stairs(initial_value=0)
    expected.layer(-4, -2)
    expected.layer(2, 2.5)
    expected.layer(7, 10)
    assert calc.identical(expected), "LT calculation not what it should be"
    assert expected.identical(calc), "LT calculation not what it should be"


def test_gt(s1_fix, s2_fix):
    calc = s1_fix > s2_fix
    expected = Stairs(initial_value=0)
    expected.layer(1, 2)
    expected.layer(2.5, 7)
    assert calc.identical(expected), "GT calculation not what it should be"
    assert expected.identical(calc), "GT calculation not what it should be"


def test_le(s1_fix, s2_fix):
    calc = s1_fix <= s2_fix
    expected = Stairs(initial_value=1)
    expected.layer(1, 2, -1)
    expected.layer(2.5, 7, -1)
    assert calc.identical(expected), "LE calculation not what it should be"
    assert expected.identical(calc), "LE calculation not what it should be"


def test_ge(s1_fix, s2_fix):
    calc = s1_fix >= s2_fix
    expected = Stairs(initial_value=1)
    expected.layer(-4, -2, -1)
    expected.layer(2, 2.5, -1)
    expected.layer(7, 10, -1)
    assert calc.identical(expected), "GE calculation not what it should be"
    assert expected.identical(calc), "GE calculation not what it should be"


def test_eq_1(s1_fix, s2_fix):
    calc = s1_fix == s2_fix
    expected = Stairs(initial_value=1)
    expected.layer(-4, -2, -1)
    expected.layer(1, 10, -1)
    assert calc.identical(expected), "EQ calculation not what it should be"
    assert expected.identical(calc), "EQ calculation not what it should be"


def test_eq_2(s1_fix, s2_fix):
    calc = s1_fix == s2_fix
    expected = Stairs(initial_value=1)
    expected.layer(-4, -2, -1)
    expected.layer(1, 10, -1)
    assert calc.identical(expected), "EQ calculation not what it should be"
    assert expected.identical(calc), "EQ calculation not what it should be"


def test_ne(s1_fix, s2_fix):
    calc = s1_fix != s2_fix
    expected = Stairs(initial_value=0)
    expected.layer(-4, -2, 1)
    expected.layer(1, 10, 1)
    assert calc.identical(expected), "NOT EQUAL calculation not what it should be"
    assert expected.identical(calc), "NOT EQUAL calculation not what it should be"


def test_eq_3():
    assert Stairs(initial_value=3) == 3


def test_ne_3(s1_fix):
    assert s1_fix != 3


@pytest.mark.parametrize(
    "op",
    [
        operator.eq,
        operator.ne,
        operator.lt,
        operator.gt,
        operator.le,
        operator.ge,
    ],
)
@pytest.mark.parametrize(
    "closed",
    ["left", "right"],
)
@pytest.mark.parametrize(
    "operands",
    [("stairs", "stairs"), ("stairs", "scalar"), ("scalar", "stairs")],
)
def test_closed_binary_ops(op, closed, operands):
    operand_dict = {"stairs": Stairs(closed=closed), "scalar": 1}
    operand0 = operand_dict[operands[0]]
    operand1 = operand_dict[operands[1]]
    result = op(operand0, operand1)
    assert result.closed == closed


RELATIONAL_OPS = [
    operator.gt,
    operator.ge,
    operator.lt,
    operator.le,
    operator.eq,
    operator.ne,
]


@pytest.mark.parametrize("closed, other", [("left", "right"), ("right", "left")])
@pytest.mark.parametrize("op", RELATIONAL_OPS)
def test_closed_ignores_operand_without_step_points(op, closed, other):
    # GH235
    s = Stairs(closed=closed).layer(1, 2).layer(3, 4, 2)
    constant = Stairs(initial_value=1, closed=other)
    points = [0, 1, 1.5, 2, 3, 3.5, 4]
    for result, expected in [
        (op(constant, s), [op(1, value) for value in s.sample(points)]),
        (op(s, constant), [op(value, 1) for value in s.sample(points)]),
    ]:
        assert result.closed == closed
        assert result.sample(points).tolist() == expected


@pytest.mark.parametrize("op", RELATIONAL_OPS)
def test_closed_ignores_operand_without_step_points_array(op):
    # GH235
    s = Stairs(closed="right").layer(1, 2)
    constant = Stairs(initial_value=1)
    for result in (op(StairsArray([constant]), s), op(constant, StairsArray([s]))):
        assert result[0].closed == "right"
        assert result[0].sample([1, 2]).tolist() == [op(1, 0), op(1, 1)]


@pytest.mark.parametrize(
    "op",
    [
        operator.eq,
        operator.ne,
        operator.lt,
        operator.gt,
        operator.le,
        operator.ge,
    ],
)
@pytest.mark.parametrize(
    "nan_pos",
    ["first", "second"],
)
def test_binary_ops_with_nan(s1_fix, op, nan_pos):
    # GH109
    operands = (np.nan, s1_fix) if nan_pos == "first" else (s1_fix, np.nan)
    result = op(*operands)
    assert result._data is None, "wrong internal representation in resulting Stairs"


def test_identical_exact_unchanged(s1_fix):
    assert s1_fix.identical(s1())
    assert not s1_fix.identical(s1().layer(1, 2, 1e-15))
    assert not Stairs().layer(0, 1, 0.1 + 0.2).identical(Stairs().layer(0, 1, 0.3))


@pytest.mark.parametrize("tol", [{"atol": 1e-12}, {"rtol": 1e-12}])
def test_identical_tolerance_float_rounding(tol):
    # GH157
    sf1 = Stairs().layer(0, 1, 0.1 + 0.2)
    sf2 = Stairs().layer(0, 1, 0.3)
    assert not sf1.identical(sf2)
    assert sf1.identical(sf2, **tol)
    assert sf2.identical(sf1, **tol)


def test_identical_atol_boundary():
    # GH157
    sf1 = Stairs().layer(0, 1, 1)
    sf2 = Stairs().layer(0, 1, 1.5)
    assert sf1.identical(sf2, atol=0.5)
    assert not sf1.identical(sf2, atol=0.49)


def test_identical_rtol():
    # GH157, numpy.isclose semantics: abs(a - b) <= atol + rtol * abs(b)
    sf1 = Stairs().layer(0, 1, 100).layer(2, 3, 1)
    sf2 = Stairs().layer(0, 1, 101).layer(2, 3, 1)
    assert sf1.identical(sf2, rtol=0.01)
    assert not sf1.identical(sf2, rtol=0.009)
    assert not sf1.identical(Stairs().layer(0, 1, 101).layer(2, 3, 1.02), rtol=0.01)
    assert sf1.identical(sf2, rtol=0.005, atol=0.5)


def test_identical_tolerance_just_outside(s1_fix):
    # GH157
    perturbed = s1().layer(-1, 0, 1e-6)
    assert perturbed.identical(s1_fix, atol=1e-6)
    assert not perturbed.identical(s1_fix, atol=1e-7)
    assert not s1_fix.identical(perturbed, atol=1e-7)


def test_identical_tolerance_initial_value():
    # GH157
    sf1 = Stairs(initial_value=1).layer(0, 1)
    sf2 = Stairs(initial_value=1 + 1e-10).layer(0, 1)
    assert not sf1.identical(sf2)
    assert sf1.identical(sf2, atol=1e-9)
    assert not sf1.identical(sf2, atol=1e-11)
    assert Stairs(initial_value=1).identical(Stairs(initial_value=1.1), atol=0.2)
    assert not Stairs(initial_value=1).identical(Stairs(initial_value=1.1), atol=0.05)


def test_identical_tolerance_redundant_step():
    # GH157, one step function has a step change, within tolerance, that the
    # other does not have
    sf1 = Stairs.from_values(
        initial_value=0,
        values=pd.Series([1.0, 1.0 + 1e-15, 0.0], index=[0.0, 0.5, 1.0]),
    )
    sf2 = Stairs().layer(0, 1)
    assert len(sf1.step_points) == 3
    assert not sf1.identical(sf2)
    assert sf1.identical(sf2, atol=1e-12)
    assert sf2.identical(sf1, atol=1e-12)


def test_identical_tolerance_different_step_locations():
    # GH157, tolerance applies to values only
    sf1 = Stairs().layer(0, 1)
    sf2 = Stairs().layer(0, 1 + 1e-12)
    assert not sf1.identical(sf2, atol=1e-6)
    assert not sf2.identical(sf1, atol=1e-6)
    assert not sf1.identical(Stairs().layer(0.5, 1.5), atol=1e-6)


def test_identical_tolerance_int_and_float_step_points():
    # GH157
    sf1 = Stairs().layer(0, 1, 0.3)
    sf2 = Stairs().layer(0.0, 1.0, 0.1 + 0.2)
    assert sf1.identical(sf2, atol=1e-12)


def test_identical_tolerance_nan():
    # GH157
    sf1 = Stairs().layer(0, 1, 0.1 + 0.2).mask((2, 3))
    sf2 = Stairs().layer(0, 1, 0.3).mask((2, 3))
    assert sf1.identical(sf2, atol=1e-12)
    assert not sf1.identical(Stairs().layer(0, 1, 0.3), atol=1e-12)
    assert not Stairs().layer(0, 1, 0.3).identical(sf1, atol=1e-12)
    assert not sf1.identical(Stairs().layer(0, 1, 0.3).mask((2, 4)), atol=1e-12)
    assert Stairs(initial_value=np.nan).identical(np.nan, atol=1e-12)
    assert not Stairs(initial_value=np.nan).identical(0, atol=1e-12)
    assert not Stairs(initial_value=0).identical(np.nan, atol=1e-12)


def test_identical_tolerance_scalar():
    # GH157
    assert Stairs(initial_value=3 + 1e-13).identical(3, atol=1e-12)
    assert not Stairs(initial_value=3 + 1e-13).identical(3)
    assert not Stairs(initial_value=3.1).identical(3, atol=1e-12)
    sf = Stairs.from_values(
        initial_value=3,
        values=pd.Series([3 + 1e-13, 3.0], index=[0.0, 1.0]),
    )
    assert not sf.identical(3)
    assert sf.identical(3, atol=1e-12)
    assert not sf.identical(3, atol=1e-14)
    assert not Stairs().layer(0, 1).identical(0, atol=1e-12)


def test_identical_tolerance_constant_self():
    # GH157
    sf = Stairs.from_values(
        initial_value=3,
        values=pd.Series([3 + 1e-13, 3.0], index=[0.0, 1.0]),
    )
    assert Stairs(initial_value=3).identical(sf, atol=1e-12)
    assert not Stairs(initial_value=3).identical(sf, atol=1e-14)


@pytest.mark.parametrize("closed", ["left", "right"])
def test_identical_tolerance_closed(closed):
    # GH157
    sf1 = Stairs(closed=closed).layer(0, 1, 0.1 + 0.2).layer(1, 2, 0.7)
    sf2 = Stairs(closed=closed).layer(0, 1, 0.3).layer(1, 2, 0.7)
    assert sf1.identical(sf2, atol=1e-12)
    sf3 = Stairs(closed=closed).layer(0, 1, 0.3).layer(1, 2, 0.8)
    assert not sf1.identical(sf3, atol=1e-12)


@pytest.mark.parametrize("tol", [{"atol": -1e-12}, {"rtol": -1e-12}])
def test_identical_negative_tolerance_raises(s1_fix, tol):
    # GH157
    with pytest.raises(ValueError):
        s1_fix.identical(s1(), **tol)


def test_identical_does_not_change_step_points():
    # GH296 - integer step points of the second became floats with pandas 2
    s1, s2 = (
        Stairs.from_values(0, pd.Series([1.5, 0.0], index=[1, 2])) for _ in range(2)
    )
    assert s1.identical(s2)
    assert s1.step_values.index.dtype == s2.step_values.index.dtype == "int64"
