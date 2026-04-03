from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from .conversation_store import PENDING_GOAL_UNSET


@dataclass
class BotReply:
    text: str
    intent: Optional[str] = None
    pending_goal: Any = PENDING_GOAL_UNSET
    metadata: Dict[str, Any] = field(default_factory=dict)


class LLMConfigurationError(RuntimeError):
    """Se lanza cuando la configuración del proveedor LLM es inválida."""


class LLMInvocationError(RuntimeError):
    """Se lanza cuando la llamada al proveedor LLM falla."""
