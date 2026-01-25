"""Base Skill class - Foundation for all AI skills using GitHub Copilot SDK."""

import asyncio
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable

from backend.config import settings


class SkillStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    FALLBACK = "fallback"
    SKIPPED = "skipped"


@dataclass
class SkillResult:
    """Result from a skill execution."""

    status: SkillStatus
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    fallback_used: bool = False
    execution_time_ms: int = 0
    tokens_used: int = 0

    @property
    def success(self) -> bool:
        return self.status in (SkillStatus.SUCCESS, SkillStatus.FALLBACK)


class SkillError(Exception):
    """Exception raised when a skill fails."""

    def __init__(self, skill_name: str, message: str, recoverable: bool = True):
        self.skill_name = skill_name
        self.message = message
        self.recoverable = recoverable
        super().__init__(f"[{skill_name}] {message}")


class CopilotClientManager:
    """
    Singleton manager for Copilot SDK client.

    Manages client lifecycle and provides shared access across skills.
    """

    _instance = None
    _client = None
    _started = False
    _last_error = None  # Track last error for diagnostics
    _quota_exceeded = False  # Track quota status

    # Hardcoded list of available models (SDK has no list_models() method)
    # This will be updated when SDK adds native model listing support
    AVAILABLE_MODELS = {
        "gpt-4.1": {
            "name": "GPT-4.1 (Standard)",
            "description": "Ausgewogenes Modell für die meisten Aufgaben",
            "speed": "standard"
        },
        "gpt-4o": {
            "name": "GPT-4o (Optimiert)",
            "description": "Optimierte Variante mit besserem Preis-Leistungs-Verhältnis",
            "speed": "optimized"
        },
        "gpt-4-turbo": {
            "name": "GPT-4 Turbo (Schnell)",
            "description": "Schnellere Variante für einfachere Aufgaben",
            "speed": "fast"
        },
        "gpt-3.5-turbo": {
            "name": "GPT-3.5 Turbo (Sehr schnell)",
            "description": "Sehr schnell, gut für einfache Strukturierungen",
            "speed": "very_fast"
        },
    }

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def get_client(self):
        """Get or create the Copilot client."""
        if self._client is None:
            try:
                from copilot import CopilotClient
                self._client = CopilotClient({
                    "cli_path": "copilot",
                    "use_stdio": True,
                    "auto_start": True,
                    "auto_restart": True,
                    "log_level": "info",
                })
            except ImportError:
                print("[CopilotClientManager] github-copilot-sdk not installed (pip install github-copilot-sdk)")
                return None

        if not self._started and self._client:
            try:
                await self._client.start()
                self._started = True
            except Exception as e:
                print(f"[CopilotClientManager] Failed to start client: {e}")
                return None

        return self._client

    async def get_available_models(self) -> dict[str, dict]:
        """
        Get available models.

        NOTE: GitHub Copilot SDK doesn't provide a list_models() method,
        so we maintain a hardcoded list. This will be updated when SDK
        adds native model listing support.
        """
        client = await self.get_client()
        if not client:
            return {}

        # Future: If SDK adds list_models() method
        # try:
        #     if hasattr(client, 'list_models'):
        #         return await client.list_models()
        # except Exception as e:
        #     print(f"Could not fetch models from SDK: {e}")

        # For now: Return hardcoded list
        return self.AVAILABLE_MODELS

    async def is_model_available(self, model: str) -> bool:
        """Check if a model is available."""
        models = await self.get_available_models()
        return model in models

    async def stop(self):
        """Stop the client."""
        if self._client and self._started:
            try:
                await self._client.stop()
                self._started = False
            except Exception as e:
                print(f"[CopilotClientManager] Failed to stop client: {e}")

    def set_error(self, error_type: str, message: str):
        """Track the last error for diagnostics."""
        self._last_error = {"type": error_type, "message": message}
        if error_type == "quota_exceeded":
            self._quota_exceeded = True

    def clear_error(self):
        """Clear error state (e.g., after successful call)."""
        self._last_error = None

    def get_status(self) -> dict:
        """Get current status of the Copilot client."""
        return {
            "client_initialized": self._client is not None,
            "client_started": self._started,
            "quota_exceeded": self._quota_exceeded,
            "last_error": self._last_error,
            "sdk_available": self._check_sdk_available(),
        }

    def _check_sdk_available(self) -> bool:
        """Check if the Copilot SDK is installed."""
        try:
            from copilot import CopilotClient
            return True
        except ImportError:
            return False

    async def health_check(self) -> dict:
        """
        Perform a health check on the Copilot service.

        Returns status dict with availability info.
        """
        result = {
            "healthy": False,
            "sdk_installed": self._check_sdk_available(),
            "client_started": False,
            "quota_available": None,
            "error": None,
        }

        if not result["sdk_installed"]:
            result["error"] = "github-copilot-sdk not installed"
            return result

        try:
            client = await self.get_client()
            if not client:
                result["error"] = "Failed to initialize Copilot client"
                return result

            result["client_started"] = self._started

            # If we previously detected quota exceeded, report it
            if self._quota_exceeded:
                result["quota_available"] = False
                result["error"] = "Quota exceeded - upgrade at https://github.com/features/copilot/plans"
                return result

            result["healthy"] = True
            result["quota_available"] = True

        except Exception as e:
            result["error"] = str(e)

        return result


