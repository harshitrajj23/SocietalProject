"""Preset academic datasets for demonstration, benchmarking, and stress testing.

Provides:
1. Standard Demo Dataset (4 semesters, Section A, 11 courses)
2. Large University Benchmark Dataset (4 semesters x 3 sections = 12 sections,
   29 faculty members, 72 courses, 207 weekly slots, 12 classrooms, 8 labs)
3. Large Conflict / Infeasibility Stress Dataset (for testing Section 36 detection)
"""

from __future__ import annotations

from typing import List, Tuple

from data.models import Classroom, Faculty, Laboratory


def get_standard_demo_dataset() -> Tuple[List[Faculty], List[Classroom], List[Laboratory]]:
    """Return the standard 4-semester Section A demonstration dataset."""
    faculty_data = [
        # 1st Semester
        Faculty(
            faculty_id="F101", name="Dr. Ada Lovelace", department="CSE",
            designation="Professor", subject="Programming in C", course_code="CS101",
            semester="1st", section="A", theory_or_lab="Theory",
            required_hours=3, max_weekly_workload=16, unavailable_slots=["Monday Period 1"],
        ),
        Faculty(
            faculty_id="F101", name="Dr. Ada Lovelace", department="CSE",
            designation="Professor", subject="Programming Lab", course_code="CS102",
            semester="1st", section="A", theory_or_lab="Lab",
            required_hours=2, max_weekly_workload=16,
        ),
        Faculty(
            faculty_id="F102", name="Dr. Carl Gauss", department="Mathematics",
            designation="Assoc. Prof", subject="Engineering Math I", course_code="MA101",
            semester="1st", section="A", theory_or_lab="Theory",
            required_hours=4, max_weekly_workload=18,
        ),
        # 3rd Semester
        Faculty(
            faculty_id="F103", name="Dr. Edgar Codd", department="CSE",
            designation="Professor", subject="Database Systems", course_code="CS301",
            semester="3rd", section="A", theory_or_lab="Theory",
            required_hours=3, max_weekly_workload=18,
        ),
        Faculty(
            faculty_id="F103", name="Dr. Edgar Codd", department="CSE",
            designation="Professor", subject="DBMS Lab", course_code="CS302",
            semester="3rd", section="A", theory_or_lab="Lab",
            required_hours=2, max_weekly_workload=18,
        ),
        Faculty(
            faculty_id="F104", name="Dr. Andrew Tanenbaum", department="CSE",
            designation="Professor", subject="Operating Systems", course_code="CS303",
            semester="3rd", section="A", theory_or_lab="Theory",
            required_hours=3, max_weekly_workload=18,
        ),
        # 5th Semester (Multi-semester overlap: Dr. Edgar Codd teaches here too)
        Faculty(
            faculty_id="F103", name="Dr. Edgar Codd", department="CSE",
            designation="Professor", subject="Data Warehousing", course_code="CS501",
            semester="5th", section="A", theory_or_lab="Theory",
            required_hours=3, max_weekly_workload=18,
        ),
        Faculty(
            faculty_id="F105", name="Dr. Claude Shannon", department="CSE",
            designation="Assoc. Prof", subject="Computer Networks", course_code="CS502",
            semester="5th", section="A", theory_or_lab="Theory",
            required_hours=3, max_weekly_workload=16,
        ),
        # 7th Semester
        Faculty(
            faculty_id="F106", name="Dr. Alan Turing", department="CSE",
            designation="Distinguished Prof", subject="Artificial Intelligence", course_code="CS701",
            semester="7th", section="A", theory_or_lab="Theory",
            required_hours=3, max_weekly_workload=18,
        ),
        Faculty(
            faculty_id="F106", name="Dr. Alan Turing", department="CSE",
            designation="Distinguished Prof", subject="AI & Robotics Lab", course_code="CS702",
            semester="7th", section="A", theory_or_lab="Lab",
            required_hours=2, max_weekly_workload=18,
        ),
        Faculty(
            faculty_id="F107", name="Dr. John von Neumann", department="CSE",
            designation="Professor", subject="Cloud Computing", course_code="CS703",
            semester="7th", section="A", theory_or_lab="Theory",
            required_hours=3, max_weekly_workload=18,
        ),
    ]

    classroom_data = [
        Classroom(room_number="CR-101", room_name="Lecture Hall 1", building="Aryabhata Block", floor="1st", capacity=60),
        Classroom(room_number="CR-102", room_name="Lecture Hall 2", building="Aryabhata Block", floor="1st", capacity=60),
        Classroom(room_number="CR-201", room_name="Lecture Hall 3", building="Babbage Block", floor="2nd", capacity=70),
        Classroom(room_number="CR-202", room_name="Lecture Hall 4", building="Babbage Block", floor="2nd", capacity=70),
    ]

    lab_data = [
        Laboratory(lab_id="LAB-1", lab_name="Advanced Computing Lab", room_number="LAB-101", capacity=35, lab_type="Computer Lab", equipment="PCs, High-speed LAN"),
        Laboratory(lab_id="LAB-2", lab_name="Database & Systems Lab", room_number="LAB-102", capacity=35, lab_type="Database Lab", equipment="Oracle, PostgreSQL, Linux"),
        Laboratory(lab_id="LAB-3", lab_name="AI & Networks Lab", room_number="LAB-201", capacity=30, lab_type="AI Lab", equipment="GPU Workstations, Cisco Routers"),
    ]

    return faculty_data, classroom_data, lab_data


