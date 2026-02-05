# Whisper Local Integration Plan

## Overview

Integrate OpenAI's Whisper model (running locally on the server) as a Speech-to-Text
frontend for BrainDump Butler. Users record audio in the PWA, the server transcribes it
via a local Whisper instance, and the resulting text enters the existing skill pipeline
(`Intake -> Structure -> Tag -> Link`).

---

## 1. Architecture Decision: Where Whisper Runs

**Decision: Server-side transcription**

```
Browser (PWA)                          Server
+--------------------+                 +------------------------------+
| MediaRecorder API  | -- audio blob ->| POST /api/transcribe         |
| (WebM/Opus or WAV) |                 |   -> WhisperService          |
+--------------------+                 |      (faster-whisper / lib)  |
                                       |   -> text                    |
                                       |   -> Orchestrator pipeline   |
                                       +------------------------------+
```

**Why server-side, not browser-side (WASM/WebGPU):**

| Factor                 | Server-side (local)          | Browser-side (WASM)           |
|------------------------|------------------------------|-------------------------------|
| Model size             | Large/medium models OK       | Only `tiny`/`base` practical  |
| Accuracy               | High (medium/large models)   | Low-medium                    |
| Device independence    | Works on any phone browser   | Needs powerful client device   |
| Startup latency        | Model pre-loaded in memory   | ~30s download + warm-up       |
| Offline PWA support    | No (needs server)            | Yes                           |
| GPU acceleration       | CUDA/ROCm if available       | Limited WebGPU support        |

The server already hosts everything (FastAPI + static PWA). Running Whisper there
keeps clients thin and enables larger, more accurate models.

---

## 2. Whisper Library Choice

### Recommended: `faster-whisper`

```
pip install faster-whisper
```

- Uses CTranslate2 under the hood (4x faster than openai/whisper, ~2x less RAM)
- CPU-only mode works well for `small` and `medium` models
- GPU support via CUDA if available
- Same model quality as original Whisper
- Actively maintained, widely adopted

### Alternative considered:

| Library              | Pros                         | Cons                          |
|----------------------|------------------------------|-------------------------------|
| `openai-whisper`     | Official, simple API         | Slow, high VRAM, PyTorch dep  |
| `whisper.cpp`        | Fastest CPU inference        | C++ FFI, harder to integrate  |
| `whisperX`           | Word-level timestamps        | Heavier deps, overkill here   |

---

## 3. Challenging Cases & Mitigations

### 3.1 Long Audio Recordings (> 5 minutes)

**Problem:** Users may record entire meetings (30-60 min). Whisper processes audio
sequentially; a 30-min recording with `medium` model on CPU can take 10-15 minutes.
The current HTTP request/response pattern has no progress feedback, and the browser
fetch will time out.

**Mitigations:**
- **Chunked upload with progress:** Use a job-based async pattern:
  1. `POST /api/transcribe` returns `{ "job_id": "...", "status": "processing" }`
  2. `GET /api/transcribe/{job_id}` polls for status/progress
  3. Frontend shows a progress bar based on segments transcribed
- **Server-side chunking:** Split audio into ~30s segments, transcribe in parallel
  (if CPU cores allow), then concatenate. `faster-whisper` supports segment-level
  callbacks for progress reporting.
- **Set a configurable max duration** (default: 10 minutes) with clear error messaging.
- **Future:** WebSocket for real-time progress push instead of polling.

### 3.2 Audio Format & Codec Compatibility

**Problem:** `MediaRecorder` across browsers outputs different containers/codecs:
- Chrome/Edge: `audio/webm;codecs=opus`
- Firefox: `audio/ogg;codecs=opus`
- Safari (iOS): `audio/mp4;codecs=aac` (sometimes `audio/wav`)
- Older browsers: May not support MediaRecorder at all

Whisper expects 16kHz mono WAV/PCM input internally.

**Mitigations:**
- **Server-side normalization with `ffmpeg`:** Transcode any input format to 16kHz
  mono WAV before passing to Whisper. `ffmpeg` handles all browser codec variants.
  ```python
  ffmpeg -i input.webm -ar 16000 -ac 1 -f wav output.wav
  ```
- **Depend on `ffmpeg` as a system requirement** (document in setup instructions).
  `faster-whisper` can also accept file paths and uses ffmpeg internally.
- **Frontend: prefer `audio/webm;codecs=opus`** as primary, fall back to whatever
  the browser supports. Send the MIME type in the upload so the server knows what
  it's dealing with.
- **Validate audio on upload:** Check file magic bytes, reject non-audio payloads.

### 3.3 Bilingual / Code-Switching (German + English)

