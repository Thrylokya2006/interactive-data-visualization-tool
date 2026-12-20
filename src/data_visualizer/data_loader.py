"""Validate and load comma-separated datasets."""

import csv
from pathlib import Path

import pandas as pd


class DatasetError(ValueError):
    """A CSV could not be decoded or validated."""


def load_csv(path: Path, encoding: str = "utf-8-sig") -> pd.DataFrame:
    """Load a rectangular CSV with unique, nonempty column names.

    The default accepts UTF-8 with or without a BOM. Other encodings can be
    selected explicitly to avoid silently replacing undecodable characters.
    """
    try:
        with path.open("r", encoding=encoding, newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader, None)
            if not header or not any(cell.strip() for cell in header):
                raise DatasetError("The CSV has no header.")
            names = [cell.strip() for cell in header]
            if any(not name for name in names) or len(set(names)) != len(names):
                raise DatasetError("Column names must be nonempty and unique.")
            rows = 0
            for row in reader:
                if not row or (len(row) == 1 and not row[0].strip()):
                    continue
                if len(row) != len(names):
                    raise DatasetError(f"CSV row near line {reader.line_num} has {len(row)} fields; expected {len(names)}.")
                rows += 1
            if not rows:
                raise DatasetError("The CSV contains a header but no records.")
        frame = pd.read_csv(path, encoding=encoding, header=0)
        if frame.empty or len(frame.columns) != len(names):
            raise DatasetError("The CSV does not contain a usable rectangular dataset.")
        frame.columns = names
        return frame
    except UnicodeError as error:
        raise DatasetError("Cannot decode this CSV. Try selecting Windows-1252 or Latin-1.") from error
    except (OSError, csv.Error, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise DatasetError(f"Cannot load CSV: {error}") from error
