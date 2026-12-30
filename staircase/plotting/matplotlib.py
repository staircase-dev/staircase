from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pandas.plotting import register_matplotlib_converters

from staircase.util._decorators import Appender

from . import docstrings

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.collections import LineCollection
    from matplotlib.lines import Line2D

    from staircase.core.stairs import Stairs


def _draw_arrows(
    frame: pd.DataFrame,
    ax: Axes,
    color: Any,
    linewidth: float,
    arrow_kwargs: dict[str, Any],
) -> None:

    ax.get_ylim()  # bugfix to trigger axes transform

    axis_to_data = ax.transAxes + ax.transData.inverted()
    axes_lims = axis_to_data.transform([(0, 0), (1, 1)])
    head_width = (axes_lims[1, 1] - axes_lims[0, 1]) * 0.03
    arrow_length = (axes_lims[1, 0] - axes_lims[0, 0]) * 0.1

    if len(frame) == 1:
        y = frame.iloc[0, -1]
        x = sum(ax.get_xlim()) / 2
        frame = pd.DataFrame(
            {
                "start": [None, x],
                "end": [x, None],
                "value": [y, y],
            }
        )
    arrow_kwargs = dict(arrow_kwargs)
    if "lw" in arrow_kwargs:  # matplotlib does not accept both
        arrow_kwargs["linewidth"] = arrow_kwargs.pop("lw")
    kwargs: dict[str, Any] = {
        "head_width": head_width,
        "head_length": arrow_length * 0.5,
        "color": color,
        "linewidth": linewidth,
        **arrow_kwargs,
    }
    if not pd.isnull(frame.iloc[-1]["start"]):
        x = frame.iloc[-1]["start"]
        y = frame.iloc[-1]["value"]
        ax.arrow(
            x,
            y,
            arrow_length,
            0,
            **kwargs,
        )
    if not pd.isnull(frame.iloc[0]["value"]):
        x = frame.iloc[0]["end"]
        y = frame.iloc[0]["value"]
        ax.arrow(
            x,
            y,
            -arrow_length,
            0,
            **kwargs,
        )


def _plot_matplotlib_steps(
    frame: pd.DataFrame, ax: Axes, **kwargs: Any
) -> list[Line2D]:
    first_end: Any = frame.loc[0, "end"]
    frame.loc[0, "start"] = first_end

    return ax.step(
        frame["start"],
        frame["value"],
        where="post",
        **kwargs,
    )


def _plot_matplotlib_hlines(
    frame: pd.DataFrame, ax: Axes, **kwargs: Any
) -> LineCollection:
    plot_data = frame.iloc[1:-1].loc[lambda df: df["value"].notnull()]

    return ax.hlines(
        plot_data["value"],
        plot_data["start"],
        plot_data["end"],
        **kwargs,
    )


@Appender(docstrings.matplotlib_docstring, join="\n", indents=1)
def plot(
    self: Stairs,
    ax: Axes | None = None,
    style: Literal["step", "hlines"] = "step",
    arrows: bool = False,
    linewidth: float = 1,
    arrow_kwargs: dict[str, Any] | None = None,
    **kwargs: Any,
) -> Axes:
    if style not in ("step", "hlines"):
        raise ValueError(f"'style' must be 'step' or 'hlines', got {style!r}.")
    if "lw" in kwargs:  # `lw` is matplotlib's alias for `linewidth`
        linewidth = kwargs.pop("lw")
    if "c" in kwargs:  # `c` is matplotlib's alias for `color`, but not for `hlines`
        kwargs["color"] = kwargs.pop("c")
    register_matplotlib_converters()
    # TODO warn if style is hlines and arrow is None
    if arrow_kwargs is None:
        arrow_kwargs = {}
    if ax is None:
        _, ax = plt.subplots()
    frame = self.to_frame()
    if len(frame) == 1:
        value: Any = frame.iloc[0, -1]
        if not np.isnan(value):
            if arrows:
                color = kwargs.get("color", None)
                _draw_arrows(frame, ax, color, linewidth, arrow_kwargs)
            else:
                kwargs["linewidth"] = linewidth
                ax.axhline(value, **kwargs)
        return ax
    if style == "step":
        lines = _plot_matplotlib_steps(frame, ax=ax, linewidth=linewidth, **kwargs)
        color = lines[0].get_color()
    else:
        segments = _plot_matplotlib_hlines(frame, ax=ax, linewidth=linewidth, **kwargs)
        color = segments.get_colors()[0]
    if arrows or style == "hlines":
        _draw_arrows(frame, ax, color, linewidth, arrow_kwargs)
    return ax
