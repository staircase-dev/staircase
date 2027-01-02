from typing import (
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
)
from typing import Type as type_t
from typing import TypeVar, Union

if TYPE_CHECKING:
    # Aliases for use in annotations.  They only exist for type checkers, so modules
    # must import them in an "if TYPE_CHECKING" block too.
    import datetime
    from typing import Literal, TypeAlias

    import numpy as np
    import pandas as pd
    from pandas.api.typing import NaTType, NAType

    from staircase.constants import Inf, NegInf
    from staircase.core.arrays.extension import StairsArray
    from staircase.core.stairs import Stairs

    # a value of a step function
    Number: TypeAlias = float | np.number
    Numbers: TypeAlias = Sequence[Number] | np.ndarray | pd.Series | pd.Index

    # a distance between two points in the domain of a step function
    # NaTType is included because, without pandas-stubs, pyright considers
    # pandas.Timedelta(...) and pandas.Timestamp(...) to be a possible NaT
    Offset: TypeAlias = (
        Number | pd.Timedelta | datetime.timedelta | np.timedelta64 | NaTType
    )

    # a point in the domain of a step function
    Point: TypeAlias = Offset | pd.Timestamp | datetime.datetime | np.datetime64
    Points: TypeAlias = Sequence[Point | None] | np.ndarray | pd.Series | pd.Index

    # an endpoint of an interval, where None is an infinite endpoint
    Bound: TypeAlias = Point | Inf | NegInf | None

    # a pair of endpoints, where strings are converted to timestamps
    Interval: TypeAlias = Sequence[Bound | str]

    # several step functions, where the keys of a mapping are used as labels
    StairsCollection: TypeAlias = (
        Sequence[Stairs]
        | Mapping[Any, Stairs]
        | np.ndarray
        | pd.Series
        | pd.Index
        | StairsArray
    )

    # the other operand of a StairsArray operator.  Series and Index are not included
    # because pandas handles these, and the result can be a Series or Index.
    ArrayOperand: TypeAlias = (
        Number
        | Stairs
        | NAType
        | Sequence[Number | Stairs | NAType | None]
        | np.ndarray
        | StairsArray
    )

    Side: TypeAlias = Literal["left", "right"]
    IntervalClosed: TypeAlias = Literal["left", "right", "both", "neither"]

    # the parameters of the hist methods
    HistBins: TypeAlias = Literal["unit"] | Numbers | pd.IntervalIndex
    HistStat: TypeAlias = Literal["sum", "frequency", "density", "probability"]
