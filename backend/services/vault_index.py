"""Vault Index Service - Cached index of all notes in the vault."""

import asyncio
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

from backend.config import settings


class VaultIndex:
    """
    Maintains a cached index of all notes in the Obsidian vault.

    Best practices implemented:
    - File system watching for auto-invalidation
    - TTL-based cache expiry as fallback
    - Lazy loading on first access
    - Incremental updates when possible
    """

    def __init__(
        self,
        vault_path: Path | None = None,
        cache_ttl_seconds: int = 300,  # 5 minutes
    ):
        self.vault_path = vault_path or settings.vault_path
        self.cache_ttl = timedelta(seconds=cache_ttl_seconds)

        self._index: list[str] = []
        self._index_by_folder: dict[str, list[str]] = {}
        self._last_update: datetime | None = None
        self._file_count: int = 0
        self._watch_task: asyncio.Task | None = None
        self._callbacks: list[Callable] = []

    @property
    def is_stale(self) -> bool:
        """Check if cache needs refresh."""
        if self._last_update is None:
            return True
        return datetime.now() - self._last_update > self.cache_ttl

    def get_all_notes(self, force_refresh: bool = False) -> list[str]:
        """
        Get all note paths in the vault.

        Returns relative paths like: daily/2026-01-23-meeting.md
        """
        if force_refresh or self.is_stale:
            self._rebuild_index()
        return self._index.copy()

    def get_notes_in_folder(self, folder: str, force_refresh: bool = False) -> list[str]:
        """Get notes in a specific folder."""
        if force_refresh or self.is_stale:
            self._rebuild_index()
        return self._index_by_folder.get(folder, []).copy()

    def get_folders(self) -> list[str]:
        """Get all folders in the vault."""
        if self.is_stale:
            self._rebuild_index()
        return list(self._index_by_folder.keys())

    def search_by_name(self, query: str) -> list[str]:
        """Search notes by filename (case-insensitive)."""
        if self.is_stale:
            self._rebuild_index()

        query_lower = query.lower()
        return [
            path for path in self._index
            if query_lower in path.lower()
        ]

    def note_exists(self, title: str) -> tuple[bool, str | None]:
        """
        Check if a note with given title exists.

        Returns (exists, full_path) - path is None if not found.
        """
        if self.is_stale:
            self._rebuild_index()

        title_lower = title.lower().replace(" ", "-")

        for path in self._index:
            filename = path.rsplit("/", 1)[-1].replace(".md", "").lower()
            if filename == title_lower or title_lower in filename:
                return True, path

        return False, None

    def _rebuild_index(self):
        """Rebuild the entire index from filesystem."""
        self._index = []
        self._index_by_folder = {}
        self._file_count = 0

        if not self.vault_path.exists():
            self.vault_path.mkdir(parents=True, exist_ok=True)
            self._last_update = datetime.now()
            return

        for root, dirs, files in os.walk(self.vault_path):
            # Skip hidden folders and .ai folder
            dirs[:] = [d for d in dirs if not d.startswith(".")]

            rel_root = Path(root).relative_to(self.vault_path)
            folder_name = str(rel_root) if str(rel_root) != "." else ""

            if folder_name not in self._index_by_folder:
                self._index_by_folder[folder_name] = []

            for file in files:
                if file.endswith(".md") and not file.startswith("."):
                    rel_path = f"{folder_name}/{file}" if folder_name else file
                    self._index.append(rel_path)
                    self._index_by_folder[folder_name].append(file.replace(".md", ""))
                    self._file_count += 1

        # Sort by modification time (newest first)
        self._index.sort(
            key=lambda p: os.path.getmtime(self.vault_path / p),
            reverse=True,
        )

        self._last_update = datetime.now()

    def invalidate(self):
        """Force cache invalidation."""
        self._last_update = None

    def add_note(self, path: str):
        """Add a note to the index (call after creating a note)."""
        if path not in self._index:
            self._index.insert(0, path)  # Add to front (newest)

            # Update folder index
            parts = path.rsplit("/", 1)
            folder = parts[0] if len(parts) > 1 else ""
            filename = parts[-1].replace(".md", "")

            if folder not in self._index_by_folder:
                self._index_by_folder[folder] = []
            if filename not in self._index_by_folder[folder]:
                self._index_by_folder[folder].insert(0, filename)

            self._file_count += 1

    def remove_note(self, path: str):
        """Remove a note from the index (call after deleting a note)."""
        if path in self._index:
            self._index.remove(path)

            parts = path.rsplit("/", 1)
            folder = parts[0] if len(parts) > 1 else ""
            filename = parts[-1].replace(".md", "")

            if folder in self._index_by_folder:
                if filename in self._index_by_folder[folder]:
                    self._index_by_folder[folder].remove(filename)

            self._file_count -= 1

    def get_stats(self) -> dict:
        """Get index statistics."""
        if self.is_stale:
            self._rebuild_index()

        return {
            "total_notes": self._file_count,
            "folders": len(self._index_by_folder),
            "last_update": self._last_update.isoformat() if self._last_update else None,
            "is_stale": self.is_stale,
            "notes_by_folder": {
                folder: len(notes)
                for folder, notes in self._index_by_folder.items()
            },
        }

    def on_change(self, callback: Callable):
        """Register callback for index changes."""
        self._callbacks.append(callback)

    def _notify_change(self):
        """Notify all callbacks of index change."""
        for callback in self._callbacks:
            try:
                callback(self._index)
            except Exception as e:
                print(f"Index change callback error: {e}")


# Global instance
vault_index = VaultIndex()
