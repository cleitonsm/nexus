"""Nós do chat do contexto montado até a resposta gravada (SPEC-003, 012; SPEC-021).

orcamento -> geracao -> validacao das citacoes -> fallback -> gravacao. Os
roteadores dizem o proximo no depois da avaliacao e depois da validacao.
"""
from __future__ import annotations

import logging
from uuid import uuid4

from src.domain import (
    AuditAction,
    AuditResource,
    ChatMessage,
    ContextChunk,
    ConversationRepository,
    MessageId,
    MessageRole,
    MetricsRecorder,
    TokenCounter,
    detect_prompt_injection,
)

from .access_control import AccessControl
from .chat_state import ChatState, ChatTurn
from .grounded_answer import fit_context, fit_structural_context
from .retrieval import StructuralContext

# Mesmo logger do caso de uso: os eventos chat.* nao mudam de origem (SPEC-021).
logger = logging.getLogger("src.application.use_cases.chat_with_assistant")


def next_after_evaluation(state: ChatState) -> str:
    return "fallback_answer" if state["fallback_used"] else "build_context"


def next_after_validation(state: ChatState) -> str:
    return "fallback_answer" if state["fallback_used"] else "persist_assistant_message"


class ChatAnswerSteps:
    def __init__(
        self,
        *,
        conversation_repository: ConversationRepository,
        token_counter: TokenCounter,
        access_control: AccessControl,
        metrics: MetricsRecorder,
        turn: ChatTurn,
    ) -> None:
        self._conversations = conversation_repository
        self._token_counter = token_counter
        self._access = access_control
        self._metrics = metrics
        self._turn = turn

    def build_context(self, state: ChatState) -> ChatState:
        structural = state["structural"]
        notice: str | None = None
        settings = self._turn.retriever.settings
        if structural is None:
            context_chunks = fit_context(
                state["relevant"], self._token_counter, settings.context_token_budget
            )
        else:
            context_chunks, notice = fit_structural_context(
                structural.results,
                structural.reference,
                self._token_counter,
                settings.structural_context_token_budget,
            )
            log_structural(structural, len(context_chunks))
            # Auditoria (RF-45) so com os trechos que entraram no contexto.
            used = structural.results[: len(context_chunks)]
            self._turn.ranked_so_far = used
            state = {**state, "ranked": used}
        return {
            **state,
            "context_chunks": context_chunks,
            "context_notice": notice,
            "injection_flags": self._flag_injection(state, context_chunks),
        }

    def _flag_injection(self, state: ChatState, context_chunks: list[ContextChunk]) -> int:
        """RF-60: sinaliza e registra; a resposta segue (RN-31 ja protege)."""
        flagged = [
            {
                "document_id": chunk.document_id.value if chunk.document_id else None,
                "chunk_id": chunk.chunk_id,
                "patterns": list(patterns),
            }
            for chunk in context_chunks
            if (patterns := detect_prompt_injection(chunk.text))
        ]
        if not flagged:
            return 0
        self._metrics.increment("nexus_prompt_injection_suspected_total", float(len(flagged)))
        logger.warning("chat.prompt_injection.suspected", extra={"flagged_chunks": len(flagged)})
        self._access.audit(
            state["user"],
            AuditAction.PROMPT_INJECTION_SUSPECTED,
            resource_type=AuditResource.ASSISTANT,
            resource_id=state["assistant_id"].value,
            details={
                "assistant_id": state["assistant_id"].value,
                "conversation_id": state["conversation_id"].value,
                "chunks": flagged,
            },
        )
        return len(flagged)

    def generate_answer(self, state: ChatState) -> ChatState:
        logger.info(
            "chat.answer.generating",
            extra={
                "context_chunks": len(state["context_chunks"]),
                "history_messages": len(state["conversation_history"]),
            },
        )
        completion = self._turn.answer_generator.generate_completion(
            question=state["question"],
            context_chunks=state["context_chunks"],
            history=state["conversation_history"],
            instruction=state["assistant_initial_prompt"],
            notice=state["context_notice"],
        )
        usage = state["usage"] + completion.usage
        self._turn.usage_so_far = usage
        return {**state, "answer": completion.text, "usage": usage}

    def validate_citations(self, state: ChatState) -> ChatState:
        grounded = self._turn.answer_generator.validate(state["answer"], state["context_chunks"])
        if grounded is None:
            logger.info("chat.answer.rejected", extra={"reason": "no_valid_citation"})
            return {**state, "fallback_used": True}
        return {
            **state,
            "answer": grounded.text,
            "citations": grounded.citations,
            "fallback_used": False,
        }

    def fallback_answer(self, state: ChatState) -> ChatState:
        logger.info("chat.fallback.used", extra={"context_chunks": len(state["context_chunks"])})
        return {
            **state,
            "answer": state["fallback_answer"],
            "citations": (),
            "fallback_used": True,
        }

    def persist_assistant_message(self, state: ChatState) -> ChatState:
        saved = self._conversations.save_message(
            ChatMessage(
                id=MessageId(str(uuid4())),
                conversation_id=state["conversation_id"],
                role=MessageRole.ASSISTANT,
                content=state["answer"],
                citations=state["citations"],
            )
        )
        return {**state, "assistant_message": saved}


def log_structural(structural: StructuralContext, context_chunks: int) -> None:
    """RF-85: so identificadores e contagens; nenhum texto da norma no log."""
    reference = structural.reference
    logger.info(
        "chat.context.structural",
        extra={
            "article": reference.article,
            "item": reference.item,
            "paragraph": reference.paragraph,
            "documents": structural.documents,
            "chunks_read": len(structural.results),
            "context_chunks": context_chunks,
            "omitted_chunks": len(structural.results) - context_chunks,
        },
    )
