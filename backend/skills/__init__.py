"""Skills module - Modular AI capabilities for note processing."""

from backend.skills.base import BaseSkill, SkillResult, SkillError
from backend.skills.intake import IntakeSkill
from backend.skills.structure import StructureSkill
from backend.skills.tag import TagSkill
from backend.skills.link import LinkSkill
from backend.skills.clarify import ClarifySkill
from backend.skills.refine import RefineSkill
from backend.skills.orchestrator import SkillOrchestrator

__all__ = [
    "BaseSkill",
    "SkillResult",
    "SkillError",
    "IntakeSkill",
    "StructureSkill",
    "TagSkill",
    "LinkSkill",
    "ClarifySkill",
    "RefineSkill",
    "SkillOrchestrator",
]
