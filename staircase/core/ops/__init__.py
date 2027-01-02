from typing import Any

from staircase.core.ops.arithmetic import add, divide, multiply, negate, subtract
from staircase.core.ops.common import make_operator
from staircase.core.ops.logical import (
    invert,
    logical_and,
    logical_or,
    logical_xor,
    make_boolean,
)
from staircase.core.ops.masking import clip, fillna, isna, mask, notna, where
from staircase.core.ops.relational import eq, ge, gt, identical, le, lt, ne
from staircase.core.ops.rops import (
    logical_rand,
    logical_ror,
    logical_rxor,
    radd,
    rdivide,
    rmultiply,
    rsubtract,
)


def add_operations(cls: Any) -> None:

    cls.negate = negate

    cls.add = add
    cls.subtract = subtract
    cls.clip = clip
    cls.mask = mask
    cls.where = where
    cls.isna = isna
    cls.notna = notna
    cls.fillna = fillna
    cls.multiply = multiply
    cls.divide = divide
    cls.eq = eq
    cls.ne = ne
    cls.lt = lt
    cls.gt = gt
    cls.le = le
    cls.ge = ge

    cls.__neg__ = negate
    cls.__add__ = make_operator(add)
    cls.__sub__ = make_operator(subtract)
    cls.__mul__ = make_operator(multiply)
    cls.__truediv__ = make_operator(divide)
    cls.__eq__ = make_operator(eq)
    cls.__ne__ = make_operator(ne)
    cls.__lt__ = make_operator(lt)
    cls.__gt__ = make_operator(gt)
    cls.__le__ = make_operator(le)
    cls.__ge__ = make_operator(ge)

    cls.invert = invert
    cls.logical_and = logical_and
    cls.logical_or = logical_or
    cls.logical_xor = logical_xor
    cls.make_boolean = make_boolean

    cls.__or__ = make_operator(logical_or)
    cls.__xor__ = make_operator(logical_xor)
    cls.__and__ = make_operator(logical_and)
    cls.__invert__ = invert

    cls.identical = identical

    cls.radd = radd
    cls.rdivide = rdivide
    cls.rmultiply = rmultiply
    cls.rsubtract = rsubtract
    cls.logical_rand = logical_rand
    cls.logical_ror = logical_ror
    cls.logical_rxor = logical_rxor

    cls.__radd__ = make_operator(radd)
    # cls.__rdiv__ = rdivide
    cls.__rtruediv__ = make_operator(rdivide)
    cls.__rmul__ = make_operator(rmultiply)
    cls.__rsub__ = make_operator(rsubtract)
    cls.__rand__ = make_operator(logical_rand)
    cls.__ror__ = make_operator(logical_ror)
    cls.__rxor__ = make_operator(logical_rxor)
