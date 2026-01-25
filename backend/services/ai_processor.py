"""AI Processor - Uses GitHub Copilot SDK for note structuring."""

import json
import re
from datetime import datetime

from backend.config import settings
from backend.knowledge.context import knowledge_base
from backend.models.schemas import AIQuestion, NoteInput, NoteType, ProcessedNote

# Note: github-copilot-sdk import will fail until package is installed
# This is a facade that can work with or without the SDK
try:
    from copilot import CopilotClient
    COPILOT_AVAILABLE = True
except ImportError:
    COPILOT_AVAILABLE = False
    CopilotClient = None


SYSTEM_PROMPT = """You are a note-structuring assistant. Your job is to take raw, unstructured notes and transform them into clean, well-organized Markdown files suitable for an Obsidian vault.

## Your Tasks:
1. **Determine note type**: daily, meeting, idea, project, or general
2. **Create a clear title** from the content
3. **Structure the content** with proper Markdown headings, lists, etc.
4. **Extract tags** - use existing tags when relevant, create new ones sparingly
5. **Identify links** - find references to other notes, projects, or concepts that should be [[linked]]
6. **Ask clarifying questions** if the note is ambiguous

## Output Format (JSON):
{
    "title": "Clear, concise title",
    "note_type": "meeting|daily|idea|project|general",
    "content": "# Title\\n\\nStructured markdown content...",
    "tags": ["tag1", "tag2"],
    "links": ["Related Note", "Project Name"],
    "questions": [
        {"question": "Who attended this meeting?", "field": "attendees", "options": null}
    ]
}

## Rules:
- Use German or English based on the input language
- Keep the original meaning, don't add information
- Tags should be lowercase, hyphenated (e.g., projekt-alpha)
- Only ask questions if truly necessary for structure
- If no questions needed, return empty questions array
"""


