# AI Semester Timetable Generator

[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/frontend-Streamlit%201.42.0-red.svg)](https://streamlit.io/)
[![Validation](https://img.shields.io/badge/validation-deterministic%20Python-green.svg)](#architecture)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An intelligent, constraint-aware university timetable scheduling system. Powered by OpenAI GPT models for combinatorial planning and an uncompromising, deterministic Python constraint validation and repair engine.

Designed for real-world university departments to generate conflict-free academic semester schedules for:
- **1st Semester**
- **3rd Semester**
- **5th Semester**
- **7th Semester**

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [Architecture & LLM-Validation Workflow](#architecture--llm-validation-workflow)
4. [Hard vs Soft Constraints](#hard-vs-soft-constraints)
5. [Project Folder Structure](#project-folder-structure)
6. [Prerequisites & Python Version](#prerequisites--python-version)
7. [Installation & Setup](#installation--setup)
8. [Environment Configuration (.env)](#environment-configuration-env)
9. [Excel Input Formats](#excel-input-formats)
10. [Running the Application](#running-the-application)
11. [Generating a Timetable & Automated Repair](#generating-a-timetable--automated-repair)
12. [ChatGPT-Style Question Answering](#chatgpt-style-question-answering)
13. [Exporting Results](#exporting-results)
14. [Testing & Conflict Detection Demo](#testing--conflict-detection-demo)
15. [Security & Safe Logging](#security--safe-logging)
16. [Troubleshooting](#troubleshooting)

---

## Project Overview

University semester timetabling is an NP-hard combinatorial optimization challenge involving overlapping constraints across faculty workloads, classroom capacities, laboratory availability, and cross-semester teacher assignments.

Traditional LLM approaches fail because language models can hallucinate assignments or subtly violate hard mathematical constraints. The **AI Semester Timetable Generator** solves this by establishing a strict separation of concerns:
- **The OpenAI Model** acts as an intelligent reasoning component that proposes optimal schedules respecting educational preferences and soft heuristics.
- **The Python Validation Engine** acts as an uncompromising mathematical verifier that deterministically detects any conflict or violation.
- **The Automatic Repair Loop** iteratively sends conflicting assignments back for surgical correction or uses deterministic constraint reassignment until all constraints pass.

---

## Key Features

- **Multi-Semester Global Conflict Checking**: Ensures a faculty member teaching multiple semesters (e.g., 3rd Sem DBMS and 5th Sem Data Warehousing) is never double-booked.
- **Intelligent Header Normalization**: Automatically maps variations in Excel headers (e.g., `Faculty_Name`, `Faculty Name`, `Teacher`, `Name`) to canonical schema.
- **Pre-Flight Infeasibility Detection**: Detects mathematically impossible inputs (e.g., faculty requiring 24 hours when only 20 teaching slots exist) before calling the AI model.
- **Automatic Multi-Stage Repair**: Automatically isolates conflicting assignments and resolves them within a configurable maximum attempts budget (`MAX_REPAIR_ATTEMPTS`).
- **Comprehensive 8-Sheet Excel Export**: Generates workbooks with separate sheets for 1st, 3rd, 5th, and 7th Semesters, Faculty Workload, Room Utilization, Laboratory Utilization, and the Validation Report.
- **Interactive Timetable Assistant**: Built-in chat interface using `st.chat_message` to query faculty workloads, room availability, and class schedules using the validated timetable as ground truth.
- **Safe Logging & Security**: Redacts secrets and API keys from logs and terminal outputs; displays safe warnings if configuration is missing.

---

## Architecture & LLM-Validation Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                       INPUT STAGE                           │
│  Excel Files: Faculty, Classrooms, Laboratories, Courses     │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│              STAGE 1: CONSTRAINT PREPARATION                │
│  • Clean missing values & normalize column aliases          │
│  • Pre-flight mathematical infeasibility checks             │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│              STAGE 2: INTELLIGENT PLANNING                  │
│  OpenAI GPT Model (or deterministic heuristic solver)       │
│  Strict System Prompt: ZERO invented entities allowed       │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│          DETERMINISTIC PYTHON VALIDATION ENGINE             │
│  • Faculty collisions across ALL semesters                  │
│  • Classroom & laboratory collisions                        │
│  • Availability & maximum weekly workload limits            │
│  • Exact weekly subject hours & consecutive lab blocks      │
└──────────────┬───────────────────────────────┬──────────────┘
               │ FAIL                          │ PASS
               ▼                               ▼
┌──────────────────────────────┐ ┌─────────────────────────────┐
│    AUTOMATIC REPAIR LOOP     │ │     PRESENTATION & EXPORT   │
│ Surgical conflict resolution │ │ • Visual Weekly Grid        │
│ Up to MAX_REPAIR_ATTEMPTS    │ │ • Workload & Utilization    │
└──────────────┬───────────────┘ │ • Multi-Sheet Excel / PDF   │
               │ (Re-validate)   │ • Timetable QA Chatbot      │
               └────────────────►└─────────────────────────────┘
```

---

## Hard vs Soft Constraints

### HARD CONSTRAINTS (Zero Tolerance)
1. **Faculty Conflict**: A faculty member cannot teach two classes at the same time across any semester or section.
2. **Classroom Conflict**: A classroom cannot be assigned to two classes simultaneously.
3. **Laboratory Conflict**: A laboratory cannot be assigned to two laboratory sessions simultaneously.
4. **Section Conflict**: A section cannot attend two subjects at the same time.
5. **Faculty Availability**: Faculty cannot be scheduled during their explicitly marked unavailable slots.
6. **Room Availability**: Rooms cannot be assigned outside their available operating hours.
7. **Laboratory Compatibility**: Practical laboratory courses must use designated laboratories, not lecture halls.
8. **Workload Limit**: Total assigned weekly hours cannot exceed `max_weekly_workload`.
9. **Required Subject Hours**: Exactly the required weekly hours must be allocated for each course.
10. **Redundancy Prevention**: No duplicate timetable entries.

### SOFT CONSTRAINTS (Pedagogical Optimization)
1. **Consecutive Lab Blocks**: Practical sessions should occupy consecutive periods (e.g., Periods 2+3 or 2+3+4).
2. **Even Subject Distribution**: Spread theory lectures across different days of the week.
3. **Balanced Workload**: Distribute teaching hours evenly across working days for faculty.
4. **Minimal Free Gaps**: Avoid scattered idle periods for students between classes.

---

## Project Folder Structure

```
SocietelProj/
├── app.py                      # Main Streamlit web application
├── requirements.txt            # Pinned production dependencies
├── .env                        # Local environment variables (never committed)
├── .env.example                # Sample environment template
├── .gitignore                  # Git ignore rules (Section 28)
├── README.md                   # Comprehensive documentation
│
├── config/
│   ├── __init__.py
│   └── settings.py             # python-dotenv settings loader & Section 27 warning
│
├── data/
│   ├── __init__.py
│   ├── models.py               # Pydantic models for domain entities
│   ├── excel_reader.py         # Multi-sheet Excel parsing via openpyxl
│   ├── data_validator.py       # Pre-flight infeasibility & schema validation
│   ├── data_normalizer.py      # Column alias normalization & sanitization
│   └── sample_templates/       # Ready-to-use sample academic Excel datasets
│
├── ai/
│   ├── __init__.py
│   ├── openai_client.py        # Secure OpenAI client wrapper
│   ├── timetable_prompt.py     # Section 32 system prompt & repair prompt builder
│   └── timetable_parser.py     # JSON extractor & Pydantic validator
│
├── scheduler/
│   ├── __init__.py
│   ├── timetable_generator.py  # Two-stage master generation coordinator
│   ├── constraint_validator.py # Section 12 deterministic validation engine
│   ├── conflict_detector.py    # Zero-tolerance collision detection algorithms
│   └── timetable_repair.py     # Iterative automatic repair loop
│
├── chat/
│   ├── __init__.py
│   └── timetable_qa.py         # Natural language timetable question answering
│
├── export/
│   ├── __init__.py
│   ├── excel_exporter.py       # Section 19 8-worksheet Excel export
│   ├── csv_exporter.py         # Flat CSV schedule export
│   └── pdf_exporter.py         # Formatted printable PDF export via ReportLab
│
├── utils/
│   ├── __init__.py
│   ├── logging_config.py       # Safe redacting file & console logger
│   └── helpers.py              # Time slot calculators & Section 27 alerts
│
└── tests/
    ├── __init__.py
    ├── test_excel_reader.py    # Tests for workbook reading
    ├── test_constraints.py     # Tests for column mapping & infeasibility
    ├── test_conflicts.py       # Tests for multi-semester collisions
    └── test_scheduler.py       # Tests for end-to-end generation & repair
```

---

## Prerequisites & Python Version

- **Python Version**: Recommended `Python 3.11` or `Python 3.12`.
- **Operating Systems**: macOS, Linux, or Windows.

---

## Installation & Setup

### 1. Clone or Open the Project
Ensure you are in the project root directory:
```bash
cd SocietelProj
```

### 2. Create and Activate Virtual Environment

**macOS / Linux:**
```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

**Windows (Command Prompt):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## Environment Configuration (.env)

Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Edit `.env` with your desired configuration:
```env
OPENAI_API_KEY=your_actual_openai_api_key_here
OPENAI_MODEL=gpt-5.6-sol
OPENAI_TEMPERATURE=0.1
MAX_REPAIR_ATTEMPTS=5
```

> **Security Note (Section 27):**
> If `OPENAI_API_KEY` is not provided or set to a placeholder, the system will display:
> `"OpenAI API key is not configured. Please create a .env file using .env.example and add your OpenAI API key."`
> The application will safely fall back to its internal deterministic constraint satisfaction engine, allowing full offline generation and testing without leaking secrets.

---

## Excel Input Formats

Sample templates are automatically generated in `data/sample_templates/`:
- `faculty_sample.xlsx`
- `classroom_sample.xlsx`
- `laboratory_sample.xlsx`

### 1. Faculty Details Excel
| Faculty ID | Faculty Name | Department | Designation | Subject | Course Code | Semester | Section | Theory/Lab | Required Hours | Maximum Weekly Workload | Unavailable Slots |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| F101 | Dr. Ada Lovelace | CSE | Professor | Programming | CS101 | 1st | A | Theory | 3 | 16 | Monday Period 1 |
| F103 | Dr. Edgar Codd | CSE | Professor | Database Systems | CS301 | 3rd | A | Theory | 3 | 18 | |
| F103 | Dr. Edgar Codd | CSE | Professor | Data Warehousing | CS501 | 5th | A | Theory | 3 | 18 | |

*The normalizer automatically supports aliases such as `Teacher`, `Faculty_Name`, `ID`, `Hours`, `Max Workload`.*

### 2. Classroom Details Excel
| Room Number | Room Name | Building | Floor | Capacity | Room Type | Available Days |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| CR-101 | Lecture Hall 1 | Aryabhata Block | 1st | 60 | Classroom | Monday, Tuesday, Wednesday, Thursday, Friday |
| CR-201 | Lecture Hall 3 | Babbage Block | 2nd | 70 | Classroom | Monday, Tuesday, Wednesday, Thursday, Friday |

### 3. Laboratory Details Excel
| Lab ID | Lab Name | Room Number | Capacity | Laboratory Type | Equipment |
| :--- | :--- | :--- | :--- | :--- | :--- |
| LAB-1 | Advanced Computing Lab | LAB-101 | 35 | Computer Lab | PCs, High-speed LAN |
| LAB-2 | Database & Systems Lab | LAB-102 | 35 | Database Lab | Oracle, PostgreSQL, Linux |

---

## Running the Application

Launch the Streamlit web application:
```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

## Generating a Timetable & Automated Repair

1. **Upload Files or Click "Load Demo Academic Data"**: In the sidebar or file upload area, load the Excel sheets.
2. **Review Metrics**: Check the preview counts for faculty, classrooms, labs, and courses.
3. **Configure Settings**: Select active semesters (1st, 3rd, 5th, 7th), working days, and periods.
4. **Click "Generate Conflict-Free Timetable"**:
   - The application checks feasibility (Stage 1).
   - Generates the schedule (Stage 2).
   - Validates all constraints deterministically.
   - Automatically repairs any collisions up to `MAX_REPAIR_ATTEMPTS`.
5. **View Results**: Browse the visual timetable grid filtered by Semester and Section.

---

## ChatGPT-Style Question Answering

Navigate to the **💬 Timetable Q&A Chat** tab to ask natural language questions:
- *"Who is teaching Database Systems for 3rd semester?"*
- *"Which faculty is free on Monday Period 4?"*
- *"Show the schedule for room CR-101."*
- *"How many hours is Dr. Edgar Codd teaching?"*
- *"Which laboratory sessions are held on Wednesday?"*

Questions are answered using the validated timetable as ground truth.

---

## Exporting Results

In the **📅 Timetable Grid** tab, download:
- **📊 Download Full Excel (8 Sheets)**: Contains 1st Sem, 3rd Sem, 5th Sem, 7th Sem, Faculty Workload, Room Utilization, Laboratory Utilization, and the Validation Report.
- **📄 Download CSV**: Standard tabular export of the selected semester.
- **📑 Download PDF**: Printable document generated with ReportLab.

---

## Testing & Conflict Detection Demo

Run the automated test suite with pytest:
```bash
pytest -v
```

### Demonstrating Conflict Detection:
Run the targeted collision test to verify that cross-semester faculty collisions are flagged:
```bash
pytest tests/test_conflicts.py -v
```

The test `test_multi_semester_faculty_conflict_detection` demonstrates that when a faculty member is assigned to two different semesters at the same time (e.g., 3rd Sem DBMS and 5th Sem Compiler Design on Monday Period 3), the system detects:
```
Faculty conflict: 'Dr. ABC' is simultaneously assigned to multiple classes on Monday Period 3: 3rd Sem (Sec A), 5th Sem (Sec B).
```

---

## Security & Safe Logging

- **No Hardcoded Keys**: Environment variables are managed via `python-dotenv`.
- **Automatic Secret Redaction**: The custom logging formatter in `utils/logging_config.py` filters out API keys (`sk-...`), bearer tokens, and configured secrets from `timetable_generator.log`.
- **User-Facing Safety**: Technical stack traces and internal system prompts are hidden from regular UI users.

---

## Troubleshooting

- **Error: `OpenAI API key is not configured`**:
  Copy `.env.example` to `.env` and provide your API key. (The application will continue to work using its deterministic heuristic engine if no key is configured).
- **Infeasibility Warning**:
  If a faculty member requires more teaching hours than available slots in the week, adjust their required hours or add additional periods/days in the sidebar.
- **Excel Formatting Issues**:
  Ensure Excel column names match or resemble standard names. You can inspect mapped columns in the "View Normalized Data Tables" preview.
