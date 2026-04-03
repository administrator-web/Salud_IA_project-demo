from __future__ import annotations

import json
from typing import Any, Dict, List

from django.utils.text import slugify

from .conversation_store import ConversationContext, Message, PENDING_GOAL_UNSET
from .llm_provider import build_groq_provider
from .types import BotReply, LLMInvocationError


SYSTEM_PROMPT = (
    "Eres Mosafc, un asistente virtual de salud latinoamericano. "
    "Debes responder en español neutro con empatía y precisión médica friendly. "
    "Tu salida debe ser un JSON con el siguiente formato: "
    '{"message": "texto para el usuario", '
    '"intent": "(opcional) intención principal", '
    '"pending_goal": "(opcional) clave para el siguiente paso", '
    '"metadata": {"..."}}. '
    "Nunca incluyas texto fuera del JSON. "
    "Analiza la conversación previa y el nuevo mensaje. "
    "Si detectas que necesitas planes estructurados (nutrición, ejercicio) o mapas, añade en metadata "
    "campos específicos (p. ej. metadata.plan, metadata.rutina, metadata.map). "
    "Si el usuario comparte métricas personales (como litros de agua, horas de sueño o su IMC), "
    "añade el objeto metadata.metrics con llaves en snake_case (hydration_liters, sleep_hours, bmi) y valores numéricos. "
    "Incluye metadata.legal_advice con recordatorios de acudir a un profesional cuando interpretes estudios. "
    "Usa lenguaje inclusivo y sugiere acudir a profesionales ante síntomas de riesgo."
)


def _format_history(history: List[Message]) -> List[Dict[str, Any]]:
    formatted: List[Dict[str, Any]] = []
    for item in history:
        role = item.role
        if role not in {"system", "user", "assistant"}:
            role = "assistant" if role != "user" else "user"
        formatted.append({"role": role, "content": item.content})
    return formatted


def _build_messages(
    conversation: ConversationContext,
    user_message: str,
    user_context: Dict[str, Any],
) -> List[Dict[str, Any]]:
    history_messages = _format_history(conversation.history)
    context_blob = json.dumps({"usuario": user_context}, ensure_ascii=False)
    system_message = {
        "role": "system",
        "content": f"{SYSTEM_PROMPT} Contexto del usuario: {context_blob}",
    }
    messages = [system_message]
    if history_messages:
        messages.extend(history_messages)
    messages.append({"role": "user", "content": user_message})
    return messages


def invoke_assistant(
    conversation: ConversationContext,
    user_message: str,
    user_context: Dict[str, Any],
) -> BotReply:
    provider = build_groq_provider()
    messages = _build_messages(conversation, user_message, user_context)
    llm_message = provider.chat(messages)

    raw_content = llm_message.get("content")
    if not raw_content:
        raise LLMInvocationError("Groq respondió sin contenido utilizable")

    try:
        payload = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        raise LLMInvocationError(f"La respuesta del modelo no es JSON válido: {raw_content}") from exc

    text = payload.get("message")
    if not text:
        raise LLMInvocationError("El JSON devuelto por el modelo no contiene 'message'")

    intent = payload.get("intent")
    pending_goal = payload.get("pending_goal", PENDING_GOAL_UNSET)
    metadata = payload.get("metadata") or {}

    # Normalizar intent si viene vacío
    if isinstance(intent, str):
        intent = intent.strip() or None

    # Convertir cadenas "null"/"None" en None real
    if isinstance(pending_goal, str) and pending_goal.lower() in {"none", "null", ""}:
        pending_goal = None

    if metadata and not isinstance(metadata, dict):
        metadata = {"raw_metadata": metadata}

    # Enriquecer metadatos con slugs útiles
    if intent:
        metadata.setdefault("intent_slug", slugify(intent))

    metrics = metadata.get("metrics")
    if isinstance(metrics, dict):
        normalized: Dict[str, float] = {}
        for key in ("hydration_liters", "sleep_hours", "bmi"):
            value = metrics.get(key)
            if value in (None, "", []):
                continue
            try:
                normalized[key] = float(value)
            except (TypeError, ValueError):
                continue
        metadata["metrics"] = normalized

    return BotReply(text=text, intent=intent, pending_goal=pending_goal, metadata=metadata)