def get_large_university_dataset() -> Tuple[List[Faculty], List[Classroom], List[Laboratory]]:
    """Return a large multi-semester, multi-section university scheduling dataset.

    Scale:
    - 4 Semesters (1st, 3rd, 5th, 7th) x 3 Sections (A, B, C) = 12 class sections
    - 29 Faculty members with cross-semester assignments & unavailable slots
    - 72 Teaching assignment rows totaling 207 weekly hours
    - 12 Classrooms across 3 academic blocks & 8 Specialized Laboratories
    """
    # Faculty metadata helper tuples:
    # (id, name, dept, designation, max_load, unavail)
    fac_profiles = {
        "F101": ("Dr. Ada Lovelace", "CSE", "Professor", 16, ["Monday Period 1", "Friday Period 7"]),
        "F102": ("Prof. Dennis Ritchie", "CSE", "Assoc. Prof", 16, ["Wednesday Period 4"]),
        "F103": ("Prof. Brian Kernighan", "CSE", "Asst. Prof", 16, []),
        "F104": ("Dr. Carl Gauss", "Mathematics", "Professor", 18, ["Tuesday Period 1"]),
        "F105": ("Dr. Leonhard Euler", "Mathematics", "Professor", 18, []),
        "F106": ("Prof. George Boole", "ECE", "Assoc. Prof", 16, []),
        "F107": ("Dr. Claude Shannon", "CSE", "Professor", 16, ["Thursday Period 1"]),
        "F108": ("Dr. Richard Feynman", "Physics", "Professor", 16, []),
        "F109": ("Dr. Marie Curie", "Physics", "Professor", 14, ["Friday"]),
        "F110": ("Prof. Maya Lin", "Humanities", "Asst. Prof", 14, []),
        "F111": ("Dr. Donald Knuth", "CSE", "Distinguished Prof", 18, ["Monday Period 1"]),
        "F112": ("Dr. Robert Tarjan", "CSE", "Assoc. Prof", 16, []),
        "F113": ("Dr. Edgar Codd", "CSE", "Professor", 18, ["Wednesday Period 1"]),
        "F114": ("Dr. Michael Stonebraker", "CSE", "Assoc. Prof", 16, []),
        "F115": ("Dr. Andrew Tanenbaum", "CSE", "Professor", 18, []),
        "F116": ("Prof. Linus Torvalds", "CSE", "Asst. Prof", 16, ["Monday Period 7", "Tuesday Period 7"]),
        "F117": ("Dr. Vint Cerf", "CSE", "Professor", 16, []),
        "F118": ("Dr. Whitfield Diffie", "CSE", "Assoc. Prof", 16, []),
        "F119": ("Dr. Margaret Hamilton", "CSE", "Professor", 16, ["Friday Period 6", "Friday Period 7"]),
        "F120": ("Dr. Barbara Liskov", "CSE", "Professor", 16, []),
        "F121": ("Dr. Alonzo Church", "CSE", "Assoc. Prof", 16, []),
        "F122": ("Dr. Alan Turing", "CSE", "Distinguished Prof", 18, ["Tuesday Period 5"]),
        "F123": ("Dr. Tim Berners-Lee", "CSE", "Professor", 16, []),
        "F124": ("Dr. Brendan Eich", "CSE", "Asst. Prof", 16, []),
        "F125": ("Dr. John McCarthy", "CSE", "Professor", 16, []),
        "F126": ("Dr. Geoffrey Hinton", "CSE", "Professor", 18, ["Thursday Period 7"]),
        "F127": ("Dr. Yoshua Bengio", "CSE", "Assoc. Prof", 16, []),
        "F128": ("Dr. John von Neumann", "CSE", "Professor", 16, []),
        "F129": ("Dr. Adi Shamir", "CSE", "Assoc. Prof", 14, []),
    }

    # (fid, subject, code, sem, sec, type, hours)
    assignments = [
        # --- 1st Semester (Sections A, B, C) ---
        ("F101", "Programming in C", "CS101", "1st", "A", "Theory", 3),
        ("F101", "Programming in C", "CS101", "1st", "B", "Theory", 3),
        ("F102", "Programming in C", "CS101", "1st", "C", "Theory", 3),
        ("F101", "Programming in C Lab", "CS102", "1st", "A", "Lab", 2),
        ("F102", "Programming in C Lab", "CS102", "1st", "B", "Lab", 2),
        ("F103", "Programming in C Lab", "CS102", "1st", "C", "Lab", 2),
        ("F104", "Engineering Mathematics I", "MA101", "1st", "A", "Theory", 4),
        ("F104", "Engineering Mathematics I", "MA101", "1st", "B", "Theory", 4),
        ("F105", "Engineering Mathematics I", "MA101", "1st", "C", "Theory", 4),
        ("F106", "Digital Logic Design", "EC101", "1st", "A", "Theory", 3),
        ("F106", "Digital Logic Design", "EC101", "1st", "B", "Theory", 3),
        ("F107", "Digital Logic Design", "EC101", "1st", "C", "Theory", 3),
        ("F108", "Applied Physics", "PH101", "1st", "A", "Theory", 3),
        ("F108", "Applied Physics", "PH101", "1st", "B", "Theory", 3),
        ("F109", "Applied Physics", "PH101", "1st", "C", "Theory", 3),
        ("F110", "Professional Communication", "HS101", "1st", "A", "Theory", 2),
        ("F110", "Professional Communication", "HS101", "1st", "B", "Theory", 2),
        ("F110", "Professional Communication", "HS101", "1st", "C", "Theory", 2),

        # --- 3rd Semester (Sections A, B, C) ---
        ("F111", "Data Structures & Algorithms", "CS301", "3rd", "A", "Theory", 4),
        ("F111", "Data Structures & Algorithms", "CS301", "3rd", "B", "Theory", 4),
        ("F112", "Data Structures & Algorithms", "CS301", "3rd", "C", "Theory", 4),
        ("F111", "Data Structures Lab", "CS302", "3rd", "A", "Lab", 2),
        ("F112", "Data Structures Lab", "CS302", "3rd", "B", "Lab", 2),
        ("F103", "Data Structures Lab", "CS302", "3rd", "C", "Lab", 2),
        ("F113", "Database Management Systems", "CS303", "3rd", "A", "Theory", 3),
        ("F113", "Database Management Systems", "CS303", "3rd", "B", "Theory", 3),
        ("F114", "Database Management Systems", "CS303", "3rd", "C", "Theory", 3),
        ("F113", "DBMS Lab", "CS304", "3rd", "A", "Lab", 2),
        ("F114", "DBMS Lab", "CS304", "3rd", "B", "Lab", 2),
        ("F114", "DBMS Lab", "CS304", "3rd", "C", "Lab", 2),
        ("F115", "Operating Systems", "CS305", "3rd", "A", "Theory", 4),
        ("F115", "Operating Systems", "CS305", "3rd", "B", "Theory", 4),
        ("F116", "Operating Systems", "CS305", "3rd", "C", "Theory", 4),
        ("F105", "Discrete Mathematics", "MA301", "3rd", "A", "Theory", 3),
        ("F105", "Discrete Mathematics", "MA301", "3rd", "B", "Theory", 3),
        ("F104", "Discrete Mathematics", "MA301", "3rd", "C", "Theory", 3),

        # --- 5th Semester (Sections A, B, C) ---
        ("F107", "Computer Networks", "CS501", "5th", "A", "Theory", 3),
        ("F107", "Computer Networks", "CS501", "5th", "B", "Theory", 3),
        ("F117", "Computer Networks", "CS501", "5th", "C", "Theory", 3),
        ("F117", "Networks & Security Lab", "CS502", "5th", "A", "Lab", 2),
        ("F117", "Networks & Security Lab", "CS502", "5th", "B", "Lab", 2),
        ("F118", "Networks & Security Lab", "CS502", "5th", "C", "Lab", 2),
        ("F119", "Software Engineering", "CS503", "5th", "A", "Theory", 3),
        ("F119", "Software Engineering", "CS503", "5th", "B", "Theory", 3),
        ("F120", "Software Engineering", "CS503", "5th", "C", "Theory", 3),
        ("F121", "Theory of Computation", "CS504", "5th", "A", "Theory", 3),
        ("F121", "Theory of Computation", "CS504", "5th", "B", "Theory", 3),
        ("F122", "Theory of Computation", "CS504", "5th", "C", "Theory", 3),
        ("F123", "Web Technologies", "CS505", "5th", "A", "Theory", 3),
        ("F123", "Web Technologies", "CS505", "5th", "B", "Theory", 3),
        ("F124", "Web Technologies", "CS505", "5th", "C", "Theory", 3),
        ("F123", "Web Technologies Lab", "CS506", "5th", "A", "Lab", 3),
        ("F124", "Web Technologies Lab", "CS506", "5th", "B", "Lab", 3),
        ("F124", "Web Technologies Lab", "CS506", "5th", "C", "Lab", 3),

        # --- 7th Semester (Sections A, B, C) ---
        ("F122", "Artificial Intelligence", "CS701", "7th", "A", "Theory", 3),
        ("F122", "Artificial Intelligence", "CS701", "7th", "B", "Theory", 3),
        ("F125", "Artificial Intelligence", "CS701", "7th", "C", "Theory", 3),
        ("F122", "AI & Robotics Lab", "CS702", "7th", "A", "Lab", 2),
        ("F125", "AI & Robotics Lab", "CS702", "7th", "B", "Lab", 2),
        ("F125", "AI & Robotics Lab", "CS702", "7th", "C", "Lab", 2),
        ("F126", "Machine Learning", "CS703", "7th", "A", "Theory", 4),
        ("F126", "Machine Learning", "CS703", "7th", "B", "Theory", 4),
        ("F127", "Machine Learning", "CS703", "7th", "C", "Theory", 4),
        ("F126", "ML & Data Science Lab", "CS704", "7th", "A", "Lab", 2),
        ("F127", "ML & Data Science Lab", "CS704", "7th", "B", "Lab", 2),
        ("F127", "ML & Data Science Lab", "CS704", "7th", "C", "Lab", 2),
        ("F128", "Cloud & Distributed Systems", "CS705", "7th", "A", "Theory", 3),
        ("F128", "Cloud & Distributed Systems", "CS705", "7th", "B", "Theory", 3),
        ("F120", "Cloud & Distributed Systems", "CS705", "7th", "C", "Theory", 3),
        ("F118", "Cyber Security & Cryptography", "CS706", "7th", "A", "Theory", 3),
        ("F118", "Cyber Security & Cryptography", "CS706", "7th", "B", "Theory", 3),
        ("F129", "Cyber Security & Cryptography", "CS706", "7th", "C", "Theory", 3),
    ]

    faculty_data: List[Faculty] = []
    for fid, subj, code, sem, sec, tol, hrs in assignments:
        name, dept, desig, max_load, unavail = fac_profiles[fid]
        faculty_data.append(
            Faculty(
                faculty_id=fid,
                name=name,
                department=dept,
                designation=desig,
                subject=subj,
                course_code=code,
                semester=sem,
                section=sec,
                theory_or_lab=tol,
                required_hours=hrs,
                max_weekly_workload=max_load,
                unavailable_slots=list(unavail),
            )
        )

    days_5 = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    classroom_data = [
        Classroom(room_number="CR-101", room_name="Aryabhata Hall 1", building="Aryabhata Block", floor="1st", capacity=65, available_days=days_5),
        Classroom(room_number="CR-102", room_name="Aryabhata Hall 2", building="Aryabhata Block", floor="1st", capacity=65, available_days=days_5),
        Classroom(room_number="CR-103", room_name="Aryabhata Hall 3", building="Aryabhata Block", floor="1st", capacity=65, available_days=days_5),
        Classroom(room_number="CR-104", room_name="Aryabhata Hall 4", building="Aryabhata Block", floor="1st", capacity=65, available_days=days_5),
        Classroom(room_number="CR-201", room_name="Babbage Hall 1", building="Babbage Block", floor="2nd", capacity=70, available_days=days_5),
        Classroom(room_number="CR-202", room_name="Babbage Hall 2", building="Babbage Block", floor="2nd", capacity=70, available_days=days_5),
        Classroom(room_number="CR-203", room_name="Babbage Hall 3", building="Babbage Block", floor="2nd", capacity=70, available_days=days_5),
        Classroom(room_number="CR-204", room_name="Babbage Hall 4", building="Babbage Block", floor="2nd", capacity=70, available_days=days_5),
        Classroom(room_number="CR-301", room_name="Turing Auditorium A", building="Turing Block", floor="3rd", capacity=75, available_days=days_5),
        Classroom(room_number="CR-302", room_name="Turing Auditorium B", building="Turing Block", floor="3rd", capacity=75, available_days=days_5),
        Classroom(room_number="CR-303", room_name="Turing Seminar Hall 1", building="Turing Block", floor="3rd", capacity=75, available_days=days_5),
        Classroom(room_number="CR-304", room_name="Turing Seminar Hall 2", building="Turing Block", floor="3rd", capacity=75, available_days=days_5),
    ]

    lab_data = [
        Laboratory(lab_id="LAB-1", lab_name="Programming Lab 1", room_number="LAB-101", capacity=35, lab_type="Computer Lab", equipment="40x Linux/GCC Workstations"),
        Laboratory(lab_id="LAB-2", lab_name="Programming Lab 2", room_number="LAB-102", capacity=35, lab_type="Computer Lab", equipment="40x Dual-Boot PCs"),
        Laboratory(lab_id="LAB-3", lab_name="Database & SQL Lab", room_number="LAB-103", capacity=35, lab_type="Database Lab", equipment="PostgreSQL, Oracle, MongoDB Cluster"),
        Laboratory(lab_id="LAB-4", lab_name="OS & Systems Lab", room_number="LAB-201", capacity=35, lab_type="Systems Lab", equipment="Ubuntu VMs, Kernel Simulators"),
        Laboratory(lab_id="LAB-5", lab_name="Networks & Security Lab", room_number="LAB-202", capacity=35, lab_type="Networking Lab", equipment="Cisco Switches, Packet Tracer, Wireshark"),
        Laboratory(lab_id="LAB-6", lab_name="Web & Cloud Lab", room_number="LAB-203", capacity=35, lab_type="Web Lab", equipment="Node.js, Docker, Cloud Sandboxes"),
        Laboratory(lab_id="LAB-7", lab_name="AI & Robotics Lab", room_number="LAB-301", capacity=35, lab_type="AI Lab", equipment="NVIDIA RTX Workstations, ROS2 Kits"),
        Laboratory(lab_id="LAB-8", lab_name="ML & Data Science Lab", room_number="LAB-302", capacity=35, lab_type="Data Science Lab", equipment="A100 GPU Nodes, JupyterHub"),
    ]

    return faculty_data, classroom_data, lab_data


