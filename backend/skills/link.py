"""Link Skill - Create Obsidian wiki-links with Vault awareness."""

import re
from datetime import datetime, timedelta
from typing import Any

from backend.skills.base import BaseSkill, SkillResult, SkillStatus


class LinkSkill(BaseSkill):
    """
    Create [[wiki-links]] for Obsidian based on:
    - Knowledge Base (people, projects)
    - Existing notes in vault (via index)
    - Date references (yesterday, tomorrow, etc.)
    """

    name = "link"
    description = "Create Obsidian wiki-links"
    required = True

    @property
    def system_prompt(self) -> str:
        return """Du bist ein Obsidian-Link-Experte. Erstelle sinnvolle [[wiki-links]].

Antworte NUR mit JSON:
{
    "links": [
        {
            "original_text": "Thomas Müller",
            "link": "[[People/Thomas Müller|Thomas Müller]]",
            "type": "person"
        },
        {
            "original_text": "gestern",
            "link": "[[Daily/2026-01-22|gestern]]",
            "type": "date"
        },
        {
            "original_text": "Projekt Alpha",
            "link": "[[Projects/Projekt Alpha]]",
            "type": "project"
        }
    ],
    "potential_new_notes": [
        {
            "title": "API Redesign Konzept",
            "reason": "Wird erwähnt aber existiert noch nicht",
            "suggested_path": "Ideas/API Redesign Konzept"
        }
    ]
}

Regeln:
- Verlinke nur sinnvolle Entitäten (Personen, Projekte, Konzepte, Daten)
- Nutze Alias-Syntax [[target|display]] wenn der Anzeigename abweicht
- Verlinke relative Daten (gestern, morgen, letzte Woche) auf Daily Notes
- Schlage neue Notizen nur vor wenn sie wertvoll wären
- Keine Links für generische Wörter"""

    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """Create links for the structured note."""
        structured_content = context.get("structured_content", "")
        knowledge_base = context.get("knowledge_base", {})
        vault_index = context.get("vault_index", [])

        # Format KB context
        kb_context = self._format_kb_context(knowledge_base)
        vault_context = self._format_vault_context(vault_index)

        user_prompt = f"""Erstelle Obsidian-Links für diese Notiz:

{kb_context}

{vault_context}

---
{structured_content[:2000]}
---

Heute ist {datetime.now().strftime("%Y-%m-%d")}."""

        result = await self._call_ai(user_prompt)

        if result and "links" in result:
            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={
                    "links": result.get("links", []),
                    "potential_new_notes": result.get("potential_new_notes", []),
                },
                tokens_used=self._estimate_tokens(self.system_prompt + user_prompt),
            )

        return self.fallback(context)

    def _format_kb_context(self, kb: dict) -> str:
        """Format Knowledge Base for prompt."""
        parts = []

        people = kb.get("people", {})
        if people:
            people_str = ", ".join(f"{k} ({v.get('full_name', k)})" for k, v in list(people.items())[:20])
            parts.append(f"Bekannte Personen: {people_str}")

        projects = kb.get("projects", {})
        if projects:
            projects_str = ", ".join(list(projects.keys())[:15])
            parts.append(f"Bekannte Projekte: {projects_str}")

        return "\n".join(parts) if parts else "Keine Knowledge Base vorhanden."

    def _format_vault_context(self, index: list) -> str:
        """Format Vault index for prompt."""
        if not index:
            return "Vault ist leer."

        # Group by folder
        folders = {}
        for path in index[:100]:  # Limit
            parts = path.rsplit("/", 1)
            folder = parts[0] if len(parts) > 1 else ""
            name = parts[-1].replace(".md", "")
            if folder not in folders:
                folders[folder] = []
            folders[folder].append(name)

        lines = ["Existierende Notizen:"]
        for folder, notes in folders.items():
            folder_name = folder or "(root)"
            notes_preview = ", ".join(notes[:5])
            if len(notes) > 5:
                notes_preview += f" (+{len(notes)-5} mehr)"
            lines.append(f"  {folder_name}/: {notes_preview}")

        return "\n".join(lines)

    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """Rule-based link creation."""
        structured_content = context.get("structured_content", "")
        knowledge_base = context.get("knowledge_base", {})
        vault_index = context.get("vault_index", [])

        links = []
        potential_notes = []

        # Link known people
        people = knowledge_base.get("people", {})
        for short_name, info in people.items():
            full_name = info.get("full_name", short_name)
            # Check both short and full name
            for name in [short_name, full_name]:
                if name.lower() in structured_content.lower():
                    links.append({
                        "original_text": name,
                        "link": f"[[People/{full_name}|{name}]]",
                        "type": "person",
                    })
                    break

        # Link known projects
        projects = knowledge_base.get("projects", {})
        for project_name in projects:
            if project_name.lower() in structured_content.lower():
                links.append({
                    "original_text": project_name,
                    "link": f"[[Projects/{project_name}]]",
                    "type": "project",
                })

        # Link relative dates
        today = datetime.now()
        date_mappings = {
            "gestern": today - timedelta(days=1),
            "yesterday": today - timedelta(days=1),
            "vorgestern": today - timedelta(days=2),
            "morgen": today + timedelta(days=1),
            "tomorrow": today + timedelta(days=1),
            "übermorgen": today + timedelta(days=2),
            "heute": today,
            "today": today,
            "letzte woche": today - timedelta(weeks=1),
            "last week": today - timedelta(weeks=1),
        }

        content_lower = structured_content.lower()
        for date_text, date_obj in date_mappings.items():
            if date_text in content_lower:
                date_str = date_obj.strftime("%Y-%m-%d")
                links.append({
                    "original_text": date_text,
                    "link": f"[[Daily/{date_str}|{date_text}]]",
                    "type": "date",
                })

        # Check for potential new notes (capitalized multi-word phrases)
        potential_titles = re.findall(
            r"\b([A-ZÄÖÜ][a-zäöüß]+(?:\s+[A-ZÄÖÜ][a-zäöüß]+)+)\b",
            structured_content
        )

        # Filter out already linked items and common phrases
        existing_note_names = [p.rsplit("/", 1)[-1].replace(".md", "").lower() for p in vault_index]
        linked_texts = [l["original_text"].lower() for l in links]
        common_phrases = ["action items", "nächste schritte", "next steps", "to do"]

        for title in potential_titles[:5]:
            title_lower = title.lower()
            if (
                title_lower not in existing_note_names
                and title_lower not in linked_texts
                and title_lower not in common_phrases
                and len(title) > 5
            ):
                potential_notes.append({
                    "title": title,
                    "reason": "Erwähnt aber keine existierende Notiz",
                    "suggested_path": f"Ideas/{title}",
                })

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "links": links,
                "potential_new_notes": potential_notes[:3],
            },
        )
