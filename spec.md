PROJECT: AI-BASED SEMESTER TIMETABLE GENERATOR

Build a production-quality Python application called AI Semester Timetable Generator using Streamlit as the frontend and an OpenAI GPT model as the intelligent timetable-generation engine.

The application must generate conflict-free semester timetables for:

• 1st Semester
• 3rd Semester
• 5th Semester
• 7th Semester
The system must accept Excel files containing faculty information, classroom information, and laboratory room information. It must intelligently assign faculty members, classrooms, and laboratories while ensuring that there are no overlaps, duplicate allocations, or scheduling conflicts.

The application must be designed as a real academic timetable-generation system rather than a simple text-generation application.

 
1. PRIMARY OBJECTIVE

Develop an AI-assisted timetable generation system that accepts structured academic information through Excel files and produces a complete weekly timetable for the specified semesters.

The timetable generator must consider:

• Faculty availability
• Faculty workload
• Faculty subject allocation
• Semester
• Section
• Subject
• Subject type
• Theory hours
• Laboratory hours
• Classroom capacity
• Laboratory availability
• Faculty availability
• Room availability
• Working days
• Number of periods per day
• Period duration
• Lunch break
• Laboratory consecutive-period requirements
• Faculty non-overlap
• Class/section non-overlap
• Room non-overlap
• Laboratory non-overlap
• Subject hour requirements
• Appropriate distribution of subjects throughout the week
The generated timetable must be validated before it is displayed to the user.

 
2. SEMESTERS

The application must support:

1. 1st Semester
2. 3rd Semester
3. 5th Semester
4. 7th Semester
The user should be able to:

• Generate a timetable for one semester.
• Generate timetables for multiple semesters.
• Generate the complete timetable for all four semesters.
The system should ensure that a faculty member teaching multiple semesters is never assigned to two classes during the same time slot.

 
3. INPUT EXCEL FILES

The Streamlit interface must allow the user to upload Excel files.

At minimum, support these input files:

File 1 — Faculty Details

Expected information should include fields such as:

• Faculty ID
• Faculty Name
• Department
• Designation
• Subject/Course
• Course Code
• Semester
• Section
• Theory/Lab
• Required Hours
• Maximum Weekly Workload
• Preferred Slots, if available
• Unavailable Slots, if available
The application should not assume that every Excel file has exactly the same column names.

Implement column detection and validation so that minor variations such as:

• Faculty Name
• Faculty_Name
• Faculty
• Name
can be intelligently mapped to the required field.

If mandatory information is missing, display a clear validation message.

 
4. CLASSROOM DETAILS

The classroom Excel file should contain information such as:

• Room Number
• Room Name
• Building
• Floor
• Capacity
• Room Type
• Available Days
• Available Periods
• Department
• Equipment
The system must ensure that a classroom is assigned to only one class during a particular time slot.

 
5. LABORATORY DETAILS

The laboratory Excel file should contain:

• Lab ID
• Lab Name
• Room Number
• Capacity
• Laboratory Type
• Equipment
• Department
• Available Days
• Available Periods
• Number of seats
Laboratory sessions should normally occupy consecutive periods where required.

For example:

A 3-hour laboratory should preferably be scheduled as:

Period 2 + Period 3 + Period 4

rather than:

Period 2 + Period 5 + Period 7.

 
6. ADDITIONAL ACADEMIC INPUT

Provide a Streamlit interface where the user can optionally enter or upload:

• Academic year
• Semester
• Section
• Working days
• Number of periods per day
• Period duration
• Lunch break
• Start time
• End time
• Maximum faculty workload
• Minimum/maximum subject frequency per week
Allow configuration of working days such as:

Monday
Tuesday
Wednesday
Thursday
Friday
Saturday

Allow configuration of periods such as:

Period 1
Period 2
Period 3
Period 4
Period 5
Period 6
Period 7

 
7. TIMETABLE GENERATION ENGINE

Use the OpenAI GPT model as an intelligent planning and reasoning component.

Use the configured OpenAI model from an environment variable.

The default model should be the current flagship reasoning model suitable for complex planning and coding tasks, but the model must remain configurable.

Example configuration:

OPENAI_MODEL=gpt-5.6-sol

Do not hard-code the API key.

The LLM should receive the normalized academic data and generate a structured timetable.

Do not ask the LLM to simply return an uncontrolled text timetable.

