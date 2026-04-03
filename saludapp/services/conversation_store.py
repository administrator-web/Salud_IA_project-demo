from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, MutableMapping, Optional

from django.db import transaction

from saludapp.models import ChatConversation, ChatMessage

from .health_metrics import record_message_snapshot, record_user_message_metrics


SESSION_KEY = "chatbot_context"
SESSION_THREAD_KEY = "chatbot_conversation_id"
MAX_HISTORY_LENGTH = 10
PENDING_GOAL_UNSET = object()


@dataclass
class Message:
    role: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        payload = {"role": self.role, "content": self.content}
        if self.metadata:
            payload["metadata"] = self.metadata
        return payload

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Message":
        role = raw.get("role", "assistant")
        content = raw.get("content", "")
        metadata = raw.get("metadata", {})
        if not isinstance(metadata, dict):
            metadata = {}
        return cls(role=role, content=content, metadata=metadata)


@dataclass
class ConversationContext:
    history: List[Message] = field(default_factory=list)
    last_intent: Optional[str] = None
    pending_goal: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "history": [message.to_dict() for message in self.history],
            "last_intent": self.last_intent,
            "pending_goal": self.pending_goal,
        }

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "ConversationContext":
        history_raw = raw.get("history", [])
        messages: List[Message] = []
        if isinstance(history_raw, list):
            messages = [Message.from_dict(item) for item in history_raw if isinstance(item, dict)]
        return cls(
            history=messages,
            last_intent=raw.get("last_intent"),
            pending_goal=raw.get("pending_goal"),
        )

    def append(self, message: Message) -> None:
        self.history.append(message)
        # recortar historial
        if len(self.history) > MAX_HISTORY_LENGTH:
            self.history = self.history[-MAX_HISTORY_LENGTH:]


class ConversationStore:
    """Gestiona el contexto conversacional en sesión y, si corresponde, en base de datos."""

    def __init__(self, session: MutableMapping[str, Any], user: Optional[Any] = None):
        self._session = session
        self._user = user if getattr(user, "is_authenticated", False) else None

    # ------------------------------------------------------------------
    # Utilidades internas
    # ------------------------------------------------------------------

    def _get_or_create_conversation(self) -> Optional[ChatConversation]:
        if not self._user:
            return None

        conversation_id = self._session.get(SESSION_THREAD_KEY)
        conversation: Optional[ChatConversation] = None
        if conversation_id:
            conversation = ChatConversation.objects.filter(
                id=conversation_id,
                user=self._user,
                is_active=True,
            ).first()

        if not conversation:
            conversation = ChatConversation.objects.create(user=self._user)
            self._session[SESSION_THREAD_KEY] = conversation.id
            if hasattr(self._session, "modified"):
                self._session.modified = True

        return conversation

    def _load_from_database(self) -> ConversationContext:
        conversation = self._get_or_create_conversation()
        if not conversation:
            return ConversationContext()

        recent_messages = list(
            conversation.messages.order_by("-created_at")[:MAX_HISTORY_LENGTH]
        )
        recent_messages.reverse()
        history = [
            Message(role=msg.role, content=msg.content, metadata=msg.metadata or {})
            for msg in recent_messages
        ]

        return ConversationContext(
            history=history,
            last_intent=conversation.last_intent or None,
            pending_goal=conversation.pending_goal or None,
        )

    def _save_to_database(
        self,
        *,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]],
        intent: Optional[str],
        pending_goal: Any,
    ) -> ConversationContext:
        conversation = self._get_or_create_conversation()
        if not conversation:
            # Si no hay usuario autenticado, replegamos a sesión
            return self._save_to_session(role, content, metadata, intent, pending_goal)

        with transaction.atomic():
            message = ChatMessage.objects.create(
                conversation=conversation,
                role=role,
                content=content,
                metadata=metadata or {},
                intent=intent or "",
                pending_goal="" if pending_goal is PENDING_GOAL_UNSET else (pending_goal or ""),
            )

            if role == "assistant":
                record_message_snapshot(message)
            elif role == "user":
                record_user_message_metrics(message)

            updated_fields = ["updated_at"]
            if intent is not None:
                conversation.last_intent = intent
                updated_fields.append("last_intent")
            if pending_goal is not PENDING_GOAL_UNSET:
                conversation.pending_goal = pending_goal or ""
                updated_fields.append("pending_goal")
            conversation.save(update_fields=updated_fields)

        return self._load_from_database()

    def _load_from_session(self) -> ConversationContext:
        raw = self._session.get(SESSION_KEY, {})
        if not isinstance(raw, dict):
            raw = {}
        return ConversationContext.from_dict(raw)

    def _save_to_session(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]],
        intent: Optional[str],
        pending_goal: Any,
    ) -> ConversationContext:
        context = self._load_from_session()
        if intent is not None:
            context.last_intent = intent
        if pending_goal is not PENDING_GOAL_UNSET:
            context.pending_goal = pending_goal
        context.append(Message(role=role, content=content, metadata=metadata or {}))
        self._session[SESSION_KEY] = context.to_dict()
        if hasattr(self._session, "modified"):
            self._session.modified = True
        return context

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------

    def load(self) -> ConversationContext:
        if self._user:
            return self._load_from_database()
        return self._load_from_session()

    def append_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        *,
        intent: Optional[str] = None,
        pending_goal: Any = PENDING_GOAL_UNSET,
    ) -> ConversationContext:
        if self._user:
            return self._save_to_database(
                role=role,
                content=content,
                metadata=metadata,
                intent=intent,
                pending_goal=pending_goal,
            )
        return self._save_to_session(role, content, metadata, intent, pending_goal)

    def clear(self) -> None:
        if self._user:
            conversation_id = self._session.pop(SESSION_THREAD_KEY, None)
            if conversation_id:
                ChatConversation.objects.filter(id=conversation_id, user=self._user).update(is_active=False)
            if hasattr(self._session, "modified"):
                self._session.modified = True
            return

        if SESSION_KEY in self._session:
            del self._session[SESSION_KEY]
        if hasattr(self._session, "modified"):
            self._session.modified = True


__all__ = [
    "ConversationStore",
    "ConversationContext",
    "Message",
    "SESSION_KEY",
    "SESSION_THREAD_KEY",
    "PENDING_GOAL_UNSET",
]
