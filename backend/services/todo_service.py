"""Todo Service - Manages todos stored as a Markdown file in the vault."""

import re
import uuid
from datetime import datetime
from pathlib import Path

import aiofiles

from backend.config import settings
from backend.models.schemas import TodoItem, TodoPriority


class TodoService:
    """Reads and writes todos from/to a Markdown file in the Obsidian vault."""

    FILENAME = "todos.md"

    def __init__(self, vault_path: Path | None = None):
        self.vault_path = vault_path or settings.vault_path

    @property
    def file_path(self) -> Path:
        return self.vault_path / self.FILENAME

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    async def list_todos(self) -> list[TodoItem]:
        """Read all todos from the markdown file."""
        if not self.file_path.exists():
            return []
        async with aiofiles.open(self.file_path, "r", encoding="utf-8") as f:
            content = await f.read()
        return self._parse_markdown(content)

    async def add_todo(self, text: str, priority: TodoPriority = TodoPriority.MEDIUM,
                       due: str | None = None, tags: list[str] | None = None) -> TodoItem:
        """Add a new todo and persist to markdown."""
        todos = await self.list_todos()
        item = TodoItem(
            id=uuid.uuid4().hex[:8],
            text=text,
            done=False,
            priority=priority,
            due=due,
            tags=tags or [],
            created=datetime.now().strftime("%Y-%m-%d"),
        )
        todos.append(item)
        await self._write_markdown(todos)
        return item

    async def update_todo(self, todo_id: str, **kwargs) -> TodoItem | None:
        """Update an existing todo by id."""
        todos = await self.list_todos()
        for i, todo in enumerate(todos):
            if todo.id == todo_id:
                update_data = {k: v for k, v in kwargs.items() if v is not None}
                # Track completion date
                if update_data.get("done") and not todo.done:
                    update_data["done_date"] = datetime.now().strftime("%Y-%m-%d")
                elif update_data.get("done") is False:
                    update_data["done_date"] = None
                todos[i] = todo.model_copy(update=update_data)
                await self._write_markdown(todos)
                return todos[i]
        return None

    async def delete_todo(self, todo_id: str) -> bool:
        """Delete a todo by id."""
        todos = await self.list_todos()
        filtered = [t for t in todos if t.id != todo_id]
        if len(filtered) == len(todos):
            return False
        await self._write_markdown(filtered)
        return True

    async def reorder_todos(self, todo_ids: list[str]) -> list[TodoItem]:
        """Reorder todos according to the given id list."""
        todos = await self.list_todos()
        by_id = {t.id: t for t in todos}
        reordered = []
        for tid in todo_ids:
            if tid in by_id:
                reordered.append(by_id.pop(tid))
        # Append any remaining todos not in the id list
        reordered.extend(by_id.values())
        await self._write_markdown(reordered)
        return reordered

    # -------------------------------------------------------------------------
    # Markdown parsing / writing
    # -------------------------------------------------------------------------

    def _parse_markdown(self, content: str) -> list[TodoItem]:
        """Parse a markdown file into TodoItem objects.

        Supports format:
        - [ ] Task text #tag1 #tag2 @due(2026-02-10) @id(abc123) @pri(high) @created(2026-02-01)
        - [x] Done task #tag @due(2026-02-05) @id(def456) @pri(medium) @done(2026-02-04) @created(2026-02-01)
        """
        todos = []
        # Match markdown task list items
        pattern = re.compile(r"^- \[([ xX])\] (.+)$", re.MULTILINE)

        for match in pattern.finditer(content):
            done = match.group(1).lower() == "x"
            raw = match.group(2)

            # Extract metadata from inline annotations
            todo_id = self._extract_annotation(raw, "id") or uuid.uuid4().hex[:8]
            priority_str = self._extract_annotation(raw, "pri") or "medium"
            due = self._extract_annotation(raw, "due")
            created = self._extract_annotation(raw, "created") or ""
            done_date = self._extract_annotation(raw, "done")

            # Extract tags (#word)
            tags = re.findall(r"#(\w[\w-]*)", raw)

            # Clean text: remove annotations and tags
            text = raw
            text = re.sub(r"@(id|pri|due|created|done)\([^)]*\)", "", text)
            text = re.sub(r"#\w[\w-]*", "", text)
            text = text.strip()

            try:
                priority = TodoPriority(priority_str)
            except ValueError:
                priority = TodoPriority.MEDIUM

            todos.append(TodoItem(
                id=todo_id,
                text=text,
                done=done,
                priority=priority,
                due=due,
                tags=tags,
                created=created,
                done_date=done_date,
            ))

        return todos

    async def _write_markdown(self, todos: list[TodoItem]) -> None:
        """Write todos to markdown file."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            "---",
            "type: todos",
            f"updated: {now}",
            "---",
            "",
            "# Todo List",
            "",
        ]

        open_todos = [t for t in todos if not t.done]
        done_todos = [t for t in todos if t.done]

        if open_todos:
            for t in open_todos:
                lines.append(self._todo_to_line(t))
            lines.append("")

        if done_todos:
            lines.append("## Completed")
            lines.append("")
            for t in done_todos:
                lines.append(self._todo_to_line(t))
            lines.append("")

        async with aiofiles.open(self.file_path, "w", encoding="utf-8") as f:
            await f.write("\n".join(lines))

    def _todo_to_line(self, todo: TodoItem) -> str:
        """Convert a TodoItem to a markdown task line."""
        check = "x" if todo.done else " "
        parts = [f"- [{check}] {todo.text}"]

        # Add tags
        for tag in todo.tags:
            parts.append(f"#{tag}")

        # Add annotations
        parts.append(f"@id({todo.id})")
        parts.append(f"@pri({todo.priority.value})")
        if todo.due:
            parts.append(f"@due({todo.due})")
        if todo.created:
            parts.append(f"@created({todo.created})")
        if todo.done_date:
            parts.append(f"@done({todo.done_date})")

        return " ".join(parts)

    @staticmethod
    def _extract_annotation(text: str, key: str) -> str | None:
        """Extract @key(value) from text."""
        m = re.search(rf"@{key}\(([^)]*)\)", text)
        return m.group(1) if m else None


# Global instance
todo_service = TodoService()
