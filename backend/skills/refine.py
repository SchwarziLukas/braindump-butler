"""Refine Skill - Interactive note refinement and information extraction."""

from typing import Any

from backend.skills.base import BaseSkill, SkillResult, SkillStatus


class RefineSkill(BaseSkill):
    """
    Interactive skill for refining notes after initial processing.
    Can:
    - Ask probing questions to extract more value from notes
    - Summarize, expand, or reformat content
    - Extract action items, decisions, key insights
    - Suggest improvements based on note type
    """

    name = "refine"
    description = "Interactive note refinement"
    required = False

    @property
    def system_prompt(self) -> str:
        return """Du bist ein interaktiver Notiz-Coach. Dein Ziel ist es, dem User zu helfen,
mehr Wert aus seinen Notizen zu ziehen.

Je nach Modus antwortest du mit JSON:

## Modus: "probe" - Tiefergehende Fragen stellen
{
    "probing_questions": [
        {
            "question": "Du hast erwähnt, dass X besprochen wurde. Gab es Einwände oder offene Punkte?",
            "purpose": "Capture dissent and open issues",
            "priority": "high"
        }
    ],
    "insights": ["Beobachtung über die Notiz..."]
}

## Modus: "extract" - Informationen extrahieren
{
    "action_items": [
        {"task": "API Review durchführen", "owner": "Thomas", "due": "2026-01-25"}
    ],
    "decisions": ["Entscheidung 1...", "Entscheidung 2..."],
    "key_insights": ["Wichtige Erkenntnis..."],
    "follow_ups": ["Mit Team X abstimmen..."]
}

## Modus: "improve" - Verbesserungsvorschläge
{
    "suggestions": [
        {"type": "structure", "suggestion": "Füge eine Zusammenfassung am Anfang hinzu"},
        {"type": "content", "suggestion": "Der Abschnitt X könnte präziser sein"}
    ],
    "improved_content": "# Verbesserte Version..."
}

Regeln:
- Sei konkret und beziehe dich auf den Inhalt
- Probing Questions sollen verstecktes Wissen aktivieren
- Extrahierte Items müssen aus dem Text ableitbar sein
- Verbesserungen sollen den Wert erhöhen, nicht nur formatieren"""

    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """Execute refinement based on mode."""
        mode = context.get("mode", "probe")  # probe, extract, improve
        structured_content = context.get("structured_content", "")
        intake_data = context.get("intake_data", {})
        user_instruction = context.get("instruction", "")
        conversation_history = context.get("conversation_history", [])

        note_type = intake_data.get("note_type", "general")
        language = intake_data.get("language", "de")

        # Build conversation context
        history_str = ""
        if conversation_history:
            history_str = "Bisheriger Dialog:\n"
            for msg in conversation_history[-5:]:  # Last 5 messages
                role = "User" if msg.get("role") == "user" else "Assistant"
                history_str += f"{role}: {msg.get('content', '')}\n"

        is_german = language == "de"

        # Build mode instruction in correct language
        if is_german:
            mode_instruction = {
                "probe": "Bitte stelle tiefergehende Fragen um mehr aus der Notiz herauszuholen.",
                "extract": "Bitte extrahiere Action Items, Entscheidungen und Key Insights.",
                "improve": "Bitte mache Verbesserungsvorschläge."
            }.get(mode, "")
        else:
            mode_instruction = {
                "probe": "Please ask probing questions to extract more value from this note.",
                "extract": "Please extract action items, decisions, and key insights.",
                "improve": "Please provide improvement suggestions."
            }.get(mode, "")

        user_prompt = f"""Modus: {mode}
Notiztyp: {note_type}
Sprache: {language}

{history_str}

Aktuelle Notiz:
---
{structured_content[:2500]}
---

{"User-Instruktion: " + user_instruction if user_instruction else ""}

{mode_instruction}"""

        result = await self._call_ai(user_prompt)

        if result:
            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={
                    "mode": mode,
                    "result": result,
                },
                tokens_used=self._estimate_tokens(self.system_prompt + user_prompt),
            )

        return self.fallback(context)

    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """Basic refinement without AI."""
        mode = context.get("mode", "probe")
        structured_content = context.get("structured_content", "")
        intake_data = context.get("intake_data", {})

        note_type = intake_data.get("note_type", "general")
        language = intake_data.get("language", "de")
        is_german = language == "de"

        result = {}

        if mode == "probe":
            result = self._generate_probing_questions(structured_content, note_type, is_german)
        elif mode == "extract":
            result = self._extract_items(structured_content, is_german)
        elif mode == "improve":
            result = self._suggest_improvements(structured_content, note_type, is_german)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "mode": mode,
                "result": result,
            },
        )

    def _generate_probing_questions(self, content: str, note_type: str, is_german: bool) -> dict:
        """Generate probing questions based on note type."""
        questions = []

        type_questions = {
            "meeting": [
                {
                    "question": "Gab es Meinungsverschiedenheiten oder kontroverse Diskussionen?" if is_german else "Were there any disagreements or controversial discussions?",
                    "purpose": "Capture different perspectives",
                    "priority": "high",
                },
                {
                    "question": "Was wurde NICHT besprochen, obwohl es wichtig gewesen wäre?" if is_german else "What was NOT discussed that should have been?",
                    "purpose": "Identify gaps",
                    "priority": "medium",
                },
                {
                    "question": "Wer hat sich auffällig wenig oder viel beteiligt?" if is_german else "Who participated notably little or a lot?",
                    "purpose": "Team dynamics insight",
                    "priority": "low",
                },
            ],
            "idea": [
                {
                    "question": "Was könnte schiefgehen bei dieser Idee?" if is_german else "What could go wrong with this idea?",
                    "purpose": "Risk identification",
                    "priority": "high",
                },
                {
                    "question": "Wer müsste überzeugt werden, damit das umgesetzt wird?" if is_german else "Who would need to be convinced for this to be implemented?",
                    "purpose": "Stakeholder mapping",
                    "priority": "medium",
                },
            ],
            "project": [
                {
                    "question": "Was ist der kritischste Blocker gerade?" if is_german else "What is the most critical blocker right now?",
                    "purpose": "Risk focus",
                    "priority": "high",
                },
                {
                    "question": "Gibt es versteckte Abhängigkeiten?" if is_german else "Are there hidden dependencies?",
                    "purpose": "Dependency mapping",
                    "priority": "medium",
                },
            ],
            "daily": [
                {
                    "question": "Was hat dich heute am meisten überrascht?" if is_german else "What surprised you most today?",
                    "purpose": "Reflection trigger",
                    "priority": "medium",
                },
                {
                    "question": "Was hättest du heute anders gemacht?" if is_german else "What would you have done differently today?",
                    "purpose": "Learning capture",
                    "priority": "low",
                },
            ],
        }

        questions = type_questions.get(note_type, [
            {
                "question": "Was ist der wichtigste Punkt, der hier festgehalten werden sollte?" if is_german else "What is the most important point to capture here?",
                "purpose": "Core value identification",
                "priority": "high",
            }
        ])

        return {
            "probing_questions": questions[:3],
            "insights": [
                f"Diese {note_type}-Notiz könnte von mehr Details profitieren." if is_german else f"This {note_type} note could benefit from more details."
            ],
        }

    def _extract_items(self, content: str, is_german: bool) -> dict:
        """Extract action items and decisions using patterns."""
        import re

        action_items = []
        decisions = []

        # Patterns for action items
        action_patterns = [
            r"- \[ \] (.+)",  # Markdown todo
            r"TODO:?\s*(.+)",
            r"Action:?\s*(.+)",
            r"@(\w+):\s*(.+)",  # @person: task
        ]

        for pattern in action_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                task = match if isinstance(match, str) else " ".join(match)
                action_items.append({"task": task.strip(), "owner": None, "due": None})

        # Patterns for decisions
        decision_keywords = ["entschieden", "beschlossen", "decided", "agreed", "festgelegt"]
        lines = content.split("\n")
        for line in lines:
            if any(kw in line.lower() for kw in decision_keywords):
                decisions.append(line.strip())

        return {
            "action_items": action_items[:10],
            "decisions": decisions[:5],
            "key_insights": [],
            "follow_ups": [],
        }

    def _suggest_improvements(self, content: str, note_type: str, is_german: bool) -> dict:
        """Suggest improvements based on note analysis."""
        suggestions = []

        # Check for missing sections based on type
        content_lower = content.lower()

        if note_type == "meeting":
            if "action" not in content_lower and "todo" not in content_lower:
                suggestions.append({
                    "type": "structure",
                    "suggestion": "Füge einen 'Action Items' Abschnitt hinzu" if is_german else "Add an 'Action Items' section",
                })
            if "teilnehmer" not in content_lower and "attendees" not in content_lower:
                suggestions.append({
                    "type": "content",
                    "suggestion": "Dokumentiere die Teilnehmer" if is_german else "Document the attendees",
                })

        if note_type == "project":
            if "status" not in content_lower:
                suggestions.append({
                    "type": "structure",
                    "suggestion": "Füge einen Status-Abschnitt hinzu" if is_german else "Add a Status section",
                })

        # General suggestions
        if len(content) < 200:
            suggestions.append({
                "type": "content",
                "suggestion": "Die Notiz ist sehr kurz. Mehr Details könnten hilfreich sein." if is_german else "The note is very short. More details could be helpful.",
            })

        return {
            "suggestions": suggestions[:5],
            "improved_content": None,  # Would need AI for actual improvement
        }


