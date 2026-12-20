"""Prepare chart data and construct Matplotlib figures without pyplot."""

from dataclasses import dataclass
from math import isfinite

import pandas as pd
from matplotlib.figure import Figure
from pandas.api.types import is_bool_dtype, is_numeric_dtype

MAX_POINTS = 10_000
MAX_CATEGORIES = 30
COLORS = ("#087e83", "#376db3", "#ad7031", "#6956aa", "#499b72", "#bc5572")


@dataclass(frozen=True)
class ChartData:
    kind: str
    x_label: str
    y_label: str
    x: tuple[float, ...]
    y: tuple[float, ...]
    labels: tuple[str, ...]
    original_count: int


def prepare_chart(frame: pd.DataFrame, kind: str, x: str, y: str) -> ChartData:
    """Validate selections and prepare bounded chart data.

    Bar and pie charts sum values by label. Line and scatter plots sample
    evenly in row order when the usable record count exceeds MAX_POINTS.
    """
    if kind not in {"Bar", "Line", "Pie", "Scatter"}:
        raise ValueError("Choose a supported chart type.")
    if x not in frame or y not in frame or x == y:
        raise ValueError("Choose two different existing columns.")

    def numeric(name: str) -> bool:
        return is_numeric_dtype(frame[name]) and not is_bool_dtype(frame[name])

    if not numeric(y) or (kind == "Scatter" and not numeric(x)):
        raise ValueError("The value column must be numeric. Scatter plots also need numeric X.")
    data = frame[[x, y]].dropna().copy()
    data = data[data[y].map(lambda value: isfinite(float(value)))]
    if numeric(x):
        data = data[data[x].map(lambda value: isfinite(float(value)))]
    if data.empty:
        raise ValueError("The selected columns have no usable paired values.")
    if kind == "Pie" and (data[y] < 0).any():
        raise ValueError("Pie values must be nonnegative with a positive total.")
    if kind in {"Bar", "Pie"}:
        grouped = data.groupby(x, sort=False, observed=True)[y].sum()
        if len(grouped) > MAX_CATEGORIES:
            raise ValueError(f"Choose a label column with at most {MAX_CATEGORIES} categories.")
        values = tuple(float(v) for v in grouped)
        if not all(isfinite(v) for v in values):
            raise ValueError("Grouped values must be finite.")
        if kind == "Pie" and (any(v < 0 for v in values) or sum(values) <= 0):
            raise ValueError("Pie values must be nonnegative with a positive total.")
        return ChartData(kind, x, y, (), values, tuple(map(str, grouped.index)), len(data))
    count = len(data)
    if count > MAX_POINTS:
        indices = [i * (count - 1) // (MAX_POINTS - 1) for i in range(MAX_POINTS)]
        data = data.iloc[indices]
    xs = tuple(float(v) for v in data[x]) if numeric(x) else ()
    labels = () if numeric(x) else tuple(map(str, data[x]))
    return ChartData(kind, x, y, xs, tuple(float(v) for v in data[y]), labels, count)


def build_figure(data: ChartData) -> Figure:
    """Create an independent figure suitable for Tk or Agg rendering."""
    figure = Figure(figsize=(8, 5), dpi=100, layout="constrained", facecolor="white")
    axes = figure.subplots()
    if data.kind == "Pie":
        axes.pie(data.y, labels=data.labels, autopct="%1.1f%%",
                 colors=[COLORS[i % len(COLORS)] for i in range(len(data.y))])
        axes.set_title(f"{data.y_label} by {data.x_label}")
        return figure
    positions = list(range(len(data.y))) if data.labels else data.x
    if data.kind == "Bar":
        axes.bar(range(len(data.y)), data.y,
                 color=[COLORS[i % len(COLORS)] for i in range(len(data.y))])
        positions = list(range(len(data.y)))
    elif data.kind == "Line":
        axes.plot(positions, data.y, color=COLORS[0], linewidth=2)
    else:
        axes.scatter(positions, data.y, color=COLORS[1], alpha=0.7, s=22)
    if data.labels:
        stride = max(1, len(data.labels) // 15)
        ticks = list(range(0, len(data.labels), stride))
        axes.set_xticks(ticks, [data.labels[i] for i in ticks], rotation=35, ha="right")
    axes.set_xlabel(data.x_label)
    axes.set_ylabel(data.y_label)
    axes.set_title(f"{data.y_label} by {data.x_label}")
    axes.grid(axis="y", alpha=0.22)
    axes.set_axisbelow(True)
    return figure
