import pandas as pd

from data_visualizer.analysis import analyze


def test_summary_missing_duplicates_and_numeric():
    frame = pd.DataFrame({"group": ["A", "A", "B"], "value": [2.0, 2.0, None],
                          "flag": [True, True, False]})
    result = analyze(frame)
    assert (result.rows, result.columns, result.missing, result.duplicate_rows) == (3, 3, 1, 1)
    assert result.numeric_columns == ["value"]
    assert result.column_info.set_index("Column").loc["value", "Missing"] == 1
    assert result.numeric_summary.loc["value", "mean"] == 2


def test_no_numeric_columns():
    result = analyze(pd.DataFrame({"label": ["a", "b"]}))
    assert result.numeric_summary.empty
    assert result.numeric_columns == []
