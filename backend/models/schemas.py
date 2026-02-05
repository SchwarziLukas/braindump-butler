from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class NoteType(str, Enum):
    DAILY = "daily"
    MEETING = "meeting"
    IDEA = "idea"
    PROJECT = "project"
    GENERAL = "general"


class TodoPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TodoItem(BaseModel):
    """A single todo item."""

    id: str = Field(..., description="Unique identifier")
    text: str = Field(..., min_length=1, description="Todo description")
    done: bool = Field(False, description="Completion status")
    priority: TodoPriority = Field(TodoPriority.MEDIUM, description="Priority level")
    due: str | None = Field(None, description="Due date (YYYY-MM-DD)")
    tags: list[str] = Field(default_factory=list, description="Tags")
    created: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    done_date: str | None = Field(None, description="Completion date")


class TodoCreateInput(BaseModel):
    """Input for creating a new todo."""

    text: str = Field(..., min_length=1)
    priority: TodoPriority = Field(TodoPriority.MEDIUM)
    due: str | None = None
    tags: list[str] = Field(default_factory=list)


class TodoUpdateInput(BaseModel):
    """Input for updating a todo."""

    text: str | None = None
    done: bool | None = None
    priority: TodoPriority | None = None
    due: str | None = None
    tags: list[str] | None = None


class TodoListResponse(BaseModel):
    """Response containing the full todo list."""

    todos: list[TodoItem]
    total: int
    open_count: int
    done_count: int


class NoteInput(BaseModel):
    """Raw note input from user."""

    content: str = Field(..., min_length=1, description="Raw note content")
    note_type: NoteType | None = Field(None, description="Optional note type hint")
    context: str | None = Field(None, description="Additional context (e.g., meeting name)")


class ProcessedNote(BaseModel):
    """Structured note after AI processing."""

    title: str
    content: str  # Markdown formatted
    note_type: NoteType
    tags: list[str] = []
    links: list[str] = []  # Obsidian [[links]]
    file_path: str
    created_at: datetime = Field(default_factory=datetime.now)


class AIQuestion(BaseModel):
    """Follow-up question from AI to clarify note."""

    question: str
    options: list[str] | None = None  # Optional predefined answers
    field: str  # Which field this clarifies


class NoteResponse(BaseModel):
    """Response after note processing."""

    success: bool
    note: ProcessedNote | None = None
    questions: list[AIQuestion] | None = None  # If AI needs clarification
    message: str = ""
    git_committed: bool = False
    git_pushed: bool = False


class KnowledgeEntry(BaseModel):
    """Entry in the knowledge base."""

    key: str
    description: str
    related: list[str] = []
    first_seen: datetime = Field(default_factory=datetime.now)
    frequency: int = 1


class SyncStatus(BaseModel):
    """Git sync status."""

    has_changes: bool
    pending_commits: int
    last_push: datetime | None
    remote_url: str
