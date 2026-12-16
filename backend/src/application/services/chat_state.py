"""Estado do grafo do chat e o que vale para a pergunta em curso (SPEC-021).

``ChatState`` é o estado que passa de nó em nó. ``ChatTurn`` guarda o que muda
a cada pergunta e é lido pelos nós no momento da chamada: o recuperador e o
gerador do assistente (SPEC-013), o modelo e o preço do consumo e o que já foi
ranqueado e gasto, para a auditoria e o consumo de uma pergunta que falhe no
meio (C9).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict

from src.domain import (
    AssistantId,
    AuthenticatedUser,
    ChatMessage,
    Citation,
    ContextChunk,
    ConversationId,
    LLMPricing,
    PersonalScope,
    SearchResult,
    TokenUsage,
)

from .grounded_answer import GroundedAnswerGenerator
from .retrieval import ContextRetriever, StructuralContext
from .summarizer_chat import SummarizerPlan


class ChatState(TypedDict):
    user: AuthenticatedUser
    conversation_id: ConversationId
    assistant_id: AssistantId
    question: str
    # Grupos de quem pergunta: filtro obrigatorio da busca (RF-43).
    user_groups: frozenset[str]
    top_n: int
    fallback_answer: str
    assistant_initial_prompt: str | None
    conversation_history: list[ChatMessage]
    user_message: ChatMessage
    search_query: str
    candidates: list[SearchResult]
    # SPEC-012 (D6): o dispositivo citado na pergunta, quando encontrado.
    structural: StructuralContext | None
    # RN-36: aviso de conteudo que o orcamento deixou de fora.
    context_notice: str | None
    ranked: list[SearchResult]
    relevant: list[SearchResult]
    context_chunks: list[ContextChunk]
    citations: tuple[Citation, ...]
    fallback_used: bool
    answer: str
    assistant_message: ChatMessage
    # Tokens das chamadas ao LLM desta pergunta (RF-57).
    usage: TokenUsage
    # Trechos com padrao de injecao de prompt (RF-60); so sinalizados.
    injection_flags: int
    # SPEC-018 (RN-59, RN-61): rota do resumidor e escopo da busca pessoal.
    summarizer_plan: SummarizerPlan | None
    personal_scope: PersonalScope | None


@dataclass(slots=True)
class ChatTurn:
    retriever: ContextRetriever
    answer_generator: GroundedAnswerGenerator
    # Modelo e preco do consumo desta pergunta (D8); ``None`` = ambiente.
    usage_model: str | None = None
    usage_pricing: LLMPricing | None = None
    ranked_so_far: list[SearchResult] = field(default_factory=list)
    usage_so_far: TokenUsage = field(default_factory=TokenUsage)

    def reset_progress(self) -> None:
        self.ranked_so_far = []
        self.usage_so_far = TokenUsage()
