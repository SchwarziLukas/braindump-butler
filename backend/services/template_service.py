"""Template Service - Manages Obsidian note templates."""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.config import settings


class Template:
    """Represents a note template."""

    def __init__(self, data: dict):
        self.id = data.get("id", "")
        self.name = data.get("name", "")
        self.description = data.get("description", "")
        self.note_type = data.get("note_type", "general")
        self.variables = data.get("variables", [])
        self.template = data.get("template", "")
        self.tags = data.get("tags", [])
        self.created = data.get("created", "")
        self.builtin = data.get("builtin", False)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "note_type": self.note_type,
            "variables": self.variables,
            "template": self.template,
            "tags": self.tags,
            "created": self.created,
            "builtin": self.builtin,
        }

    def render(self, variables: dict[str, str] | None = None) -> str:
        """
        Render the template with given variables.

        Supports:
        - {{variable}} - simple replacement
        - {{today}} - current date
        - {{weekday}} - day of week
        - {{time}} - current time
        - Default values from template variable definitions
        """
        content = self.template
        variables = variables or {}

        # Built-in variables
        now = datetime.now()
        builtins = {
            "today": now.strftime("%Y-%m-%d"),
            "weekday": now.strftime("%A"),
            "time": now.strftime("%H:%M"),
            "year": now.strftime("%Y"),
            "month": now.strftime("%m"),
            "week": now.strftime("%W"),
        }

        # Extract defaults from template variable definitions
        defaults = {}
        for var in self.variables:
            var_name = var.get("name", "")
            default_value = var.get("default")
            if var_name and default_value is not None:
                defaults[var_name] = default_value

        # Merge: builtins < defaults < provided variables (provided takes precedence)
        all_vars = {**builtins, **defaults, **variables}

        # Replace all {{variable}} patterns
        def replace_var(match):
            var_name = match.group(1)
            return all_vars.get(var_name, match.group(0))

        content = re.sub(r"\{\{(\w+)\}\}", replace_var, content)

        return content

    def get_required_variables(self) -> list[dict]:
        """Get list of required variables that need user input."""
        return [v for v in self.variables if v.get("required", False)]

    def get_optional_variables(self) -> list[dict]:
        """Get list of optional variables."""
        return [v for v in self.variables if not v.get("required", False)]


