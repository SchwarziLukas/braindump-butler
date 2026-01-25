"""Git Sync API endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.services.git_sync import git_sync

router = APIRouter(prefix="/sync", tags=["sync"])


class RemoteSetup(BaseModel):
    remote_url: str


@router.get("/status")
async def get_sync_status():
    """Get current Git sync status."""
    return git_sync.get_status()


@router.post("/push")
async def push_to_remote():
    """Manually trigger push to remote."""
    if not git_sync.has_remote():
        raise HTTPException(status_code=400, detail="No remote configured")

    success = await git_sync.push()
    if not success:
        raise HTTPException(status_code=500, detail="Push failed")

    return {"success": True, "message": "Pushed to remote"}


@router.post("/pull")
async def pull_from_remote():
    """Pull latest changes from remote."""
    if not git_sync.has_remote():
        raise HTTPException(status_code=400, detail="No remote configured")

    success = git_sync.pull()
    if not success:
        raise HTTPException(status_code=500, detail="Pull failed")

    return {"success": True, "message": "Pulled from remote"}


@router.post("/setup-remote")
async def setup_remote(config: RemoteSetup):
    """Configure the remote repository."""
    git_sync.setup_remote(config.remote_url)
    return {"success": True, "message": f"Remote set to {config.remote_url}"}
