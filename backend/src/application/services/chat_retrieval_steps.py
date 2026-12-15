"""Nós do chat da pergunta até o contexto avaliado (SPEC-003, 012, 018; SPEC-021).

historico -> pergunta gravada -> reescrita -> busca hibrida -> dispositivo
citado -> reranking -> nota minima. Cada metodo e um no do grafo: recebe o
estado e devolve o estado com as chaves que mudam.
"""
from __future__ import annotations

import logging
import time
from uuid import uuid4

from src.domain import (
    ChatMessage,
    ConversationRepository,
    MessageId,
    MessageRole,
    TokenCounter,
)

from .chat_state import ChatState, ChatTurn
from .grounded_answer import trim_history

# Mesmo logger do caso de uso: os eventos chat.* nao mudam de origem (SPEC-021).
logger = logging.getLogger("src.application.use_cases.chat_with_assistant")


def elapsed_ms(started_at: float) -> int:
    return round((time.perf_counter() - started_at) * 1000)


class ChatRetrievalSteps:
    def __init__(
        self,
        *,
        conversation_repository: ConversationRepository,
        token_counter: TokenCounter,
        turn: ChatTurn,
    ) -> None:
        self._conversations = conversation_repository
        self._token_counter = token_counter
        self._turn = turn

    def load_conversation_history(self, state: ChatState) -> ChatState:
        """RN-19: o historico ja sai limitado ao orcamento de tokens."""
        history = self._conversations.list_messages(state["conversation_id"])
        window = trim_history(
            history,
            self._token_counter,
            self._turn.retriever.settings.history_token_budget,
        )
        logger.info(
            "chat.history.loaded",
            extra={"history_messages": len(history), "history_messages_sent": len(window)},
        )
        return {**state, "conversation_history": window}

    def persist_user_message(self, state: ChatState) -> ChatState:
        saved = self._conversations.save_message(
            ChatMessage(
                id=MessageId(str(uuid4())),
                conversation_id=state["conversation_id"],
                role=MessageRole.USER,
                content=state["question"],
            )
        )
        return {**state, "user_message": saved}

    def rewrite_question(self, state: ChatState) -> ChatState:
        completion = self._turn.answer_generator.rewrite(
            state["question"], state["conversation_history"]
        )
        usage = state["usage"] + completion.usage
        self._turn.usage_so_far = usage
        logger.info(
            "chat.question.rewritten",
            extra={"rewritten": completion.text != state["question"]},
        )
        return {**state, "search_query": completion.text, "usage": usage}

    def retrieve_context(self, state: ChatState) -> ChatState:
        started_at = time.perf_counter()
        scope = state.get("personal_scope")
        candidates = self._turn.retriever.search(
            state["assistant_id"],
            state["search_query"],
            user_groups=state["user_groups"],
            # SPEC-018 (RN-59): so a conversa do resumidor tem escopo pessoal.
            **({"personal_scope": scope} if scope is not None else {}),
        )
        logger.info(
            "chat.retrieval.finished",
            extra={"candidates": len(candidates), "duration_ms": elapsed_ms(started_at)},
        )
        return {**state, "candidates": candidates}

    def structural_context(self, state: ChatState) -> ChatState:
        if state.get("personal_scope") is not None:
            # SPEC-018: documento pessoal nao passa pela leitura de artigo.
            return {**state, "structural": None}
        structural = self._turn.retriever.structural_context(
            state["assistant_id"],
            state["search_query"],
            state["candidates"],
            user_groups=state["user_groups"],
        )
        return {**state, "structural": structural}

    def rerank_context(self, state: ChatState) -> ChatState:
        structural = state["structural"]
        if structural is not None:
            # D6: o artigo ja vem em ordem; a nota do reranking nao decide.
            self._turn.ranked_so_far = structural.results
            return {**state, "ranked": structural.results}
        started_at = time.perf_counter()
        ranked = self._turn.retriever.rerank(
            state["search_query"], state["candidates"], limit=state["top_n"]
        )
        self._turn.ranked_so_far = ranked
        logger.info(
            "chat.rerank.finished",
            extra={
                "ranked": len(ranked),
                "top_score": round(ranked[0].score, 4) if ranked else None,
                "duration_ms": elapsed_ms(started_at),
            },
        )
        return {**state, "ranked": ranked}

    def evaluate_context(self, state: ChatState) -> ChatState:
        structural = state["structural"]
        if structural is not None:
            relevant = structural.results
        else:
            relevant = self._turn.retriever.select_relevant(state["ranked"])
        logger.info(
            "chat.context.evaluated",
            extra={"search_results": len(state["ranked"]), "context_chunks": len(relevant)},
        )
        return {
            **state,
            "relevant": relevant,
            "context_chunks": [],
            "citations": (),
            "fallback_used": not relevant,
        }
