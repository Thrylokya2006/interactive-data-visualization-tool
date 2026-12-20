"""Dataset summaries used by the interface and reports."""

from dataclasses import dataclass

import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype


@dataclass
class Analysis:
    rows: int
    columns: int
    missing: int
    duplicate_rows: int
    column_info: pd.DataFrame
    numeric_summary: pd.DataFrame
    numeric_columns: list[str]


def analyze(frame: pd.DataFrame) -> Analysis:
    """Summarize types, missing values and numeric distributions."""
    numeric = [name for name in frame.columns
               if is_numeric_dtype(frame[name]) and not is_bool_dtype(frame[name])]
    info = pd.DataFrame({
        "Column": frame.columns,
        "Type": [str(dtype) for dtype in frame.dtypes],
        "Missing": frame.isna().sum().to_numpy(),
        "Missing %": (frame.isna().mean().to_numpy() * 100).round(2),
    })
    summary = frame[numeric].describe().T if numeric else pd.DataFrame()
    return Analysis(len(frame), len(frame.columns), int(frame.isna().sum().sum()),
                    int(frame.duplicated().sum()), info, summary, numeric)
