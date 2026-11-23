# SPEC Audit & Traceability Matrix

This document provides a strict, section-by-section traceability audit of the project against `SPEC.md` (Sections 1 to 41).
In accordance with audit requirements, any capability or specification without dedicated automated test coverage or that relies solely on mocks or unverified live API calls is strictly evaluated as **PARTIAL**.

### Summary of Section Statuses
- **DONE**: 26 sections
- **PARTIAL**: 15 sections
- **MISSING**: 0 sections
- **Total**: 41 sections

---

## Verification Status
- Sample dataset (`data/sample_templates/`, all four semesters) verified through the Streamlit UI: Validation status PASS, all counts zero, no availability violations, faculty hours match required hours. Date: 24 Nov 2026.
- Live OpenAI generation: NOT verified. Mocked tests only.
- Repair loop LLM path: mock-verified only.
- Layout deviations: listed under Approved Layout Deviations.

---

## Traceability Table

| Section # | Section Title | Implementation File(s) | Test File(s) | Status | Verification Evidence / Unverified Aspects |
| :---: | :--- | :--- | :--- | :---: | :--- |
| **1** | Primary Objective | `app.py`, `scheduler/timetable_generator.py` | `tests/test_scheduler.py` | **PARTIAL** | End-to-end deterministic scheduling and validation runs for real; live OpenAI generation is bypassed when unconfigured. |
| **2** | Semesters (1st, 3rd, 5th, 7th) | `scheduler/timetable_generator.py`, `scheduler/conflict_detector.py` | `tests/test_conflicts.py`, `tests/test_scheduler.py` | **DONE** | Real deterministic test generates across 1st, 3rd, 5th, 7th semesters asserting 0 faculty collisions. |
| **3** | Input Excel Files (Faculty Details) | `data/excel_reader.py`, `data/data_normalizer.py`, `data/data_validator.py` | `tests/test_excel_reader.py` | **DONE** | Real openpyxl Excel files loaded from disk and byte streams; column aliases mapped and verified. |
| **4** | Classroom Details | `data/models.py`, `data/data_validator.py`, `scheduler/conflict_detector.py` | `tests/test_conflicts.py`, `tests/test_constraints.py` | **DONE** | Real classroom collision detection and capacity checks execute against domain models. |
| **5** | Laboratory Details | `data/models.py`, `data/data_validator.py`, `scheduler/conflict_detector.py` | `tests/test_conflicts.py` | **DONE** | Real lab collision checks, single-session constraints, and capacity checks execute. |
| **6** | Additional Academic Input | `app.py`, `utils/helpers.py`, `config/settings.py` | `tests/test_helpers.py` | **DONE** | Real calculation of period intervals, start/end times, and lunch breaks. |
| **7** | Timetable Generation Engine | `ai/openai_client.py`, `ai/timetable_prompt.py`, `config/settings.py` | `tests/test_openai_client.py` | **PARTIAL**<br>*(Live LLM path is unverified)* | Tests run solely against a mocked OpenAI client (`MagicMock`). Live API generation is unverified. |
| **8** | Hard Constraints (Zero Tolerance) | `scheduler/conflict_detector.py`, `scheduler/constraint_validator.py` | `tests/test_conflicts.py`, `tests/test_scheduler.py` | **DONE** | Real deterministic collision detection executed for faculty, sections, rooms, labs, workloads. |
| **9** | Soft Constraints | `scheduler/conflict_detector.py`, `scheduler/timetable_generator.py` | `tests/test_conflicts.py` | **DONE** | Real check for consecutive lab period violations. |
| **10** | Timetable Generation Strategy | `scheduler/timetable_generator.py` | `tests/test_scheduler.py`, `tests/test_feasibility.py` | **PARTIAL** | Stage 1 preflight feasibility & Stage 2 fallback are verified; Stage 2 LLM generation runs only via mock/offline fallback. |
| **11** | AI Planning Stage | `ai/timetable_prompt.py`, `ai/openai_client.py` | `tests/test_ai_prompt.py` | **PARTIAL**<br>*(Live LLM path is unverified)* | System and user prompt construction verified against Section 32; model invocation is unverified against live LLM. |
| **12** | Validation Engine | `scheduler/constraint_validator.py`, `scheduler/conflict_detector.py` | `tests/test_conflicts.py`, `tests/test_scheduler.py` | **DONE** | Real deterministic verification engine runs and produces exact Section 12 report text. |
| **13** | Automatic Repair | `scheduler/timetable_repair.py`, `scheduler/timetable_generator.py` | `tests/test_repair.py` | **PARTIAL**<br>*(Live LLM path is unverified)* | Deterministic heuristic slot repair is verified; LLM targeted repair prompt & model response cycle is unverified against live API. |
| **14** | Output Format | `data/models.py`, `export/` | `tests/test_scheduler.py`, `tests/test_exporters.py` | **DONE** | Real TimetableEntry objects verified for all required fields (Day, Period, Times, Sem, Sec, Course, Faculty, Room, Type). |
| **15** | Streamlit User Interface | `app.py` | `tests/test_structure.py` | **PARTIAL** | `app.py` module import is tested; interactive UI controls and Streamlit rendering lack automated `AppTest` coverage. |
| **16** | Data Preview | `app.py`, `data/data_validator.py` | `tests/test_constraints.py` | **PARTIAL** | Data metrics parsing is verified; Streamlit UI rendering of cards/expanders is not covered by an automated test. |
| **17** | Generate Timetable Button | `app.py`, `scheduler/timetable_generator.py` | `tests/test_scheduler.py` | **PARTIAL** | Backend generation pipeline is verified; Streamlit button trigger and progress bar are unverified by automated test. |
| **18** | Timetable Display | `app.py` | `tests/test_scheduler.py` | **PARTIAL** | Grid data structures are verified; Streamlit interactive weekly grid UI display is not tested via automated UI test. |
| **19** | Download Options | `export/excel_exporter.py`, `export/csv_exporter.py`, `export/pdf_exporter.py` | `tests/test_exporters.py` | **DONE** | Real exports generated and verified: 8 sheets in Excel (openpyxl), CSV rows, and PDF binary. |
| **20** | Faculty Workload View | `export/excel_exporter.py`, `app.py` | `tests/test_exporters.py` | **DONE** | Real Excel workload worksheet verified for faculty hours, theory/lab breakdown, and overload flags. |
| **21** | Room & Lab Utilization | `export/excel_exporter.py`, `app.py` | `tests/test_exporters.py` | **DONE** | Real Excel utilization worksheets verified for room and lab usage percentages. |
| **22** | ChatGPT-Style QA | `chat/timetable_qa.py`, `app.py` | `tests/test_timetable_qa.py` | **PARTIAL** | Deterministic regex Q&A engine verified for all 6 query patterns; LLM conversational QA fallback is unverified. |
| **23** | Conversation History | `chat/timetable_qa.py`, `app.py` | `tests/test_timetable_qa.py` | **PARTIAL** | Engine accepts `chat_history` lists; Streamlit session state chat widgets (`st.chat_message`) lack automated UI test. |
| **24** | Question Validation | `chat/timetable_qa.py` | `tests/test_timetable_qa.py` | **DONE** | Real test confirms empty and whitespace-only queries return friendly messages with 0 API calls. |
| **25** | Error Handling | `ai/openai_client.py`, `data/excel_reader.py`, `scheduler/feasibility.py` | `tests/test_openai_client.py`, `tests/test_excel_reader.py`, `tests/test_feasibility.py` | **PARTIAL** | Bad files and infeasible inputs tested with real data; OpenAI network/timeout/rate-limit handlers tested via mocks. |
| **26** | Environment Configuration | `config/settings.py`, `.env`, `.env.example` | `tests/test_settings.py` | **DONE** | Real loading of `.env`, custom monkeypatched env vars, and safe default values verified. |
| **27** | Security | `config/settings.py`, `utils/helpers.py`, `utils/logging_config.py` | `tests/test_security.py` | **DONE** | Exact Section 27 message verified; key masking and secret redaction tested with real formatter. |
| **28** | .gitignore | `.gitignore` | `tests/test_security.py` | **DONE** | Real test verifies every Section 28 pattern in `.gitignore`; git status confirms untracked `.env`. |
| **29** | Project Structure | Project directory tree | `tests/test_structure.py` | **PARTIAL** | Structural tests pass, with approved deviations recorded in the Approved Layout Deviations section. |
| **30** | Python Requirements | `requirements.txt` | `tests/test_structure.py` | **DONE** | Real test parses `requirements.txt` and validates pinned versions (`streamlit`, `pandas`, `openpyxl`, `openai`, etc.). |
| **31** | Structured Data Models | `data/models.py` | `tests/test_conflicts.py`, `tests/test_constraints.py` | **DONE** | Pydantic domain models strictly validated and used throughout generation and conflict detection. |
| **32** | LLM Prompt Design | `ai/timetable_prompt.py` | `tests/test_ai_prompt.py` | **DONE** | Real test validates system prompt persona, JSON schema instructions, and hard/soft constraint separation. |
| **33** | Deterministic Python Verification Mandatory | `scheduler/constraint_validator.py` | `tests/test_scheduler.py` | **DONE** | Real tests prove generator never blindly accepts schedules without passing deterministic validator. |
| **34** | Multi-Semester Conflict Detection | `scheduler/conflict_detector.py` | `tests/test_conflicts.py`, `tests/test_scheduler.py` | **DONE** | Real test detects shared faculty collisions across 1st, 3rd, 5th, 7th semester slots. |
| **35** | Redundancy Prevention | `scheduler/conflict_detector.py` | `tests/test_conflicts.py` | **DONE** | Real tests detect identical slot collisions and excessive subject weekly hours. |
| **36** | Impossible Schedule Detection | `scheduler/feasibility.py` | `tests/test_feasibility.py` | **DONE** | Real tests verify all 6 resource checks with exact Section 36 prefix and formatted entity listings. |
| **37** | Logging | `utils/logging_config.py` | `tests/test_security.py` | **DONE** | Real logging formatter tested with secrets; confirms automatic redaction of `sk-...` and Bearer tokens. |
| **38** | Testing | `tests/` | Pytest test suite | **DONE** | Real test suite executed via `pytest -v` (60 real tests passing). |
| **39** | README | `README.md` | Manual verification | **PARTIAL** | File exists and covers all spec requirements, but is not verified by an automated test. |
| **40** | Production-Quality Expectations | All modules | `pyflakes`, `tests/` | **DONE** | Clean execution with 0 pyflakes findings, complete type annotations, docstrings, modular design. |
| **41** | Final Implementation Requirement | Entire project | `pytest`, `pyflakes` | **PARTIAL** | End-to-end deterministic scheduling verified; live LLM workflow unverified without real credentials. |