class AIProcessor:
    """Processes notes using GitHub Copilot SDK."""

    def __init__(self):
        self._client = None
        self._started = False

    async def _get_client(self):
        """Get or create the Copilot client."""
        if not COPILOT_AVAILABLE:
            return None

        if self._client is None:
            self._client = CopilotClient({
                "cli_path": "copilot",
                "use_stdio": True,
                "auto_start": True,
                "auto_restart": True,
                "log_level": "info",
            })

        if not self._started:
            await self._client.start()
            self._started = True

        return self._client

    async def process_note(self, note_input: NoteInput) -> tuple[ProcessedNote | None, list[AIQuestion]]:
        """Process raw note input and return structured note."""

        # Build context from knowledge base
        context = knowledge_base.get_context_prompt()

        # Build the prompt
        user_prompt = f"""
## Your Knowledge Base:
{context}

## User's Raw Note:
{note_input.content}

{"## Hint: Note type is " + note_input.note_type.value if note_input.note_type else ""}
{"## Additional Context: " + note_input.context if note_input.context else ""}

Please structure this note and return JSON.
"""

        client = await self._get_client()
        if client:
            # Use Copilot SDK
            response = await self._call_copilot(client, user_prompt)
        else:
            # Fallback: basic processing without AI
            response = self._fallback_process(note_input)

        return self._parse_response(response, note_input)

    async def _call_copilot(self, client, prompt: str) -> dict:
        """Call GitHub Copilot SDK using session-based API."""
        import asyncio

        response_content = []
        done = asyncio.Event()

        def handle_event(event):
            """Event handler for assistant messages."""
            event_type = event.type.value if hasattr(event.type, 'value') else str(event.type)

            if event_type == "assistant.message":
                content = getattr(event.data, 'content', '')
                if content:
                    response_content.append(content)
            elif event_type == "assistant.message_delta":
                delta = getattr(event.data, 'delta_content', '')
                if delta:
                    response_content.append(delta)
            elif event_type == "session.idle":
                done.set()

        session = None
        try:
            # Create session
            session = await client.create_session({
                "model": "gpt-4.1",
                "streaming": False,
            })

            # Register event handler
            session.on(handle_event)

            # Build full prompt with system context
            full_prompt = f"""System: {SYSTEM_PROMPT}

User: {prompt}"""

            # Send the prompt
            await session.send({"prompt": full_prompt})

            # Wait for response (with timeout)
            await asyncio.wait_for(done.wait(), timeout=60.0)

            # Parse the response
            full_response = "".join(response_content)
            if full_response:
                return self._parse_json_from_response(full_response)
            return {}

        except asyncio.TimeoutError:
            print("Copilot SDK timeout")
            return {}
        except Exception as e:
            print(f"Copilot SDK error: {e}")
            return {}
        finally:
            if session:
                try:
                    await session.destroy()
                except Exception:
                    pass

    def _parse_json_from_response(self, content: str) -> dict:
        """Parse JSON from AI response, handling markdown code blocks."""
        try:
            return json.loads(content.strip())
        except json.JSONDecodeError:
            pass

        # Handle markdown code blocks
        try:
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0]
                return json.loads(json_str.strip())
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0]
                return json.loads(json_str.strip())
        except (json.JSONDecodeError, IndexError):
            pass

        # Try to find JSON object in content
        try:
            start = content.find("{")
            end = content.rfind("}") + 1
            if start != -1 and end > start:
                return json.loads(content[start:end])
        except json.JSONDecodeError:
            pass

        print(f"Failed to parse JSON from response: {content[:200]}")
        return {}

    def _fallback_process(self, note_input: NoteInput) -> dict:
        """Fallback processing when Copilot SDK is not available."""
        content = note_input.content.strip()
        lines = content.split("\n")

        # Simple title extraction
        title = lines[0][:50] if lines else "Untitled Note"
        title = re.sub(r"[#\-*]", "", title).strip()

        # Simple tag extraction (words starting with #)
        tags = re.findall(r"#(\w+)", content)

        # Determine note type
        note_type = note_input.note_type or NoteType.GENERAL
        if not note_input.note_type:
            content_lower = content.lower()
            if any(w in content_lower for w in ["meeting", "besprechung", "call", "teilnehmer"]):
                note_type = NoteType.MEETING
            elif any(w in content_lower for w in ["idee", "idea", "könnte", "maybe", "vielleicht"]):
                note_type = NoteType.IDEA
            elif any(w in content_lower for w in ["projekt", "project", "milestone", "deadline"]):
                note_type = NoteType.PROJECT

        # Format content
        formatted = f"# {title}\n\n{content}"
        if tags:
            formatted += "\n\n---\nTags: " + " ".join(f"#{t}" for t in tags)

        return {
            "title": title,
            "note_type": note_type.value,
            "content": formatted,
            "tags": tags,
            "links": [],
            "questions": [],
        }

    def _parse_response(
        self, response: dict, original: NoteInput
    ) -> tuple[ProcessedNote | None, list[AIQuestion]]:
        """Parse AI response into ProcessedNote and questions."""

        if not response:
            return None, []

        # Extract questions
        questions = [
            AIQuestion(
                question=q.get("question", ""),
                options=q.get("options"),
                field=q.get("field", "unknown"),
            )
            for q in response.get("questions", [])
            if q.get("question")
        ]

        # Determine file path
        note_type = NoteType(response.get("note_type", "general"))
        date_str = datetime.now().strftime("%Y-%m-%d")
        title_slug = re.sub(r"[^\w\s-]", "", response.get("title", "note")).strip()
        title_slug = re.sub(r"[\s]+", "-", title_slug).lower()[:50]

        type_folders = {
            NoteType.DAILY: "daily",
            NoteType.MEETING: "meetings",
            NoteType.IDEA: "ideas",
            NoteType.PROJECT: "projects",
            NoteType.GENERAL: "",
        }
        folder = type_folders.get(note_type, "")
        file_path = f"{folder}/{date_str}-{title_slug}.md" if folder else f"{date_str}-{title_slug}.md"

        # Build ProcessedNote
        note = ProcessedNote(
            title=response.get("title", "Untitled"),
            content=response.get("content", original.content),
            note_type=note_type,
            tags=response.get("tags", []),
            links=response.get("links", []),
            file_path=file_path,
        )

        # Update knowledge base with new tags
        knowledge_base.update_from_note(note.tags)

        return note, questions


# Global instance
ai_processor = AIProcessor()
