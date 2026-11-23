"""Timetable Question Answering Engine.

Implements ChatGPT-style timetable interrogation (Section 22), question validation
(Section 24), and conversation management (Section 23). Uses the generated timetable
and validated academic dataset as the ground-truth source of truth.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from ai.openai_client import TimetableOpenAIClient
from config.settings import get_settings
from data.models import Classroom, Faculty, Laboratory, Timetable, TimetableEntry
from utils.logging_config import get_logger

logger = get_logger("timetable_qa")


class TimetableQAEngine:
    """Answers user queries regarding generated timetables and resource allocations."""

    def __init__(
        self,
        timetable: Optional[Timetable] = None,
        faculty_list: Optional[List[Faculty]] = None,
        classrooms: Optional[List[Classroom]] = None,
        laboratories: Optional[List[Laboratory]] = None,
        ai_client: Optional[TimetableOpenAIClient] = None,
    ) -> None:
        self.timetable = timetable
        self.faculty_list = faculty_list or []
        self.classrooms = classrooms or []
        self.laboratories = laboratories or []
        self.ai_client = ai_client or TimetableOpenAIClient()

    def update_context(self, timetable: Timetable) -> None:
        """Update current active timetable reference."""
        self.timetable = timetable

    def ask(self, question: str, chat_history: Optional[List[Dict[str, str]]] = None) -> str:
        """Process a user question with input validation and contextual querying.

        Args:
            question: User-submitted query text.
            chat_history: Prior chat messages list of {'role': ..., 'content': ...}.

        Returns:
            str: Assistant response text.
        """
        # Section 24: Question validation
        if not question or not question.strip():
            return "Please enter a valid question about the timetable."

        cleaned_q = question.strip()
        if len(cleaned_q) < 3:
            return "Please provide more details in your question (e.g., 'Who teaches DBMS in 3rd semester?')."

        if not self.timetable or not self.timetable.entries:
            return (
                "No timetable has been generated yet. Please upload the required Excel files "
                "and click 'Generate Timetable' before asking scheduling questions."
            )

        # 1. First, attempt fast deterministic rule-based answer matching
        fast_answer = self._query_deterministically(cleaned_q)
        if fast_answer:
            return fast_answer

        # 2. If OpenAI key configured, ask LLM using compact timetable context
        if get_settings().is_api_key_valid:
            try:
                return self._ask_llm(cleaned_q, chat_history or [])
            except Exception as exc:
                logger.warning(f"LLM QA failed: {exc}. Providing tabular summary fallback.")

        # 3. Fallback to comprehensive contextual summary
        return self._generate_general_search_response(cleaned_q)

    def _query_deterministically(self, query: str) -> Optional[str]:
        """Perform deterministic lookups for standard university timetable inquiries."""
        q_lower = query.lower()
        entries = self.timetable.entries if self.timetable else []

        # Example 1: "Who is teaching [subject]?"
        match_who = re.search(r"who\s+(?:is\s+)?teaching\s+([a-zA-Z0-9\s\-]+?)(?:\s+for|\s+in|\?|$)", q_lower)
        if match_who:
            subj_term = match_who.group(1).strip()
            matching = [
                e for e in entries
                if subj_term in e.subject.lower() or subj_term in e.course_code.lower()
            ]
            if matching:
                faculties = sorted(list({f"**{e.faculty}** ({e.subject} - {e.semester} Sem Section {e.section})" for e in matching}))
                return f"Teaching assignment for '{subj_term.upper()}':\n\n• " + "\n• ".join(faculties)

        # Example 2: "How many hours is [faculty] teaching?"
        match_hours = re.search(r"(?:how\s+many\s+hours|workload)\s+(?:is\s+)?([a-zA-Z0-9\.\s\-]+?)(?:\s+teaching|\?|$)", q_lower)
        if match_hours:
            fac_name = match_hours.group(1).strip()
            matching = [e for e in entries if fac_name in e.faculty.lower()]
            if matching:
                display_fac = matching[0].faculty
                theory_hrs = sum(1 for e in matching if e.session_type.lower() != "lab")
                lab_hrs = sum(1 for e in matching if e.session_type.lower() == "lab")
                total_hrs = len(matching)
                subjects = sorted(list({e.subject for e in matching}))
                return (
                    f"**Workload for {display_fac}:**\n\n"
                    f"- Total teaching hours: **{total_hrs}** hours/week\n"
                    f"- Theory hours: **{theory_hrs}**\n"
                    f"- Laboratory hours: **{lab_hrs}**\n"
                    f"- Assigned subjects: {', '.join(subjects)}"
                )

        # Example 3: "Show classes in [room/lab]"
        match_room = re.search(r"(?:classes|sessions|schedule|timetable)\s+(?:in|for|at)\s+([a-zA-Z0-9\-\s]+?)(?:\?|$)", q_lower)
        if match_room:
            rm_term = match_room.group(1).strip()
            matching = [e for e in entries if rm_term in e.room.lower()]
            if matching:
                lines = [f"**Schedule for room/lab '{matching[0].room}':**\n"]
                for e in sorted(matching, key=lambda x: (x.day, x.period)):
                    lines.append(f"• **{e.day} Period {e.period}** ({e.start_time}-{e.end_time}): {e.subject} ({e.semester} Sem Sec {e.section}) — {e.faculty}")
                return "\n".join(lines)

        # Example 4: "Which faculty is free on [day] period [p]?"
        match_free = re.search(r"(?:who|which\s+faculty)\s+(?:is\s+)?free\s+on\s+([a-zA-Z]+)\s+period\s+(\d+)", q_lower)
        if match_free:
            day_target = match_free.group(1).capitalize()
            period_target = int(match_free.group(2))
            busy_faculty = {
                e.faculty.lower()
                for e in entries
                if e.day.lower() == day_target.lower() and e.period == period_target
            }
            all_fac = {f.name for f in self.faculty_list}
            free_faculty = sorted(list({f for f in all_fac if f.lower() not in busy_faculty}))
            if free_faculty:
                return (
                    f"**Faculty free on {day_target} Period {period_target}:**\n\n• "
                    + "\n• ".join(free_faculty)
                )
            return f"All registered faculty members have classes scheduled on {day_target} Period {period_target}."

        # Example 5: "Is Faculty [name] free on [day]?"
        match_fac_day = re.search(r"is\s+(?:faculty\s+)?([a-zA-Z\.\s]+?)\s+free\s+on\s+([a-zA-Z]+)", q_lower)
        if match_fac_day:
            fac_name = match_fac_day.group(1).strip()
            day_target = match_fac_day.group(2).strip().capitalize()
            classes_on_day = [
                e for e in entries
                if fac_name in e.faculty.lower() and e.day.lower() == day_target.lower()
            ]
            if not classes_on_day:
                return f"Yes, **{fac_name.title()}** has no classes scheduled on {day_target} and is completely free."
            else:
                periods = ", ".join(f"Period {e.period} ({e.subject})" for e in sorted(classes_on_day, key=lambda x: x.period))
                return f"No, **{classes_on_day[0].faculty}** is teaching on {day_target}: {periods}."

        # Example 6: "Show timetable for [semester] semester"
        match_sem = re.search(r"(?:show|display|get)\s+(?:the\s+)?timetable\s+for\s+(?:the\s+)?([1357](?:st|rd|th)?|[a-zA-Z]+)\s+semester", q_lower)
        if match_sem:
            raw_sem = match_sem.group(1).strip()
            from data.data_normalizer import normalize_semester
            sem_norm = normalize_semester(raw_sem)
            sem_entries = [e for e in entries if e.semester.lower() == sem_norm.lower()]
            if sem_entries:
                lines = [f"**Timetable for {sem_norm} Semester:**\n"]
                for e in sorted(sem_entries, key=lambda x: (x.day, x.period)):
                    lines.append(f"• **{e.day} Period {e.period}**: {e.subject} ({e.session_type}) | Faculty: {e.faculty} | Room: {e.room}")
                return "\n".join(lines)
            return f"No timetable entries found for {raw_sem} semester."

        # Example 7: "Which laboratory is used on [day] Period [period]?"
        match_lab_used = re.search(r"which\s+laboratory\s+(?:is\s+)?(?:used|scheduled|occupied)\s+on\s+([a-zA-Z]+)\s+period\s+(\d+)", q_lower)
        if match_lab_used:
            day_target = match_lab_used.group(1).capitalize()
            p_target = int(match_lab_used.group(2))
            lab_entries = [
                e for e in entries
                if e.day.lower() == day_target.lower() and e.period == p_target and e.session_type.lower() == "lab"
            ]
            if lab_entries:
                details = [f"**{e.room}** (Subject: *{e.subject}*, Class: {e.semester} Sem {e.section}, Faculty: {e.faculty})" for e in lab_entries]
                return f"Laboratory in use on {day_target} Period {p_target}:\n\n• " + "\n• ".join(details)
            return f"No laboratory is scheduled on {day_target} Period {p_target}."

        # Example 8: "Which subjects are scheduled on [day]?"
        match_subj_day = re.search(r"which\s+subjects\s+(?:are\s+)?scheduled\s+on\s+([a-zA-Z]+)", q_lower)
        if match_subj_day:
            day_target = match_subj_day.group(1).capitalize()
            day_entries = [e for e in entries if e.day.lower() == day_target.lower()]
            if day_entries:
                unique_subjs = sorted(list({f"*{e.subject}* ({e.semester} Sem Sec {e.section} - {e.faculty})" for e in day_entries}))
                return f"Subjects scheduled on {day_target}:\n\n• " + "\n• ".join(unique_subjs)
            return f"No subjects scheduled on {day_target}."

        return None

    def _ask_llm(self, question: str, chat_history: List[Dict[str, str]]) -> str:
        """Query OpenAI model using compact tabular ground-truth context."""
        entries = self.timetable.entries if self.timetable else []
        compact_entries = [
            f"{e.day}|P{e.period}|{e.semester} Sem|Sec {e.section}|{e.subject}|{e.faculty}|{e.room}|{e.session_type}"
            for e in entries
        ]
        context_str = "\n".join(compact_entries[:400])

        system_prompt = (
            "You are a helpful university timetable assistant. Answer the user's question "
            "strictly based on the following verified timetable schedule. Never invent information.\n\n"
            f"TIMETABLE DATA (Day|Period|Semester|Section|Subject|Faculty|Room|Type):\n{context_str}"
        )

        return self.ai_client.generate_completion(
            system_prompt=system_prompt,
            user_prompt=question,
        )

    def _generate_general_search_response(self, query: str) -> str:
        """Search timetable entries across all fields and format matching records."""
        entries = self.timetable.entries if self.timetable else []
        words = [w.lower() for w in re.split(r"\s+", query) if len(w) > 2]
        matches: List[TimetableEntry] = []

        for e in entries:
            text = f"{e.day} {e.period} {e.semester} {e.section} {e.subject} {e.faculty} {e.room} {e.session_type}".lower()
            if any(w in text for w in words):
                matches.append(e)

        if not matches:
            return f"No timetable entries found matching your query: '{query}'."

        results = [f"Found {len(matches)} matching timetable slots:\n"]
        for e in matches[:15]:
            results.append(
                f"• **{e.day} Period {e.period}** ({e.semester} Sem Sec {e.section}): "
                f"*{e.subject}* by **{e.faculty}** in **{e.room}** ({e.session_type})"
            )
        if len(matches) > 15:
            results.append(f"\n*(and {len(matches) - 15} more matches)*")

        return "\n".join(results)
