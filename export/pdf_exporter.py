"""PDF timetable exporter using reportlab.

Generates printable tabular semester schedule documents.
"""

from __future__ import annotations

import io
from typing import Optional
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

from data.models import Timetable
from utils.logging_config import get_logger

logger = get_logger("pdf_exporter")


def export_timetable_to_pdf(
    timetable: Timetable, semester: Optional[str] = None
) -> bytes:
    """Generate printable PDF document for timetable allocations.

    Args:
        timetable: Generated Timetable data.
        semester: Optional specific semester to export.

    Returns:
        bytes: PDF file binary content.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30,
    )
    elements = []
    styles = getSampleStyleSheet()

    title_text = f"University Academic Timetable — {timetable.academic_year}"
    if semester:
        title_text += f" ({semester} Semester)"
    elements.append(Paragraph(title_text, styles["Title"]))
    elements.append(Spacer(1, 15))

    target_semesters = [semester] if semester else sorted(list({e.semester for e in timetable.entries}))

    for sem in target_semesters:
        sem_entries = [e for e in timetable.entries if e.semester.lower() == sem.lower()]
        if not sem_entries:
            continue

        elements.append(Paragraph(f"<b>{sem} Semester Timetable</b>", styles["Heading2"]))
        elements.append(Spacer(1, 8))

        # Build table data
        headers = ["Day", "Period", "Time", "Section", "Course Code", "Subject", "Faculty", "Room", "Type"]
        data = [headers]

        for e in sorted(sem_entries, key=lambda x: (x.day, x.period, x.section)):
            time_str = f"{e.start_time}-{e.end_time}" if e.start_time else "-"
            data.append([
                e.day,
                str(e.period),
                time_str,
                e.section,
                e.course_code,
                e.subject,
                e.faculty,
                e.room,
                e.session_type,
            ])

        t = Table(data, repeatRows=1)
        t.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A365D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F7FAFC")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
            ])
        )
        elements.append(t)
        elements.append(Spacer(1, 20))

    doc.build(elements)
    logger.info("Generated PDF timetable export successfully.")
    return buffer.getvalue()