The LLM must produce structured timetable data that can be programmatically validated.

Prefer structured JSON output or another strongly structured response format.

 
8. IMPORTANT: HARD CONSTRAINTS

Treat the following as HARD CONSTRAINTS.

The generated timetable must NEVER violate them.

Faculty conflict

A faculty member cannot teach two classes at the same time.

For example:

Monday Period 3:

Faculty A → 3rd Semester Section A

Faculty A → 5th Semester Section B

This is INVALID.

 
Classroom conflict

A classroom cannot be assigned to two classes at the same time.

 
Laboratory conflict

A laboratory cannot be assigned to two laboratory sessions at the same time.

 
Section conflict

A section cannot attend two subjects at the same time.

 
Faculty availability

A faculty member cannot be assigned outside their explicitly unavailable periods.

 
Room availability

A room cannot be assigned outside its available periods.

 
Laboratory requirements

A laboratory subject must use an appropriate laboratory.

For example:

Database Lab → Database/Computer Lab

Programming Lab → Programming/Computer Lab

Networking Lab → Networking Lab

Do not assign an incompatible laboratory.

 
Capacity constraint

The assigned room capacity must be sufficient for the number of students in the class/section.

 
Workload constraint

Do not assign more teaching hours to a faculty member than their permitted workload unless the user explicitly permits it.

 
9. SOFT CONSTRAINTS

After satisfying all hard constraints, optimize the timetable using soft constraints.

Prefer:

• Balanced faculty workload
• Balanced subject distribution
• Avoiding too many consecutive classes for the same faculty
• Avoiding unnecessary free periods for students
• Avoiding unnecessary faculty gaps
• Spreading the same subject across different days
• Scheduling laboratories in consecutive periods
• Avoiding too many difficult subjects on the same day
• Reasonable first and last-period distribution
• Efficient room utilization
• Efficient laboratory utilization
Never violate a hard constraint merely to satisfy a soft constraint.

 
10. TIMETABLE GENERATION STRATEGY

Use a two-stage approach.

Stage 1 — Constraint preparation

Before calling the LLM:

1. Read all Excel files.
2. Validate file contents.
3. Normalize column names.
4. Clean missing values.
5. Remove accidental duplicate records.
6. Validate faculty information.
7. Validate classroom information.
8. Validate laboratory information.
9. Construct the available time slots.
10. Construct faculty availability.
11. Construct room availability.
12. Construct laboratory availability.
13. Calculate required teaching hours.
14. Identify courses requiring laboratory sessions.
15. Identify faculty members teaching multiple semesters.
16. Detect impossible scheduling requirements.
If the data is mathematically impossible to schedule, do not ask the LLM to blindly generate a timetable.

Instead, clearly report the conflict.

For example:

"Timetable cannot be generated because Faculty F12 requires 24 hours but only 20 valid teaching slots are available."

 
11. AI PLANNING STAGE

Send the normalized academic scheduling problem to the OpenAI model.

The model must behave as an expert university timetable planner.

The model must:

1. Analyze all constraints.
2. Allocate courses.
3. Allocate faculty.
4. Allocate rooms.
5. Allocate laboratories.
6. Allocate time slots.
7. Check cross-semester faculty conflicts.
8. Balance the weekly timetable.
9. Return structured timetable data.
The model must never invent faculty names, rooms, laboratories, subjects, course codes, or sections.

Every generated value must originate from the supplied input data.

 
12. VALIDATION ENGINE

This is extremely important.

Do not trust the LLM output blindly.

After receiving the timetable from the LLM, implement a deterministic Python validation engine.

Validate:

• Faculty conflicts
• Section conflicts
• Classroom conflicts
• Laboratory conflicts
• Faculty availability
• Room availability
• Lab availability
• Capacity
• Required subject hours
• Faculty workload
• Semester consistency
• Section consistency
• Duplicate timetable entries
• Invalid room assignments
• Invalid faculty assignments
• Invalid subject assignments
• Laboratory consecutive-period requirements
Generate a validation report.

Example:

VALIDATION RESULT

Status: PASS

Faculty conflicts: 0
Class conflicts: 0
Room conflicts: 0
Laboratory conflicts: 0
Workload violations: 0
Missing subject hours: 0
Duplicate allocations: 0

Only display the timetable as successfully generated if validation passes.

 
13. AUTOMATIC REPAIR

If validation fails, do not immediately show an invalid timetable.

