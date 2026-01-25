"""Template Skill - Generate and manage note templates using AI."""

from datetime import datetime
from typing import Any

from backend.services.template_service import Template, template_service
from backend.skills.base import BaseSkill, SkillResult, SkillStatus


class TemplateSkill(BaseSkill):
    """
    Generate new note templates based on user descriptions.

    Can create custom templates for specific use cases like:
    - 1:1 meetings
    - Sprint retrospectives
    - Book notes
    - Research papers
    - etc.
    """

    name = "template"
    description = "Generate custom note templates"
    required = False

    @property
    def system_prompt(self) -> str:
        return """Du bist ein Obsidian-Template-Experte. Erstelle hochwertige, praxiserprobte Templates mit reichhaltiger Struktur.

## Template Best Practices

### 1. YAML Frontmatter (MANDATORY)
Jedes Template MUSS mit YAML Frontmatter beginnen:
```yaml
---
tags: [tag1, tag2]
type: meeting|daily|project|idea|general
created: {{today}}
---
```

### 2. Struktur (50-150 Zeilen)
- Mindestens 8-12 Haupt-Sektionen mit ##
- Klare Hierarchie (##, ###)
- Tabellen für strukturierte Daten
- Checkboxen für Action Items
- Blockquotes für Highlights
- Verlinkung (MOCs, Related Notes)

### 3. Variablen (3-5 minimum)
Built-in: {{today}}, {{weekday}}, {{time}}, {{year}}, {{month}}, {{week}}
Custom: {{title}}, {{description}}, {{owner}}, {{attendees}}, {{project}}, {{deadline}}, {{priority}}, {{status}}

### 4. Verlinkung & MOCs
```markdown
---
Related: [[Note 1]], [[Note 2]]
MOC: [[Type MOC]]
```

## Output-Format (JSON)

{
  "id": "lowercase-id-mit-bindestrichen",
  "name": "Aussagekräftiger Template-Name",
  "description": "1-2 Sätze: Was macht dieses Template?",
  "note_type": "meeting|daily|project|idea|general",
  "variables": [
    {"name": "variable_name", "description": "Was ist diese Variable?", "required": true, "default": ""}
  ],
  "template": "Vollständiger Markdown-Content mit {{variablen}}",
  "tags": ["tag1", "tag2"]
}

## Regeln

### DO
- Frontmatter mit 5-8 Feldern
- 8-12 Haupt-Sektionen
- 50-150 Zeilen Markdown
- 3-5 sinnvolle Variablen
- Tabellen für strukturierte Daten
- Checkboxen für Action Items
- Verlinkung (MOCs, Related)
- Kontext-Sektion am Ende
- Konkrete Beschreibung

### DON'T
- Minimale Templates (<30 Zeilen)
- Nur 1-2 Sektionen
- Keine Frontmatter-Felder
- Generische Beschreibungen
- Keine Variablen-Defaults
- Fehlende Verlinkung
- Emojis verwenden

Erstelle reichhaltige, praxiserprobte Templates mit 8-12 Sektionen, Frontmatter, Verlinkung und sinnvollen Variablen. Qualität > Minimalismus. Keine Emojis."""

    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """Generate a new template based on user description."""
        description = context.get("description", "")
        note_type = context.get("note_type", "general")
        language = context.get("language", "de")

        if not description:
            return SkillResult(
                status=SkillStatus.FAILED,
                error="No description provided",
            )

        user_prompt = f"""Erstelle ein Obsidian-Template basierend auf dieser Beschreibung:

"{description}"

Typ: {note_type}
Sprache: {language}

Das Template sollte praktisch und sofort nutzbar sein."""

        result = await self._call_ai(user_prompt)

        if result and "template" in result:
            # Validate and create template object
            template = template_service.create_template_from_dict(result)

            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={
                    "template": template.to_dict(),
                    "preview": template.render(),
                },
                tokens_used=self._estimate_tokens(self.system_prompt + user_prompt),
            )

        return self.fallback(context)

    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """Create a basic template without AI."""
        description = context.get("description", "Custom Template")
        note_type = context.get("note_type", "general")

        # Generate a simple ID
        template_id = description.lower()[:30].replace(" ", "-")
        template_id = "".join(c for c in template_id if c.isalnum() or c == "-")

        # Create basic template
        template_data = {
            "id": template_id,
            "name": description[:50],
            "description": description,
            "note_type": note_type,
            "variables": [
                {"name": "title", "description": "Title", "required": True},
                {"name": "date", "description": "Date", "default": "{{today}}"},
            ],
            "template": f"# {{{{title}}}}\n\n## Notizen\n\n\n## Action Items\n- [ ] \n\n---\n*Erstellt: {{{{date}}}}*\n",
            "tags": [note_type] if note_type != "general" else [],
        }

        template = template_service.create_template_from_dict(template_data)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "template": template.to_dict(),
                "preview": template.render(),
            },
        )


class TemplateRefineSkill(BaseSkill):
    """Refine or modify an existing template based on feedback."""

    name = "template_refine"
    description = "Refine existing templates"
    required = False

    @property
    def system_prompt(self) -> str:
        return """Du bist ein Experte für Obsidian-Templates. Verbessere das gegebene Template basierend auf dem Feedback.

Antworte NUR mit dem vollständigen, verbesserten Template als JSON (gleiches Format wie das Original):
{
    "id": "...",
    "name": "...",
    "description": "...",
    "note_type": "...",
    "variables": [...],
    "template": "...",
    "tags": [...]
}

Behalte die ID bei, es sei denn, der Name ändert sich grundlegend."""

    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """Refine a template based on feedback."""
        current_template = context.get("current_template", {})
        feedback = context.get("feedback", "")

        if not current_template or not feedback:
            return SkillResult(
                status=SkillStatus.FAILED,
                error="Missing template or feedback",
            )

        user_prompt = f"""Aktuelles Template:
```json
{current_template}
```

Feedback/Änderungswunsch:
"{feedback}"

Bitte erstelle eine verbesserte Version des Templates."""

        result = await self._call_ai(user_prompt)

        if result and "template" in result:
            template = template_service.create_template_from_dict(result)
            # Keep original ID if not changed
            if not result.get("id"):
                template.id = current_template.get("id", template.id)

            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={
                    "template": template.to_dict(),
                    "preview": template.render(),
                    "changes": feedback,
                },
                tokens_used=self._estimate_tokens(self.system_prompt + user_prompt),
            )

        return self.fallback(context)

    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """Return original template if refinement fails."""
        current_template = context.get("current_template", {})

        return SkillResult(
            status=SkillStatus.FALLBACK,
            data={
                "template": current_template,
                "preview": Template(current_template).render() if current_template else "",
                "changes": "Refinement failed, returning original",
            },
        )


# Global instances
template_skill = TemplateSkill()
template_refine_skill = TemplateRefineSkill()
