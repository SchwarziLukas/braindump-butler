"""Transcription API endpoints - Whisper-based speech-to-text."""

import tempfile
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from backend.config import settings
from backend.knowledge.context import knowledge_base
from backend.services.whisper_service import whisper_service

router = APIRouter(prefix="/transcribe", tags=["transcribe"])

# 50 MB max upload size
MAX_UPLOAD_BYTES = 50 * 1024 * 1024

# Allowed audio MIME type prefixes
ALLOWED_MIME_PREFIXES = ("audio/", "video/webm", "application/octet-stream")


class TranscribeResponse(BaseModel):
    """Response from transcription endpoint."""

    text: str
    language: str
    duration_seconds: float
    confidence: float


@router.post("/", response_model=TranscribeResponse)
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: str | None = Form(None),
):
    """
    Transcribe an audio file using local Whisper model.

    Accepts audio via multipart/form-data. Supports WebM/Opus, OGG/Opus,
    MP4/AAC, WAV, and other formats that ffmpeg can handle.

    Args:
        audio: Audio file upload
        language: Optional language code (e.g., 'en', 'de'). Auto-detects if not set.

    Returns:
        TranscribeResponse with transcribed text, detected language, duration, confidence.
    """
    # Validate ffmpeg availability
    if not whisper_service.check_ffmpeg():
        raise HTTPException(
            status_code=503,
            detail="ffmpeg is not installed on the server. It is required for audio transcription.",
        )

    # Validate content type
    content_type = audio.content_type or "application/octet-stream"
    if not any(content_type.startswith(prefix) for prefix in ALLOWED_MIME_PREFIXES):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {content_type}. Please upload an audio file.",
        )

    # Read and validate file size
    audio_bytes = await audio.read()
    if len(audio_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    if len(audio_bytes) == 0:
        raise HTTPException(status_code=400, detail="Empty audio file.")

    # Determine file extension from content type
    ext = _ext_from_content_type(content_type)

    # Write to temp file and transcribe
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = Path(tmp.name)

        # Check duration
        duration = await whisper_service.get_audio_duration(tmp_path)
        if duration > settings.whisper_max_duration_seconds:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Audio duration ({duration:.0f}s) exceeds maximum "
                    f"({settings.whisper_max_duration_seconds}s)."
                ),
            )

        # Build domain-specific initial prompt from knowledge base
        kb_context = knowledge_base.get_full_context()
        initial_prompt = whisper_service.build_initial_prompt(kb_context)

        # Transcribe
        result = await whisper_service.transcribe(
            audio_path=tmp_path,
            language=language,
            initial_prompt=initial_prompt or None,
        )

        if not result.text:
            raise HTTPException(
                status_code=422,
                detail="No speech detected in the audio. The recording may be silent or too noisy.",
            )

        return TranscribeResponse(
            text=result.text,
            language=result.language,
            duration_seconds=result.duration_seconds,
            confidence=result.confidence,
        )

    finally:
        # Always clean up temp file
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()


@router.post("/process")
async def transcribe_and_process(
    audio: UploadFile = File(...),
    language: str | None = Form(None),
    note_type: str | None = Form(None),
    context: str | None = Form(None),
):
    """
    Transcribe audio and process it through the note pipeline in one step.

    This is a convenience endpoint that combines:
    1. POST /api/transcribe (speech-to-text)
    2. POST /api/notes/ (note processing pipeline)

    Returns the same response as POST /api/notes/.
    """
    from backend.api.notes import NoteInput, create_note

    # First, transcribe
    transcribe_response = await transcribe_audio(audio=audio, language=language)

    # Then process through note pipeline
    note_input = NoteInput(
        content=transcribe_response.text,
        note_type=note_type,
        context=context,
        language=transcribe_response.language,
    )

    return await create_note(note_input)


def _ext_from_content_type(content_type: str) -> str:
    """Map MIME type to file extension."""
    mime_map = {
        "audio/webm": ".webm",
        "audio/ogg": ".ogg",
        "audio/mp4": ".m4a",
        "audio/mpeg": ".mp3",
        "audio/wav": ".wav",
        "audio/x-wav": ".wav",
        "audio/flac": ".flac",
        "video/webm": ".webm",
    }
    for prefix, ext in mime_map.items():
        if content_type.startswith(prefix):
            return ext
    return ".bin"
