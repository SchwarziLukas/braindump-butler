"""Git Sync Service - Handles automatic commits and pushes to GitHub."""

import asyncio
from datetime import datetime
from pathlib import Path

from git import InvalidGitRepositoryError, Repo
from git.exc import GitCommandError

from backend.config import settings


class GitSyncService:
    """Manages Git operations for the Obsidian vault."""

    def __init__(self, vault_path: Path | None = None):
        self.vault_path = vault_path or settings.vault_path
        self.repo: Repo | None = None
        self._init_repo()

    def _init_repo(self):
        """Initialize or open Git repository."""
        try:
            self.repo = Repo(self.vault_path)
        except InvalidGitRepositoryError:
            # Initialize new repo if doesn't exist
            self.repo = Repo.init(self.vault_path)
            self._setup_gitignore()

        # Auto-configure remote from settings if provided
        if settings.vault_git_remote and not self.has_remote():
            self.setup_remote(settings.vault_git_remote)

    def _setup_gitignore(self):
        """Create .gitignore with sensible defaults."""
        gitignore_path = self.vault_path / ".gitignore"
        if not gitignore_path.exists():
            gitignore_content = """# Obsidian
.obsidian/workspace.json
.obsidian/workspace-mobile.json
.obsidian/plugins/
.obsidian/community-plugins.json
.obsidian/hotkeys.json

# System
.DS_Store
Thumbs.db

# Temporary
*.tmp
*.temp
"""
            gitignore_path.write_text(gitignore_content)
            self.repo.index.add([".gitignore"])
            self.repo.index.commit("Initial setup: add .gitignore")

    def has_remote(self) -> bool:
        """Check if remote is configured."""
        try:
            return len(self.repo.remotes) > 0
        except Exception:
            return False

    def setup_remote(self, remote_url: str):
        """Configure remote repository."""
        if not self.repo:
            return

        try:
            if "origin" in [r.name for r in self.repo.remotes]:
                self.repo.delete_remote("origin")
            self.repo.create_remote("origin", remote_url)
        except GitCommandError as e:
            print(f"Error setting up remote: {e}")

    def commit_note(self, file_path: str, message: str | None = None) -> bool:
        """Stage and commit a note file."""
        if not self.repo:
            return False

        try:
            # Stage the file
            self.repo.index.add([file_path])

            # Also stage .ai folder changes (knowledge base)
            ai_path = self.vault_path / ".ai"
            if ai_path.exists():
                for json_file in ai_path.glob("*.json"):
                    rel_path = json_file.relative_to(self.vault_path)
                    self.repo.index.add([str(rel_path)])

            # Create commit message
            if not message:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
                message = f"Add note: {file_path} ({timestamp})"

            self.repo.index.commit(message)
            return True

        except GitCommandError as e:
            print(f"Git commit error: {e}")
            return False

    async def push(self) -> bool:
        """Push commits to remote."""
        if not self.repo or not self.has_remote():
            return False

        try:
            # Run push in executor to not block
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: self.repo.remote("origin").push())
            return True
        except GitCommandError as e:
            print(f"Git push error: {e}")
            return False

    def get_status(self) -> dict:
        """Get current git status."""
        if not self.repo:
            return {"error": "No repository"}

        return {
            "has_changes": self.repo.is_dirty(),
            "untracked": self.repo.untracked_files,
            "staged": [d.a_path for d in self.repo.index.diff("HEAD")] if self.repo.head.is_valid() else [],
            "branch": self.repo.active_branch.name if self.repo.head.is_valid() else "main",
            "has_remote": self.has_remote(),
            "remote_url": self.repo.remotes.origin.url if self.has_remote() else None,
        }

    def pull(self) -> bool:
        """Pull latest changes from remote."""
        if not self.repo or not self.has_remote():
            return False

        try:
            self.repo.remote("origin").pull()
            return True
        except GitCommandError as e:
            print(f"Git pull error: {e}")
            return False


# Global instance
git_sync = GitSyncService()
