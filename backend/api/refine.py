"""Refine API endpoints - Interactive note refinement."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.skills.orchestrator import orchestrator

router = APIRouter(prefix="/refine", tags=["refine"])


# In-memory session storage (in production, use Redis or DB)
_refine_sessions: dict[str, dict] = {}


class RefineStartRequest(BaseModel):
    """Request to start a refine session."""
    note_content: str = Field(..., description="The processed note content to refine")
    note_type: str = Field("general", description="Type of note")
    mode: str = Field("probe", description="Mode: probe, extract, improve")
    language: str = Field("en", description="UI language: en, de")


class RefineStartResponse(BaseModel):
    """Response when starting a refine session."""
    session_id: str
    mode: str
    probing_questions: list[dict] = []
    insights: list[str] = []
    action_items: list[dict] = []
    decisions: list[str] = []
    suggestions: list[dict] = []
    message: str = ""


class RefineContinueRequest(BaseModel):
    """Request to continue a refine session."""
    session_id: str
    user_response: str = Field(..., description="User's response or instruction")
    mode: str = Field("probe", description="Mode for this turn")
    language: str = Field("en", description="UI language: en, de")


class RefineContinueResponse(BaseModel):
    """Response when continuing a refine session."""
    session_id: str
    mode: str
    probing_questions: list[dict] = []
    insights: list[str] = []
    action_items: list[dict] = []
    decisions: list[str] = []
    key_insights: list[str] = []
    follow_ups: list[str] = []
    suggestions: list[dict] = []
    improved_content: str | None = None
    conversation_length: int = 0


@router.post("/start", response_model=RefineStartResponse)
async def start_refine_session(request: RefineStartRequest):
    """
    Start an interactive refine session.

    Modes:
    - probe: Ask probing questions to extract more value from the note
    - extract: Extract action items, decisions, key insights
    - improve: Suggest improvements to the note

    Returns a session_id to continue the conversation.
    """
    import uuid

    session_id = str(uuid.uuid4())[:8]

    intake_data = {
        "note_type": request.note_type,
        "language": request.language,
    }

    result = await orchestrator.start_refine_session(
        structured_content=request.note_content,
        intake_data=intake_data,
        mode=request.mode,
    )

    if not result.success:
        raise HTTPException(status_code=500, detail="Failed to start refine session")

    # Store session data
    _refine_sessions[session_id] = {
        "note_content": request.note_content,
        "intake_data": intake_data,
        "conversation_history": [],
        "mode": request.mode,
    }

    # Extract response based on mode
    response_data = result.data.get("result", {})

    return RefineStartResponse(
        session_id=session_id,
        mode=request.mode,
        probing_questions=response_data.get("probing_questions", []),
        insights=response_data.get("insights", []),
        action_items=response_data.get("action_items", []),
        decisions=response_data.get("decisions", []),
        suggestions=response_data.get("suggestions", []),
        message="Session started. Respond with your answers or switch modes.",
    )


@router.post("/continue", response_model=RefineContinueResponse)
async def continue_refine_session(request: RefineContinueRequest):
    """
    Continue an existing refine session.

    Send user responses to probing questions or switch modes.
    The assistant will continue to help extract value from the note.
    """
    session = _refine_sessions.get(request.session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found. Start a new session.")

    # Update conversation history
    session["conversation_history"].append({
        "role": "user",
        "content": request.user_response,
    })

    result = await orchestrator.continue_refine(
        structured_content=session["note_content"],
        intake_data=session["intake_data"],
        user_response=request.user_response,
        conversation_history=session["conversation_history"],
        mode=request.mode,
    )

    if not result.success:
        raise HTTPException(status_code=500, detail="Failed to continue refine session")

    # Add assistant response to history
    session["conversation_history"].append({
        "role": "assistant",
        "content": str(result.data),
    })

    # Extract response based on mode
    response_data = result.data.get("result", {})

    return RefineContinueResponse(
        session_id=request.session_id,
        mode=request.mode,
        probing_questions=response_data.get("probing_questions", []),
        insights=response_data.get("insights", []),
        action_items=response_data.get("action_items", []),
        decisions=response_data.get("decisions", []),
        key_insights=response_data.get("key_insights", []),
        follow_ups=response_data.get("follow_ups", []),
        suggestions=response_data.get("suggestions", []),
        improved_content=response_data.get("improved_content"),
        conversation_length=len(session["conversation_history"]),
    )


@router.post("/extract/{session_id}")
async def extract_from_session(session_id: str):
    """
    Extract all structured data from the note in one go.

    Uses the conversation context to provide better extraction.
    """
    session = _refine_sessions.get(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    is_german = session["intake_data"].get("language") == "de"
    prompt = "Bitte extrahiere alle Action Items, Entscheidungen und Key Insights." if is_german else "Please extract all action items, decisions, and key insights."

    result = await orchestrator.continue_refine(
        structured_content=session["note_content"],
        intake_data=session["intake_data"],
        user_response=prompt,
        conversation_history=session["conversation_history"],
        mode="extract",
    )

    if not result.success:
        raise HTTPException(status_code=500, detail="Extraction failed")

    response_data = result.data.get("result", {})

    return {
        "session_id": session_id,
        "action_items": response_data.get("action_items", []),
        "decisions": response_data.get("decisions", []),
        "key_insights": response_data.get("key_insights", []),
        "follow_ups": response_data.get("follow_ups", []),
    }


@router.delete("/{session_id}")
async def end_refine_session(session_id: str):
    """End a refine session and clean up."""
    if session_id in _refine_sessions:
        del _refine_sessions[session_id]
        return {"message": "Session ended", "session_id": session_id}

    raise HTTPException(status_code=404, detail="Session not found")


@router.get("/sessions")
async def list_sessions():
    """List active refine sessions (for debugging)."""
    return {
        "active_sessions": len(_refine_sessions),
        "sessions": [
            {
                "session_id": sid,
                "mode": data["mode"],
                "conversation_length": len(data["conversation_history"]),
            }
            for sid, data in _refine_sessions.items()
        ],
    }
