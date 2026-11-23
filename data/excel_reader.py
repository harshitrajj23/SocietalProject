"""Excel reader module for academic timetable datasets.

Reads uploaded Excel files or local file paths, handles multiple sheets,
and returns raw DataFrames with proper error handling and logging.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Optional, Union
import pandas as pd

from utils.logging_config import get_logger

logger = get_logger("excel_reader")


def read_excel_file(
    source: Union[str, Path, io.BytesIO, bytes],
    sheet_name: Optional[Union[str, int]] = 0,
) -> pd.DataFrame:
    """Read an Excel sheet into a pandas DataFrame.

    Args:
        source: File path, BytesIO stream, or raw bytes.
        sheet_name: Name or zero-based index of worksheet to load.

    Returns:
        pd.DataFrame: Cleaned DataFrame.

    Raises:
        ValueError: If file is empty or cannot be parsed.
    """
    try:
        if isinstance(source, (str, Path)):
            path = Path(source)
            if not path.exists():
                raise FileNotFoundError(f"Excel file not found at: {path}")
            df = pd.read_excel(path, sheet_name=sheet_name, engine="openpyxl")
        elif isinstance(source, bytes):
            df = pd.read_excel(io.BytesIO(source), sheet_name=sheet_name, engine="openpyxl")
        else:
            # BytesIO or UploadedFile
            df = pd.read_excel(source, sheet_name=sheet_name, engine="openpyxl")

        if df.empty:
            logger.warning("Loaded empty Excel sheet.")
            return pd.DataFrame()

        # Drop entirely empty rows and columns
        df = df.dropna(how="all").dropna(axis=1, how="all")
        return df

    except Exception as exc:
        logger.error(f"Failed to read Excel data: {exc}")
        raise ValueError(f"Could not parse Excel document: {exc}") from exc


def get_sheet_names(source: Union[str, Path, io.BytesIO, bytes]) -> list[str]:
    """Inspect and return available worksheet names in an Excel workbook."""
    try:
        if isinstance(source, bytes):
            source = io.BytesIO(source)
        excel_file = pd.ExcelFile(source, engine="openpyxl")
        return excel_file.sheet_names
    except Exception as exc:
        logger.warning(f"Could not read sheet names: {exc}")
        return []
