from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # GitHub Copilot SDK (Optional - uses gh auth if not set)
    github_token: str | None = None

    # Vault Configuration
    vault_path: Path = Path("./vault")

    # Git Sync (all optional - local commits always work)
    vault_git_remote: str | None = None  # Remote URL (optional)
    vault_auto_push: bool = False  # Opt-in: push after each note

    # Whisper Configuration
    whisper_model: str = "small"
    whisper_device: str = "auto"  # auto, cpu, cuda
    whisper_compute_type: str = "int8"  # float16, float32, int8
    whisper_max_duration_seconds: int = 600  # 10 minutes

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


settings = Settings()