def get_infeasible_stress_dataset() -> Tuple[List[Faculty], List[Classroom], List[Laboratory]]:
    """Return an intentionally infeasible dataset to demonstrate Section 36 error reporting."""
    faculty_data = [
        Faculty(
            faculty_id="F901", name="Dr. Overloaded Faculty", department="CSE",
            designation="Professor", subject="Advanced Compilers", course_code="CS901",
            semester="7th", section="A", theory_or_lab="Theory",
            required_hours=24, max_weekly_workload=16,
        ),
        Faculty(
            faculty_id="F902", name="Dr. Constrained Availability", department="CSE",
            designation="Assoc. Prof", subject="Quantum Computing", course_code="CS902",
            semester="5th", section="A", theory_or_lab="Theory",
            required_hours=15, max_weekly_workload=18,
            unavailable_slots=[
                f"{day} Period {p}"
                for day in ("Monday", "Tuesday", "Wednesday", "Thursday")
                for p in range(1, 8)
            ],
        ),
        Faculty(
            faculty_id="F903", name="Dr. Lab Bottleneck A", department="CSE",
            designation="Asst. Prof", subject="Robotics Lab Core", course_code="CS309",
            semester="3rd", section="A", theory_or_lab="Lab",
            required_hours=20, max_weekly_workload=22,
        ),
        Faculty(
            faculty_id="F904", name="Dr. Lab Bottleneck B", department="CSE",
            designation="Asst. Prof", subject="Robotics Lab Capstone", course_code="CS709",
            semester="7th", section="A", theory_or_lab="Lab",
            required_hours=20, max_weekly_workload=22,
        ),
    ]
    classroom_data = [
        Classroom(room_number="CR-101", room_name="Small Room", building="Main", floor="1st", capacity=40),
    ]
    lab_data = [
        Laboratory(lab_id="LAB-R1", lab_name="Robotics Lab", room_number="LAB-101", capacity=25, lab_type="AI Lab"),
    ]
    return faculty_data, classroom_data, lab_data


