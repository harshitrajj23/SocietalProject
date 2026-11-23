"""Tests for Excel reader, column alias normalization, and multi-sheet parsing."""

import io
from pathlib import Path
import pandas as pd

from data.data_normalizer import map_columns
from data.excel_reader import get_sheet_names, read_excel_file

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def test_read_valid_excel_bytes():
    """Verify reading in-memory Excel file bytes."""
    df_src = pd.DataFrame({
        "Faculty Name": ["Dr. Alan Turing", "Dr. Ada Lovelace"],
        "Department": ["CSE", "CSE"],
        "Course": ["Algorithms", "Programming"],
    })
    buf = io.BytesIO()
    df_src.to_excel(buf, index=False, engine="openpyxl")
    buf.seek(0)

    df_loaded = read_excel_file(buf.getvalue())
    assert not df_loaded.empty
    assert len(df_loaded) == 2
    assert "Faculty Name" in df_loaded.columns


def test_read_from_fixture_file():
    """Verify reading from generated fixture Excel files on disk."""
    fac_fixture = FIXTURES_DIR / "faculty_valid.xlsx"
    assert fac_fixture.exists(), "Faculty fixture must exist"
    df = read_excel_file(fac_fixture)
    assert not df.empty
    assert len(df) >= 5


def test_sheet_names_inspection():
    """Verify extracting sheet names from workbook."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        pd.DataFrame({"A": [1]}).to_excel(writer, sheet_name="FacultySheet", index=False)
        pd.DataFrame({"B": [2]}).to_excel(writer, sheet_name="RoomsSheet", index=False)
    buf.seek(0)

    names = get_sheet_names(buf.getvalue())
    assert "FacultySheet" in names
    assert "RoomsSheet" in names


def test_empty_excel_handling():
    """Verify graceful handling of empty sheets."""
    buf = io.BytesIO()
    pd.DataFrame().to_excel(buf, index=False, engine="openpyxl")
    buf.seek(0)

    df_loaded = read_excel_file(buf.getvalue())
    assert df_loaded.empty


def test_column_alias_mapping():
    """Section 3: Flexible column mapping for minor variations in headers."""
    # 1. Faculty column variations
    df_fac = pd.DataFrame({
        "Faculty_Name": ["Dr. Smith"],
        "emp_id": ["F01"],
        "dept": ["Computer Science"],
        "req_hours": [4],
        "maximum weekly workload": [16],
    })
    norm_fac = map_columns(df_fac, "faculty")
    assert "name" in norm_fac.columns
    assert "faculty_id" in norm_fac.columns
    assert "department" in norm_fac.columns
    assert "required_hours" in norm_fac.columns
    assert "max_weekly_workload" in norm_fac.columns

    # 2. Classroom column variations
    df_cr = pd.DataFrame({
        "room_no": ["CR-101"],
        "seating_capacity": [60],
        "block": ["Block A"],
    })
    norm_cr = map_columns(df_cr, "classroom")
    assert "room_number" in norm_cr.columns
    assert "capacity" in norm_cr.columns
    assert "building" in norm_cr.columns

    # 3. Laboratory column variations
    df_lab = pd.DataFrame({
        "lab": ["Advanced Computing"],
        "lab_code": ["L01"],
        "number of seats": [35],
    })
    norm_lab = map_columns(df_lab, "laboratory")
    assert "lab_name" in norm_lab.columns
    assert "lab_id" in norm_lab.columns
    assert "capacity" in norm_lab.columns
