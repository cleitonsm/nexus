"""Rotas do resumidor que respondem fora do grafo do chat (SPEC-018, T3; SPEC-021).

Finalidade, progresso e resumo gravado respondem direto, sem LLM e sem contar
como pergunta (RN-65); o resumo sob medida chama o LLM e conta.
"""
from __future__ import annotations

import logging

from src.application.dto import ChatTurnResult, MessageDTO
from src.domain import Assistant, Citation, ConversationId, SummarizerRoute, TokenUsage

from .chat_answer_steps import ChatAnswerSteps
from .chat_retrieval_steps import ChatRetrievalSteps
from .chat_state import ChatState, ChatTurn
from .chat_turn_records import ChatTurnRecorder
from .document_summary import tailored_summary
from .summarizer_chat import SummarizerChat, SummarizerPlan

# Mesmo logger do caso de uso: os eventos chat.* nao mudam de origem (SPEC-021).
logger = logging.getLogger("src.application.use_cases.chat_with_assistant")


class SummarizerTurn:
    def __init__(
        self,
        *,
        summarizer: SummarizerChat | None,
        retrieval: ChatRetrievalSteps,
        answer: ChatAnswerSteps,
        records: ChatTurnRecorder,
        turn: ChatTurn,
    ) -> None:
        self._summarizer = summarizer
        self._retrieval = retrieval
        self._answer = answer
        self._records = records
        self._turn = turn

    def plan(
        self, assistant: Assistant | None, conversation_id: ConversationId, question: str
    ) -> SummarizerPlan | None:
        """RN-61: so a conversa do resumidor passa pelo roteamento."""
        if self._summarizer is None or assistant is None or not assistant.is_system:
            return None
        plan = self._summarizer.plan(conversation_id, question)
        logger.info(
            "chat.summarizer.routed",
            extra={"route": plan.route.value, "conversation_id": conversation_id.value},
        )
        return plan

    def finish(self, state: ChatState, *, mode: str) -> ChatTurnResult:
        plan = state["summarizer_plan"]
        assert plan is not None and self._summarizer is not None
        state = self._retrieval.persist_user_message(state)
        try:
            answer, citations, usage = self._direct_answer(plan, state["question"])
        except Exception as exc:
            # Se falhar, o consumo registrado e o zerado no inicio da pergunta (C9).
            if plan.counts_as_question:
                self._records.finish_failure(state, exc, mode=mode)
            raise
        state = self._answer.persist_assistant_message(
            {
                **state,
                "answer": answer,
                "citations": citations,
                "fallback_used": False,
                "ranked": [],
                "search_query": state["question"],
                "context_chunks": [],
                "usage": usage,
            }
        )
        self._records.audit_question(state)
        if plan.counts_as_question:
            self._records.record_usage(state, usage, fallback_used=False, failed=False)
        self._records.count(mode, f"summarizer_{plan.route.value}")
        return ChatTurnResult(
            conversation_id=state["conversation_id"].value,
            assistant_id=state["assistant_id"].value,
            user_message=MessageDTO.from_entity(state["user_message"]),
            assistant_message=MessageDTO.from_entity(state["assistant_message"]),
            used_context_chunks=len(citations),
            fallback_used=False,
            rewritten_query=state["question"],
        )

    def _direct_answer(
        self, plan: SummarizerPlan, question: str
    ) -> tuple[str, tuple[Citation, ...], TokenUsage]:
        """Resumo sob medida (chama o LLM) ou resposta pronta do resumidor."""
        assert self._summarizer is not None
        if plan.route is SummarizerRoute.TAILORED_SUMMARY and plan.document:
            completion = tailored_summary(
                self._turn.answer_generator.llm_gateway,
                plan.document,
                self._summarizer.sections(plan),
                question,
            )
            return completion.text, completion.citations, completion.usage
        answer, citations = self._summarizer.direct_answer(plan)
        return answer, citations, TokenUsage()