# Global client manager
copilot_manager = CopilotClientManager()


class BaseSkill(ABC):
    """
    Abstract base class for all skills.

    Each skill should:
    - Have a focused, single responsibility
    - Define its own minimal context/prompt
    - Implement fallback behavior
    - Return structured SkillResult

    Uses GitHub Copilot SDK with event-based messaging pattern.
    """

    name: str = "base_skill"
    description: str = "Base skill"
    required: bool = True  # If False, can be skipped on failure
    model: str = "gpt-4.1"  # Default model, can be overridden

    def __init__(self):
        self.manager = copilot_manager

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """The system prompt for this skill. Should be minimal and focused."""
        pass

    @abstractmethod
    async def execute(self, context: dict[str, Any]) -> SkillResult:
        """
        Execute the skill with given context.

        Args:
            context: Dictionary containing all inputs needed for this skill

        Returns:
            SkillResult with status and data
        """
        pass

    @abstractmethod
    def fallback(self, context: dict[str, Any]) -> SkillResult:
        """
        Fallback logic when AI is unavailable or fails.

        Should provide basic functionality without AI.
        """
        pass

    async def run(self, context: dict[str, Any]) -> SkillResult:
        """
        Run the skill with error handling and fallback.

        This is the main entry point - handles errors gracefully.
        """
        start_time = datetime.now()

        try:
            result = await self.execute(context)
            result.execution_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
            return result

        except Exception as e:
            # Log the error
            print(f"[{self.name}] Error: {e}")

            # Try fallback
            try:
                result = self.fallback(context)
                result.fallback_used = True
                result.status = SkillStatus.FALLBACK
                result.execution_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
                return result

            except Exception as fallback_error:
                return SkillResult(
                    status=SkillStatus.FAILED,
                    error=f"Skill and fallback failed: {e} / {fallback_error}",
                    execution_time_ms=int((datetime.now() - start_time).total_seconds() * 1000),
                )

    async def _call_ai(self, user_prompt: str, response_format: str = "json") -> dict | str | None:
        """
        Call the AI with the skill's system prompt using Copilot SDK.

        Uses event-based pattern:
        1. Create session with system prompt via custom_agents
        2. Register event handler
        3. Send user prompt
        4. Wait for response via session.idle event
        5. Clean up session

        Returns parsed JSON if response_format is "json", otherwise raw string.
        """
        client = await self.manager.get_client()

        if not client:
            print(f"[{self.name}] Copilot client not available")
            return None

        response_content = []
        error_info = {"message": None, "code": None}
        done = asyncio.Event()

        def handle_event(event):
            """Event handler for assistant messages and errors."""
            event_type = event.type.value if hasattr(event.type, 'value') else str(event.type)

            # Handle content events
            if event_type == "assistant.message":
                content = getattr(event.data, 'content', '')
                if content:
                    response_content.append(content)
            elif event_type == "assistant.message_delta":
                delta = getattr(event.data, 'delta_content', '')
                if delta:
                    response_content.append(delta)
            # Handle error events
            elif event_type in ("error", "session.error", "api.error"):
                error_info["message"] = getattr(event.data, 'message', str(event.data))
                error_info["code"] = getattr(event.data, 'code', None)
                done.set()
            elif event_type == "session.idle":
                done.set()

        session = None
        try:
            # Create session (system_message is NOT supported by SDK)
            session = await client.create_session({
                "model": self.model,
            })

            # Register event handler
            session.on(handle_event)

            # Embed system prompt into the message (SDK doesn't support system_message parameter)
            full_prompt = f"""System: {self.system_prompt}

User: {user_prompt}"""

            # Send the combined prompt
            await session.send({"prompt": full_prompt})

            # Wait for response (with timeout)
            try:
                await asyncio.wait_for(done.wait(), timeout=30.0)
            except asyncio.TimeoutError:
                print(f"[{self.name}] AI response timeout after 30s")
                return None

            # Check for errors
            if error_info["message"]:
                error_msg = error_info["message"]
                error_code = error_info["code"]

                # Provide helpful messages for known error types
                if "quota" in str(error_msg).lower() or error_code == 402:
                    print(f"[{self.name}] ⚠️  QUOTA EXCEEDED - GitHub Copilot quota exhausted")
                    print(f"[{self.name}]    Upgrade at: https://github.com/features/copilot/plans")
                    self.manager.set_error("quota_exceeded", "GitHub Copilot quota exhausted")
                elif error_code == 401:
                    print(f"[{self.name}] ⚠️  AUTHENTICATION ERROR - Copilot not authenticated")
                    print(f"[{self.name}]    Run: copilot auth login")
                    self.manager.set_error("auth_error", "Copilot not authenticated")
                elif error_code == 403:
                    print(f"[{self.name}] ⚠️  ACCESS DENIED - Copilot access forbidden")
                    self.manager.set_error("access_denied", "Copilot access forbidden")
                else:
                    print(f"[{self.name}] ⚠️  API ERROR: {error_msg} (code: {error_code})")
                    self.manager.set_error("api_error", f"{error_msg} (code: {error_code})")

                return None

            # Get the full response
            full_response = "".join(response_content)

            if not full_response:
                # Check if quota was previously exceeded
                if self.manager._quota_exceeded:
                    print(f"[{self.name}] ⚠️  QUOTA EXCEEDED - GitHub Copilot quota exhausted (cached)")
                    print(f"[{self.name}]    Upgrade at: https://github.com/features/copilot/plans")
                else:
                    print(f"[{self.name}] Empty response from Copilot (possible quota/auth issue)")
                    print(f"[{self.name}]    Check: copilot -p 'say hello' --allow-all-tools")
                return None

            # Clear any previous errors on success
            self.manager.clear_error()

            # Parse response based on format
            if response_format == "json":
                return self._parse_json_response(full_response)

            return full_response

        except Exception as e:
            error_str = str(e).lower()

            # Check for quota errors in exception message
            if "quota" in error_str or "402" in error_str:
                print(f"[{self.name}] ⚠️  QUOTA EXCEEDED - GitHub Copilot quota exhausted")
                print(f"[{self.name}]    Upgrade at: https://github.com/features/copilot/plans")
                self.manager.set_error("quota_exceeded", "GitHub Copilot quota exhausted")
            elif "401" in error_str or "unauthorized" in error_str:
                print(f"[{self.name}] ⚠️  AUTHENTICATION ERROR - Copilot not authenticated")
                self.manager.set_error("auth_error", "Copilot not authenticated")
            else:
                print(f"[{self.name}] AI call failed: {e}")
                self.manager.set_error("unknown", str(e))

            return None
        finally:
            # Clean up session
            if session:
                try:
                    await session.destroy()
                except Exception:
                    pass

    def _parse_json_response(self, content: str) -> dict | None:
        """Parse JSON from AI response, handling markdown code blocks."""
        try:
            # Try direct JSON parse first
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

        print(f"[{self.name}] Failed to parse JSON from response: {content[:200]}")
        return None

    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimation (4 chars ≈ 1 token)."""
        return len(text) // 4


class ConversationalSkill(BaseSkill):
    """
    Extended base class for skills that maintain conversation history.

    Used for interactive skills like Refine that need multi-turn conversations.
    """

    def __init__(self):
        super().__init__()
        self._sessions: dict[str, Any] = {}  # session_id -> session data

    async def _call_ai_conversational(
        self,
        session_id: str,
        user_prompt: str,
        conversation_history: list[dict] | None = None,
    ) -> dict | str | None:
        """
        Call AI with conversation history for multi-turn interactions.

        Args:
            session_id: Unique identifier for this conversation
            user_prompt: Current user message
            conversation_history: Previous messages in the conversation
        """
        client = await self.manager.get_client()

        if not client:
            return None

        # Build context from history
        context_prompt = ""
        if conversation_history:
            context_prompt = "Previous conversation:\n"
            for msg in conversation_history[-10:]:  # Last 10 messages
                role = "User" if msg.get("role") == "user" else "Assistant"
                context_prompt += f"{role}: {msg.get('content', '')}\n"
            context_prompt += "\n---\n\n"

        full_prompt = context_prompt + f"User: {user_prompt}"

        return await self._call_ai(full_prompt, response_format="json")
