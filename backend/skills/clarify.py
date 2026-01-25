"""Clarify Skill - Generate intelligent follow-up questions."""

from typing import Any

from backend.skills.base import BaseSkill, SkillResult, SkillStatus


class ClarifySkill(BaseSkill):
    """
    Generate follow-up questions when note is incomplete.
    Uses Knowledge Base to suggest options (known people, projects).
    Only triggers when Intake indicates clarification is needed.
    """

    name = "clarify"
    description = "Generate clarifying questions"
    required = False  # Optional skill - only runs when needed

    @property
    def system_prompt(self) -> str:
        return """Du bist ein Assistent der hilft, Notizen zu vervollständigen.

Generiere kurze, präzise Rückfragen für fehlende Informationen.

Antworte NUR mit JSON:
{
    "questions": [
        {
            "field": "attendees",
            "question": "Wer war beim Meeting dabei?",
            "suggestions": ["Thomas Müller", "Sarah Schmidt"],
            "required": true,
            "input_type": "multi_select"
        },
        {
            "field": "project",
            "question": "Zu welchem Projekt gehört das?",
            "suggestions": ["Projekt Alpha", "Projekt Beta"],
            "required": false,
            "input_type": "single_select"
        }
    ]
}

Regeln:
- Max 3 Fragen, nur das Wichtigste
- input_type: "text", "single_select", "multi_select", "date"
- suggestions aus Knowledge Base wenn verfügbar
- Fragen in der Sprache der Notiz
- required: true nur für wirklich essentielle Infos"""

    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """Generate clarifying questions."""
        raw_content = context.get("raw_content", "")
        intake_data = context.get("intake_data", {})
        knowledge_base = context.get("knowledge_base", {})

        # Check if clarification is needed
        if not intake_data.get("needs_clarification", False):
            return SkillResult(
                status=SkillStatus.SKIPPED,
                data={"questions": [], "reason": "No clarification needed"},
            )

        hints = intake_data.get("clarification_hints", [])
        note_type = intake_data.get("note_type", "general")
        language = intake_data.get("language", "de")

        # Format KB for suggestions
        people_list = list(knowledge_base.get("people", {}).keys())[:10]
        projects_list = list(knowledge_base.get("projects", {}).keys())[:10]

        hints_str = ", ".join(hints) if hints else "general"

        user_prompt = f"""Generiere Rückfragen für diese {note_type}-Notiz ({language}).

Fehlende Infos: {hints_str}

Bekannte Personen: {", ".join(people_list) if people_list else "keine"}
Bekannte Projekte: {", ".join(projects_list) if projects_list else "keine"}

Notiz-Auszug:
---
{raw_content[:1000]}
---

Erstelle passende Rückfragen mit Vorschlägen."""

        result = await self._call_ai(user_prompt)

        if result and "questions" in result:
            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={"questions": result.get("questions", [])},
                tokens_used=self._estimate_tokens(self.system_prompt + user_prompt),
            )

        return self.fallback(context)

    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """Generate basic questions based on hints."""
        intake_data = context.get("intake_data", {})
        knowledge_base = context.get("knowledge_base", {})

        hints = intake_data.get("clarification_hints", [])
        note_type = intake_data.get("note_type", "general")
        language = intake_data.get("language", "de")

        is_german = language == "de"
        people = list(knowledge_base.get("people", {}).keys())
        projects = list(knowledge_base.get("projects", {}).keys())

        questions = []

        # Map hints to questions
        hint_questions = {
            "attendees_missing": {
                "field": "attendees",
                "question": "Wer war beim Meeting dabei?" if is_german else "Who attended the meeting?",
                "suggestions": people[:5] if people else None,
                "required": True,
                "input_type": "multi_select" if people else "text",
            },
            "project_unclear": {
                "field": "project",
                "question": "Zu welchem Projekt gehört das?" if is_german else "Which project is this for?",
                "suggestions": projects[:5] if projects else None,
                "required": False,
                "input_type": "single_select" if projects else "text",
            },
            "date_missing": {
                "field": "date",
                "question": "Wann war das?" if is_german else "When was this?",
                "suggestions": None,
                "required": False,
                "input_type": "date",
            },
            "context_missing": {
                "field": "context",
                "question": "Kannst du mehr Kontext geben?" if is_german else "Can you provide more context?",
                "suggestions": None,
                "required": False,
                "input_type": "text",
            },
        }

        for hint in hints:
            if hint in hint_questions:
                q = hint_questions[hint].copy()
                # Remove suggestions if empty
                if not q.get("suggestions"):
                    q.pop("suggestions", None)
                questions.append(q)

        # Add default question for meetings without specific hints
        if note_type == "meeting" and not questions:
            questions.append({
                "field": "summary",
                "question": "Was waren die wichtigsten Ergebnisse?" if is_german else "What were the key outcomes?",
                "required": False,
                "input_type": "text",
            })

        return SkillResult(
            status=SkillStatus.SUCCESS if questions else SkillStatus.SKIPPED,
            data={"questions": questions[:3]},  # Max 3
        )
