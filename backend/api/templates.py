"""Template API endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.services.template_service import template_service
from backend.skills.template import template_skill, template_refine_skill

router = APIRouter(prefix="/templates", tags=["templates"])


class TemplateGenerateRequest(BaseModel):
    """Request to generate a new template."""

    description: str = Field(..., min_length=10, description="Description of what the template should do")
    note_type: str = Field("general", description="Type: meeting, daily, idea, project, general")
    language: str = Field("de", description="Language: de, en")


class TemplateRefineRequest(BaseModel):
    """Request to refine an existing template."""

    template_id: str = Field(..., description="ID of template to refine")
    feedback: str = Field(..., min_length=5, description="What to change or improve")


class TemplateSaveRequest(BaseModel):
    """Request to save a template."""

    template: dict = Field(..., description="Template data to save")


@router.get("/")
async def list_templates(language: str | None = None):
    """List all available templates, optionally filtered by language."""
    templates = template_service.get_all_templates(language)

    return {
        "count": len(templates),
        "templates": [
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "note_type": t.note_type,
                "builtin": t.builtin,
                "tags": t.tags,
            }
            for t in templates
        ],
    }


@router.get("/{template_id}")
async def get_template(template_id: str):
    """Get a specific template by ID."""
    template = template_service.get_template(template_id)

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    return {
        "template": template.to_dict(),
        "preview": template.render(),
    }


@router.get("/{template_id}/preview")
async def preview_template(template_id: str, title: str = "Example Title"):
    """Preview a template with sample variables."""
    template = template_service.get_template(template_id)

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    sample_variables = {
        "title": title,
        "attendees": "Max, Maria, Thomas",
        "project": "Example Project",
        "owner": "John Doe",
        "deadline": "2026-02-15",
    }

    return {
        "template_id": template_id,
        "rendered": template.render(sample_variables),
        "variables": template.variables,
    }


@router.post("/generate")
async def generate_template(request: TemplateGenerateRequest):
    """Generate a new template using AI."""
    result = await template_skill.run({
        "description": request.description,
        "note_type": request.note_type,
        "language": request.language,
    })

    if not result.success:
        raise HTTPException(status_code=500, detail=result.error or "Failed to generate template")

    return {
        "success": True,
        "template": result.data.get("template"),
        "preview": result.data.get("preview"),
        "fallback_used": result.fallback_used,
    }


@router.post("/refine")
async def refine_template(request: TemplateRefineRequest):
    """Refine an existing template based on feedback."""
    current_template = template_service.get_template(request.template_id)

    if not current_template:
        raise HTTPException(status_code=404, detail="Template not found")

    result = await template_refine_skill.run({
        "current_template": current_template.to_dict(),
        "feedback": request.feedback,
    })

    if not result.success:
        raise HTTPException(status_code=500, detail=result.error or "Failed to refine template")

    return {
        "success": True,
        "template": result.data.get("template"),
        "preview": result.data.get("preview"),
        "changes": result.data.get("changes"),
        "fallback_used": result.fallback_used,
    }


@router.post("/save")
async def save_template(request: TemplateSaveRequest):
    """Save a generated or refined template."""
    from backend.services.template_service import Template

    template = Template(request.template)

    # Don't allow overwriting builtin templates
    existing = template_service.get_template(template.id)
    if existing and existing.builtin:
        raise HTTPException(
            status_code=400,
            detail="Cannot overwrite builtin template. Change the ID first.",
        )

    success = template_service.save_template(template)

    if not success:
        raise HTTPException(status_code=500, detail="Failed to save template")

    return {
        "success": True,
        "template_id": template.id,
        "message": f"Template '{template.name}' saved successfully",
    }


@router.delete("/{template_id}")
async def delete_template(template_id: str):
    """Delete a custom template (not builtin)."""
    template = template_service.get_template(template_id)

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    if template.builtin:
        raise HTTPException(status_code=400, detail="Cannot delete builtin template")

    success = template_service.delete_template(template_id)

    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete template")

    return {
        "success": True,
        "message": f"Template '{template_id}' deleted",
    }


@router.get("/types/{note_type}")
async def get_templates_by_type(note_type: str):
    """Get all templates for a specific note type."""
    templates = template_service.get_templates_by_type(note_type)

    return {
        "note_type": note_type,
        "count": len(templates),
        "templates": [
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "builtin": t.builtin,
            }
            for t in templates
        ],
    }