class TemplateService:
    """Service for managing note templates."""

    # Built-in templates that ship with the application
    # German templates (suffix -de)
    BUILTIN_TEMPLATES = {
        "daily-note-de": {
            "id": "daily-note-de",
            "name": "Daily Note - Tagesreflexion",
            "description": "Strukturierte tägliche Notiz mit Reflexion, Aufgaben und Highlights",
            "note_type": "daily",
            "builtin": True,
            "tags": ["daily-note", "productivity", "journal"],
            "variables": [
                {"name": "date", "description": "Datum (YYYY-MM-DD)", "required": True, "default": "{{today}}"},
                {"name": "weekday", "description": "Wochentag", "required": False, "default": "{{weekday}}"},
                {"name": "mood", "description": "Stimmung (1-5)", "required": False, "default": "3"},
                {"name": "energy", "description": "Energie-Level", "required": False, "default": "medium"}
            ],
            "template": "---\ntags: [daily-note]\ndate: {{date}}\ntype: daily\nmood: {{mood}}\nenergy: {{energy}}\n---\n\n# {{date}} - {{weekday}}\n\n## Morgenreflexion\n\n**Energie-Level:** {{energy}}\n**Stimmung:** {{mood}}/5\n\n### Dankbarkeit\n- Was schätze ich heute?\n\n### Top 3 Prioritäten\n1. [ ]\n2. [ ]\n3. [ ]\n\n## Notizen & Highlights\n\n\n## Erledigtes\n\n- [ ]\n\n\n## Abendreflexion\n\n### Was lief gut?\n\n\n### Was könnte besser laufen?\n\n\n### Learnings\n\n\n## Verlinkte Notizen\n\n**Projekte:**\n**Personen:**\n**Themen:**\n\n---\nVorheriger Tag: [[{{date-1}}]]\nNächster Tag: [[{{date+1}}]]\n\n**Weekly Review:** [[Woche {{week}}]]\n"
        },
        "daily-note-en": {
            "id": "daily-note-en",
            "name": "Daily Note - Reflection",
            "description": "Structured daily note with reflection, tasks and highlights",
            "note_type": "daily",
            "builtin": True,
            "tags": ["daily-note", "productivity", "journal"],
            "variables": [
                {"name": "date", "description": "Date (YYYY-MM-DD)", "required": True, "default": "{{today}}"},
                {"name": "weekday", "description": "Day of week", "required": False, "default": "{{weekday}}"},
                {"name": "mood", "description": "Mood (1-5)", "required": False, "default": "3"},
                {"name": "energy", "description": "Energy level", "required": False, "default": "medium"}
            ],
            "template": "---\ntags: [daily-note]\ndate: {{date}}\ntype: daily\nmood: {{mood}}\nenergy: {{energy}}\n---\n\n# {{date}} - {{weekday}}\n\n## Morning Reflection\n\n**Energy Level:** {{energy}}\n**Mood:** {{mood}}/5\n\n### Gratitude\n- What am I grateful for today?\n\n### Top 3 Priorities\n1. [ ]\n2. [ ]\n3. [ ]\n\n## Notes & Highlights\n\n\n## Completed\n\n- [ ]\n\n\n## Evening Reflection\n\n### What went well?\n\n\n### What could be better?\n\n\n### Learnings\n\n\n## Linked Notes\n\n**Projects:**\n**People:**\n**Topics:**\n\n---\nPrevious Day: [[{{date-1}}]]\nNext Day: [[{{date+1}}]]\n\n**Weekly Review:** [[Week {{week}}]]\n"
        },
        "meeting-note-de": {
            "id": "meeting-note-de",
            "name": "Meeting Note - Professionell",
            "description": "Umfassendes Meeting-Template mit Agenda, Notizen, Entscheidungen und Action Items",
            "note_type": "meeting",
            "builtin": True,
            "tags": ["meeting", "collaboration"],
            "variables": [
                {"name": "title", "description": "Meeting-Titel", "required": True},
                {"name": "date", "description": "Meeting-Datum", "required": True, "default": "{{today}}"},
                {"name": "time", "description": "Meeting-Zeit", "required": False, "default": "{{time}}"},
                {"name": "attendees", "description": "Teilnehmer (komma-separiert)", "required": False},
                {"name": "project", "description": "Zugehöriges Projekt", "required": False},
                {"name": "location", "description": "Ort oder Plattform", "required": False, "default": "Zoom"}
            ],
            "template": "---\ntags: [meeting]\ndate: {{date}}\ntime: {{time}}\ntype: meeting\nproject: \"{{project}}\"\nattendees: [{{attendees}}]\n---\n\n# Meeting: {{title}}\n\n**Datum:** {{date}} {{time}}\n**Teilnehmer:** {{attendees}}\n**Projekt:** [[{{project}}]]\n**Ort/Plattform:** {{location}}\n\n## Agenda\n\n1.\n2.\n3.\n\n## Diskussions-Notizen\n\n### Thema 1\n\n\n\n### Thema 2\n\n\n\n## Entscheidungen\n\n| Entscheidung | Kontext | Owner |\n|--------------|---------|-------|\n|              |         |       |\n\n## Action Items\n\n- [ ] **Task** - @person - Due: YYYY-MM-DD\n- [ ]\n\n## Wichtige Punkte\n\n> Wichtiger Insight oder Zitat\n\n\n## Follow-up\n\n**Nächstes Meeting:**\n**Offene Fragen:**\n-\n\n## Kontext\n\n**Related Meetings:**\n**Related Projects:** [[{{project}}]]\n**Related People:** {{attendees}}\n\n---\n**MOC:** [[Meetings]]\n**Previous Meeting:** [[]]\n**Next Meeting:** [[]]\n"
        },
        "meeting-note-en": {
            "id": "meeting-note-en",
            "name": "Meeting Note - Professional",
            "description": "Comprehensive meeting template with agenda, notes, decisions and action items",
            "note_type": "meeting",
            "builtin": True,
            "tags": ["meeting", "collaboration"],
            "variables": [
                {"name": "title", "description": "Meeting title", "required": True},
                {"name": "date", "description": "Meeting date", "required": True, "default": "{{today}}"},
                {"name": "time", "description": "Meeting time", "required": False, "default": "{{time}}"},
                {"name": "attendees", "description": "Attendees (comma-separated)", "required": False},
                {"name": "project", "description": "Related project", "required": False},
                {"name": "location", "description": "Location or platform", "required": False, "default": "Zoom"}
            ],
            "template": "---\ntags: [meeting]\ndate: {{date}}\ntime: {{time}}\ntype: meeting\nproject: \"{{project}}\"\nattendees: [{{attendees}}]\n---\n\n# Meeting: {{title}}\n\n**Date:** {{date}} {{time}}\n**Attendees:** {{attendees}}\n**Project:** [[{{project}}]]\n**Location/Platform:** {{location}}\n\n## Agenda\n\n1.\n2.\n3.\n\n## Discussion Notes\n\n### Topic 1\n\n\n\n### Topic 2\n\n\n\n## Decisions\n\n| Decision | Context | Owner |\n|----------|---------|-------|\n|          |         |       |\n\n## Action Items\n\n- [ ] **Task** - @person - Due: YYYY-MM-DD\n- [ ]\n\n## Key Points\n\n> Important insight or quote\n\n\n## Follow-up\n\n**Next Meeting:**\n**Open Questions:**\n-\n\n## Context\n\n**Related Meetings:**\n**Related Projects:** [[{{project}}]]\n**Related People:** {{attendees}}\n\n---\n**MOC:** [[Meetings]]\n**Previous Meeting:** [[]]\n**Next Meeting:** [[]]\n"
        },
        "project-note-de": {
            "id": "project-note-de",
            "name": "Project Note - Umfassend",
            "description": "Vollständiges Projekt-Management-Template mit Timeline, Deliverables, Risks und Success Metrics",
            "note_type": "project",
            "builtin": True,
            "tags": ["project", "planning"],
            "variables": [
                {"name": "title", "description": "Projekt-Titel", "required": True},
                {"name": "status", "description": "Status", "required": False, "default": "planning"},
                {"name": "priority", "description": "Priorität", "required": False, "default": "medium"},
                {"name": "deadline", "description": "Deadline (YYYY-MM-DD)", "required": False},
                {"name": "owner", "description": "Projekt-Owner", "required": False},
                {"name": "team", "description": "Team-Mitglieder", "required": False}
            ],
            "template": "---\ntags: [project]\ntype: project\nstatus: {{status}}\npriority: {{priority}}\ndeadline: {{deadline}}\nowner: \"{{owner}}\"\nteam: [{{team}}]\ncreated: {{today}}\n---\n\n# Project: {{title}}\n\n## Overview\n\n**Ziel:**\n**Status:** {{status}}\n**Priorität:** {{priority}}\n**Owner:** [[{{owner}}]]\n**Timeline:** Start: {{today}} - Deadline: {{deadline}}\n\n## Objectives & Success Metrics\n\n### Objectives\n- [ ] **Objective 1:** Success Metric...\n- [ ] **Objective 2:** Success Metric...\n- [ ] **Objective 3:** Success Metric...\n\n### Success Metrics\n| Metric | Current | Target | Measurement |\n|--------|---------|--------|-------------|\n|        |         |        |             |\n\n## Team & Rollen\n\n| Name | Rolle | Verantwortlichkeit |\n|------|-------|-------------------|\n| [[{{owner}}]] | Owner | Overall success |\n| {{team}} |  |  |\n\n## Deliverables\n\n- [ ] **Deliverable 1** - Owner: - Due: YYYY-MM-DD\n- [ ] **Deliverable 2** - Owner: - Due: YYYY-MM-DD\n\n## Timeline & Phasen\n\n### Phase 1: Planning\n**Zeitraum:**\n- [ ] Task 1\n- [ ] Task 2\n\n### Phase 2: Implementation\n**Zeitraum:**\n- [ ] Task 1\n- [ ] Task 2\n\n### Phase 3: Launch\n**Zeitraum:**\n- [ ] Task 1\n- [ ] Task 2\n\n## Risks & Mitigation\n\n| Risk | Impact | Probability | Mitigation |\n|------|--------|-------------|------------|\n|      | High/Medium/Low | High/Medium/Low |            |\n\n## Resources\n\n### Documentation\n- [[Technical Docs]]\n- [[Design Specs]]\n\n### Tools & Tech Stack\n-\n\n### Budget & Resources\n-\n\n## Meeting Notes & Updates\n\n- [[YYYY-MM-DD - Kickoff Meeting]]\n- [[YYYY-MM-DD - Status Update]]\n\n## Learnings & Retrospective\n\n### What went well\n\n\n### What could be improved\n\n\n### Action items for next time\n- [ ]\n\n## Related\n\n**Related Projects:**\n**Dependencies:**\n**Stakeholders:**\n\n---\n**MOC:** [[Projects MOC]]\n**Parent Project:** [[]]\n**Sub-Projects:** [[]]\n"
        },
        "project-note-en": {
            "id": "project-note-en",
            "name": "Project Note - Comprehensive",
            "description": "Complete project management template with timeline, deliverables, risks and success metrics",
            "note_type": "project",
            "builtin": True,
            "tags": ["project", "planning"],
            "variables": [
                {"name": "title", "description": "Project title", "required": True},
                {"name": "status", "description": "Status", "required": False, "default": "planning"},
                {"name": "priority", "description": "Priority", "required": False, "default": "medium"},
                {"name": "deadline", "description": "Deadline (YYYY-MM-DD)", "required": False},
                {"name": "owner", "description": "Project owner", "required": False},
                {"name": "team", "description": "Team members", "required": False}
            ],
            "template": "---\ntags: [project]\ntype: project\nstatus: {{status}}\npriority: {{priority}}\ndeadline: {{deadline}}\nowner: \"{{owner}}\"\nteam: [{{team}}]\ncreated: {{today}}\n---\n\n# Project: {{title}}\n\n## Overview\n\n**Goal:**\n**Status:** {{status}}\n**Priority:** {{priority}}\n**Owner:** [[{{owner}}]]\n**Timeline:** Start: {{today}} - Deadline: {{deadline}}\n\n## Objectives & Success Metrics\n\n### Objectives\n- [ ] **Objective 1:** Success Metric...\n- [ ] **Objective 2:** Success Metric...\n- [ ] **Objective 3:** Success Metric...\n\n### Success Metrics\n| Metric | Current | Target | Measurement |\n|--------|---------|--------|-------------|\n|        |         |        |             |\n\n## Team & Roles\n\n| Name | Role | Responsibility |\n|------|------|----------------|\n| [[{{owner}}]] | Owner | Overall success |\n| {{team}} |  |  |\n\n## Deliverables\n\n- [ ] **Deliverable 1** - Owner: - Due: YYYY-MM-DD\n- [ ] **Deliverable 2** - Owner: - Due: YYYY-MM-DD\n\n## Timeline & Phases\n\n### Phase 1: Planning\n**Period:**\n- [ ] Task 1\n- [ ] Task 2\n\n### Phase 2: Implementation\n**Period:**\n- [ ] Task 1\n- [ ] Task 2\n\n### Phase 3: Launch\n**Period:**\n- [ ] Task 1\n- [ ] Task 2\n\n## Risks & Mitigation\n\n| Risk | Impact | Probability | Mitigation |\n|------|--------|-------------|------------|\n|      | High/Medium/Low | High/Medium/Low |            |\n\n## Resources\n\n### Documentation\n- [[Technical Docs]]\n- [[Design Specs]]\n\n### Tools & Tech Stack\n-\n\n### Budget & Resources\n-\n\n## Meeting Notes & Updates\n\n- [[YYYY-MM-DD - Kickoff Meeting]]\n- [[YYYY-MM-DD - Status Update]]\n\n## Learnings & Retrospective\n\n### What went well\n\n\n### What could be improved\n\n\n### Action items for next time\n- [ ]\n\n## Related\n\n**Related Projects:**\n**Dependencies:**\n**Stakeholders:**\n\n---\n**MOC:** [[Projects MOC]]\n**Parent Project:** [[]]\n**Sub-Projects:** [[]]\n"
        },
        "idea-note-de": {
            "id": "idea-note-de",
            "name": "Idea Note - Strukturiert",
            "description": "Template für Ideen-Erfassung mit Problem-Solution-Framework und nächsten Schritten",
            "note_type": "idea",
            "builtin": True,
            "tags": ["idea", "innovation"],
            "variables": [
                {"name": "title", "description": "Idee-Titel", "required": True},
                {"name": "category", "description": "Kategorie", "required": False, "default": "product"},
                {"name": "feasibility", "description": "Machbarkeit", "required": False, "default": "medium"},
                {"name": "impact", "description": "Erwarteter Impact", "required": False, "default": "medium"}
            ],
            "template": "---\ntags: [idea, {{category}}]\ntype: idea\ncategory: {{category}}\nfeasibility: {{feasibility}}\nimpact: {{impact}}\ncreated: {{today}}\nstatus: concept\n---\n\n# Idea: {{title}}\n\n## Kernidee (One-Liner)\n\n[Beschreibe die Idee in 1-2 Sätzen]\n\n## Problem\n\n### Aktuelles Problem\n[Was ist das Problem, das gelöst werden soll?]\n\n### Wer ist betroffen?\n- **Target Audience:**\n- **Pain Points:**\n  -\n\n## Lösungsansatz\n\n### Vorgeschlagene Lösung\n[Wie soll das Problem gelöst werden?]\n\n### Key Features\n- **Feature 1:**\n- **Feature 2:**\n- **Feature 3:**\n\n### Warum diese Lösung?\n[Was macht diese Lösung besser als Alternativen?]\n\n## Impact & Value\n\n### Erwarteter Impact\n**Impact-Level:** {{impact}}\n\n**Metrics:**\n| Metric | Current | Target | Time Frame |\n|--------|---------|--------|------------|\n|        |         |        |            |\n\n### Value Proposition\n- **Für Users:**\n- **Für Business:**\n- **Für Team:**\n\n## Machbarkeit\n\n**Feasibility:** {{feasibility}}\n\n### Technische Anforderungen\n-\n\n### Ressourcen benötigt\n- **Team:**\n- **Zeit:**\n- **Budget:**\n- **Tools/Tech:**\n\n### Risiken & Challenges\n- (Risiko)\n\n## Nächste Schritte\n\n### Validation\n- [ ] User Research durchführen\n- [ ] Competitive Analysis\n- [ ] Technical Spike / Proof of Concept\n\n### Planning\n- [ ] Requirements dokumentieren\n- [ ] Design Mockups / Wireframes\n- [ ] Aufwandsschätzung\n- [ ] Roadmap-Planung\n\n### Decision Point\n- [ ] **Go/No-Go Entscheidung:** [Datum]\n\n## Hypothesen zum Testen\n\n1. **H1:** [Hypothese 1]\n   - **Test:** [Wie testen?]\n   - **Success Metric:** [Wie messen?]\n\n2. **H2:** [Hypothese 2]\n   - **Test:**\n   - **Success Metric:**\n\n## Verwandte Konzepte\n\n**Related Ideas:**\n**Related Projects:**\n**Inspiration:**\n**Research Links:**\n-\n\n## Updates & Evolution\n\n### [{{today}}] - Initial Concept\n\n\n---\n**MOC:** [[Ideas MOC]]\n**Category MOC:** [[{{category}} Ideas]]\n**Status:** Concept\n"
        },
        "idea-note-en": {
            "id": "idea-note-en",
            "name": "Idea Note - Structured",
            "description": "Template for idea capture with problem-solution framework and next steps",
            "note_type": "idea",
            "builtin": True,
            "tags": ["idea", "innovation"],
            "variables": [
                {"name": "title", "description": "Idea title", "required": True},
                {"name": "category", "description": "Category", "required": False, "default": "product"},
                {"name": "feasibility", "description": "Feasibility", "required": False, "default": "medium"},
                {"name": "impact", "description": "Expected impact", "required": False, "default": "medium"}
            ],
            "template": "---\ntags: [idea, {{category}}]\ntype: idea\ncategory: {{category}}\nfeasibility: {{feasibility}}\nimpact: {{impact}}\ncreated: {{today}}\nstatus: concept\n---\n\n# Idea: {{title}}\n\n## Core Idea (One-Liner)\n\n[Describe the idea in 1-2 sentences]\n\n## Problem\n\n### Current Problem\n[What problem needs to be solved?]\n\n### Who is affected?\n- **Target Audience:**\n- **Pain Points:**\n  -\n\n## Solution Approach\n\n### Proposed Solution\n[How should the problem be solved?]\n\n### Key Features\n- **Feature 1:**\n- **Feature 2:**\n- **Feature 3:**\n\n### Why this solution?\n[What makes this solution better than alternatives?]\n\n## Impact & Value\n\n### Expected Impact\n**Impact Level:** {{impact}}\n\n**Metrics:**\n| Metric | Current | Target | Time Frame |\n|--------|---------|--------|------------|\n|        |         |        |            |\n\n### Value Proposition\n- **For Users:**\n- **For Business:**\n- **For Team:**\n\n## Feasibility\n\n**Feasibility:** {{feasibility}}\n\n### Technical Requirements\n-\n\n### Resources Needed\n- **Team:**\n- **Time:**\n- **Budget:**\n- **Tools/Tech:**\n\n### Risks & Challenges\n- (Risk)\n\n## Next Steps\n\n### Validation\n- [ ] Conduct user research\n- [ ] Competitive analysis\n- [ ] Technical spike / Proof of Concept\n\n### Planning\n- [ ] Document requirements\n- [ ] Design mockups / Wireframes\n- [ ] Effort estimation\n- [ ] Roadmap planning\n\n### Decision Point\n- [ ] **Go/No-Go Decision:** [Date]\n\n## Hypotheses to Test\n\n1. **H1:** [Hypothesis 1]\n   - **Test:** [How to test?]\n   - **Success Metric:** [How to measure?]\n\n2. **H2:** [Hypothesis 2]\n   - **Test:**\n   - **Success Metric:**\n\n## Related Concepts\n\n**Related Ideas:**\n**Related Projects:**\n**Inspiration:**\n**Research Links:**\n-\n\n## Updates & Evolution\n\n### [{{today}}] - Initial Concept\n\n\n---\n**MOC:** [[Ideas MOC]]\n**Category MOC:** [[{{category}} Ideas]]\n**Status:** Concept\n"
        },
    }

    def __init__(self, vault_path: Path | None = None):
        self.vault_path = vault_path or settings.vault_path
        self.templates_path = self.vault_path / ".templates"
        self._templates: dict[str, Template] = {}
        self._loaded = False

    def _ensure_loaded(self):
        """Ensure templates are loaded."""
        if not self._loaded:
            self.load_templates()

    def load_templates(self):
        """Load all templates from the templates directory."""
        self._templates = {}

        if not self.templates_path.exists():
            self.templates_path.mkdir(parents=True, exist_ok=True)
            return

        for file_path in self.templates_path.glob("*.json"):
            try:
                data = json.loads(file_path.read_text(encoding="utf-8"))
                template = Template(data)
                self._templates[template.id] = template
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Failed to load template {file_path}: {e}")

        self._loaded = True

    def get_template(self, template_id: str) -> Template | None:
        """Get a specific template by ID."""
        self._ensure_loaded()
        return self._templates.get(template_id)

    def get_template_for_type(self, note_type: str, language: str = "de") -> Template | None:
        """Get the default template for a note type in the specified language."""
        self._ensure_loaded()

        # First try language-specific template: {note_type}-note-{language}
        lang_specific_id = f"{note_type}-note-{language}"
        if lang_specific_id in self._templates:
            return self._templates[lang_specific_id]

        # Then try exact match
        if note_type in self._templates:
            return self._templates[note_type]

        # Then search by note_type field with matching language suffix
        for template in self._templates.values():
            if template.note_type == note_type and template.id.endswith(f"-{language}"):
                return template

        # Fallback: any template of this type
        for template in self._templates.values():
            if template.note_type == note_type:
                return template

        # Fallback to general
        return self._templates.get("general")

    def get_all_templates(self, language: str | None = None) -> list[Template]:
        """Get all available templates, optionally filtered by language."""
        self._ensure_loaded()
        templates = list(self._templates.values())

        if language:
            # Filter to templates matching the language suffix or no language suffix
            templates = [
                t for t in templates
                if t.id.endswith(f"-{language}") or (
                    not t.id.endswith("-de") and not t.id.endswith("-en")
                )
            ]

        return templates

    def get_templates_by_type(self, note_type: str) -> list[Template]:
        """Get all templates for a specific note type."""
        self._ensure_loaded()
        return [t for t in self._templates.values() if t.note_type == note_type]

    def save_template(self, template: Template) -> bool:
        """Save a template to disk."""
        try:
            self.templates_path.mkdir(parents=True, exist_ok=True)
            file_path = self.templates_path / f"{template.id}.json"
            file_path.write_text(
                json.dumps(template.to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            self._templates[template.id] = template
            return True
        except Exception as e:
            print(f"Failed to save template: {e}")
            return False

    def delete_template(self, template_id: str) -> bool:
        """Delete a template."""
        self._ensure_loaded()

        template = self._templates.get(template_id)
        if not template:
            return False

        # Allow deletion of builtin templates (user can delete them)
        try:
            file_path = self.templates_path / f"{template_id}.json"
            if file_path.exists():
                file_path.unlink()
            del self._templates[template_id]
            return True
        except Exception as e:
            print(f"Failed to delete template: {e}")
            return False

    async def initialize_builtin_templates(self, force: bool = False) -> None:
        """
        Initialize built-in templates on first start.

        Args:
            force: If True, overwrites existing templates. If False, only creates
                   templates that don't exist yet (preserves user modifications).
        """
        self.templates_path.mkdir(parents=True, exist_ok=True)

        for template_id, template_data in self.BUILTIN_TEMPLATES.items():
            template_path = self.templates_path / f"{template_id}.json"

            # Only create if doesn't exist (or force=True)
            if not template_path.exists() or force:
                template = Template(template_data)
                self.save_template(template)
                print(f"[TemplateService] Initialized builtin template: {template_id}")

    def render_template(
        self,
        template_id: str,
        variables: dict[str, str] | None = None,
    ) -> str | None:
        """Render a template with variables."""
        template = self.get_template(template_id)
        if not template:
            return None
        return template.render(variables)

    def create_template_from_dict(self, data: dict) -> Template:
        """Create a new template from dictionary data."""
        # Generate ID if not provided
        if "id" not in data:
            data["id"] = data.get("name", "template").lower().replace(" ", "-")

        # Set created date
        if "created" not in data:
            data["created"] = datetime.now().strftime("%Y-%m-%d")

        # Not builtin
        data["builtin"] = False

        return Template(data)

    def get_template_variables_for_content(
        self,
        template: Template,
        content: str,
    ) -> dict[str, str]:
        """
        Extract variable values from content that match template variables.

        This helps the StructureSkill pre-fill template variables from
        the raw note content.
        """
        extracted = {}

        # Simple extraction based on variable names
        content_lower = content.lower()

        for var in template.variables:
            var_name = var.get("name", "")

            # Try to find patterns like "Title: Something" or "Attendees: A, B, C"
            patterns = [
                rf"{var_name}:\s*(.+?)(?:\n|$)",
                rf"{var_name}\s*[:=]\s*(.+?)(?:\n|$)",
            ]

            for pattern in patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    extracted[var_name] = match.group(1).strip()
                    break

        return extracted


# Global instance
template_service = TemplateService()
