from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

from staircase.plotting import docstrings
from staircase.plotting.matplotlib import plot as plot_matplotlib
from staircase.util._decorators import Appender

if TYPE_CHECKING:
    from matplotlib.axes import Axes

    from staircase.core.stairs import Stairs
    from staircase.core.stats.distribution import Dist


class PlotAccessor:
    def __init__(self, stairs: Stairs) -> None:
        self._stairs = stairs

    def _dist(self) -> Dist:
        return self._stairs.dist

    @Appender(docstrings.matplotlib_docstring, join="\n", indents=1)
    def __call__(
        self,
        ax: Axes | None = None,
        style: Literal["step", "hlines"] = "step",
        arrows: bool = False,
        linewidth: float = 1,
        arrow_kwargs: dict[str, Any] | None = None,
        *,
        backend: str = "matplotlib",
        **kwargs: Any,
    ) -> Axes:
        # register_matplotlib_converters()
        # if self._stairs._data is None:
        #    return
        if backend == "matplotlib":
            return plot_matplotlib(
                self._stairs, ax, style, arrows, linewidth, arrow_kwargs, **kwargs
            )
        else:
            raise ValueError(f"Plotting backend {backend} not defined")

    def ecdf(self, backend: str = "matplotlib", **kwargs: Any) -> Axes:
        if backend == "matplotlib":
            return plot_matplotlib(self._dist().ecdf, **kwargs)
        else:
            raise ValueError(f"Plotting backend {backend} not defined")
