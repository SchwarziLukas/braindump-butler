"""BrainDump Butler - AI-powered note-taking with Obsidian integration."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api import knowledge, models, notes, refine, sync, templates, transcribe
from backend.config import settings
from backend.services.template_service import template_service

app = FastAPI(
    title="BrainDump Butler",
    description="AI-powered note-taking assistant with Obsidian integration",
    version="0.1.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    # Initialize builtin templates (only if they don't exist yet)
    await template_service.initialize_builtin_templates(force=False)
    print("[App] Startup complete - builtin templates initialized")


# API routes
app.include_router(notes.router, prefix="/api")
app.include_router(sync.router, prefix="/api")
app.include_router(knowledge.router, prefix="/api")
app.include_router(refine.router, prefix="/api")
app.include_router(templates.router, prefix="/api")
app.include_router(transcribe.router, prefix="/api")
app.include_router(models.router)

# Static files (frontend)
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=frontend_path / "static"), name="static")


@app.get("/")
async def root():
    """Serve the frontend."""
    index_path = frontend_path / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "BrainDump Butler API", "docs": "/docs"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    from backend.services.whisper_service import whisper_service
    from backend.skills.base import copilot_manager

    copilot_status = await copilot_manager.health_check()
    whisper_status = await whisper_service.health_check()

    return {
        "status": "healthy" if copilot_status["healthy"] else "degraded",
        "vault_path": str(settings.vault_path),
        "copilot": copilot_status,
        "whisper": whisper_status,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
