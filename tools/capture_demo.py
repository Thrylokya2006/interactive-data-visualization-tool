"""Verify the running desktop workflow and capture genuine Windows screenshots."""

import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from window_capture import capture_window

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
from data_visualizer.gui import VisualizerApp


def main() -> None:
    output = PROJECT / "screenshots"
    output.mkdir(exist_ok=True)
    images = [output / "overview.png", output / "chart.png"]
    replace = sys.argv[1:] == ["--replace"]
    if any(path.exists() for path in images) and not replace:
        raise FileExistsError("Screenshots already exist. Use --replace to refresh them.")
    root = tk.Tk()
    app = VisualizerApp(root)

    def wait() -> None:
        deadline = time.monotonic() + 30
        while app.jobs.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(0.01)
        root.update()
        if app.jobs.busy:
            raise TimeoutError("Desktop task timed out.")

    def capture(path: Path) -> None:
        root.lift()
        root.update()
        time.sleep(0.3)
        root.update()
        image = capture_window(root)
        with path.open("wb" if replace else "xb") as stream:
            image.save(stream, format="PNG")

    try:
        app.load(PROJECT / "samples" / "example.csv")
        wait()
        assert app.dataset is not None
        capture(images[0])
        app.navigate("Charts")
        for kind in ("Bar", "Line", "Pie", "Scatter"):
            app.kind.set(kind)
            app._set_columns()
            app._generate()
            wait()
            assert app.chart is not None and app.chart.kind == kind
            if kind == "Bar":
                capture(images[1])
        with tempfile.TemporaryDirectory() as directory:
            chart = Path(directory) / "chart.png"
            report = Path(directory) / "report.html"
            with patch.object(app, "_destination", return_value=(chart, False)):
                app._save_chart()
                wait()
            with patch.object(app, "_destination", return_value=(report, False)):
                app._save_report()
                wait()
            assert chart.read_bytes().startswith(b"\x89PNG")
            assert "<html" in report.read_text(encoding="utf-8")
        print("Verified CSV loading, four embedded charts, PNG and HTML exports.")
        print("Captured overview.png and chart.png from the running application.")
    finally:
        app._close()


if __name__ == "__main__":
    main()