Automatically attempt to repair the timetable.

The repair process should:

1. Identify the exact conflict.
2. Identify alternative valid slots.
3. Identify alternative valid rooms.
4. Identify alternative valid faculty slots.
5. Send the conflict information back to the LLM.
6. Ask the LLM to revise only the conflicting assignments.
7. Revalidate the revised timetable.
Limit the repair process to a configurable number of attempts.

For example:

MAX_REPAIR_ATTEMPTS=5

If the timetable still cannot be made valid, show a clear explanation of the unresolved constraints.

 
14. OUTPUT FORMAT

Generate a timetable containing at least:

• Day
• Period
• Start Time
• End Time
• Semester
• Section
• Course Code
• Subject
• Faculty
• Room/Lab
• Session Type
Example:

Day

Period

Semester

Section

Course

Faculty

Room

Type

Monday

1

3rd

A

DBMS

Dr. ABC

CR-301

Theory

Monday

2

3rd

A

DBMS

Dr. ABC

CR-301

Theory

Monday

3

3rd

A

DBMS Lab

Dr. XYZ

LAB-2

Lab

 
15. STREAMLIT USER INTERFACE

Create a professional Streamlit interface.

The application should contain:

Header

AI Semester Timetable Generator

Subtitle:

Intelligent, Constraint-Aware Academic Timetable Scheduling System

 
Sidebar

Provide:

• Academic Year
• Select Semester
• Select Section
• Working Days
• Number of Periods
• Period Duration
• Lunch Break
• OpenAI Model
• Temperature/configurable generation parameters
• Maximum Repair Attempts
 
File Upload Area

Provide separate upload controls for:

1. Faculty Details Excel
2. Classroom Details Excel
3. Laboratory Details Excel
Optionally allow a fourth Excel file containing course/subject requirements.

Provide a "Submit Files" button.

 
16. DATA PREVIEW

After uploading files, display:

• Number of faculty members
• Number of classrooms
• Number of laboratories
• Number of courses
• Number of sections
• Number of semesters
Provide expandable previews of the uploaded data.

Do not send unnecessary duplicated or irrelevant information to the model.

 
17. GENERATE TIMETABLE BUTTON

Provide a prominent:

"Generate Timetable"

button.

When clicked:

1. Validate input.
2. Normalize Excel data.
3. Prepare constraints.
4. Display a progress/loading indicator.
5. Send the scheduling problem to the OpenAI model.
6. Receive structured timetable.
7. Validate timetable.
8. Repair conflicts if required.
9. Display final timetable.
Use Streamlit loading/status components such as a spinner or progress indicator.

 
18. TIMETABLE DISPLAY

Display the generated timetable in a clean grid.

Allow the user to select:

• Semester
• Section
• Day
Display a weekly timetable such as:

Time

Monday

Tuesday

Wednesday

Thursday

Friday

Saturday

9:00–10:00

DBMS

OS

CN

AI

SE

Mathematics

10:00–11:00

OS

DBMS

AI

CN

SE

DBMS

Each cell should display:

Subject
Faculty
Room/Lab

 
19. DOWNLOAD OPTIONS

Provide download options for:

• Excel
• CSV
Optionally provide PDF export if practical.

The Excel output should contain separate worksheets for:

1. 1st Semester
2. 3rd Semester
3. 5th Semester
4. 7th Semester
5. Faculty Workload
6. Room Utilization
7. Laboratory Utilization
8. Validation Report
 
20. FACULTY WORKLOAD VIEW

Provide a separate Streamlit page/tab showing:

Faculty

Semester

Subject

Hours

Also show:

• Total weekly workload
• Number of theory hours
• Number of laboratory hours
• Free periods
Highlight workload violations.

 
21. ROOM UTILIZATION

Display:

• Room
• Total available slots
• Occupied slots
• Utilization percentage
Do the same for laboratories.

 
22. CHATGPT-STYLE QUESTION ANSWERING

The application must also function as a timetable question-answering system.

Maintain conversation history in Streamlit session state.

Use Streamlit chat components.

The user should be able to ask questions such as:

"Who is teaching DBMS for 3rd semester?"

"Which faculty is free on Monday Period 4?"

"Show the timetable for 5th semester."

"Which laboratory is used on Wednesday Period 3?"

"How many hours is Dr. ABC teaching?"

"Is Faculty XYZ free on Friday?"

"Show all classes in Lab-2."