class RefineSession:
    """Manages an interactive refine session with conversation history."""

    def __init__(self, note_content: str, intake_data: dict):
        self.note_content = note_content
        self.intake_data = intake_data
        self.conversation_history: list[dict] = []
        self.extracted_data: dict = {}
        self.skill = RefineSkill()

    async def start_session(self) -> SkillResult:
        """Start a new refine session with initial probing."""
        return await self.skill.run({
            "mode": "probe",
            "structured_content": self.note_content,
            "intake_data": self.intake_data,
            "conversation_history": [],
        })

    async def respond(self, user_response: str, mode: str = "probe") -> SkillResult:
        """Process user response and continue conversation."""
        # Add user response to history
        self.conversation_history.append({
            "role": "user",
            "content": user_response,
        })

        result = await self.skill.run({
            "mode": mode,
            "structured_content": self.note_content,
            "intake_data": self.intake_data,
            "conversation_history": self.conversation_history,
            "instruction": user_response,
        })

        # Add assistant response to history
        if result.success:
            self.conversation_history.append({
                "role": "assistant",
                "content": str(result.data),
            })

        return result

    async def extract_all(self) -> SkillResult:
        """Extract all structured data from the note."""
        return await self.skill.run({
            "mode": "extract",
            "structured_content": self.note_content,
            "intake_data": self.intake_data,
            "conversation_history": self.conversation_history,
        })
