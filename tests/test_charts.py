import io

import pandas as pd
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg

from data_visualizer.charts import MAX_POINTS, build_figure, prepare_chart


@pytest.fixture
def frame():
    return pd.DataFrame({"group": ["A", "B", "A"], "x": [1, 2, 3], "value": [2, 3, 4]})


@pytest.mark.parametrize(("kind", "x"), [
    ("Bar", "group"), ("Line", "x"), ("Pie", "group"), ("Scatter", "x"),
])
def test_render_all_chart_types(frame, kind, x):
    data = prepare_chart(frame, kind, x, "value")
    figure = build_figure(data)
    output = io.BytesIO()
    FigureCanvasAgg(figure).print_png(output)
    assert output.getvalue().startswith(b"\x89PNG")


def test_grouping_and_invalid_selections(frame):
    data = prepare_chart(frame, "Bar", "group", "value")
    assert data.labels == ("A", "B")
    assert data.y == (6.0, 3.0)
    for kind, x, y in [("Scatter", "group", "value"), ("Bar", "x", "group"),
                       ("Line", "x", "x"), ("Unknown", "x", "value"),
                       ("Bar", "missing", "value")]:
        with pytest.raises(ValueError):
            prepare_chart(frame, kind, x, y)


def test_invalid_pie_and_nonfinite_values():
    frame = pd.DataFrame({"group": ["a", "b"], "value": [-1, 2]})
    with pytest.raises(ValueError, match="nonnegative"):
        prepare_chart(frame, "Pie", "group", "value")
    frame["value"] = [float("inf"), float("nan")]
    with pytest.raises(ValueError, match="usable"):
        prepare_chart(frame, "Bar", "group", "value")


def test_category_limit_and_sampling():
    frame = pd.DataFrame({"x": range(MAX_POINTS + 1), "y": range(MAX_POINTS + 1)})
    with pytest.raises(ValueError, match="categories"):
        prepare_chart(frame, "Bar", "x", "y")
    data = prepare_chart(frame, "Scatter", "x", "y")
    assert len(data.y) == MAX_POINTS
    assert data.original_count == MAX_POINTS + 1