def _build_scaled_campus_dataset(
    sections: List[str],
    num_classrooms: int,
    num_labs: int,
    id_prefix: str,
) -> Tuple[List[Faculty], List[Classroom], List[Laboratory]]:
    """Build a multi-department scaled university dataset across 4 semesters and N sections."""
    semesters_catalog = {
        "1st": [
            ("Programming in C", "CS101", "Theory", 3, "CSE"),
            ("Programming in C Lab", "CS102", "Lab", 2, "CSE"),
            ("Engineering Mathematics I", "MA101", "Theory", 4, "Mathematics"),
            ("Digital Logic Design", "EC101", "Theory", 3, "ECE"),
            ("Applied Physics", "PH101", "Theory", 3, "Physics"),
            ("Physics & Electronics Lab", "PH102", "Lab", 2, "Physics"),
            ("Professional Communication", "HS101", "Theory", 3, "Humanities"),
        ],
        "3rd": [
            ("Data Structures & Algorithms", "CS301", "Theory", 4, "CSE"),
            ("Data Structures Lab", "CS302", "Lab", 2, "CSE"),
            ("Database Management Systems", "CS303", "Theory", 3, "CSE"),
            ("DBMS Lab", "CS304", "Lab", 2, "CSE"),
            ("Operating Systems", "CS305", "Theory", 3, "CSE"),
            ("Discrete Mathematics", "MA301", "Theory", 3, "Mathematics"),
            ("Computer Organization", "EC301", "Theory", 3, "ECE"),
        ],
        "5th": [
            ("Computer Networks", "CS501", "Theory", 3, "CSE"),
            ("Networks & Security Lab", "CS502", "Lab", 2, "CSE"),
            ("Software Engineering", "CS503", "Theory", 3, "CSE"),
            ("Theory of Computation", "CS504", "Theory", 3, "CSE"),
            ("Web Technologies", "CS505", "Theory", 3, "IT"),
            ("Web Technologies Lab", "CS506", "Lab", 2, "IT"),
            ("Data Warehousing & Mining", "CS507", "Theory", 4, "AI&DS"),
        ],
        "7th": [
            ("Artificial Intelligence", "CS701", "Theory", 3, "AI&DS"),
            ("AI & Robotics Lab", "CS702", "Lab", 2, "AI&DS"),
            ("Machine Learning", "CS703", "Theory", 4, "AI&DS"),
            ("ML & Data Science Lab", "CS704", "Lab", 2, "AI&DS"),
            ("Cloud & Distributed Systems", "CS705", "Theory", 3, "CSE"),
            ("Cyber Security & Cryptography", "CS706", "Theory", 3, "IT"),
            ("Compiler Design", "CS707", "Theory", 3, "CSE"),
        ],
    }

    first_names = [
        "Dr. Aarav", "Prof. Ananya", "Dr. Vikram", "Prof. Priya", "Dr. Siddharth",
        "Prof. Meera", "Dr. Rohan", "Prof. Kavita", "Dr. Arjun", "Prof. Neha",
        "Dr. Karthik", "Prof. Sneha", "Dr. Aditya", "Prof. Divya", "Dr. Nikhil",
        "Prof. Pooja", "Dr. Pranav", "Prof. Ritu", "Dr. Varun", "Prof. Shreya",
        "Dr. Harish", "Prof. Swati", "Dr. Deepak", "Prof. Nisha", "Dr. Manish",
        "Prof. Sunita", "Dr. Vivek", "Prof. Anjali", "Dr. Rajesh", "Prof. Shalini",
    ]
    last_names = [
        "Sharma", "Verma", "Iyer", "Nair", "Kulkarni",
        "Deshmukh", "Banerjee", "Chatterjee", "Reddy", "Menon",
        "Joshi", "Kapoor", "Malhotra", "Srinivasan", "Bhattacharya",
        "Patel", "Rao", "Krishnan", "Subramanian", "Agarwal",
    ]
    designations = ["Distinguished Prof", "Professor", "Assoc. Prof", "Asst. Prof"]
    unavail_patterns = [
        ["Monday Period 1"],
        ["Friday Period 7"],
        ["Wednesday Period 4"],
        ["Tuesday Period 1", "Thursday Period 7"],
        ["Friday"],
        [],
        [],
        [],
    ]

    # Allocate courses across a realistic faculty pool: each faculty teaches 2-3 courses (max <= 15 hrs)
    faculty_assignments: List[Faculty] = []
    # Track per-faculty hours and identity so names & IDs stay consistent across cross-semester rows
    fac_hours: dict[int, int] = {}
    fac_dept: dict[int, str] = {}
    next_fac_idx = 0

    def _get_faculty_for_assignment(dept: str, hrs: int) -> Tuple[str, str, str, str, int, List[str]]:
        nonlocal next_fac_idx
        # Try reusing a cross-semester faculty in same or allied dept when their weekly load <= 12
        for candidate_idx in range(next_fac_idx):
            if fac_dept[candidate_idx] == dept and fac_hours[candidate_idx] + hrs <= 13:
                fac_hours[candidate_idx] += hrs
                return _fac_tuple(candidate_idx, dept)

        # Otherwise mint a new faculty profile
        idx = next_fac_idx
        next_fac_idx += 1
        fac_hours[idx] = hrs
        fac_dept[idx] = dept
        return _fac_tuple(idx, dept)

    def _fac_tuple(idx: int, dept: str) -> Tuple[str, str, str, str, int, List[str]]:
        fn = first_names[idx % len(first_names)]
        ln = last_names[(idx // len(first_names) + idx * 3) % len(last_names)]
        suffix = f" {idx // (len(first_names) * len(last_names)) + 1}" if idx >= len(first_names) * len(last_names) else ""
        full_name = f"{fn} {ln}{suffix}"
        fid = f"{id_prefix}{100 + idx}"
        desig = designations[idx % len(designations)]
        max_load = 18 if desig in ("Distinguished Prof", "Professor") else 16
        unavail = list(unavail_patterns[idx % len(unavail_patterns)])
        return fid, full_name, dept, desig, max_load, unavail

    for sem, courses in semesters_catalog.items():
        for subj, code, tol, hrs, dept in courses:
            for sec in sections:
                fid, full_name, fdept, desig, max_load, unavail = _get_faculty_for_assignment(dept, hrs)
                faculty_assignments.append(
                    Faculty(
                        faculty_id=fid,
                        name=full_name,
                        department=fdept,
                        designation=desig,
                        subject=subj,
                        course_code=code,
                        semester=sem,
                        section=sec,
                        theory_or_lab=tol,
                        required_hours=hrs,
                        max_weekly_workload=max_load,
                        unavailable_slots=unavail,
                    )
                )

    days_5 = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    blocks = ["Aryabhata Block", "Babbage Block", "Turing Block", "Ramanujan Block", "Shannon Block"]
    floors = ["1st", "2nd", "3rd", "4th"]
    classrooms: List[Classroom] = []
    for i in range(num_classrooms):
        blk = blocks[i // 7 % len(blocks)]
        flr = floors[i % len(floors)]
        room_num = f"CR-{101 + (i // 8) * 100 + (i % 8)}"
        classrooms.append(
            Classroom(
                room_number=room_num,
                room_name=f"{blk.split()[0]} Hall {i + 1}",
                building=blk,
                floor=flr,
                capacity=65 + (i % 3) * 10,
                available_days=days_5,
            )
        )

    lab_specs = [
        ("Programming in C Lab", "Computer Lab", "Linux / GCC Workstations"),
        ("Physics & Electronics Lab", "Electronics Lab", "Oscilloscopes, FPGA & Optics Kits"),
        ("Data Structures Lab", "Computer Lab", "High-Performance C++/Python Nodes"),
        ("DBMS Lab", "Database Lab", "PostgreSQL, Oracle, MongoDB Cluster"),
        ("Networks & Security Lab", "Networking Lab", "Cisco Routers, Switches & Wireshark"),
        ("Web Technologies Lab", "Web Lab", "Node.js, Docker, Cloud Sandboxes"),
        ("AI & Robotics Lab", "AI Lab", "NVIDIA RTX Workstations, ROS2"),
        ("ML & Data Science Lab", "Data Science Lab", "GPU Compute Nodes, JupyterHub"),
        ("Central Computing Lab", "General Computing", "Dual-Boot Lab Terminals"),
    ]
    laboratories: List[Laboratory] = []
    for i in range(num_labs):
        base_name, lab_type, equip = lab_specs[i % len(lab_specs)]
        copy_num = i // len(lab_specs) + 1
        laboratories.append(
            Laboratory(
                lab_id=f"LAB-{i + 1}",
                lab_name=f"{base_name} #{copy_num}",
                room_number=f"LAB-{101 + (i // 6) * 100 + (i % 6)}",
                capacity=35 + (i % 2) * 5,
                lab_type=lab_type,
                equipment=equip,
            )
        )

    return faculty_assignments, classrooms, laboratories


def get_mega_university_dataset() -> Tuple[List[Faculty], List[Classroom], List[Laboratory]]:
    """Return a Mega Multi-Department University dataset.

    Scale:
    - 4 Semesters (1st, 3rd, 5th, 7th) x 6 Sections (A-F) = 24 class sections
    - 168 course/lab assignments totaling 480 weekly scheduled periods
    - ~60+ faculty across CSE, IT, AI&DS, ECE, Math, Physics, Humanities
    - 20 Lecture Classrooms & 12 Specialized Laboratories
    """
    return _build_scaled_campus_dataset(
        sections=["A", "B", "C", "D", "E", "F"],
        num_classrooms=20,
        num_labs=12,
        id_prefix="MG",
    )


def get_campus_enterprise_dataset() -> Tuple[List[Faculty], List[Classroom], List[Laboratory]]:
    """Return a Full Campus Enterprise benchmark dataset.

    Scale:
    - 4 Semesters (1st, 3rd, 5th, 7th) x 10 Sections (A-J) = 40 class sections
    - 280 course/lab assignments totaling 800 weekly scheduled periods
    - ~95+ faculty across 7 academic departments
    - 32 Lecture Classrooms across 5 blocks & 18 Specialized Laboratories
    """
    return _build_scaled_campus_dataset(
        sections=["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"],
        num_classrooms=32,
        num_labs=18,
        id_prefix="EN",
    )


def get_complex_constraint_dataset() -> Tuple[List[Faculty], List[Classroom], List[Laboratory]]:
    """Return a Complex Constraint Mesh dataset testing tight interlocking edge cases.

    Complexity scenarios included:
    - 4-semester bridge faculty at 100% workload saturation (16/16 hrs)
    - Narrow-window visiting industry faculty (unavailable 24 of 35 slots)
    - Multi-format unavailable slot notations ('Monday Period 1', 'Wednesday_4', 'FridayP7', 'Friday')
    - Preferred time slots for specific instructors
    - 2-hour, 3-hour, and 4-hour labs (testing [2, 2] block splitting)
    - Restricted classroom & lab availability windows (MWF-only auditorium, afternoon-only
      seminar hall, maintenance-window labs) under high room contention
    """
    visiting_unavail = [
        f"{d} Period {p}"
        for d in ("Monday", "Tuesday", "Wednesday")
        for p in range(1, 8)
    ] + ["Thursday Period 1", "Thursday Period 2", "Thursday Period 3"]

    profiles = {
        "CF101": ("Prof. Bridge Master", "CSE", "Distinguished Prof", 16, ["Monday Period 1", "Wednesday_4", "FridayP7"], ["Tuesday Period 2", "Thursday Period 2"]),
        "CF102": ("Dr. Visiting AI Expert", "AI&DS", "Adjunct Professor", 12, visiting_unavail, ["Friday Period 2", "Friday Period 3"]),
        "CF103": ("Dr. Capstone Coordinator", "CSE", "Professor", 16, ["Friday"], ["Monday Period 2", "Wednesday Period 2"]),
        "CF104": ("Prof. Core Systems", "CSE", "Professor", 16, ["Monday Period 7", "Tuesday Period 1"], ["Wednesday Period 3"]),
        "CF105": ("Dr. Math Specialist", "Mathematics", "Professor", 16, ["Thursday Period 1"], ["Monday Period 2"]),
        "CF106": ("Prof. Digital Hardware", "ECE", "Assoc. Prof", 16, ["Wednesday Period 7"], []),
        "CF107": ("Dr. Database Architect", "CSE", "Professor", 16, ["Tuesday Period 5"], ["Thursday Period 3"]),
        "CF108": ("Prof. Network Security", "IT", "Assoc. Prof", 16, ["Monday Period 1", "Friday Period 7"], []),
        "CF109": ("Dr. Applied Physics", "Physics", "Professor", 14, ["Wednesday"], []),
        "CF110": ("Prof. Cloud Lead", "CSE", "Assoc. Prof", 14, ["Thursday Period 6", "Thursday Period 7"], []),
        "CF111": ("Dr. Theory & Comp", "CSE", "Professor", 16, [], ["Monday Period 3"]),
        "CF112": ("Prof. Web Systems", "IT", "Asst. Prof", 14, ["Tuesday Period 7"], []),
        "CF113": ("Dr. Ethics & Comm", "Humanities", "Assoc. Prof", 12, ["Monday", "Wednesday Period 1"], []),
        "CF114": ("Prof. Algorithms Lab Lead", "CSE", "Asst. Prof", 14, ["Thursday Period 1"], []),
    }

    rows = [
        # --- Bridge Master (1st A, 3rd B, 5th A, 7th B = 16/16 hrs!) ---
        ("CF101", "Discrete & Computational Math", "MA105", "1st", "A", "Theory", 4),
        ("CF101", "Formal Foundations", "CS308", "3rd", "B", "Theory", 4),
        ("CF101", "Compiler Engineering", "CS508", "5th", "A", "Theory", 4),
        ("CF101", "Distributed Consensus", "CS708", "7th", "B", "Theory", 4),

        # --- Visiting AI Expert (narrow window: 6 hrs in Thu P4..7 + Fri P1..7) ---
        ("CF102", "AI & Deep Learning", "CS701", "7th", "A", "Theory", 3),
        ("CF102", "AI & Deep Learning", "CS701", "7th", "B", "Theory", 3),

        # --- Capstone Coordinator (4-hour intensive labs [2,2] + 4h theory = 12 hrs, Fri off) ---
        ("CF103", "Capstone Project Lab", "CS799", "7th", "A", "Lab", 4),
        ("CF103", "Capstone Project Lab", "CS799", "7th", "B", "Lab", 4),
        ("CF103", "Software Architecture", "CS503", "5th", "B", "Theory", 4),

        # --- Core Systems (3-hour OS Labs + 4h Operating Systems = 14 hrs) ---
        ("CF104", "Operating Systems", "CS305", "3rd", "A", "Theory", 4),
        ("CF104", "Operating Systems", "CS305", "3rd", "B", "Theory", 4),
        ("CF104", "OS & Kernel Lab", "CS306", "3rd", "A", "Lab", 3),
        ("CF104", "OS & Kernel Lab", "CS306", "3rd", "B", "Lab", 3),

        # --- 1st Semester remaining courses (Sec A & B) ---
        ("CF105", "Engineering Mathematics I", "MA101", "1st", "A", "Theory", 4),
        ("CF105", "Engineering Mathematics I", "MA101", "1st", "B", "Theory", 4),
        ("CF106", "Digital Logic & Circuits", "EC101", "1st", "A", "Theory", 3),
        ("CF106", "Digital Logic & Circuits", "EC101", "1st", "B", "Theory", 3),
        ("CF109", "Applied Physics", "PH101", "1st", "A", "Theory", 3),
        ("CF109", "Applied Physics", "PH101", "1st", "B", "Theory", 3),
        ("CF114", "Programming in C Lab", "CS102", "1st", "A", "Lab", 2),
        ("CF114", "Programming in C Lab", "CS102", "1st", "B", "Lab", 2),
        ("CF113", "Technical Communication", "HS101", "1st", "A", "Theory", 2),
        ("CF113", "Technical Communication", "HS101", "1st", "B", "Theory", 2),

        # --- 3rd Semester remaining courses ---
        ("CF107", "Database Management Systems", "CS303", "3rd", "A", "Theory", 3),
        ("CF107", "Database Management Systems", "CS303", "3rd", "B", "Theory", 3),
        ("CF107", "DBMS Lab", "CS304", "3rd", "A", "Lab", 2),
        ("CF107", "DBMS Lab", "CS304", "3rd", "B", "Lab", 2),
        ("CF114", "Data Structures & Algorithms", "CS301", "3rd", "A", "Theory", 4),
        ("CF105", "Linear Algebra", "MA302", "3rd", "A", "Theory", 3),

        # --- 5th Semester remaining courses ---
        ("CF108", "Computer Networks", "CS501", "5th", "A", "Theory", 3),
        ("CF108", "Computer Networks", "CS501", "5th", "B", "Theory", 3),
        ("CF108", "Networks & Security Lab", "CS502", "5th", "A", "Lab", 2),
        ("CF108", "Networks & Security Lab", "CS502", "5th", "B", "Lab", 2),
        ("CF111", "Theory of Computation", "CS504", "5th", "A", "Theory", 3),
        ("CF111", "Theory of Computation", "CS504", "5th", "B", "Theory", 3),
        ("CF112", "Web & Cloud Technologies", "CS505", "5th", "A", "Theory", 3),
        ("CF112", "Web & Cloud Technologies", "CS505", "5th", "B", "Theory", 3),

        # --- 7th Semester remaining courses ---
        ("CF110", "Cloud Infrastructure", "CS705", "7th", "A", "Theory", 3),
        ("CF110", "Cloud Infrastructure", "CS705", "7th", "B", "Theory", 3),
        ("CF111", "Quantum Algorithms", "CS709", "7th", "A", "Theory", 3),
        ("CF112", "GPU Systems Lab", "CS704", "7th", "A", "Lab", 2),
        ("CF112", "GPU Systems Lab", "CS704", "7th", "B", "Lab", 2),
    ]

    faculty_data: List[Faculty] = []
    for fid, subj, code, sem, sec, tol, hrs in rows:
        name, dept, desig, max_load, unavail, pref = profiles[fid]
        faculty_data.append(
            Faculty(
                faculty_id=fid,
                name=name,
                department=dept,
                designation=desig,
                subject=subj,
                course_code=code,
                semester=sem,
                section=sec,
                theory_or_lab=tol,
                required_hours=hrs,
                max_weekly_workload=max_load,
                unavailable_slots=list(unavail),
                preferred_slots=list(pref),
            )
        )

    days_5 = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    classroom_data = [
        Classroom(
            room_number="CR-AUDI",
            room_name="Main Auditorium (MWF Mornings)",
            building="Central Block",
            floor="Ground",
            capacity=120,
            available_days=["Monday", "Wednesday", "Friday"],
            available_periods=[1, 2, 3, 4],
        ),
        Classroom(
            room_number="CR-SEM-1",
            room_name="Afternoon Seminar Hall",
            building="Research Wing",
            floor="2nd",
            capacity=60,
            available_days=days_5,
            available_periods=[4, 5, 6, 7],
        ),
        Classroom(
            room_number="CR-101",
            room_name="Lecture Hall 1",
            building="Aryabhata Block",
            floor="1st",
            capacity=70,
            available_days=days_5,
        ),
        Classroom(
            room_number="CR-102",
            room_name="Lecture Hall 2",
            building="Aryabhata Block",
            floor="1st",
            capacity=70,
            available_days=days_5,
        ),
        Classroom(
            room_number="CR-201",
            room_name="Lecture Hall 3 (Mon-Thu)",
            building="Babbage Block",
            floor="2nd",
            capacity=70,
            available_days=["Monday", "Tuesday", "Wednesday", "Thursday"],
        ),
    ]

    lab_data = [
        Laboratory(
            lab_id="LAB-GPU",
            lab_name="AI & GPU Lab",
            room_number="LAB-301",
            capacity=35,
            lab_type="AI Lab",
            equipment="NVIDIA GPU Cluster (MWF P1-P6)",
            available_days=["Monday", "Wednesday", "Friday"],
            available_periods=[1, 2, 3, 4, 5, 6],
        ),
        Laboratory(
            lab_id="LAB-HW",
            lab_name="Hardware & Networks Lab",
            room_number="LAB-202",
            capacity=35,
            lab_type="Networking Lab",
            equipment="Cisco Racks & Oscilloscopes (Tue/Thu/Fri P2-P7)",
            available_days=["Tuesday", "Thursday", "Friday"],
            available_periods=[2, 3, 4, 5, 6, 7],
        ),
        Laboratory(
            lab_id="LAB-DB",
            lab_name="Database & Cloud Lab",
            room_number="LAB-103",
            capacity=35,
            lab_type="Database Lab",
            equipment="PostgreSQL & Kubernetes Cluster",
            available_days=days_5,
        ),
        Laboratory(
            lab_id="LAB-SYS",
            lab_name="Systems & Coding Lab",
            room_number="LAB-101",
            capacity=35,
            lab_type="Computer Lab",
            equipment="Linux Kernel & C/C++ Nodes",
            available_days=days_5,
        ),
    ]

    return faculty_data, classroom_data, lab_data