**Problem:** The app is bilingual (DE/EN). Users in German-speaking contexts frequently
mix languages: German sentences with English technical terms, or entire meetings that
switch between languages. Whisper's `language` parameter locks transcription to one
language, and auto-detect picks the dominant language, potentially mangling the other.

**Mitigations:**
- **Default to auto-detect** (`language=None`) which works well when one language
  dominates. Whisper auto-detect is correct ~95% of the time.
- **Let user override** via a language toggle in the recording UI (matching the existing
  `i18n.currentLang` toggle).
- **For heavily mixed audio:** Use `faster-whisper`'s segment-level language detection.
  Each 30s segment gets its own language tag, so `de`->`en`->`de` transitions are
  handled per-segment.
- **Post-processing:** The existing IntakeSkill already handles bilingual content well
  (German prompts with English fallback). The transcribed text feeds directly into the
  same pipeline regardless of detected language.

### 3.4 Server Resource Contention

**Problem:** The server already runs FastAPI + Copilot SDK. Whisper inference is
CPU/GPU intensive. Running `medium` model on CPU uses ~2-3 GB RAM and pins cores at
100% during transcription. Concurrent transcription requests could OOM the server or
starve the API.

**Mitigations:**
- **Single-worker transcription queue:** Use an `asyncio.Semaphore(1)` or a task queue
  to serialize transcription jobs. Only one transcription runs at a time; others queue.
- **Model selection by hardware:**
  | Server spec       | Recommended model | VRAM / RAM    | Real-time factor |
  |-------------------|-------------------|---------------|------------------|
  | CPU, 4GB+ RAM     | `small`           | ~1.5 GB RAM   | ~4x real-time    |
  | CPU, 8GB+ RAM     | `medium`          | ~3 GB RAM     | ~8x real-time    |
  | GPU, 4GB+ VRAM    | `medium`          | ~3 GB VRAM    | ~1x real-time    |
  | GPU, 8GB+ VRAM    | `large-v3`        | ~6 GB VRAM    | ~0.5x real-time  |
- **Lazy model loading:** Load Whisper model on first transcription request, not at
  server startup. This avoids wasting RAM when no one is using voice input.
- **Configurable model via `.env`:**
  ```
  WHISPER_MODEL=small
  WHISPER_DEVICE=auto    # auto, cpu, cuda
  WHISPER_COMPUTE_TYPE=int8  # float16, int8 for reduced memory
  ```
- **Health check integration:** Extend `/health` to report Whisper model status and
  available memory.

### 3.5 Noisy / Low-Quality Audio from Mobile Devices

**Problem:** Users will record from phone microphones in noisy environments (cafes,
open offices, commutes). Mobile browser audio capture quality varies significantly.
Background noise, echo, and low bitrate degrade transcription accuracy.

**Mitigations:**
- **Use Whisper's VAD (Voice Activity Detection) filter:** `faster-whisper` supports
  Silero VAD integration that skips non-speech segments, improving both speed and
  accuracy.
  ```python
  model.transcribe(audio, vad_filter=True, vad_parameters={"min_silence_duration_ms": 500})
  ```
- **Frontend: Use `echoCancellation`, `noiseSuppression`, `autoGainControl`** in
  `getUserMedia` constraints:
  ```javascript
  navigator.mediaDevices.getUserMedia({
      audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 16000
      }
  })
  ```
- **Prompt priming:** Whisper accepts an `initial_prompt` parameter. We can pass
  domain-specific vocabulary (from the knowledge base: project names, people names,
  abbreviations) to bias the model toward expected terms:
  ```python
  initial_prompt = "Meeting with Thomas Müller about Project Alpha, Sprint Planning"
  ```
  This is built dynamically from `knowledge_base.get_full_context()`.

### 3.6 Service Worker & Offline Behavior

**Problem:** The PWA has a service worker (`sw.js`) with network-first caching for
static assets. Audio recording works offline (browser API), but transcription requires
the server. Users might record while offline expecting it to process later.

**Mitigations:**
- **Record-now, transcribe-later pattern:**
  1. Frontend saves audio blob to IndexedDB when offline
  2. Service worker detects when back online
  3. Auto-uploads pending recordings via Background Sync API
  4. User gets notified when transcription completes
- **Phase 1 (simpler):** Disable the record button when offline, show clear messaging.
  Queue-and-sync can be Phase 2.
- **Update `sw.js`:** Add audio blobs to an offline queue cache strategy.

### 3.7 Concurrent Users / Multi-Tenancy

**Problem:** Currently single-user (no auth). If multiple users hit the server
simultaneously with audio uploads, Whisper inference serializes but upload bandwidth
and temp storage accumulate.

