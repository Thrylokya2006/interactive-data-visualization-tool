"""Tkinter desktop workspace for exploring CSV datasets."""

import gc
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from .analysis import Analysis, analyze
from .charts import ChartData, build_figure, prepare_chart
from .data_loader import load_csv
from .jobs import Jobs
from .reports import export_chart, export_report

NAVY = "#15283e"
BG = "#edf2f7"
INK = "#182c42"
TEAL = "#087e83"
PAGES = ("Overview", "Data Preview", "Charts", "Analysis", "Reports")


@dataclass
class Dataset:
    path: Path
    frame: pd.DataFrame
    analysis: Analysis


class VisualizerApp:
    """Own the widgets and process worker results on the Tk event loop."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        # Tk image and variable finalizers must run on the Tk thread. Collect
        # explicitly there while worker threads are active.
        self._gc_was_enabled = gc.isenabled()
        gc.disable()
        root.title("Interactive Data Visualization Tool")
        width = min(1180, max(940, root.winfo_screenwidth() - 60))
        height = min(760, max(580, root.winfo_screenheight() - 90))
        root.geometry(f"{width}x{height}+30+16")
        root.minsize(900, 560)
        root.configure(bg=BG)
        self.jobs = Jobs()
        self.dataset: Dataset | None = None
        self.chart: ChartData | None = None
        self.callback = None
        self.canvas = None
        self.toolbar = None
        self.status = tk.StringVar(value="Ready · Import a CSV to begin")
        self.encoding = tk.StringVar(value="UTF-8 / BOM")
        self.kind = tk.StringVar(value="Bar")
        self.x = tk.StringVar()
        self.y = tk.StringVar()
        self.page = "Overview"
        self._style()
        self._shell()
        root.protocol("WM_DELETE_WINDOW", self._close)
        self.poll_id = root.after(60, self._poll)

    def _style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), foreground=INK)
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG)
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"))
        style.configure("Muted.TLabel", foreground="#586b80")
        style.configure("Card.TFrame", background="white")
        style.configure("Card.TLabel", background="white")
        style.configure("CardTitle.TLabel", background="white", font=("Segoe UI", 13, "bold"))
        style.configure("TButton", padding=(12, 8), background="white")
        style.configure("Primary.TButton", background=TEAL, foreground="white",
                        font=("Segoe UI", 10, "bold"))
        style.map("Primary.TButton", background=[("active", "#06676b"), ("disabled", "#b9c8d0")])
        style.configure("TCombobox", padding=6)
        style.configure("Treeview", rowheight=30, background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=7,
                        background="#dfe9f1")
        style.configure("Horizontal.TProgressbar", background=TEAL)

    def _shell(self) -> None:
        sidebar = tk.Frame(self.root, bg=NAVY, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="Data Studio", bg=NAVY, fg="white",
                 font=("Segoe UI", 19, "bold")).pack(anchor="w", padx=20, pady=(24, 0))
        tk.Label(sidebar, text="VISUALIZATION WORKSPACE", bg=NAVY, fg="#9fb5c9",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=20, pady=(2, 24))
        self.nav = {}
        for page in PAGES:
            button = tk.Button(sidebar, text=page, anchor="w", bg=NAVY, fg="#d6e2ed",
                               activebackground="#254763", activeforeground="white",
                               relief="flat", bd=0, padx=16, pady=12,
                               font=("Segoe UI", 11), cursor="hand2",
                               command=lambda p=page: self.navigate(p))
            button.pack(fill="x", padx=10, pady=2)
            self.nav[page] = button
        main = ttk.Frame(self.root)
        main.pack(side="left", fill="both", expand=True)
        top = ttk.Frame(main, padding=(24, 14))
        top.pack(fill="x")
        self.import_button = ttk.Button(top, text="Import CSV", style="Primary.TButton",
                                        command=self._choose_file)
        self.import_button.pack(side="left")
        ttk.Label(top, text="Encoding", style="Muted.TLabel").pack(side="left", padx=(14, 6))
        self.encoding_box = ttk.Combobox(top, textvariable=self.encoding, state="readonly",
                                        values=("UTF-8 / BOM", "Windows-1252", "Latin-1"), width=15)
        self.encoding_box.pack(side="left")
        footer = ttk.Frame(main, padding=(18, 8))
        footer.pack(side="bottom", fill="x")
        ttk.Label(footer, textvariable=self.status, style="Muted.TLabel").pack(side="left")
        self.progress = ttk.Progressbar(footer, length=110, mode="indeterminate")
        self.progress.pack(side="right")
        self.content = ttk.Frame(main, padding=(24, 4, 24, 12))
        self.content.pack(fill="both", expand=True)
        self.frames = {}
        for page in PAGES:
            frame = ttk.Frame(self.content)
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.frames[page] = frame
        self.action_buttons = [self.import_button]
        self._overview()
        self._preview_page()
        self._charts_page()
        self._analysis_page()
        self._reports_page()
        self.navigate("Overview")
        self._refresh_buttons()

    def _heading(self, parent, title: str, subtitle: str) -> None:
        ttk.Label(parent, text=title, style="Title.TLabel").pack(anchor="w")
        ttk.Label(parent, text=subtitle, style="Muted.TLabel").pack(anchor="w", pady=(0, 14))

    def _card(self, parent):
        return ttk.Frame(parent, style="Card.TFrame", padding=14)

    def _overview(self) -> None:
        frame = self.frames["Overview"]
        self._heading(frame, "Dataset overview", "A summary of the active CSV dataset.")
        self.dataset_label = tk.StringVar(value="No dataset loaded")
        card = self._card(frame)
        card.pack(fill="x", pady=(0, 12))
        ttk.Label(card, text="Active dataset", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=self.dataset_label, style="Card.TLabel",
                  wraplength=650).pack(anchor="w", pady=(4, 0))
        metrics = ttk.Frame(frame)
        metrics.pack(fill="x", pady=(0, 12))
        self.metrics = []
        for index, label in enumerate(("Rows", "Columns", "Missing cells", "Duplicate rows")):
            metrics.columnconfigure(index, weight=1, uniform="metrics")
            card = self._card(metrics)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 6, 0))
            ttk.Label(card, text=label, style="Card.TLabel").pack(anchor="w")
            value = tk.StringVar(value="—")
            ttk.Label(card, textvariable=value, style="CardTitle.TLabel",
                      font=("Segoe UI", 22, "bold")).pack(anchor="w")
            self.metrics.append(value)
        card = self._card(frame)
        card.pack(fill="both", expand=True)
        ttk.Label(card, text="Getting started", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, text="Import a CSV, inspect its records, then choose columns to chart.",
                  style="Card.TLabel").pack(anchor="w", pady=6)
        self.overview_info = tk.StringVar(value="No file selected.")
        ttk.Label(card, textvariable=self.overview_info, style="Card.TLabel").pack(anchor="w")

    def _table(self, parent):
        container = self._card(parent)
        container.pack(fill="both", expand=True)
        tree = ttk.Treeview(container, show="headings")
        vertical = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        horizontal = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        return tree

    @staticmethod
    def _fill_table(tree, columns, rows) -> None:
        tree.delete(*tree.get_children())
        keys = tuple(f"c{i}" for i in range(len(columns)))
        tree.configure(columns=keys)
        for key, label in zip(keys, columns):
            tree.heading(key, text=str(label))
            tree.column(key, width=145, minwidth=70, stretch=False)
        for row in rows:
            tree.insert("", "end", values=tuple("" if pd.isna(v) else str(v) for v in row))

    def _preview_page(self) -> None:
        frame = self.frames["Data Preview"]
        self._heading(frame, "Data preview", "Inspect the first 300 records and 50 columns.")
        self.preview_tree = self._table(frame)

    def _charts_page(self) -> None:
        frame = self.frames["Charts"]
        self._heading(frame, "Chart workspace", "Choose a chart type and two columns.")
        card = self._card(frame)
        card.pack(fill="x", pady=(0, 10))
        for label, variable, values in (("Chart", self.kind, ("Bar", "Line", "Pie", "Scatter")),
                                        ("X / label", self.x, ()), ("Y / value", self.y, ())):
            group = ttk.Frame(card, style="Card.TFrame")
            group.pack(side="left", fill="x", expand=True, padx=(0, 8))
            ttk.Label(group, text=label, style="Card.TLabel").pack(anchor="w")
            box = ttk.Combobox(group, textvariable=variable, values=values, state="readonly", width=12)
            box.pack(fill="x", pady=(3, 0))
            if label == "Chart":
                box.bind("<<ComboboxSelected>>", lambda _: self._set_columns())
            elif label == "X / label":
                self.x_box = box
            else:
                self.y_box = box
        self.generate_button = ttk.Button(card, text="Generate", style="Primary.TButton",
                                          command=self._generate)
        self.generate_button.pack(side="left", padx=(0, 6))
        self.save_chart_button = ttk.Button(card, text="Save PNG", command=self._save_chart)
        self.save_chart_button.pack(side="left")
        self.action_buttons.extend((self.generate_button, self.save_chart_button))
        self.plot_area = self._card(frame)
        self.plot_area.pack(fill="both", expand=True)
        self.plot_hint = ttk.Label(self.plot_area, text="Generate a chart to display it here.",
                                   style="Card.TLabel")
        self.plot_hint.pack(anchor="center", expand=True)

    def _analysis_page(self) -> None:
        frame = self.frames["Analysis"]
        self._heading(frame, "Dataset analysis", "First 200 columns and 100 numeric summaries. Reports include all.")
        self.analysis_tree = self._table(frame)
        self.numeric_text = tk.Text(frame, height=6, bg="white", fg=INK, relief="flat",
                                    font=("Consolas", 10), state="disabled")
        self.numeric_text.pack(fill="x", pady=(10, 0))

    def _reports_page(self) -> None:
        frame = self.frames["Reports"]
        self._heading(frame, "Analysis reports", "Export a self-contained HTML summary.")
        card = self._card(frame)
        card.pack(fill="x")
        ttk.Label(card, text="HTML report", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, text="Includes dataset metrics, column information, numeric statistics and a record preview.",
                  style="Card.TLabel", wraplength=600).pack(anchor="w", pady=8)
        self.report_button = ttk.Button(card, text="Export report", style="Primary.TButton",
                                        command=self._save_report)
        self.report_button.pack(anchor="w")
        self.action_buttons.append(self.report_button)

    def navigate(self, page: str) -> None:
        self.page = page
        self.frames[page].lift()
        for name, button in self.nav.items():
            button.configure(bg="#254763" if name == page else NAVY,
                             fg="white" if name == page else "#d6e2ed")

    def _refresh_buttons(self) -> None:
        self.import_button.configure(state="disabled" if self.jobs.busy else "normal")
        available = self.dataset is not None and not self.jobs.busy
        self.generate_button.configure(state="normal" if available else "disabled")
        self.report_button.configure(state="normal" if available else "disabled")
        self.save_chart_button.configure(state="normal" if self.chart and not self.jobs.busy else "disabled")

    def _choose_file(self) -> None:
        path = filedialog.askopenfilename(parent=self.root, filetypes=[("CSV files", "*.csv"),
                                                                     ("All files", "*.*")])
        if path:
            self.load(Path(path))

    def load(self, path: Path) -> None:
        encoding = {"UTF-8 / BOM": "utf-8-sig", "Windows-1252": "cp1252",
                    "Latin-1": "latin-1"}[self.encoding.get()]

        def work():
            frame = load_csv(path, encoding)
            return Dataset(path, frame, analyze(frame))

        self._start("Loading dataset", work, self._loaded)

    def _loaded(self, dataset: Dataset) -> None:
        self.dataset = dataset
        self.chart = None
        self.dataset_label.set(dataset.path.name)
        a = dataset.analysis
        for variable, value in zip(self.metrics, (a.rows, a.columns, a.missing, a.duplicate_rows)):
            variable.set(f"{value:,}")
        self.overview_info.set("Dataset ready. Use Data Preview, Charts or Analysis to explore it.")
        preview = dataset.frame.iloc[:300, :50]
        self._fill_table(self.preview_tree, preview.columns,
                         preview.itertuples(index=False, name=None))
        self._fill_table(self.analysis_tree, a.column_info.columns,
                         a.column_info.head(200).itertuples(index=False, name=None))
        self.numeric_text.configure(state="normal")
        self.numeric_text.delete("1.0", "end")
        self.numeric_text.insert("end", a.numeric_summary.head(100).round(3).to_string()
                                 if not a.numeric_summary.empty else "No numeric columns.")
        self.numeric_text.configure(state="disabled")
        self._clear_plot()
        self._set_columns()
        self.navigate("Overview")

    def _set_columns(self) -> None:
        if self.dataset is None:
            return
        columns = list(self.dataset.frame.columns)
        numeric = self.dataset.analysis.numeric_columns
        choices = numeric if self.kind.get() == "Scatter" else columns
        self.x_box.configure(values=choices)
        self.y_box.configure(values=numeric)
        x = self.x.get() if self.x.get() in choices else next(iter(choices), "")
        y = self.y.get() if self.y.get() in numeric and self.y.get() != x else next(
            (name for name in numeric if name != x), "")
        if not y and numeric:
            y = numeric[0]
        self.x.set(x)
        self.y.set(y)

    def _clear_plot(self) -> None:
        for child in self.plot_area.winfo_children():
            child.destroy()
        self.canvas = self.toolbar = None
        self.plot_hint = ttk.Label(self.plot_area, text="Generate a chart to display it here.",
                                   style="Card.TLabel")
        self.plot_hint.pack(anchor="center", expand=True)

    def _generate(self) -> None:
        if self.dataset is None:
            return
        frame, kind, x, y = self.dataset.frame, self.kind.get(), self.x.get(), self.y.get()
        self._start("Preparing chart", lambda: prepare_chart(frame, kind, x, y), self._show_chart)

    def _show_chart(self, data: ChartData) -> None:
        figure = build_figure(data)
        self._clear_plot()
        self.plot_hint.destroy()
        self.canvas = FigureCanvasTkAgg(figure, master=self.plot_area)
        self.canvas.draw()
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.plot_area, pack_toolbar=False)
        self.toolbar.update()
        self.toolbar.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.chart = data
        if data.original_count > len(data.y) and data.kind in ("Line", "Scatter"):
            self.status.set(f"Chart ready · {len(data.y):,} of {data.original_count:,} paired rows shown")

    def _destination(self, extension: str) -> tuple[Path, bool] | None:
        name = filedialog.asksaveasfilename(parent=self.root, defaultextension=extension,
                                            filetypes=[(extension.upper()[1:] + " files", "*" + extension)],
                                            confirmoverwrite=False)
        if not name:
            return None
        path = Path(name)
        exists = path.exists()
        if exists and not messagebox.askyesno("Replace file?", f"Replace {path.name}?", parent=self.root):
            return None
        return path, exists

    def _save_chart(self) -> None:
        if self.chart is None:
            return
        destination = self._destination(".png")
        if destination:
            path, overwrite = destination
            data = self.chart
            self._start("Exporting chart", lambda: export_chart(path, data, overwrite=overwrite))

    def _save_report(self) -> None:
        if self.dataset is None:
            return
        destination = self._destination(".html")
        if destination:
            path, overwrite = destination
            dataset = self.dataset
            self._start("Exporting report", lambda: export_report(
                path, dataset.frame, dataset.analysis, dataset.path.stem, overwrite=overwrite))

    def _start(self, label, task, callback=None) -> None:
        if self.jobs.busy:
            return
        self.callback = callback
        self.jobs.start(task)
        self.status.set(label + "…")
        self.progress.start(12)
        self._refresh_buttons()

    def _poll(self) -> None:
        result = self.jobs.poll()
        if result is not None:
            success, value = result
            self.progress.stop()
            self.status.set("Ready" if success else "Operation failed")
            try:
                if success and self.callback:
                    self.callback(value)
                elif not success:
                    messagebox.showerror("Operation failed", str(value), parent=self.root)
            except Exception as error:
                self.status.set("Operation failed")
                messagebox.showerror("Operation failed", str(error), parent=self.root)
            self.callback = None
            self._refresh_buttons()
            gc.collect()
        self.poll_id = self.root.after(60, self._poll)

    def _close(self) -> None:
        if self.jobs.busy:
            self.status.set("Please wait for the current operation to finish.")
            return
        self.root.after_cancel(self.poll_id)
        self.canvas = self.toolbar = None
        self.root.destroy()
        gc.collect()
        if self._gc_was_enabled:
            gc.enable()


def main() -> None:
    root = tk.Tk()
    VisualizerApp(root)
    root.mainloop()
