"""Export reports and charts without silently replacing existing files."""

import html
import os
import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg

from .analysis import Analysis
from .charts import ChartData, build_figure


def export_file(path: Path, writer: Callable[[BinaryIO], None], *, overwrite: bool = False) -> None:
    """Write to a temporary file first, then publish with explicit overwrite control."""
    temporary = None
    created = False
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            writer(stream)
            stream.flush()
            os.fsync(stream.fileno())
        if overwrite:
            os.replace(temporary, path)
            temporary = None
        else:
            with path.open("xb") as destination:
                created = True
                with temporary.open("rb") as source:
                    shutil.copyfileobj(source, destination)
            created = False
    finally:
        if created:
            path.unlink(missing_ok=True)
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def export_chart(path: Path, data: ChartData, *, overwrite: bool = False) -> None:
    """Render a fresh PNG figure for export."""
    def write(stream: BinaryIO) -> None:
        figure = build_figure(data)
        FigureCanvasAgg(figure)
        figure.savefig(stream, format="png", dpi=150)

    export_file(path, write, overwrite=overwrite)


def export_report(
    path: Path, frame: pd.DataFrame, summary: Analysis, title: str, *,
    overwrite: bool = False,
) -> None:
    """Export an escaped, self-contained HTML analysis report."""
    def write(stream: BinaryIO) -> None:
        heading = html.escape(title)
        columns = summary.column_info.to_html(index=False, escape=True, border=0)
        numeric = (summary.numeric_summary.to_html(escape=True, border=0)
                   if not summary.numeric_summary.empty else "<p>No numeric columns.</p>")
        preview = frame.head(20).to_html(index=False, escape=True, border=0)
        document = (
            "<!doctype html><html lang='en'><meta charset='utf-8'>"
            f"<title>{heading}</title><style>body{{font:16px Segoe UI,Arial;max-width:1100px;"
            "margin:40px auto;color:#182c42}}table{border-collapse:collapse}"
            "th,td{padding:8px 12px;border-bottom:1px solid #d6e0e9;text-align:left}"
            "th{background:#edf2f7}</style>"
            f"<h1>{heading}</h1><p>{summary.rows} rows · {summary.columns} columns · "
            f"{summary.missing} missing cells · {summary.duplicate_rows} duplicate rows</p>"
            f"<h2>Column information</h2>{columns}<h2>Numeric summary</h2>{numeric}"
            f"<h2>First 20 records</h2>{preview}</html>"
        )
        stream.write(document.encode("utf-8"))

    export_file(path, write, overwrite=overwrite)