**Mitigations:**
- **Max upload size:** Enforce a 50MB limit (FastAPI `UploadFile` size check). That
  covers ~30 min of Opus audio or ~15 min of WAV.
- **Temp file cleanup:** Delete transcoded/temp audio files immediately after
  transcription completes (use `try/finally` or `tempfile.NamedTemporaryFile`).
- **Rate limiting:** Add per-IP rate limiting on `/api/transcribe` (1 concurrent
  request per client). Can use `slowapi` or a simple in-memory tracker.
- **Future:** Add auth before exposing transcription publicly.

### 3.8 Hallucination on Silence / Music / Non-Speech

**Problem:** Whisper is known to hallucinate text when given silence, music, or
non-speech audio. It may produce phantom sentences, repeated phrases, or
nonsensical output.

**Mitigations:**
- **VAD pre-filter** (see 3.5): Skip silent segments entirely.
- **Post-transcription validation:** Check for common hallucination patterns:
  - Repeated phrases (3+ consecutive identical segments)
  - Very low `avg_logprob` or high `no_speech_prob` per segment
  - Filter segments where `no_speech_prob > 0.6`
- **`faster-whisper` exposes these metrics per segment**, so we can filter
  programmatically before concatenating the final transcript.
- **Minimum speech duration:** Reject recordings under 1 second of detected speech.

---

## 4. Implementation Plan

### Phase 1: Core Transcription (MVP)

**Backend changes:**

1. **New config entries** (`backend/config.py`):
   ```python
   # Whisper Configuration
   whisper_model: str = "small"
   whisper_device: str = "auto"
   whisper_compute_type: str = "int8"
   whisper_max_duration_seconds: int = 600  # 10 minutes
   ```

2. **New service** (`backend/services/whisper_service.py`):
   - Lazy-load `faster-whisper` model on first call
   - `transcribe(audio_path, language, initial_prompt) -> TranscriptionResult`
   - `TranscriptionResult` contains: `text`, `language`, `segments[]`, `duration`
   - Semaphore-guarded to prevent concurrent model runs
   - Temp file management with automatic cleanup

3. **New API endpoint** (`backend/api/transcribe.py`):
   ```
   POST /api/transcribe
     Content-Type: multipart/form-data
     Fields: audio (file), language (optional), note_type (optional)
     Returns: { text, language, duration_seconds, confidence }
   ```
   - Accepts audio file via `UploadFile`
   - Validates size, duration
   - Calls WhisperService
   - Returns transcribed text (does NOT auto-process into note pipeline)

4. **New API endpoint** (`backend/api/transcribe.py`):
   ```
   POST /api/transcribe-and-process
     Content-Type: multipart/form-data
     Fields: audio (file), language (optional), note_type (optional), context (optional)
     Returns: Same as POST /api/notes/ (NoteResponse)
   ```
   - Transcribes, then feeds text into the existing `orchestrator.process_note()`
   - One-shot voice-to-note endpoint

5. **Dependencies** (`pyproject.toml`):
   ```toml
   "faster-whisper>=1.0.0",
   ```
   System dependency: `ffmpeg` (document in README)

6. **Register routes** (`backend/main.py`):
   ```python
   from backend.api import transcribe
   app.include_router(transcribe.router, prefix="/api")
   ```

**Frontend changes:**

7. **Recording UI** (`frontend/index.html` + `frontend/static/app.js`):
   - Add a microphone button next to the textarea in the Create tab
   - States: idle -> recording (pulsing red) -> uploading -> done
   - Show recording timer while active
   - Stop button to end recording

8. **Audio capture** (`frontend/static/app.js`):
   ```javascript
   // New AudioRecorder module
   const AudioRecorder = {
       mediaRecorder: null,
       chunks: [],
       startTime: null,

       async start() { ... },
       stop() { ... },  // returns Blob
       getSupported() { ... }  // check browser support
   };
   ```
   - Use `navigator.mediaDevices.getUserMedia()` with noise suppression
   - Collect chunks via `MediaRecorder.ondataavailable`
   - On stop: create Blob, POST to `/api/transcribe`
   - Insert returned text into the textarea (user can review before processing)

9. **i18n additions** (both `en` and `de`):
   ```
   btn_record / btn_stop_recording
   status_recording / status_transcribing / status_transcription_complete
   error_microphone_denied / error_recording_failed / error_transcription_failed
   error_browser_no_recording
   ```

10. **PWA manifest** (`manifest.json`):
    - Microphone permission is requested at runtime by `getUserMedia`, no manifest
      change needed. But document this in README.