---

## Approved Layout Deviations

The following files and directories deviate from the minimal layout in Section 29 and are formally approved:

| Item / Path | Spec Section | Rationale |
| :--- | :--- | :--- |
| `scheduler/feasibility.py` | Section 36 ("Impossible Schedule Detection") | Isolates pre-flight mathematical feasibility checks from schema validation. |
| `data/models.py` | Section 31 ("Structured Data Models") | Encapsulates Pydantic domain models (`Faculty`, `Classroom`, `TimetableEntry`, `ValidationResult`, etc.). |
| `docs/` and `docs/SPEC_AUDIT.md` | Audit requirement | Tracks project traceability, test coverage verification, and audit status. |
| `tests/fixtures/` and `make_fixtures.py` | Section 38 ("Testing") | Manages valid and conflicting Excel test fixture generation. |
| `data/sample_templates/` | Section 15 / UI File Upload | Stores pre-configured valid and conflicting sample workbooks for download via the Streamlit UI. |
| Extra test files (`test_ai_prompt.py`, `test_exporters.py`, `test_feasibility.py`, `test_helpers.py`, `test_openai_client.py`, `test_repair.py`, `test_security.py`, `test_settings.py`, `test_structure.py`, `test_timetable_qa.py`) | Section 38 ("Testing") | Provides granular, modular test coverage for individual spec sections (Sections 6, 7, 13, 19, 22, 26, 27, 28, 30, 32, 36, 37). |

---

## Known Issues

1. **Stale Validation Result in Repair Loop (`scheduler/timetable_repair.py`)**:
   - Re-evaluated validation immediately following any LLM repair attempt (whether returning True, False, or raising an exception) and logged only `type(exc).__name__` on failure.
   - **Status**: **FIXED (mock-verified, live OpenAI path not yet tested)**.
   - Covered and verified by tests:
     - `test_mock_attempt_llm_repair_valid_assert_heuristic_not_called`
     - `test_mock_attempt_llm_repair_leaves_conflicts_heuristic_called`
     - `test_mock_attempt_llm_repair_json_error_fallback_to_heuristic`
     - `test_mock_attempt_llm_repair_timeout_fallback_to_heuristic`
     - `test_repair_failure_assert_is_valid_false_and_status_fail`

2. **No Live OpenAI API Call Executed**:
   - No live network call to OpenAI API endpoints has been made.
   - All AI unit tests in `tests/test_openai_client.py` run against a mocked client (`unittest.mock.MagicMock`).
   - The timetable generation engine operates offline via its deterministic constraint satisfaction fallback, and the Q&A engine operates offline via its deterministic regex parser.
   - **Status**: **Informational / Unverified Live Integration**.
