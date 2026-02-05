"""Whisper transcription service - lazy-loaded, semaphore-guarded."""

import asyncio
import logging
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from backend.config import settings

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionSegment:
    """A single transcription segment."""

    text: str
    start: float
    end: float
    avg_logprob: float = 0.0
    no_speech_prob: float = 0.0


@dataclass
class TranscriptionResult:
    """Result of a transcription."""

    text: str
    language: str
    duration_seconds: float
    segments: list[TranscriptionSegment] = field(default_factory=list)
    confidence: float = 0.0


class WhisperService:
    """
    Server-side Whisper transcription using faster-whisper.

    Features:
    - Lazy model loading on first transcription request
    - Semaphore to serialize concurrent transcriptions
    - VAD filtering for noise/silence handling
    - Hallucination detection and filtering
    - Temp file management with automatic cleanup
    """

    def __init__(self):
        self._model = None
        self._model_lock = asyncio.Lock()
        self._transcription_semaphore = asyncio.Semaphore(1)

    @property
    def is_model_loaded(self) -> bool:
        return self._model is not None

    @property
    def model_name(self) -> str:
        return settings.whisper_model

    async def _ensure_model(self):
        """Lazy-load the Whisper model on first use."""
        if self._model is not None:
            return

        async with self._model_lock:
            # Double-check after acquiring lock
            if self._model is not None:
                return

            logger.info(
                "Loading Whisper model: %s (device=%s, compute_type=%s)",
                settings.whisper_model,
                settings.whisper_device,
                settings.whisper_compute_type,
            )

            # Run model loading in a thread to avoid blocking the event loop
            loop = asyncio.get_event_loop()
            self._model = await loop.run_in_executor(None, self._load_model)

            logger.info("Whisper model loaded successfully")

    def _load_model(self):
        """Load the faster-whisper model (runs in thread)."""
        from faster_whisper import WhisperModel

        device = settings.whisper_device
        if device == "auto":
            device = "cuda" if self._cuda_available() else "cpu"

        return WhisperModel(
            settings.whisper_model,
            device=device,
            compute_type=settings.whisper_compute_type,
        )

    @staticmethod
    def _cuda_available() -> bool:
        """Check if CUDA is available."""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False

    @staticmethod
    def check_ffmpeg() -> bool:
        """Check if ffmpeg is installed."""
        try:
            subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                check=True,
                timeout=5,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False

    async def get_audio_duration(self, audio_path: Path) -> float:
        """Get audio duration in seconds using ffprobe."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._get_audio_duration_sync, audio_path)

    @staticmethod
    def _get_audio_duration_sync(audio_path: Path) -> float:
        """Get audio duration synchronously."""
        try:
            result = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(audio_path),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return float(result.stdout.strip())
        except (subprocess.CalledProcessError, ValueError, subprocess.TimeoutExpired):
            return 0.0

    async def transcribe(
        self,
        audio_path: Path,
        language: str | None = None,
        initial_prompt: str | None = None,
    ) -> TranscriptionResult:
        """
        Transcribe an audio file.

        Args:
            audio_path: Path to the audio file
            language: Optional language code (e.g., 'en', 'de'). None for auto-detect.
            initial_prompt: Optional prompt to bias transcription toward domain vocabulary.

        Returns:
            TranscriptionResult with text, language, segments, and confidence.
        """
        await self._ensure_model()

        async with self._transcription_semaphore:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None,
                self._transcribe_sync,
                audio_path,
                language,
                initial_prompt,
            )

    def _transcribe_sync(
        self,
        audio_path: Path,
        language: str | None,
        initial_prompt: str | None,
    ) -> TranscriptionResult:
        """Run transcription synchronously (called in thread)."""
        transcribe_kwargs = {
            "vad_filter": True,
            "vad_parameters": {"min_silence_duration_ms": 500},
        }

        if language:
            transcribe_kwargs["language"] = language

        if initial_prompt:
            transcribe_kwargs["initial_prompt"] = initial_prompt

        segments_iter, info = self._model.transcribe(
            str(audio_path),
            **transcribe_kwargs,
        )

        segments = []
        full_text_parts = []
        repeat_count = 0
        last_text = ""

        for segment in segments_iter:
            # Filter hallucinations: skip segments with high no-speech probability
            if segment.no_speech_prob > 0.6:
                continue

            # Filter repeated phrases: skip if same text appears 2+ consecutive times
            stripped = segment.text.strip()
            if stripped == last_text:
                repeat_count += 1
                if repeat_count >= 2:
                    continue
            else:
                repeat_count = 0
            last_text = stripped

            seg = TranscriptionSegment(
                text=segment.text,
                start=segment.start,
                end=segment.end,
                avg_logprob=segment.avg_logprob,
                no_speech_prob=segment.no_speech_prob,
            )
            segments.append(seg)
            full_text_parts.append(segment.text)

        text = "".join(full_text_parts).strip()

        # Calculate average confidence from log probabilities
        if segments:
            import math
            avg_logprob = sum(s.avg_logprob for s in segments) / len(segments)
            confidence = math.exp(avg_logprob)  # Convert log prob to probability
            confidence = min(max(confidence, 0.0), 1.0)
        else:
            confidence = 0.0

        return TranscriptionResult(
            text=text,
            language=info.language,
            duration_seconds=info.duration,
            segments=segments,
            confidence=confidence,
        )

    def build_initial_prompt(self, knowledge_context: dict) -> str:
        """
        Build an initial_prompt from the knowledge base to bias Whisper
        toward domain-specific vocabulary.
        """
        parts = []

        people = knowledge_context.get("people", {})
        if people:
            names = [v.get("full_name", k) for k, v in people.items()]
            parts.append(", ".join(names[:10]))

        projects = knowledge_context.get("projects", {})
        if projects:
            parts.append(", ".join(list(projects.keys())[:10]))

        abbreviations = knowledge_context.get("abbreviations", {})
        if abbreviations:
            abbr_parts = [f"{k} ({v})" for k, v in list(abbreviations.items())[:10]]
            parts.append(", ".join(abbr_parts))

        return ". ".join(parts) if parts else ""

    async def health_check(self) -> dict:
        """Return Whisper service health info."""
        return {
            "model_loaded": self.is_model_loaded,
            "model_name": settings.whisper_model,
            "device": settings.whisper_device,
            "compute_type": settings.whisper_compute_type,
            "ffmpeg_available": self.check_ffmpeg(),
            "max_duration_seconds": settings.whisper_max_duration_seconds,
        }


# Global instance
whisper_service = WhisperService()
