"""Intake Skill - Quick analysis of raw note input."""

import re
from typing import Any

from backend.skills.base import BaseSkill, SkillResult, SkillStatus


class IntakeSkill(BaseSkill):
    """
    First skill in the chain - analyzes raw input to determine:
    - Note type (meeting, daily, idea, project, general)
    - Language (de, en)
    - Whether clarification is needed
    - Confidence level
    """

    name = "intake"
    description = "Analyze raw note to determine type and requirements"
    required = True

    @property
    def system_prompt(self) -> str:
        return """Du bist ein Notiz-Analyst. Deine Aufgabe ist es, eine Rohnotiz schnell zu analysieren.

Antworte NUR mit JSON im folgenden Format:
{
    "note_type": "meeting|daily|idea|project|general",
    "language": "de|en",
    "needs_clarification": true|false,
    "clarification_hints": ["attendees_missing", "project_unclear", "date_missing", "context_missing"],
    "confidence": 0.0-1.0,
    "summary": "Kurze Zusammenfassung in 5-10 Wörtern"
}

Regeln:
- note_type: Basierend auf Inhalt und Keywords
- needs_clarification: true wenn wichtige Infos fehlen (Teilnehmer bei Meeting, Projektzuordnung unklar)
- confidence: Wie sicher bist du bei der Typ-Erkennung?
- Keine Erklärungen, NUR JSON"""

    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """Analyze the raw note input."""
        raw_content = context.get("raw_content", "")
        user_hint_type = context.get("note_type_hint")  # Optional user-provided hint

        # Truncate for analysis (save tokens)
        preview = raw_content[:1500] if len(raw_content) > 1500 else raw_content

        user_prompt = f"""Analysiere diese Notiz:

---
{preview}
---

{"Hinweis vom User: Typ ist " + user_hint_type if user_hint_type else ""}"""

        result = await self._call_ai(user_prompt)

        if result:
            # Override with user hint if provided
            if user_hint_type:
                result["note_type"] = user_hint_type
                result["confidence"] = max(result.get("confidence", 0.5), 0.9)

            # Override with UI language if provided
            ui_language = context.get("language")
            if ui_language:
                result["language"] = ui_language

            return SkillResult(
                status=SkillStatus.SUCCESS,
                data=result,
                tokens_used=self._estimate_tokens(self.system_prompt + user_prompt),
            )

        # AI failed, use fallback
        return self.fallback(context)

    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """Rule-based fallback for note type detection."""
        raw_content = context.get("raw_content", "").lower()
        user_hint_type = context.get("note_type_hint")
        ui_language = context.get("language")  # UI-provided language takes precedence

        # Detect language (only if not provided by UI)
        if ui_language:
            language = ui_language
        else:
            german_indicators = ["und", "oder", "mit", "für", "bei", "ist", "sind", "wurde", "haben"]
            german_count = sum(1 for word in german_indicators if f" {word} " in f" {raw_content} ")
            language = "de" if german_count >= 2 else "en"

        # Detect note type
        note_type = user_hint_type or "general"

        if not user_hint_type:
            meeting_keywords = ["meeting", "besprechung", "call", "teilnehmer", "attendees", "agenda", "minutes"]
            daily_keywords = ["heute", "today", "morgen", "tomorrow", "tasks", "done", "todo", "tagebuch"]
            idea_keywords = ["idee", "idea", "könnte", "could", "maybe", "vielleicht", "brainstorm", "concept"]
            project_keywords = ["projekt", "project", "milestone", "deadline", "sprint", "release", "roadmap"]

            if any(kw in raw_content for kw in meeting_keywords):
                note_type = "meeting"
            elif any(kw in raw_content for kw in daily_keywords):
                note_type = "daily"
            elif any(kw in raw_content for kw in idea_keywords):
                note_type = "idea"
            elif any(kw in raw_content for kw in project_keywords):
                note_type = "project"

        # Detect if clarification needed
        needs_clarification = False
        hints = []

        if note_type == "meeting":
            # Check for attendees
            attendee_patterns = ["teilnehmer", "attendees", "mit ", "with ", "@"]
            if not any(p in raw_content for p in attendee_patterns):
                needs_clarification = True
                hints.append("attendees_missing")

        # Check for project reference
        if "projekt" in raw_content or "project" in raw_content:
            # Has project mention but might be unclear which one
            project_matches = re.findall(r"projekt\s+(\w+)", raw_content, re.IGNORECASE)
            if not project_matches:
                hints.append("project_unclear")

        # Generate summary (first line or first 50 chars)
        first_line = raw_content.split("\n")[0][:50]
        summary = re.sub(r"[#\-*]", "", first_line).strip()

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "note_type": note_type,
                "language": language,
                "needs_clarification": needs_clarification,
                "clarification_hints": hints,
                "confidence": 0.6 if not user_hint_type else 0.9,
                "summary": summary or "Notiz",
            },
        )
