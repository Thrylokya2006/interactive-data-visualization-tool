# Interactive Data Visualization Tool

A Windows desktop workspace for exploring CSV datasets with Pandas, Matplotlib and Tkinter. This portfolio project is an independent implementation.

## Features

- Import UTF-8 CSV files with or without a BOM, or explicitly choose Windows-1252 or Latin-1.
- Validate headers and row widths, with clear messages for empty, malformed or undecodable files.
- View row and column counts, missing cells, duplicate rows, column types and numeric statistics.
- Preview records in a scrollable table.
- Generate bar, line, pie and scatter charts with dynamic column selectors.
- Explore embedded charts with the Matplotlib navigation toolbar and export PNG images.
- Export a self-contained HTML analysis report.
- Run loading, chart preparation and exports in a worker, with results delivered to Tk through a queue.
- Confirm replacement of existing export files.

## Setup

Install Python 3.12 with Tcl/Tk support. Open PowerShell in this project directory.

```powershell
python --version
python -m tkinter
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

Close the Tk test window before continuing. If PowerShell activation is unavailable, use `.\.venv\Scripts\python.exe` in place of `python` for the remaining commands.

`requirements.txt` contains application dependencies. `requirements-dev.txt` includes those dependencies and pytest. For an application-only environment, install `requirements.txt` instead.

For the exact verified Windows development environment, install `requirements-lock.txt` instead of `requirements-dev.txt`.

## Run

```powershell
$env:PYTHONPATH = "src"
python -m data_visualizer
```

The environment variable tells Python where to find the package for this terminal session.

## Usage

1. Select an encoding and choose **Import CSV**. UTF-8 / BOM is the default.
2. Open **Overview** for dataset metrics, **Data Preview** for records, and **Analysis** for column details.
3. Open **Charts**, choose a chart type and columns, then select **Generate**. Y must be numeric. Scatter also requires numeric X.
4. Select **Save PNG** to export the last generated chart.
5. Open **Reports** and select **Export report** to save an HTML summary.
6. Confirm replacement if the chosen export path already exists.

The bundled `samples/example.csv` contains synthetic demonstration data. Bar and pie charts sum values by label and accept up to 30 categories. Pie values must be nonnegative with a positive total. Line and scatter charts use up to 10,000 evenly selected paired records. Missing and nonfinite pairs are omitted.

## Architecture

```text
src/data_visualizer/
  __main__.py       Desktop entry point
  gui.py            Tkinter pages and main-thread event handling
  data_loader.py    CSV validation and loading
  analysis.py       Dataset summaries
  charts.py         Chart preparation and object-oriented Matplotlib figures
  reports.py        HTML and PNG exports
  jobs.py           Background worker and result queue
tests/              pytest suite, including Agg chart rendering
samples/            Synthetic example CSV
screenshots/        Captured application windows
tools/              Windows demonstration and window capture
```

Matplotlib figures are created without pyplot. The interface embeds them using `FigureCanvasTkAgg` on the Tk thread. Export rendering uses an independent Agg canvas.

## Tests

```powershell
python -m pytest -v
```

Tests cover CSV validation and encodings, summaries, all four chart types, invalid selections, export preservation, worker results and GUI startup. GUI tests require a Windows desktop session with Tkinter.

## Screenshots

The application displaying the bundled synthetic example.

![Dataset overview](screenshots/overview.png)

![Embedded bar chart](screenshots/chart.png)

On Windows, `python tools/capture_demo.py --replace` verifies the sample workflow and replaces these screenshots with captures of the application window. Without `--replace`, the script refuses to replace existing images.

## Limitations

CSV files are loaded into memory. The preview displays up to 300 rows and 50 columns. The analysis page displays the first 200 column descriptions and 100 numeric summaries. The HTML report includes all summaries and the first 20 records. Very large datasets may require a separate processing workflow.
