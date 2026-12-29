"""
Taken from pandas.core.accessor.py, with minor adjustments.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar, overload

T = TypeVar("T")


class CachedAccessor(Generic[T]):
    """
    Custom property-like object.
    A descriptor for caching accessors.

    Parameters
    ----------
    name : str
        Namespace that will be accessed under, e.g. ``sc.plot``.
    accessor : cls
        Class with the extension methods.
    """

    def __init__(self, name: str, accessor: type[T]) -> None:
        self._name = name
        self._accessor = accessor

    @overload
    def __get__(self, obj: None, cls: type) -> type[T]:
        ...

    @overload
    def __get__(self, obj: Any, cls: type) -> T:
        ...

    def __get__(self, obj: Any, cls: type) -> type[T] | T:
        if obj is None:
            # we're accessing the attribute of the class, i.e., Stairs.plot
            return self._accessor
        accessor: Any = self._accessor
        accessor_obj = accessor(obj)
        obj.__setattr__(self._name, accessor_obj)
        return accessor_obj
