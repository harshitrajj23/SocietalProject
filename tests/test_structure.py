"""Tests for Section 29 (Project Structure) and Section 30 (Python Requirements)."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_section_29_directory_and_file_layout():
    """Section 29: Verify project structure matches the architectural design."""
    required_files = [
        "app.py",
        "requirements.txt",
        ".env",
        ".env.example",
        ".gitignore",
        "README.md",
        "config/settings.py",
        "data/excel_reader.py",
        "data/data_validator.py",
        "data/data_normalizer.py",
        "data/models.py",
        "ai/openai_client.py",
        "ai/timetable_prompt.py",
        "ai/timetable_parser.py",
        "scheduler/timetable_generator.py",
        "scheduler/constraint_validator.py",
        "scheduler/conflict_detector.py",
        "scheduler/timetable_repair.py",
        "scheduler/feasibility.py",
        "chat/timetable_qa.py",
        "export/excel_exporter.py",
        "export/csv_exporter.py",
        "export/pdf_exporter.py",
        "utils/logging_config.py",
        "utils/helpers.py",
    ]

    for rel_path in required_files:
        p = ROOT_DIR / rel_path
        assert p.exists(), f"Required file '{rel_path}' does not exist"


def test_section_30_pinned_requirements():
    """Section 30: Verify required libraries are present and pinned."""
    req_file = ROOT_DIR / "requirements.txt"
    assert req_file.exists()
    content = req_file.read_text(encoding="utf-8")

    expected_packages = [
        "streamlit",
        "pandas",
        "openpyxl",
        "pydantic",
        "python-dotenv",
        "openai",
        "xlsxwriter",
        "reportlab",
        "pytest",
    ]

    for pkg in expected_packages:
        assert pkg in content, f"Package '{pkg}' missing from requirements.txt"
        # Verify it has version pinning (== or >=)
        matching_lines = [line for line in content.splitlines() if line.strip().startswith(pkg)]
        assert len(matching_lines) > 0, f"No requirement line found for '{pkg}'"
        assert ("==" in matching_lines[0] or ">=" in matching_lines[0]), f"'{pkg}' must be pinned"


def test_app_import_cleanly():
    """Verify that app.py imports cleanly without raising syntax or import errors."""
    import importlib
    app_module = importlib.import_module("app")
    assert app_module is not None

