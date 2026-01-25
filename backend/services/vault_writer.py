"""Vault Writer - Writes processed notes to Obsidian vault."""

from pathlib import Path

import aiofiles

from backend.config import settings
from backend.models.schemas import ProcessedNote


class VaultWriter:
    """Handles writing markdown files to the Obsidian vault."""

    def __init__(self, vault_path: Path | None = None):
        self.vault_path = vault_path or settings.vault_path

    async def write_note(self, note: ProcessedNote) -> Path:
        """Write a processed note to the vault."""
        # Ensure directory exists
        file_path = self.vault_path / note.file_path
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Build frontmatter
        frontmatter = self._build_frontmatter(note)

        # Combine frontmatter and content
        full_content = f"{frontmatter}\n{note.content}"

        # Write file
        async with aiofiles.open(file_path, "w", encoding="utf-8") as f:
            await f.write(full_content)

        return file_path

    def _build_frontmatter(self, note: ProcessedNote) -> str:
        """Build YAML frontmatter for Obsidian."""
        lines = ["---"]

        # Tags
        if note.tags:
            tags_str = ", ".join(note.tags)
            lines.append(f"tags: [{tags_str}]")

        # Type
        lines.append(f"type: {note.note_type.value}")

        # Created date
        lines.append(f"created: {note.created_at.strftime('%Y-%m-%d %H:%M')}")

        # Links (as aliases for easier discovery)
        if note.links:
            links_str = ", ".join(f'"{link}"' for link in note.links)
            lines.append(f"links: [{links_str}]")

        lines.append("---")
        return "\n".join(lines)

    async def read_note(self, file_path: str) -> str | None:
        """Read a note from the vault."""
        full_path = self.vault_path / file_path
        if not full_path.exists():
            return None

        async with aiofiles.open(full_path, "r", encoding="utf-8") as f:
            return await f.read()

    def list_notes(self, note_type: str | None = None) -> list[Path]:
        """List all notes, optionally filtered by type."""
        if note_type:
            folder = self.vault_path / note_type
            if folder.exists():
                return list(folder.glob("*.md"))
            return []

        # List all markdown files
        return list(self.vault_path.rglob("*.md"))

    def search_notes(self, query: str) -> list[tuple[Path, str]]:
        """Simple search in note contents."""
        results = []
        for md_file in self.vault_path.rglob("*.md"):
            try:
                content = md_file.read_text(encoding="utf-8")
                if query.lower() in content.lower():
                    # Return path and a snippet
                    idx = content.lower().find(query.lower())
                    start = max(0, idx - 50)
                    end = min(len(content), idx + len(query) + 50)
                    snippet = content[start:end]
                    results.append((md_file, f"...{snippet}..."))
            except Exception:
                continue
        return results


# Global instance
vault_writer = VaultWriter()
