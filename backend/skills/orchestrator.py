"""Skill Orchestrator - Coordinates skill execution with smart chaining."""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from backend.knowledge.context import knowledge_base
from backend.services.vault_index import vault_index
from backend.skills.base import SkillResult, SkillStatus
from backend.skills.intake import IntakeSkill
from backend.skills.structure import StructureSkill
from backend.skills.tag import TagSkill
from backend.skills.link import LinkSkill
from backend.skills.clarify import ClarifySkill
from backend.skills.refine import RefineSkill


@dataclass
class ProcessingResult:
    """Final result from the skill orchestrator."""

    success: bool
    title: str = ""
    content: str = ""
    note_type: str = "general"
    tags: list[dict] = field(default_factory=list)
    links: list[dict] = field(default_factory=list)
    file_path: str = ""

    # Metadata
    needs_clarification: bool = False
    clarification_questions: list[dict] = field(default_factory=list)
    new_tags_to_learn: list[dict] = field(default_factory=list)
    potential_new_notes: list[dict] = field(default_factory=list)

    # Execution info
    skills_executed: list[str] = field(default_factory=list)
    fallbacks_used: list[str] = field(default_factory=list)
    total_tokens: int = 0
    total_time_ms: int = 0
    errors: list[str] = field(default_factory=list)