### Phase 2: Progress & Long Recordings

11. **Job queue system** (`backend/services/transcription_queue.py`):
    - `POST /api/transcribe` returns job ID immediately for files > threshold
    - `GET /api/transcribe/{job_id}` returns status + progress percentage
    - Progress based on segments transcribed / estimated total segments
    - Frontend polls every 2 seconds, shows progress bar

12. **WebSocket endpoint** (optional, replaces polling):
    ```
    WS /api/ws/transcribe/{job_id}
    ```
    - Push segment-by-segment as they complete
    - Frontend shows live partial transcript as it builds

### Phase 3: Smart Features

13. **Knowledge-base prompt priming:**
    - Before transcription, build an `initial_prompt` from:
      - Recent people names from `knowledge_base.people`
      - Active project names from `knowledge_base.projects`
      - Known abbreviations from `knowledge_base.abbreviations`
    - This biases Whisper toward domain vocabulary

14. **Segment-level confidence display:**
    - Show low-confidence segments highlighted in the textarea
    - User can review/correct before submitting to the note pipeline

15. **Offline recording queue:**
    - Save audio to IndexedDB when offline
    - Background Sync API to auto-upload when connection restored
    - Update service worker with sync handler

---

## 5. File Changes Summary

| File                                      | Change type | Description                                         |
|-------------------------------------------|-------------|-----------------------------------------------------|
| `backend/config.py`                       | Modify      | Add Whisper config fields                           |
| `backend/services/whisper_service.py`     | New         | Whisper transcription service                       |
| `backend/api/transcribe.py`              | New         | Transcription API endpoints                         |
| `backend/main.py`                         | Modify      | Register transcribe router                          |
| `pyproject.toml`                          | Modify      | Add `faster-whisper` dependency                     |
| `frontend/index.html`                     | Modify      | Add microphone button + recording UI                |
| `frontend/static/app.js`                  | Modify      | AudioRecorder module + transcription integration    |
| `frontend/static/style.css`              | Modify      | Recording indicator styles                          |
| `frontend/static/sw.js`                  | Modify      | (Phase 3) Offline audio queue                       |
| `README.md`                               | Modify      | Document ffmpeg requirement + Whisper config        |

---

## 6. Configuration Reference

```env
# .env additions for Whisper
WHISPER_MODEL=small          # tiny, base, small, medium, large-v3
WHISPER_DEVICE=auto          # auto, cpu, cuda
WHISPER_COMPUTE_TYPE=int8    # float16, float32, int8
WHISPER_MAX_DURATION=600     # Max recording duration in seconds
```

---

## 7. System Requirements (additions)

| Requirement      | Minimum              | Recommended            |
|------------------|----------------------|------------------------|
| RAM              | 4 GB (tiny/base)     | 8 GB (medium)          |
| CPU              | 4 cores              | 8+ cores               |
| GPU (optional)   | -                    | NVIDIA 4GB+ VRAM       |
| Disk             | +1 GB for models     | +3 GB for large models |
| Software         | ffmpeg, Python 3.11+ | Same                   |

---

## 8. Testing Strategy

1. **Unit tests** for `WhisperService`:
   - Mock `faster-whisper` model, test transcription flow
   - Test audio format validation
   - Test semaphore behavior (concurrent request handling)
   - Test hallucination filtering logic

2. **Integration tests** for `/api/transcribe`:
   - Upload test WAV file, verify transcript
   - Upload WebM (Opus), verify ffmpeg conversion + transcript
   - Upload oversized file, verify 413 rejection
   - Upload non-audio file, verify 400 rejection

3. **Frontend tests**:
   - MediaRecorder mock tests for AudioRecorder module
   - UI state transitions (idle -> recording -> uploading -> done)
   - Error handling (mic denied, server error)

4. **Manual test matrix**:
   - Chrome (Android + Desktop)
   - Firefox (Desktop)
   - Safari (iOS) -- most likely to have codec issues
   - Edge (Desktop)

---

## 9. Risk Register

| Risk                                   | Likelihood | Impact | Mitigation                          |
|----------------------------------------|-----------|--------|--------------------------------------|
| ffmpeg not installed on server         | Medium    | High   | Check at startup, clear error msg    |
| OOM with large model on small server   | Medium    | High   | Default to `small`, document reqs    |
| Safari MediaRecorder quirks            | High      | Medium | Fallback codec detection, test early |
| Hallucination on bad audio             | Medium    | Medium | VAD filter + confidence thresholds   |
| User expects real-time transcription   | Medium    | Low    | Clear UI feedback on processing time |
| Whisper model download on first run    | Low       | Medium | Document, pre-download in setup      |
