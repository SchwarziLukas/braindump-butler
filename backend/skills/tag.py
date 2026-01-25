"""Tag Skill - Extract and suggest tags with Knowledge Base awareness."""

import re
from typing import Any

from backend.skills.base import BaseSkill, SkillResult, SkillStatus


class TagSkill(BaseSkill):
    """
    Extract relevant tags from structured note.
    Cross-references with Knowledge Base to prefer existing tags.
    Suggests new tags sparingly and with descriptions.
    """

    name = "tag"
    description = "Extract and suggest tags with KB awareness"
    required = True

    @property
    def system_prompt(self) -> str:
        return """Du bist ein Tag-Experte für Obsidian. Extrahiere relevante Tags aus Notizen.

Antworte NUR mit JSON:
{
    "tags": [
        {"tag": "projekt-alpha", "source": "knowledge_base", "confidence": 0.95},
        {"tag": "meeting", "source": "extracted", "confidence": 0.9}
    ],
    "new_tags_to_learn": [
        {"tag": "sprint-planning", "description": "Sprint Planning Meetings im Scrum-Prozess"}
    ]
}

Regeln:
- Tags sind lowercase, Bindestriche statt Leerzeichen
- Bevorzuge IMMER existierende Tags aus der Knowledge Base
- source: "knowledge_base" wenn Tag bekannt, "extracted" wenn aus Text, "inferred" wenn abgeleitet
- new_tags_to_learn: NUR für wirklich neue, wiederkehrend nützliche Konzepte
- Max 5-7 Tags pro Notiz
- Keine generischen Tags wie "notiz", "text", "wichtig"
- Hierarchische Tags erlaubt: person/müller, projekt/alpha"""

    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """Extract tags from structured note."""
        structured_content = context.get("structured_content", "")
        intake_data = context.get("intake_data", {})
        known_tags = context.get("known_tags", {})

        note_type = intake_data.get("note_type", "general")

        # Format known tags for context
        known_tags_str = ""
        if known_tags:
            known_tags_str = "Bekannte Tags:\n"
            for tag, info in list(known_tags.items())[:50]:  # Limit for token efficiency
                desc = info.get("description", "")
                known_tags_str += f"- #{tag}: {desc}\n"

        user_prompt = f"""Extrahiere Tags für diese {note_type}-Notiz:

{known_tags_str}

---
{structured_content[:2000]}
---

Bevorzuge existierende Tags wo passend."""

        result = await self._call_ai(user_prompt)

        if result and "tags" in result:
            return SkillResult(
                status=SkillStatus.SUCCESS,
                data={
                    "tags": result.get("tags", []),
                    "new_tags_to_learn": result.get("new_tags_to_learn", []),
                },
                tokens_used=self._estimate_tokens(self.system_prompt + user_prompt),
            )

        return self.fallback(context)

    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """Rule-based tag extraction."""
        structured_content = context.get("structured_content", "")
        intake_data = context.get("intake_data", {})
        known_tags = context.get("known_tags", {})

        note_type = intake_data.get("note_type", "general")
        content_lower = structured_content.lower()

        tags = []
        new_tags = []

        # Always add note type as tag
        tags.append({
            "tag": note_type,
            "source": "inferred",
            "confidence": 1.0,
        })

        # Extract explicit hashtags from content
        explicit_tags = re.findall(r"#([\w\-/]+)", structured_content)
        for tag in explicit_tags:
            tag_lower = tag.lower()
            source = "knowledge_base" if tag_lower in known_tags else "extracted"
            tags.append({
                "tag": tag_lower,
                "source": source,
                "confidence": 0.95,
            })

        # Match against known tags
        for known_tag, info in known_tags.items():
            if known_tag in content_lower or known_tag.replace("-", " ") in content_lower:
                if not any(t["tag"] == known_tag for t in tags):
                    tags.append({
                        "tag": known_tag,
                        "source": "knowledge_base",
                        "confidence": 0.8,
                    })

        # Extract potential new tags from capitalized words (likely names/projects)
        potential_names = re.findall(r"\b([A-ZÄÖÜ][a-zäöüß]+(?:\s+[A-ZÄÖÜ][a-zäöüß]+)?)\b", structured_content)
        for name in potential_names[:5]:  # Limit
            tag_candidate = name.lower().replace(" ", "-")
            if len(tag_candidate) > 2 and tag_candidate not in known_tags:
                if not any(t["tag"] == tag_candidate for t in tags):
                    # Check if it looks like a person or project
                    if any(kw in content_lower for kw in ["herr", "frau", "mr", "ms", "mit", "team"]):
                        new_tags.append({
                            "tag": f"person/{tag_candidate}",
                            "description": f"Person: {name}",
                        })

        # Date-based tags
        from datetime import datetime
        now = datetime.now()
        tags.append({
            "tag": f"y{now.year}",
            "source": "inferred",
            "confidence": 1.0,
        })

        if note_type == "meeting":
            # Quarter tag for meetings
            quarter = (now.month - 1) // 3 + 1
            tags.append({
                "tag": f"q{quarter}-{now.year}",
                "source": "inferred",
                "confidence": 0.9,
            })

        # Deduplicate and limit
        seen = set()
        unique_tags = []
        for tag in tags:
            if tag["tag"] not in seen:
                seen.add(tag["tag"])
                unique_tags.append(tag)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "tags": unique_tags[:7],
                "new_tags_to_learn": new_tags[:3],
            },
        )
