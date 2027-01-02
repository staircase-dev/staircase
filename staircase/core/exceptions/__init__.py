"""
General exceptions
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from staircase.core.stairs import Stairs


class ClosedMismatchError(ValueError):
    def __init__(self, stairs1: Stairs, stairs2: Stairs) -> None:
        """
        Create a `ClosedMismatchError` indicating that `stairs1` and
        `stairs2` were supposed to have the same `clased` values but didn't.
        """
        super().__init__(
            f"`closed` values must be same but were {stairs1._closed} and {stairs2._closed}"
        )
