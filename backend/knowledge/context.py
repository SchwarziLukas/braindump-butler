"""Knowledge Base Manager - stores and retrieves context for AI."""

import json
from datetime import datetime
from pathlib import Path

from backend.config import settings


class KnowledgeBase:
    """Manages persistent knowledge about tags, projects, people, and abbreviations."""

    def __init__(self, vault_path: Path | None = None):
        self.vault_path = vault_path or settings.vault_path
        self.ai_path = self.vault_path / ".ai"
        self.ai_path.mkdir(parents=True, exist_ok=True)

        self.tags_file = self.ai_path / "tags.json"
        self.projects_file = self.ai_path / "projects.json"
        self.people_file = self.ai_path / "people.json"
        self.abbreviations_file = self.ai_path / "abbreviations.json"

        self._init_files()

    def _init_files(self):
        """Initialize JSON files if they don't exist."""
        for file in [self.tags_file, self.projects_file, self.people_file, self.abbreviations_file]:
            if not file.exists():
                file.write_text("{}")

    def _load(self, file: Path) -> dict:
        """Load JSON file."""
        try:
            return json.loads(file.read_text())
        except (json.JSONDecodeError, FileNotFoundError):
            return {}

    def _save(self, file: Path, data: dict):
        """Save to JSON file."""
        file.write_text(json.dumps(data, indent=2, default=str))

    def get_full_context(self) -> dict:
        """Get entire knowledge base as context for AI."""
        return {
            "tags": self._load(self.tags_file),
            "projects": self._load(self.projects_file),
            "people": self._load(self.people_file),
            "abbreviations": self._load(self.abbreviations_file),
        }

    def get_context_prompt(self) -> str:
        """Format knowledge base as a prompt string for AI."""
        ctx = self.get_full_context()

        parts = []

        if ctx["tags"]:
            tags_str = "\n".join(
                f"  - #{k}: {v.get('description', 'no description')}"
                for k, v in ctx["tags"].items()
            )
            parts.append(f"Known tags:\n{tags_str}")

        if ctx["projects"]:
            proj_str = "\n".join(
                f"  - {k}: {v.get('description', 'no description')}"
                for k, v in ctx["projects"].items()
            )
            parts.append(f"Known projects:\n{proj_str}")

        if ctx["people"]:
            people_str = "\n".join(
                f"  - {k}: {v.get('full_name', k)} - {v.get('context', '')}"
                for k, v in ctx["people"].items()
            )
            parts.append(f"Known people:\n{people_str}")

        if ctx["abbreviations"]:
            abbr_str = "\n".join(f"  - {k} = {v}" for k, v in ctx["abbreviations"].items())
            parts.append(f"Abbreviations:\n{abbr_str}")

        return "\n\n".join(parts) if parts else "No prior knowledge available."

    def add_tag(self, tag: str, description: str = "", related: list[str] | None = None):
        """Add or update a tag in knowledge base."""
        tags = self._load(self.tags_file)

        if tag in tags:
            tags[tag]["frequency"] = tags[tag].get("frequency", 1) + 1
            if description:
                tags[tag]["description"] = description
            if related:
                existing = set(tags[tag].get("related", []))
                tags[tag]["related"] = list(existing | set(related))
        else:
            tags[tag] = {
                "description": description,
                "related": related or [],
                "first_seen": datetime.now().isoformat(),
                "frequency": 1,
            }

        self._save(self.tags_file, tags)

    def add_project(self, name: str, description: str = ""):
        """Add or update a project."""
        projects = self._load(self.projects_file)

        if name not in projects:
            projects[name] = {
                "description": description,
                "created": datetime.now().isoformat(),
            }
        elif description:
            projects[name]["description"] = description

        self._save(self.projects_file, projects)

    def add_person(self, short_name: str, full_name: str = "", context: str = ""):
        """Add or update a person."""
        people = self._load(self.people_file)

        if short_name not in people:
            people[short_name] = {
                "full_name": full_name or short_name,
                "context": context,
            }
        else:
            if full_name:
                people[short_name]["full_name"] = full_name
            if context:
                people[short_name]["context"] = context

        self._save(self.people_file, people)

    def add_abbreviation(self, abbr: str, meaning: str):
        """Add an abbreviation."""
        abbrs = self._load(self.abbreviations_file)
        abbrs[abbr] = meaning
        self._save(self.abbreviations_file, abbrs)

    def update_from_note(self, tags: list[str], mentions: dict | None = None):
        """Update knowledge base from processed note."""
        for tag in tags:
            self.add_tag(tag)

        if mentions:
            for person in mentions.get("people", []):
                self.add_person(person)
            for project in mentions.get("projects", []):
                self.add_project(project)


# Global instance
knowledge_base = KnowledgeBase()