"Which subjects are scheduled on Monday?"

The assistant must answer using the generated timetable and validated scheduling data.

Do not regenerate the timetable for every question.

Use the existing validated timetable as the source of truth.

 
23. CONVERSATION HISTORY

Maintain conversation history during the current Streamlit session.

Use Streamlit session state.

Display conversations using:

st.chat_message

and:

st.chat_input

The conversation should have separate user and assistant messages.

Do not expose API keys, internal prompts, hidden reasoning, or sensitive configuration.

 
24. QUESTION VALIDATION

Before making an OpenAI API call:

• Check whether the question is empty.
• Ignore whitespace-only questions.
• Provide a user-friendly message if the question is empty.
Do not make unnecessary API calls.

 
25. ERROR HANDLING

Handle errors gracefully.

Handle:

• Missing API key
• Invalid API key
• API connection failure
• API timeout
• Rate-limit errors
• Invalid Excel files
• Missing Excel columns
• Invalid data
• Empty Excel files
• Invalid LLM response
• JSON parsing errors
• Timetable validation failures
• Impossible scheduling constraints
Never expose:

• API keys
• stack traces to normal users
• internal system prompts
• confidential configuration
Display user-friendly error messages.

Log technical details securely when appropriate.

 
26. ENVIRONMENT CONFIGURATION

Use python-dotenv.

Create:

.env

with:

OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5.6-sol
OPENAI_TEMPERATURE=0.1
MAX_REPAIR_ATTEMPTS=5

Create:

.env.example

containing only placeholder values.

Never commit .env.

 
27. SECURITY

Never:

• Hard-code API keys
• Print API keys
• Display API keys
• Store API keys in Excel
• Include API keys in prompts
• Commit API keys to Git
Load environment variables using python-dotenv.

If OPENAI_API_KEY is missing, display:

"OpenAI API key is not configured. Please create a .env file using .env.example and add your OpenAI API key."

Do not expose the actual environment variable value.

 
28. .GITIGNORE

Create a proper .gitignore.

It must ignore:

.env
pycache/
.pytest_cache/
.venv/
venv/
env/

.vscode/
.idea/

*.log

*.pyc
*.pyo

dist/
build/
*.egg-info/

.streamlit/secrets.toml

OS-generated files such as:

.DS_Store
Thumbs.db

 
29. PROJECT STRUCTURE

Create a clean production-quality project structure similar to:

timetable_generator/
│
├── app.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
├── README.md
│
├── config/
│ └── settings.py
│
├── data/
│ ├── excel_reader.py
│ ├── data_validator.py
│ └── data_normalizer.py
│
├── ai/
│ ├── openai_client.py
│ ├── timetable_prompt.py
│ └── timetable_parser.py
│
├── scheduler/
│ ├── timetable_generator.py
│ ├── constraint_validator.py
│ ├── conflict_detector.py
│ └── timetable_repair.py
│
├── chat/
│ └── timetable_qa.py
│
├── export/
│ ├── excel_exporter.py
│ ├── csv_exporter.py
│ └── pdf_exporter.py
│
├── utils/
│ ├── logging_config.py
│ └── helpers.py
│
└── tests/
├── test_excel_reader.py
├── test_constraints.py
├── test_conflicts.py
└── test_scheduler.py

Keep the architecture modular.

Do not put the entire application in one Python file.

 
30. PYTHON REQUIREMENTS

Use modern Python.

Use appropriate packages including:

• streamlit
• openai
• python-dotenv
• pandas
• openpyxl
• pydantic
Use additional packages only when they provide clear value.

Pin compatible package versions in requirements.txt.

 
31. STRUCTURED DATA MODELS

Use Pydantic models where appropriate.

Define structured models for:

• Faculty
• Course
• Section
• Classroom
• Laboratory
• TimeSlot
• TimetableEntry
• Timetable
• ValidationResult
• Conflict
Do not rely entirely on unvalidated dictionaries.

 
32. LLM PROMPT DESIGN

Create a strong system prompt for the timetable-planning model.

The system prompt must state:

"You are an expert university academic timetable planner."

It must instruct the model to:

