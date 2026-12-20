import pandas as pd
import pytest

from data_visualizer.analysis import analyze
from data_visualizer.charts import prepare_chart
from data_visualizer.reports import export_chart, export_file, export_report


def test_report_escapes_data_and_preserves_existing(tmp_path):
    frame = pd.DataFrame({"label": ["<script>"], "value": [3]})
    path = tmp_path / "report.html"
    export_report(path, frame, analyze(frame), "<Title>")
    text = path.read_text(encoding="utf-8")
    assert "&lt;script&gt;" in text and "&lt;Title&gt;" in text
    with pytest.raises(FileExistsError):
        export_report(path, frame, analyze(frame), "Replacement")
    assert path.read_text(encoding="utf-8") == text
    export_report(path, frame, analyze(frame), "Replacement", overwrite=True)
    assert "Replacement" in path.read_text(encoding="utf-8")


def test_failed_writer_preserves_existing(tmp_path):
    path = tmp_path / "existing.txt"
    path.write_bytes(b"original")

    def fail(stream):
        stream.write(b"partial")
        raise OSError("disk full")

    with pytest.raises(OSError):
        export_file(path, fail, overwrite=True)
    assert path.read_bytes() == b"original"
    assert list(tmp_path.iterdir()) == [path]


def test_png_export(tmp_path):
    frame = pd.DataFrame({"x": [1, 2], "y": [3, 4]})
    path = tmp_path / "chart.png"
    export_chart(path, prepare_chart(frame, "Scatter", "x", "y"))
    assert path.read_bytes().startswith(b"\x89PNG")