class SkillOrchestrator:
    """
    Orchestrates skill execution with:
    - Fixed core pipeline: Intake → Structure → Tag → Link
    - Optional skills: Clarify (when needed), Refine (on demand)
    - Parallel execution where possible (Tag + Link)
    - Graceful fallbacks on failures
    """

    def __init__(self):
        # Core skills (always run)
        self.intake = IntakeSkill()
        self.structure = StructureSkill()
        self.tag = TagSkill()
        self.link = LinkSkill()

        # Optional skills
        self.clarify = ClarifySkill()
        self.refine = RefineSkill()

    async def process_note(
        self,
        raw_content: str,
        note_type_hint: str | None = None,
        additional_context: str | None = None,
        clarify_answers: dict | None = None,
        skip_clarification: bool = False,
        language: str | None = None,
    ) -> ProcessingResult:
        """
        Process a raw note through the skill pipeline.

        Args:
            raw_content: The raw note text
            note_type_hint: Optional user hint for note type
            additional_context: Optional context (e.g., meeting name)
            clarify_answers: Answers to previous clarification questions
            skip_clarification: If True, skip clarification even if needed

        Returns:
            ProcessingResult with processed note and metadata
        """
        start_time = datetime.now()
        result = ProcessingResult(success=False)

        # Prepare shared context
        kb = knowledge_base.get_full_context()
        vi = vault_index.get_all_notes()

        # Enrich content with additional context if provided
        enriched_content = raw_content
        if additional_context:
            enriched_content = f"{additional_context}\n\n{raw_content}"

        # ============================================================
        # PHASE 1: INTAKE (always first, sequential)
        # ============================================================
        intake_result = await self.intake.run({
            "raw_content": enriched_content,
            "note_type_hint": note_type_hint,
            "language": language,
        })

        result.skills_executed.append("intake")
        result.total_tokens += intake_result.tokens_used

        if intake_result.fallback_used:
            result.fallbacks_used.append("intake")

        if not intake_result.success:
            result.errors.append(f"Intake failed: {intake_result.error}")
            # Can't continue without intake
            return self._finalize_result(result, start_time)

        intake_data = intake_result.data
        result.note_type = intake_data.get("note_type", "general")

        # ============================================================
        # PHASE 2: CLARIFICATION (optional, based on intake)
        # ============================================================
        if (
            intake_data.get("needs_clarification", False)
            and not skip_clarification
            and not clarify_answers
        ):
            clarify_result = await self.clarify.run({
                "raw_content": enriched_content,
                "intake_data": intake_data,
                "knowledge_base": kb,
            })

            result.skills_executed.append("clarify")
            result.total_tokens += clarify_result.tokens_used

            if clarify_result.success and clarify_result.data.get("questions"):
                result.needs_clarification = True
                result.clarification_questions = clarify_result.data["questions"]
                # Return early - need user input
                return self._finalize_result(result, start_time)

        # ============================================================
        # PHASE 3: STRUCTURE (sequential, depends on intake)
        # ============================================================
        structure_result = await self.structure.run({
            "raw_content": enriched_content,
            "intake_data": intake_data,
            "clarify_answers": clarify_answers or {},
        })

        result.skills_executed.append("structure")
        result.total_tokens += structure_result.tokens_used

        if structure_result.fallback_used:
            result.fallbacks_used.append("structure")

        if not structure_result.success:
            result.errors.append(f"Structure failed: {structure_result.error}")
            # Use raw content as fallback
            structured_content = f"# Note\n\n{raw_content}"
            result.title = "Untitled Note"
            short_slug = ""
        else:
            structured_content = structure_result.data.get("content", raw_content)
            result.title = structure_result.data.get("title", "Untitled")
            short_slug = structure_result.data.get("short_slug", "")
            result.content = structured_content

        # ============================================================
        # PHASE 4: TAG + LINK (parallel, both depend on structure)
        # ============================================================
        tag_context = {
            "structured_content": structured_content,
            "intake_data": intake_data,
            "known_tags": kb.get("tags", {}),
        }

        link_context = {
            "structured_content": structured_content,
            "knowledge_base": kb,
            "vault_index": vi,
        }

        # Run in parallel
        tag_result, link_result = await asyncio.gather(
            self.tag.run(tag_context),
            self.link.run(link_context),
        )

        # Process tag results
        result.skills_executed.append("tag")
        result.total_tokens += tag_result.tokens_used

        if tag_result.fallback_used:
            result.fallbacks_used.append("tag")

        if tag_result.success:
            result.tags = tag_result.data.get("tags", [])
            result.new_tags_to_learn = tag_result.data.get("new_tags_to_learn", [])

        # Process link results
        result.skills_executed.append("link")
        result.total_tokens += link_result.tokens_used

        if link_result.fallback_used:
            result.fallbacks_used.append("link")

        if link_result.success:
            result.links = link_result.data.get("links", [])
            result.potential_new_notes = link_result.data.get("potential_new_notes", [])

        # ============================================================
        # PHASE 5: FINALIZE
        # ============================================================
        # Apply links to content
        result.content = self._apply_links(structured_content, result.links)

        # Generate file path using short_slug if available
        result.file_path = self._generate_file_path(
            result.title,
            result.note_type,
            short_slug,
        )

        # Update knowledge base with new tags
        for tag_info in result.tags:
            tag = tag_info.get("tag", "")
            if tag and tag_info.get("source") != "knowledge_base":
                knowledge_base.add_tag(tag)

        for new_tag in result.new_tags_to_learn:
            knowledge_base.add_tag(
                new_tag.get("tag", ""),
                new_tag.get("description", ""),
            )

        result.success = True
        return self._finalize_result(result, start_time)

    async def start_refine_session(
        self,
        structured_content: str,
        intake_data: dict,
        mode: str = "probe",
    ) -> SkillResult:
        """
        Start an interactive refine session.

        Args:
            structured_content: The processed note content
            intake_data: Data from intake skill
            mode: "probe" (ask questions), "extract" (get items), "improve" (suggestions)
        """
        return await self.refine.run({
            "mode": mode,
            "structured_content": structured_content,
            "intake_data": intake_data,
            "conversation_history": [],
        })

    async def continue_refine(
        self,
        structured_content: str,
        intake_data: dict,
        user_response: str,
        conversation_history: list[dict],
        mode: str = "probe",
    ) -> SkillResult:
        """Continue an existing refine session."""
        # Add user response to history
        updated_history = conversation_history + [
            {"role": "user", "content": user_response}
        ]

        return await self.refine.run({
            "mode": mode,
            "structured_content": structured_content,
            "intake_data": intake_data,
            "conversation_history": updated_history,
            "instruction": user_response,
        })

    def _apply_links(self, content: str, links: list[dict]) -> str:
        """Apply wiki-links to content."""
        result = content

        for link_info in links:
            original = link_info.get("original_text", "")
            link = link_info.get("link", "")

            if original and link:
                # Simple replacement (case-insensitive, first occurrence)
                import re
                pattern = re.compile(re.escape(original), re.IGNORECASE)
                result = pattern.sub(link, result, count=1)

        return result

    def _generate_file_path(self, title: str, note_type: str, short_slug: str = "") -> str:
        """Generate file path for the note using short_slug for concise filenames."""
        import re

        # Use short_slug if provided, otherwise fallback to title-based slug
        if short_slug:
            # Clean the short_slug (should already be clean, but ensure safety)
            slug = re.sub(r"[^\w\s-]", "", short_slug).strip()
            slug = re.sub(r"[\s]+", "-", slug).lower()[:25]
        else:
            # Fallback: create short slug from title (first 3 significant words)
            stopwords = {"der", "die", "das", "und", "mit", "für", "von", "zu",
                        "the", "a", "an", "and", "or", "with", "for", "from"}
            words = re.sub(r"[^\w\s]", "", title.lower()).split()
            significant = [w for w in words if w not in stopwords and len(w) > 2][:3]
            slug = "-".join(significant)[:25] or "notiz"

        date_str = datetime.now().strftime("%Y-%m-%d")

        # Map note types to folders
        type_folders = {
            "daily": "daily",
            "meeting": "meetings",
            "idea": "ideas",
            "project": "projects",
            "general": "",
        }

        folder = type_folders.get(note_type, "")

        if folder:
            return f"{folder}/{date_str}-{slug}.md"
        return f"{date_str}-{slug}.md"

    def _finalize_result(self, result: ProcessingResult, start_time: datetime) -> ProcessingResult:
        """Finalize the result with timing info."""
        result.total_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        return result


# Global instance
orchestrator = SkillOrchestrator()
