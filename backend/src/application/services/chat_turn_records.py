"""Auditoria, consumo e métricas de cada pergunta do chat (SPEC-004, 006; SPEC-021).

Só identificadores entram na trilha: nem a pergunta nem os trechos (RF-45).
Uma pergunta que falha no meio também é registrada, com o que já foi
ranqueado e gasto até ali (C9).
"""
from __future__ import annotations

import logging

from src.application.dto import ChatTurnResult, MessageDTO
from src.domain import (
    AssistantId,
    AuditAction,
    AuditResource,
    AuthenticatedUser,
    ConversationId,
    MetricsRecorder,
    SearchResult,
    TokenUsage,
    UsageLimitExceededError,
)

from .access_control import AccessControl
from .chat_state import ChatState, ChatTurn
from .usage import UsageGovernance

# Mesmo logger do caso de uso: os eventos chat.* nao mudam de origem (SPEC-021).
logger = logging.getLogger("src.application.use_cases.chat_with_assistant")


def retrieved(ranked: list[SearchResult]) -> list[dict[str, object]]:
    return [
        {
            "document_id": item.document_id.value,
            "source_name": item.source_name,
            "chunk_id": item.chunk_id,
            "score": round(item.score, 4),
        }
        for item in ranked
    ]


class ChatTurnRecorder:
    def __init__(
        self,
        *,
        access_control: AccessControl,
        usage_governance: UsageGovernance | None,
        metrics: MetricsRecorder,
        turn: ChatTurn,
    ) -> None:
        self._access = access_control
        self._usage = usage_governance
        self._metrics = metrics
        self._turn = turn

    def check_usage_limit(
        self, user: AuthenticatedUser, conversation_id: ConversationId, assistant_id: AssistantId
    ) -> None:
        if self._usage is None:
            return
        try:
            self._usage.check(user)
        except UsageLimitExceededError as exc:
            self._access.audit(
                user,
                AuditAction.CHAT_RATE_LIMITED,
                resource_type=AuditResource.ASSISTANT,
                resource_id=assistant_id.value,
                details={
                    "assistant_id": assistant_id.value,
                    "conversation_id": conversation_id.value,
                    "window": exc.window,
                    "limit": exc.limit,
                    "retry_at": exc.retry_at.isoformat(),
                },
            )
            raise

    def finish_success(self, final_state: ChatState, *, mode: str) -> ChatTurnResult:
        fallback_used = final_state["fallback_used"]
        self.audit_question(final_state)
        self.record_usage(final_state, final_state["usage"], fallback_used=fallback_used, failed=False)
        self.count(mode, "fallback" if fallback_used else "answered")
        return ChatTurnResult(
            conversation_id=final_state["conversation_id"].value,
            assistant_id=final_state["assistant_id"].value,
            user_message=MessageDTO.from_entity(final_state["user_message"]),
            assistant_message=MessageDTO.from_entity(final_state["assistant_message"]),
            used_context_chunks=0 if fallback_used else len(final_state["context_chunks"]),
            fallback_used=fallback_used,
            rewritten_query=final_state["search_query"],
        )

    def finish_failure(self, initial_state: ChatState, error: Exception | None, *, mode: str) -> None:
        self._audit_failure(
            initial_state,
            type(error).__name__ if error is not None else "ClientDisconnected",
        )
        self.record_usage(initial_state, self._turn.usage_so_far, fallback_used=False, failed=True)
        self.count(mode, "failed" if error is not None else "cancelled")

    def count(self, mode: str, outcome: str) -> None:
        self._metrics.increment(
            "nexus_chat_questions_total", labels={"mode": mode, "outcome": outcome}
        )

    def record_usage(
        self, state: ChatState, usage: TokenUsage, *, fallback_used: bool, failed: bool
    ) -> None:
        if self._usage is None:
            return
        try:
            self._usage.record(
                state["user"],
                conversation_id=state["conversation_id"].value,
                assistant_id=state["assistant_id"].value,
                usage=usage,
                fallback_used=fallback_used,
                failed=failed,
                model=self._turn.usage_model,
                pricing=self._turn.usage_pricing,
            )
        except Exception as exc:  # noqa: BLE001 - consumo nao derruba a resposta
            logger.warning("chat.usage.record_failed", extra={"error_type": type(exc).__name__})

    def _audit_failure(self, state: ChatState, error_type: str) -> None:
        """C9: pergunta interrompida tambem entra na trilha, marcada como falha."""
        self._audit(
            state,
            {
                "failed": True,
                "error_type": error_type,
                "retrieved_documents": retrieved(self._turn.ranked_so_far),
                "cited_documents": [],
            },
        )

    def audit_question(self, state: ChatState) -> None:
        """So identificadores: nem a pergunta nem os trechos entram na trilha."""
        self._audit(
            state,
            {
                "fallback_used": state["fallback_used"],
                "failed": False,
                "retrieved_documents": retrieved(state["ranked"]),
                "cited_documents": sorted({item.document_id.value for item in state["citations"]}),
            },
        )

    def _audit(self, state: ChatState, details: dict[str, object]) -> None:
        assistant_id = state["assistant_id"].value
        self._access.audit(
            state["user"],
            AuditAction.CHAT_QUESTION,
            resource_type=AuditResource.ASSISTANT,
            resource_id=assistant_id,
            details={
                "assistant_id": assistant_id,
                "conversation_id": state["conversation_id"].value,
                **details,
            },
        )
