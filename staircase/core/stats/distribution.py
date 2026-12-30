from __future__ import annotations

import math

import numpy as np
import pandas as pd

import staircase as sc


class Xtiles(sc.core.stairs.Stairs):

    class_name: str | None = None
    scale_factor: int | None = None

    def sample(self, x, include_index=False):
        left = self.limit(x, "left", include_index)
        right = self.limit(x, "right", include_index)
        return (left + right) / 2

    def __call__(self, *args, **kwargs):
        return self.sample(*args, **kwargs)

    @classmethod
    def from_ecdf(cls, ecdf):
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
                index=np.append(0, ecdf._get_values().values * cls.scale_factor),
            ),
        )


class Percentiles(Xtiles):

    class_name = "Percentiles"
    scale_factor = 100


class Fractiles(Xtiles):

    class_name = "Fractiles"
    scale_factor = 1

    def to_percentiles(self):

        data = self._get_values().copy()
        data.index = data.index * 100
        return Percentiles._new(initial_value=self.initial_value, data=data.to_frame())


class ECDF(sc.core.stairs.Stairs):

    class_name = "ECDF"

    @staticmethod
    def from_stairs(stairs):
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

    def copy(self):
        new_instance = super().copy()
        new_instance._denormalize_probability_factor = (
            self._denormalize_probability_factor
        )
        return new_instance

    def hist(self, bins="unit", closed="left", stat="sum"):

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
            bins = pd.IntervalIndex.from_breaks(bins, closed=closed)

        values = self.limit(bins.right, side=bins.closed) - self.limit(
            bins.left, side=bins.closed
        )

        if stat == "density" and not np.any(values):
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

    def percentiles(self):
        return Percentiles.from_ecdf(self)

    def fractiles(self):
        return Fractiles.from_ecdf(self)


class Dist:
    def __init__(self, stairs):
        self._reset()
        self._stairs = stairs

    def _reset(self):
        self._ecdf = None
        self._fractiles = None
        self._percentiles = None

    @property
    def ecdf(self):
        if self._ecdf is None:
            self._ecdf = ECDF.from_stairs(self._stairs)
        return self._ecdf

    def hist(self, bins="unit", closed="left", stat="sum"):
        return self.ecdf.hist(bins, closed, stat)

    @property
    def fractile(self):
        if self._fractiles is None:
            self._fractiles = Fractiles.from_ecdf(self.ecdf)
        return self._fractiles

    @property
    def percentile(self):
        if self._percentiles is None:
            self._percentiles = Percentiles.from_ecdf(self.ecdf)
        return self._percentiles

    def quantiles(self, q):
        if not isinstance(q, int):
            raise TypeError(f"'q' must be an int, got {type(q).__name__}.")
        if q <= 0:
            raise ValueError(f"'q' must be a positive integer, got {q}.")
        return self.fractile(np.linspace(0, 1, q + 1)[1:-1])


# def _get_dist(self):
#     if self._dist is None:
#         self._dist = Dist(self)
#     return self._dist
