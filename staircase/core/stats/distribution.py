from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, Literal, cast, overload

import numpy as np
import pandas as pd

from staircase.core.stairs import Stairs

if TYPE_CHECKING:
    from typing import Self

    from staircase._typing import (
        HistBins,
        HistStat,
        Number,
        Numbers,
        Point,
        Points,
        Side,
    )


class Xtiles(Stairs):

    class_name: str | None = None
    scale_factor: int  # defined by the subclasses

    @overload
    def sample(self, x: Point, include_index: Literal[False] = False) -> float:
        ...

    @overload
    def sample(self, x: Points, include_index: Literal[False] = False) -> np.ndarray:
        ...

    @overload
    def sample(self, x: Point | Points, include_index: Literal[True]) -> pd.Series:
        ...

    @overload
    def sample(self, x: Point | Points, include_index: bool = False) -> Any:
        ...

    def sample(
        self, x: Point | Points, include_index: bool = False
    ) -> float | np.ndarray | pd.Series:
        limit: Any = self.limit  # its overloads don't accept these unions
        left = limit(x, "left", include_index)
        right = limit(x, "right", include_index)
        return (left + right) / 2

    # only numbers, unlike the points of other step functions
    @overload  # type: ignore[override]
    def __call__(self, x: Number, include_index: Literal[False] = False) -> float:
        ...

    @overload
    def __call__(self, x: Numbers, include_index: Literal[False] = False) -> np.ndarray:
        ...

    @overload
    def __call__(self, x: Number | Numbers, include_index: Literal[True]) -> pd.Series:
        ...

    @overload
    def __call__(self, x: Number | Numbers, include_index: bool = False) -> Any:
        ...

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        return self.sample(*args, **kwargs)

    @classmethod
    def from_ecdf(cls, ecdf: ECDF) -> Self:
        if ecdf.number_of_steps == 0:
            # there are no values, so every percentile is undefined
            return cls._new(
                initial_value=np.nan,
                data=pd.DataFrame({"value": []}, dtype="float64"),
            )
        assert ecdf._data is not None
        return cls._new(
            initial_value=ecdf._data.index[0],
            data=pd.DataFrame(
                {"value": np.append(ecdf._data.index, ecdf._data.index[-1])},
                index=np.append(0, ecdf._get_values().to_numpy() * cls.scale_factor),
            ),
        )


class Percentiles(Xtiles):

    class_name = "Percentiles"
    scale_factor = 100


class Fractiles(Xtiles):

    class_name = "Fractiles"
    scale_factor = 1

    def to_percentiles(self) -> Percentiles:

        data = self._get_values().copy()
        data.index = data.index * 100
        return Percentiles._new(initial_value=self.initial_value, data=data.to_frame())


class ECDF(Stairs):

    class_name = "ECDF"
    # a number or a Timedelta, depending on the domain
    _denormalize_probability_factor: Any

    @staticmethod
    def from_stairs(stairs: Stairs) -> ECDF:
        value_sums = stairs.value_sums(dropna=True)
        if value_sums is None:
            value_sums = pd.Series(dtype="float64")
        ecdf_deltas = value_sums.rename("delta")
        deltas_sum = ecdf_deltas.sum()
        normalized_probability_deltas = ecdf_deltas / deltas_sum

        ecdf = ECDF._new(
            initial_value=0,
            data=normalized_probability_deltas.to_frame(),
            closed="left",
        )
        ecdf._denormalize_probability_factor = deltas_sum
        return ecdf

    def copy(self) -> Self:
        new_instance = super().copy()
        new_instance._denormalize_probability_factor = (
            self._denormalize_probability_factor
        )
        return new_instance

    def hist(
        self,
        bins: HistBins = "unit",
        closed: Side = "left",
        stat: HistStat = "sum",
    ) -> pd.Series:

        step_points = self.step_points
        has_values = len(step_points) > 0
        if isinstance(bins, str) and bins == "unit":
            if has_values:
                round_func = math.floor if closed == "left" else math.ceil
                bins = range(
                    round_func(min(step_points)) - (closed == "right"),
                    round_func(max(step_points)) + (closed == "left") + 1,
                )
            else:
                bins = range(1)  # one bin edge, so no bins

        if not isinstance(bins, pd.IntervalIndex):
            bins = pd.IntervalIndex.from_breaks(cast(Any, bins), closed=closed)

        side = cast("Side", bins.closed)
        values = self.limit(bins.right, side=side) - self.limit(bins.left, side=side)

        if stat == "density":
            if np.isinf(bins.left).any() or np.isinf(bins.right).any():
                raise ValueError(
                    "'bins' must have finite edges if 'stat' is 'density', because the "
                    "density of an infinitely wide bin is not defined."
                )
            if not np.any(values):
                stat = "probability"  # both are zero, but the density would be 0 / 0

        # inspired by seaborn.histplot
        if stat != "probability":
            values = values * self._denormalize_probability_factor
            if stat in ("frequency", "density"):
                widths = bins.length
                if stat == "frequency":
                    values = values / widths
                elif stat == "density":
                    values = values / np.dot(values, widths)

        return pd.Series(
            data=values,
            index=bins,
            # dtype="float64",
        )

    def percentiles(self) -> Percentiles:
        return Percentiles.from_ecdf(self)

    def fractiles(self) -> Fractiles:
        return Fractiles.from_ecdf(self)


class Dist:
    def __init__(self, stairs: Stairs) -> None:
        self._reset()
        self._stairs = stairs

    def _reset(self) -> None:
        self._ecdf: ECDF | None = None
        self._fractiles: Fractiles | None = None
        self._percentiles: Percentiles | None = None

    @property
    def ecdf(self) -> ECDF:
        if self._ecdf is None:
            self._ecdf = ECDF.from_stairs(self._stairs)
        return self._ecdf

    def hist(
        self,
        bins: HistBins = "unit",
        closed: Side = "left",
        stat: HistStat = "sum",
    ) -> pd.Series:
        return self.ecdf.hist(bins, closed, stat)

    @property
    def fractile(self) -> Fractiles:
        if self._fractiles is None:
            self._fractiles = Fractiles.from_ecdf(self.ecdf)
        return self._fractiles

    @property
    def percentile(self) -> Percentiles:
        if self._percentiles is None:
            self._percentiles = Percentiles.from_ecdf(self.ecdf)
        return self._percentiles

    def quantiles(self, q: int) -> np.ndarray:
        if not isinstance(q, int):
            raise TypeError(f"'q' must be an int, got {type(q).__name__}.")
        if q <= 0:
            raise ValueError(f"'q' must be a positive integer, got {q}.")
        return self.fractile(np.linspace(0, 1, q + 1)[1:-1])


# def _get_dist(self):
#     if self._dist is None:
#         self._dist = Dist(self)
#     return self._dist
