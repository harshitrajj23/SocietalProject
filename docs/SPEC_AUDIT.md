# SPEC Audit & Traceability Matrix

This document provides a strict, section-by-section traceability audit of the project against `SPEC.md` (Sections 1 to 41).
In accordance with audit requirements, any capability or specification without dedicated automated test coverage or that relies solely on mocks or unverified live API calls is strictly evaluated as **PARTIAL**.

### Summary of Section Statuses
- **DONE**: 26 sections
- **PARTIAL**: 15 sections
- **MISSING**: 0 sections
- **Total**: 41 sections

---

## Traceability Table

| Section # | Section Title | Implementation File(s) | Test File(s) | Status | Verification Evidence / Unverified Aspects |
| :---: | :--- | :--- | :--- | :---: | :--- |
| **1** | Primary Objective | `app.py`, `scheduler/timetable_generator.py` | `tests/test_scheduler.py` | **PARTIAL** | End-to-end deterministic scheduling and validation runs for real; live OpenAI generation is bypassed when unconfigured. |
| **2** | Semesters (1st, 3rd, 5th, 7th) | `scheduler/timetable_generator.py`, `scheduler/conflict_detector.py` | `tests/test_conflicts.py`, `tests/test_scheduler.py` | **DONE** | Real deterministic test generates across 1st, 3rd, 5th, 7th semesters asserting 0 faculty collisions. |
| **3** | Input Excel Files (Faculty Details) | `data/excel_reader.py`, `data/data_normalizer.py`, `data/data_validator.py` | `tests/test_excel_reader.py` | **DONE** | Real openpyxl Excel files loaded from disk and byte streams; column aliases mapped and verified. |
| **4** | Classroom Details | `data/models.py`, `data/data_validator.py`, `scheduler/conflict_detector.py` | `tests/test_conflicts.py`, `tests/test_data_validation.py` | **DONE** | Real classroom collision detection and capacity checks execute against domain models. |
| **5** | Laboratory Details | `data/models.py`, `data/data_validator.py`, `scheduler/conflict_detector.py` | `tests/test_conflicts.py` | **DONE** | Real lab collision checks, single-session constraints, and capacity checks execute. |
| **6** | Additional Academic Input | `app.py`, `utils/helpers.py`, `config/settings.py` | `tests/test_helpers.py` | **DONE** | Real calculation of period intervals, start/end times, and lunch breaks. |
| **7** | Timetable Generation Engine | `ai/openai_client.py`, `ai/timetable_prompt.py`, `config/settings.py` | `tests/test_openai_client.py` | **PARTIAL** | Tests run solely against a mocked OpenAI client (`MagicMock`). Live API generation is unverified. |
| **8** | Hard Constraints (Zero Tolerance) | `scheduler/conflict_detector.py`, `scheduler/constraint_validator.py` | `tests/test_conflicts.py`, `tests/test_scheduler.py` | **DONE** | Real deterministic collision detection executed for faculty, sections, rooms, labs, workloads. |
| **9** | Soft Constraints | `scheduler/conflict_detector.py`, `scheduler/timetable_generator.py` | `tests/test_conflicts.py` | **DONE** | Real check for consecutive lab period violations. |
| **10** | Timetable Generation Strategy | `scheduler/timetable_generator.py` | `tests/test_scheduler.py`, `tests/test_feasibility.py` | **PARTIAL** | Stage 1 preflight feasibility & Stage 2 fallback are verified; Stage 2 LLM generation runs only via mock/offline fallback. |
| **11** | AI Planning Stage | `ai/timetable_prompt.py`, `ai/openai_client.py` | `tests/test_ai_prompt.py` | **PARTIAL** | System and user prompt construction verified against Section 32; model invocation is unverified against live LLM. |
| **12** | Validation Engine | `scheduler/constraint_validator.py`, `scheduler/conflict_detector.py` | `tests/test_conflicts.py`, `tests/test_scheduler.py` | **DONE** | Real deterministic verification engine runs and produces exact Section 12 report text. |
| **13** | Automatic Repair | `scheduler/timetable_repair.py`, `scheduler/timetable_generator.py` | `tests/test_repair.py` | **PARTIAL** | Deterministic heuristic slot repair is verified; LLM targeted repair prompt & model response cycle is unverified. |
| **14** | Output Format | `data/models.py`, `export/` | `tests/test_scheduler.py`, `tests/test_exporters.py` | **DONE** | Real TimetableEntry objects verified for all required fields (Day, Period, Times, Sem, Sec, Course, Faculty, Room, Type). |
| **15** | Streamlit User Interface | `app.py` | `tests/test_structure.py` | **PARTIAL** | `app.py` module import is tested; interactive UI controls and Streamlit rendering lack automated `AppTest` coverage. |
| **16** | Data Preview | `app.py`, `data/data_validator.py` | `tests/test_data_validation.py` | **PARTIAL** | Data metrics parsing is verified; Streamlit UI rendering of cards/expanders is not covered by an automated test. |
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
| **29** | Project Structure | Project directory tree | `tests/test_structure.py` | **PARTIAL** | Structural tests pass, but layout contains deviations from Section 29 awaiting user decision. |
| **30** | Python Requirements | `requirements.txt` | `tests/test_structure.py` | **DONE** | Real test parses `requirements.txt` and validates pinned versions (`streamlit`, `pandas`, `openpyxl`, `openai`, etc.). |
| **31** | Structured Data Models | `data/models.py` | `tests/test_conflicts.py`, `tests/test_data_validation.py` | **DONE** | Pydantic domain models strictly validated and used throughout generation and conflict detection. |
| **32** | LLM Prompt Design | `ai/timetable_prompt.py` | `tests/test_ai_prompt.py` | **DONE** | Real test validates system prompt persona, JSON schema instructions, and hard/soft constraint separation. |
| **33** | Deterministic Python Verification Mandatory | `scheduler/constraint_validator.py` | `tests/test_scheduler.py` | **DONE** | Real tests prove generator never blindly accepts schedules without passing deterministic validator. |
| **34** | Multi-Semester Conflict Detection | `scheduler/conflict_detector.py` | `tests/test_conflicts.py`, `tests/test_scheduler.py` | **DONE** | Real test detects shared faculty collisions across 1st, 3rd, 5th, 7th semester slots. |
| **35** | Redundancy Prevention | `scheduler/conflict_detector.py` | `tests/test_conflicts.py` | **DONE** | Real tests detect identical slot collisions and excessive subject weekly hours. |
| **36** | Impossible Schedule Detection | `scheduler/feasibility.py` | `tests/test_feasibility.py` | **DONE** | Real tests verify all 6 resource checks with exact Section 36 prefix and formatted entity listings. |
| **37** | Logging | `utils/logging_config.py` | `tests/test_security.py` | **DONE** | Real logging formatter tested with secrets; confirms automatic redaction of `sk-...` and Bearer tokens. |
| **38** | Testing | `tests/` | Pytest test suite | **DONE** | Real test suite executed via `pytest -v` (55 real tests passing). |
| **39** | README | `README.md` | Manual verification | **PARTIAL** | File exists and covers all spec requirements, but is not verified by an automated test. |
| **40** | Production-Quality Expectations | All modules | `pyflakes`, `tests/` | **DONE** | Clean execution with 0 pyflakes findings, complete type annotations, docstrings, modular design. |
| **41** | Final Implementation Requirement | Entire project | `pytest`, `pyflakes` | **PARTIAL** | End-to-end deterministic scheduling verified; live LLM workflow unverified without real credentials. |

