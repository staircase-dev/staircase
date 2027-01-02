from __future__ import annotations

from typing import TYPE_CHECKING

from staircase.core.ops import docstrings
from staircase.util._decorators import Appender

from .arithmetic import add, divide, multiply, subtract
from .logical import logical_and, logical_or, logical_xor

if TYPE_CHECKING:
    from staircase._typing import Number
    from staircase.core.stairs import Stairs


@Appender(docstrings.radd_docstring, join="\n", indents=1)
def radd(self: Stairs, other: Stairs | Number) -> Stairs:
    return add(other, self)


@Appender(docstrings.rdivide_docstring, join="\n", indents=1)
def rdivide(self: Stairs, other: Stairs | Number) -> Stairs:
    return divide(other, self)


@Appender(docstrings.rmultiply_docstring, join="\n", indents=1)
def rmultiply(self: Stairs, other: Stairs | Number) -> Stairs:
    return multiply(other, self)


@Appender(docstrings.rsubtract_docstring, join="\n", indents=1)
def rsubtract(self: Stairs, other: Stairs | Number) -> Stairs:
    return subtract(other, self)


@Appender(docstrings.logical_rand_docstring, join="\n", indents=1)
def logical_rand(self: Stairs, other: Stairs | Number) -> Stairs:
    return logical_and(other, self)


@Appender(docstrings.logical_ror_docstring, join="\n", indents=1)
def logical_ror(self: Stairs, other: Stairs | Number) -> Stairs:
    return logical_or(other, self)


@Appender(docstrings.logical_rxor_docstring, join="\n", indents=1)
def logical_rxor(self: Stairs, other: Stairs | Number) -> Stairs:
    return logical_xor(other, self)
