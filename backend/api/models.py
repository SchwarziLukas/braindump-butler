"""API endpoints for AI model management."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.skills.base import copilot_manager

router = APIRouter(prefix="/api/models", tags=["models"])


class ModelInfo(BaseModel):
    """Model information."""

    id: str
    name: str
    description: str
    speed: str


class AvailableModelsResponse(BaseModel):
    """Response for available models."""

    models: list[ModelInfo]
    default_model: str


@router.get("/", response_model=AvailableModelsResponse)
async def list_available_models():
    """
    Get list of available AI models.

    Returns:
        List of available models with metadata
    """
    models_dict = await copilot_manager.get_available_models()

    models = [
        ModelInfo(
            id=model_id,
            name=info["name"],
            description=info.get("description", ""),
            speed=info.get("speed", "unknown"),
        )
        for model_id, info in models_dict.items()
    ]

    return AvailableModelsResponse(models=models, default_model="gpt-4.1")


@router.get("/validate/{model_id}")
async def validate_model(model_id: str):
    """
    Check if a specific model is available.

    Args:
        model_id: The model identifier to validate

    Returns:
        Validation status
    """
    is_available = await copilot_manager.is_model_available(model_id)

    if not is_available:
        raise HTTPException(
            status_code=404, detail=f"Model '{model_id}' is not available"
        )

    return {"model": model_id, "available": True}