---

## Known Issues

1. **Stale Validation Result in Repair Loop (`scheduler/timetable_repair.py`)**:
   - In `scheduler/timetable_repair.py` at line 79:
     ```python
     if not repaired_via_llm or not current_validation.is_valid:
     ```
   - Because `current_validation` is not re-evaluated after `self._attempt_llm_repair()`, `not current_validation.is_valid` remains `True` even if `repaired_via_llm` returned `True`. Consequently, the heuristic repair (`_heuristic_slot_repair`) runs even after a successful LLM repair.
   - **Status**: **OPEN, pending user decision**. (Do not fix yet).

2. **Layout Deviations from Section 29**:
   The following file and directory layout deviations from Section 29 are present in the repository:
   - `tests/test_data_validation.py`: Renamed from `test_constraints.py`.
   - `scheduler/feasibility.py`: Added to isolate Section 36 impossible schedule detection.
   - `data/models.py`: Added to hold Section 31 Pydantic models.
   - `data/sample_templates/`: Added directory containing downloadable Excel templates.
   - `docs/` and `docs/SPEC_AUDIT.md`: Added directory and audit tracking file.
   - `tests/fixtures/` and `tests/fixtures/make_fixtures.py`: Added directory and script for fixture Excel generation.
   - Additional modular test files beyond the 4 in Section 29: `test_ai_prompt.py`, `test_exporters.py`, `test_feasibility.py`, `test_helpers.py`, `test_openai_client.py`, `test_repair.py`, `test_security.py`, `test_settings.py`, `test_structure.py`, `test_timetable_qa.py`.
   - **Status**: **Awaiting decision**.

3. **No Live OpenAI API Call Executed**:
   - No live network call to OpenAI API endpoints has been made.
   - All AI unit tests in `tests/test_openai_client.py` run against a mocked client (`unittest.mock.MagicMock`).
   - The timetable generation engine operates offline via its deterministic constraint satisfaction fallback, and the Q&A engine operates offline via its deterministic regex parser.
   - **Status**: **Informational / Unverified Live Integration**.
