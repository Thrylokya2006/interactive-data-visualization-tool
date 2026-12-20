import time
import tkinter as tk
from pathlib import Path

from data_visualizer.gui import PAGES, VisualizerApp


def test_gui_load_and_embedded_chart():
    root = tk.Tk()
    root.withdraw()
    app = VisualizerApp(root)

    def wait():
        deadline = time.monotonic() + 15
        while app.jobs.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(0.01)
        assert not app.jobs.busy

    try:
        for page in PAGES:
            app.navigate(page)
            assert app.page == page
        app.load(Path(__file__).resolve().parents[1] / "samples" / "example.csv")
        wait()
        assert app.dataset is not None
        app.navigate("Charts")
        app._generate()
        wait()
        assert app.chart is not None
        assert app.canvas is not None
    finally:
        app._close()