• Use only supplied entities.
• Never invent data.
• Respect hard constraints.
• Optimize soft constraints only after hard constraints are satisfied.
• Avoid faculty conflicts.
• Avoid room conflicts.
• Avoid section conflicts.
• Avoid laboratory conflicts.
• Respect faculty availability.
• Respect room availability.
• Respect laboratory availability.
• Satisfy required weekly teaching hours.
• Balance subjects across the week.
• Prefer consecutive laboratory periods.
• Return only structured timetable data.
• Clearly identify unresolved constraints if a valid timetable is impossible.
The prompt should explicitly distinguish:

HARD CONSTRAINTS

from

SOFT CONSTRAINTS.

 
33. IMPORTANT SCHEDULING RULE

Do not depend solely on the LLM to guarantee mathematical correctness.

The application must have a deterministic Python constraint-validation layer.

The LLM is responsible for intelligent planning and optimization.

Python is responsible for deterministic verification.

This separation is mandatory.

 
34. MULTI-SEMESTER FACULTY CONFLICT DETECTION

When generating timetables for:

1st Semester
3rd Semester
5th Semester
7th Semester

the system must combine all generated schedules and perform a global faculty conflict check.

For example:

Monday Period 5:

1st Semester → Faculty A
5th Semester → Faculty A

This must be detected as a conflict.

The system must automatically repair the timetable.

 
35. REDUNDANCY PREVENTION

Do not allow duplicate timetable entries.

For example, the following should be detected:

Monday | Period 3 | 3rd Sem | DBMS | Faculty A | CR-301

Monday | Period 3 | 3rd Sem | DBMS | Faculty A | CR-301

The second entry is redundant and must be removed.

Also prevent duplicate subject allocations that cause the required weekly hours to be exceeded.

 
36. IMPOSSIBLE SCHEDULE DETECTION

Before generating the timetable, detect obvious infeasible situations.

Examples:

• Faculty workload exceeds available slots.
• More classes require a laboratory than available lab slots.
• Room capacity is insufficient.
• Two compulsory courses require the same unique laboratory simultaneously.
• Faculty availability is insufficient.
• Required weekly hours cannot fit into available periods.
When such a situation occurs, provide a clear report:

"Timetable cannot be generated because the available resources are insufficient."

List the exact reason and affected entities.

 
37. LOGGING

Implement safe application logging.

Logs may contain:

• Application events
• Validation failures
• Scheduling attempts
• Repair attempts
• API errors
Logs must never contain:

• API keys
• Authentication tokens
• Secrets
• Confidential environment values
 
38. TESTING

Create unit tests for:

• Excel reading
• Column mapping
• Data validation
• Faculty conflicts
• Room conflicts
• Laboratory conflicts
• Section conflicts
• Faculty workload
• Duplicate detection
• Timetable validation
• Repair logic
Create sample Excel datasets for testing.

Include at least one intentionally conflicting dataset and demonstrate that the application detects the conflict.

 
39. README

Create a comprehensive README.md containing:

• Project overview
• Features
• Architecture
• Installation
• Python version
• Virtual environment setup
• Dependency installation
• .env configuration
• Excel input format
• Running the application
• Generating a timetable
• Asking timetable questions
• Downloading results
• Troubleshooting
• Security considerations
• Testing instructions
Include commands such as:

python -m venv .venv

Windows activation instructions

pip install -r requirements.txt

streamlit run app.py

 
40. PRODUCTION-QUALITY EXPECTATIONS

The generated application must:

• Have clean code.
• Use modular architecture.
• Use meaningful function and variable names.
• Include type hints.
• Include docstrings for important functions.
• Avoid duplicated code.
• Handle exceptions properly.
• Validate external input.
• Use structured data models.
• Keep UI logic separate from business logic.
• Keep OpenAI interaction separate from timetable validation.
• Keep configuration separate from application logic.
• Be maintainable and extensible.
Do not create a toy demonstration.

Build the application as if it will be used by a university department for actual semester timetable preparation.

 
41. FINAL IMPLEMENTATION REQUIREMENT

Generate all required source files.

Do not provide pseudo-code.

Do not leave major functions as TODOs.

Implement the complete working application.

After generating the application, provide:

1. Project folder structure
2. Complete source code
3. requirements.txt
4. .env.example
5. .gitignore
6. README.md
7. Sample Excel input templates
8. Sample timetable output
9. Instructions to run the application
10. Instructions to test conflict detection
11. Instructions to configure the OpenAI model
12. Explanation of how the LLM planning and deterministic validation work together
The final application must be executable using:

streamlit run app.py

and must provide a professional Streamlit user interface for generating and querying semester timetables.

 