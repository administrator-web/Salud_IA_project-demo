from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from groq import Groq

from .types import LLMConfigurationError, LLMInvocationError


class GroqProvider:
    """Cliente liviano para interactuar con Groq Cloud."""

    def __init__(self, api_key: Optional[str] = None, *, default_model: str = "llama-3.1-8b-instant"):
        key = api_key or os.getenv("GROQ_API_KEY")
        if not key:
            raise LLMConfigurationError(
                "No se encontró GROQ_API_KEY. Configúralo en variables de entorno o settings." 
            )
        self._client = Groq(api_key=key)
        self._default_model = default_model

    def chat(
        self,
        messages: List[Dict[str, Any]],
        *,
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_output_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "model": model or self._default_model,
            "messages": messages,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
        if max_output_tokens is not None:
            params["max_output_tokens"] = max_output_tokens

        try:
            response = self._client.chat.completions.create(**params)
        except Exception as exc:  # pragma: no cover - dependencias externas
            raise LLMInvocationError(f"Error al invocar Groq: {exc}") from exc

        if not response.choices:
            raise LLMInvocationError("Groq devolvió una respuesta vacía")

        message = response.choices[0].message

        if hasattr(message, "model_dump"):
            return message.model_dump()

        if isinstance(message, dict):
            return message

        return {
            "role": getattr(message, "role", "assistant"),
            "content": getattr(message, "content", None),
        }


def build_groq_provider() -> GroqProvider:
    return GroqProvider()
