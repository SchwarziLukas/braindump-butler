"""Knowledge Base API endpoints."""

from fastapi import APIRouter
from pydantic import BaseModel

from backend.knowledge.context import knowledge_base

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class TagInput(BaseModel):
    tag: str
    description: str = ""
    related: list[str] = []


class ProjectInput(BaseModel):
    name: str
    description: str = ""


class PersonInput(BaseModel):
    short_name: str
    full_name: str = ""
    context: str = ""


class AbbreviationInput(BaseModel):
    abbr: str
    meaning: str


@router.get("/")
async def get_knowledge():
    """Get the full knowledge base."""
    return knowledge_base.get_full_context()


@router.get("/context")
async def get_context_prompt():
    """Get the knowledge base formatted as a prompt."""
    return {"prompt": knowledge_base.get_context_prompt()}


@router.post("/tags")
async def add_tag(tag_input: TagInput):
    """Add or update a tag in the knowledge base."""
    knowledge_base.add_tag(tag_input.tag, tag_input.description, tag_input.related)
    return {"success": True, "tag": tag_input.tag}


@router.post("/projects")
async def add_project(project_input: ProjectInput):
    """Add or update a project."""
    knowledge_base.add_project(project_input.name, project_input.description)
    return {"success": True, "project": project_input.name}


@router.post("/people")
async def add_person(person_input: PersonInput):
    """Add or update a person."""
    knowledge_base.add_person(
        person_input.short_name, person_input.full_name, person_input.context
    )
    return {"success": True, "person": person_input.short_name}


@router.post("/abbreviations")
async def add_abbreviation(abbr_input: AbbreviationInput):
    """Add an abbreviation."""
    knowledge_base.add_abbreviation(abbr_input.abbr, abbr_input.meaning)
    return {"success": True, "abbreviation": abbr_input.abbr}
