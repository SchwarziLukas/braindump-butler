"""Notes API endpoints - Now using Skill Orchestrator."""

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.config import settings
from backend.models.schemas import NoteType
from backend.services.git_sync import git_sync
from backend.services.vault_writer import vault_writer
from backend.services.vault_index import vault_index
from backend.skills.orchestrator import orchestrator

router = APIRouter(prefix="/notes", tags=["notes"])


class NoteInput(BaseModel):
    """Input for creating a new note."""
    content: str = Field(..., min_length=1, description="Raw note content")
    note_type: str | None = Field(None, description="Optional type hint: daily, meeting, idea, project")
    context: str | None = Field(None, description="Additional context (e.g., meeting name)")
    language: str | None = Field(None, description="UI language: en, de")


class ClarifyAnswers(BaseModel):
    """Answers to clarification questions."""
    content: str = Field(..., description="Original note content")
    note_type: str | None = None
    context: str | None = None
    answers: dict[str, str] = Field(..., description="Answers keyed by field name")
    language: str | None = None


class NoteResponse(BaseModel):
    """Response after processing a note."""
    success: bool
    needs_clarification: bool = False
    clarification_questions: list[dict] = []

    # Note data (if successful)
    title: str | None = None
    content: str | None = None
    note_type: str | None = None
    file_path: str | None = None
    tags: list[dict] = []
    links: list[dict] = []

    # Suggestions for knowledge base
    new_tags_to_learn: list[dict] = []
    potential_new_notes: list[dict] = []

    # Git status
    git_committed: bool = False
    git_pushed: bool = False

    # Execution metadata
    message: str = ""
    skills_executed: list[str] = []
    fallbacks_used: list[str] = []
    processing_time_ms: int = 0


@router.post("/", response_model=NoteResponse)
async def create_note(note_input: NoteInput):
    """
    Process raw note input through the skill pipeline.

    The orchestrator will:
    1. Analyze the note (Intake)
    2. Ask clarifying questions if needed (Clarify)
    3. Structure into Markdown (Structure)
    4. Extract tags (Tag) + Create links (Link) - in parallel
    5. Save to vault and commit

    If clarification is needed, returns questions instead of saving.
    Use POST /notes/clarify to submit answers.
    """
    result = await orchestrator.process_note(
        raw_content=note_input.content,
        note_type_hint=note_input.note_type,
        additional_context=note_input.context,
        language=note_input.language,
    )

    # Check if clarification is needed
    if result.needs_clarification:
        return NoteResponse(
            success=False,
            needs_clarification=True,
            clarification_questions=result.clarification_questions,
            note_type=result.note_type,
            message="Please answer the clarifying questions",
            skills_executed=result.skills_executed,
            processing_time_ms=result.total_time_ms,
        )

    if not result.success:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process note: {', '.join(result.errors)}",
        )

    # Write to vault
    from backend.models.schemas import ProcessedNote
    processed_note = ProcessedNote(
        title=result.title,
        content=result.content,
        note_type=NoteType(result.note_type),
        tags=[t.get("tag", "") for t in result.tags],
        links=[l.get("link", "") for l in result.links],
        file_path=result.file_path,
    )

    try:
        file_path = await vault_writer.write_note(processed_note)
        rel_path = str(file_path.relative_to(settings.vault_path))
        # Update vault index
        vault_index.add_note(rel_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to write note: {e}")

    # Git commit
    committed = git_sync.commit_note(rel_path)

    # Git push (only if remote is configured and auto-push enabled)
    pushed = False
    if settings.vault_auto_push and committed and git_sync.has_remote():
        pushed = await git_sync.push()

    return NoteResponse(
        success=True,
        title=result.title,
        content=result.content,
        note_type=result.note_type,
        file_path=rel_path,
        tags=result.tags,
        links=result.links,
        new_tags_to_learn=result.new_tags_to_learn,
        potential_new_notes=result.potential_new_notes,
        git_committed=committed,
        git_pushed=pushed,
        message=f"Note saved to {rel_path}",
        skills_executed=result.skills_executed,
        fallbacks_used=result.fallbacks_used,
        processing_time_ms=result.total_time_ms,
    )


@router.post("/clarify", response_model=NoteResponse)
async def submit_clarification(clarify: ClarifyAnswers):
    """
    Submit answers to clarification questions and complete note processing.
    """
    result = await orchestrator.process_note(
        raw_content=clarify.content,
        note_type_hint=clarify.note_type,
        additional_context=clarify.context,
        clarify_answers=clarify.answers,
        skip_clarification=True,  # Don't ask again
        language=clarify.language,
    )

    if not result.success:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process note: {', '.join(result.errors)}",
        )

    # Write to vault
    from backend.models.schemas import ProcessedNote
    processed_note = ProcessedNote(
        title=result.title,
        content=result.content,
        note_type=NoteType(result.note_type),
        tags=[t.get("tag", "") for t in result.tags],
        links=[l.get("link", "") for l in result.links],
        file_path=result.file_path,
    )

    try:
        file_path = await vault_writer.write_note(processed_note)
        rel_path = str(file_path.relative_to(settings.vault_path))
        vault_index.add_note(rel_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to write note: {e}")

    committed = git_sync.commit_note(rel_path)

    # Git push (only if remote is configured and auto-push enabled)
    pushed = False
    if settings.vault_auto_push and committed and git_sync.has_remote():
        pushed = await git_sync.push()

    return NoteResponse(
        success=True,
        title=result.title,
        content=result.content,
        note_type=result.note_type,
        file_path=rel_path,
        tags=result.tags,
        links=result.links,
        new_tags_to_learn=result.new_tags_to_learn,
        potential_new_notes=result.potential_new_notes,
        git_committed=committed,
        git_pushed=pushed,
        message=f"Note saved to {rel_path}",
        skills_executed=result.skills_executed,
        fallbacks_used=result.fallbacks_used,
        processing_time_ms=result.total_time_ms,
    )


@router.get("/")
async def list_notes(note_type: str | None = None):
    """List all notes, optionally filtered by type."""
    if note_type:
        notes = vault_index.get_notes_in_folder(
            {"daily": "daily", "meeting": "meetings", "idea": "ideas", "project": "projects"}.get(note_type, note_type)
        )
        return {
            "count": len(notes),
            "notes": [{"name": n, "type": note_type} for n in notes],
        }

    all_notes = vault_index.get_all_notes()
    return {
        "count": len(all_notes),
        "notes": [
            {
                "path": path,
                "name": path.rsplit("/", 1)[-1].replace(".md", ""),
                "type": path.split("/")[0] if "/" in path else "general",
            }
            for path in all_notes
        ],
    }


@router.get("/stats")
async def get_vault_stats():
    """Get vault statistics."""
    return vault_index.get_stats()


@router.get("/search")
async def search_notes(q: str):
    """Search notes by content or name."""
    if len(q) < 2:
        raise HTTPException(status_code=400, detail="Query must be at least 2 characters")

    # First search by name in index
    name_matches = vault_index.search_by_name(q)

    # Then search by content
    content_results = vault_writer.search_notes(q)

    return {
        "query": q,
        "name_matches": name_matches[:10],
        "content_matches": [
            {"path": str(path.relative_to(settings.vault_path)), "snippet": snippet}
            for path, snippet in content_results[:10]
        ],
    }


@router.get("/{file_path:path}")
async def get_note(file_path: str):
    """Get a specific note by path."""
    content = await vault_writer.read_note(file_path)
    if content is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"path": file_path, "content": content}
