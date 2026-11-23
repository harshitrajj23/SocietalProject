"""Generate test fixtures and keep sample Excel templates synchronized."""

import shutil
from pathlib import Path
import pandas as pd


def generate_all_fixtures() -> None:
    """Generate valid and conflicting test fixtures and synchronize with sample_templates."""
    fixtures_dir = Path(__file__).resolve().parent
    templates_dir = fixtures_dir.parent.parent / "data" / "sample_templates"

    fixtures_dir.mkdir(parents=True, exist_ok=True)
    templates_dir.mkdir(parents=True, exist_ok=True)

    # 1. Valid Faculty Dataset
    faculty_valid_df = pd.DataFrame([
        {
            "Faculty ID": "F101",
            "Faculty Name": "Dr. Ada Lovelace",
            "Department": "CSE",
            "Designation": "Professor",
            "Subject": "Programming in C",
            "Course Code": "CS101",
            "Semester": "1st",
            "Section": "A",
            "Theory/Lab": "Theory",
            "Required Hours": 3,
            "Maximum Weekly Workload": 16,
            "Unavailable Slots": "Monday Period 1",
        },
        {
            "Faculty ID": "F101",
            "Faculty Name": "Dr. Ada Lovelace",
            "Department": "CSE",
            "Designation": "Professor",
            "Subject": "Programming Lab",
            "Course Code": "CS102",
            "Semester": "1st",
            "Section": "A",
            "Theory/Lab": "Lab",
            "Required Hours": 2,
            "Maximum Weekly Workload": 16,
            "Unavailable Slots": "",
        },
        {
            "Faculty ID": "F102",
            "Faculty Name": "Dr. Carl Gauss",
            "Department": "Mathematics",
            "Designation": "Assoc. Prof",
            "Subject": "Engineering Math I",
            "Course Code": "MA101",
            "Semester": "1st",
            "Section": "A",
            "Theory/Lab": "Theory",
            "Required Hours": 4,
            "Maximum Weekly Workload": 18,
            "Unavailable Slots": "",
        },
        {
            "Faculty ID": "F103",
            "Faculty Name": "Dr. Edgar Codd",
            "Department": "CSE",
            "Designation": "Professor",
            "Subject": "Database Systems",
            "Course Code": "CS301",
            "Semester": "3rd",
            "Section": "A",
            "Theory/Lab": "Theory",
            "Required Hours": 3,
            "Maximum Weekly Workload": 18,
            "Unavailable Slots": "",
        },
        {
            "Faculty ID": "F103",
            "Faculty Name": "Dr. Edgar Codd",
            "Department": "CSE",
            "Designation": "Professor",
            "Subject": "DBMS Lab",
            "Course Code": "CS302",
            "Semester": "3rd",
            "Section": "A",
            "Theory/Lab": "Lab",
            "Required Hours": 2,
            "Maximum Weekly Workload": 18,
            "Unavailable Slots": "",
        },
        {
            "Faculty ID": "F104",
            "Faculty Name": "Dr. Andrew Tanenbaum",
            "Department": "CSE",
            "Designation": "Professor",
            "Subject": "Operating Systems",
            "Course Code": "CS303",
            "Semester": "3rd",
            "Section": "A",
            "Theory/Lab": "Theory",
            "Required Hours": 3,
            "Maximum Weekly Workload": 18,
            "Unavailable Slots": "",
        },
        {
            "Faculty ID": "F103",
            "Faculty Name": "Dr. Edgar Codd",
            "Department": "CSE",
            "Designation": "Professor",
            "Subject": "Data Warehousing",
            "Course Code": "CS501",
            "Semester": "5th",
            "Section": "A",
            "Theory/Lab": "Theory",
            "Required Hours": 3,
            "Maximum Weekly Workload": 18,
            "Unavailable Slots": "",
        },
        {
            "Faculty ID": "F105",
            "Faculty Name": "Dr. Claude Shannon",
            "Department": "CSE",
            "Designation": "Assoc. Prof",
            "Subject": "Computer Networks",
            "Course Code": "CS502",
            "Semester": "5th",
            "Section": "A",
            "Theory/Lab": "Theory",
            "Required Hours": 3,
            "Maximum Weekly Workload": 16,
            "Unavailable Slots": "",
        },
        {
            "Faculty ID": "F106",
            "Faculty Name": "Dr. Alan Turing",
            "Department": "CSE",
            "Designation": "Distinguished Prof",
            "Subject": "Artificial Intelligence",
            "Course Code": "CS701",
            "Semester": "7th",
            "Section": "A",
            "Theory/Lab": "Theory",
            "Required Hours": 3,
            "Maximum Weekly Workload": 18,
            "Unavailable Slots": "",
        },
        {
            "Faculty ID": "F106",
            "Faculty Name": "Dr. Alan Turing",
            "Department": "CSE",
            "Designation": "Distinguished Prof",
            "Subject": "AI & Robotics Lab",
            "Course Code": "CS702",
            "Semester": "7th",
            "Section": "A",
            "Theory/Lab": "Lab",
            "Required Hours": 2,
            "Maximum Weekly Workload": 18,
            "Unavailable Slots": "",
        },
    ])
    faculty_path = fixtures_dir / "faculty_valid.xlsx"
    faculty_valid_df.to_excel(faculty_path, index=False, engine="openpyxl")

    # 2. Valid Classrooms Dataset
    classroom_valid_df = pd.DataFrame([
        {
            "Room Number": "CR-101",
            "Room Name": "Lecture Hall 1",
            "Building": "Aryabhata Block",
            "Floor": "1st",
            "Capacity": 60,
            "Room Type": "Classroom",
            "Available Days": "Monday, Tuesday, Wednesday, Thursday, Friday",
        },
        {
            "Room Number": "CR-102",
            "Room Name": "Lecture Hall 2",
            "Building": "Aryabhata Block",
            "Floor": "1st",
            "Capacity": 60,
            "Room Type": "Classroom",
            "Available Days": "Monday, Tuesday, Wednesday, Thursday, Friday",
        },
        {
            "Room Number": "CR-201",
            "Room Name": "Lecture Hall 3",
            "Building": "Babbage Block",
            "Floor": "2nd",
            "Capacity": 70,
            "Room Type": "Classroom",
            "Available Days": "Monday, Tuesday, Wednesday, Thursday, Friday",
        },
        {
            "Room Number": "CR-202",
            "Room Name": "Lecture Hall 4",
            "Building": "Babbage Block",
            "Floor": "2nd",
            "Capacity": 70,
            "Room Type": "Classroom",
            "Available Days": "Monday, Tuesday, Wednesday, Thursday, Friday",
        },
    ])
    classroom_path = fixtures_dir / "classrooms_valid.xlsx"
    classroom_valid_df.to_excel(classroom_path, index=False, engine="openpyxl")

    # 3. Valid Laboratories Dataset
    lab_valid_df = pd.DataFrame([
        {
            "Lab ID": "LAB-1",
            "Lab Name": "Advanced Computing Lab",
            "Room Number": "LAB-101",
            "Capacity": 35,
            "Laboratory Type": "Computer Lab",
            "Equipment": "PCs, High-speed LAN",
        },
        {
            "Lab ID": "LAB-2",
            "Lab Name": "Database & Systems Lab",
            "Room Number": "LAB-102",
            "Capacity": 35,
            "Laboratory Type": "Database Lab",
            "Equipment": "Oracle, PostgreSQL, Linux",
        },
        {
            "Lab ID": "LAB-3",
            "Lab Name": "AI & Networks Lab",
            "Room Number": "LAB-201",
            "Capacity": 30,
            "Laboratory Type": "AI Lab",
            "Equipment": "GPU Workstations, Cisco Routers",
        },
    ])
    lab_path = fixtures_dir / "laboratories_valid.xlsx"
    lab_valid_df.to_excel(lab_path, index=False, engine="openpyxl")

    # 4. Conflicting Faculty Dataset (Workload & Slot Violation)
    conflicting_faculty_df = pd.DataFrame([
        {
            "Faculty ID": "F999",
            "Faculty Name": "Dr. Infeasible Workload",
            "Department": "CSE",
            "Subject": "Theoretical Limits",
            "Semester": "1st",
            "Section": "A",
            "Theory/Lab": "Theory",
            "Required Hours": 40,
            "Maximum Weekly Workload": 15,
        }
    ])
    conflict_path = fixtures_dir / "faculty_conflicting.xlsx"
    conflicting_faculty_df.to_excel(conflict_path, index=False, engine="openpyxl")

    # Sync with data/sample_templates/
    shutil.copyfile(faculty_path, templates_dir / "faculty_sample.xlsx")
    shutil.copyfile(classroom_path, templates_dir / "classroom_sample.xlsx")
    shutil.copyfile(lab_path, templates_dir / "laboratory_sample.xlsx")
    shutil.copyfile(conflict_path, templates_dir / "conflicting_sample.xlsx")


if __name__ == "__main__":
    generate_all_fixtures()
    print("Test fixtures and sample templates generated successfully.")
