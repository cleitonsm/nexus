"""Os três grafos do chat, montados pela porta ``WorkflowEngine`` (SPEC-021).

- completo: da pergunta à gravação (rota sem streaming);
- preparação: até o contexto montado, ou o fallback decidido (streaming, parte 1);
- finalização: validação das citações, fallback e gravação (streaming, parte 2).

Cada nó vira um trecho do rastreamento ``chat.<nó>`` (RF-56).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from src.domain import END, CompiledWorkflow, Tracer, WorkflowEngine, WorkflowGraph

from .chat_answer_steps import ChatAnswerSteps, next_after_evaluation, next_after_validation
from .chat_retrieval_steps import ChatRetrievalSteps
from .chat_state import ChatState

ChatNode = Callable[[ChatState], ChatState]


@dataclass(frozen=True, slots=True)
class ChatGraphs:
    full: CompiledWorkflow
    prepare: CompiledWorkflow
    finalize: CompiledWorkflow


def _unchanged(state: ChatState) -> ChatState:
    return state


class ChatGraphBuilder:
    def __init__(
        self,
        engine: WorkflowEngine,
        tracer: Tracer,
        retrieval: ChatRetrievalSteps,
        answer: ChatAnswerSteps,
    ) -> None:
        self._engine = engine
        self._tracer = tracer
        self._retrieval = retrieval
        self._answer = answer

    def build(self) -> ChatGraphs:
        return ChatGraphs(full=self._full(), prepare=self._prepare(), finalize=self._finalize())

    def _full(self) -> CompiledWorkflow:
        graph = self._engine.new_graph(ChatState)
        self._add_preparation(graph)
        self._add_node(graph, "generate_answer", self._answer.generate_answer)
        self._add_finalization(graph)
        graph.set_entry_point("load_conversation_history")
        graph.add_conditional_edges(
            "evaluate_context",
            next_after_evaluation,
            {"build_context": "build_context", "fallback_answer": "fallback_answer"},
        )
        graph.add_edge("build_context", "generate_answer")
        graph.add_edge("generate_answer", "validate_citations")
        return graph.compile()

    def _prepare(self) -> CompiledWorkflow:
        graph = self._engine.new_graph(ChatState)
        self._add_preparation(graph)
        graph.set_entry_point("load_conversation_history")
        graph.add_conditional_edges(
            "evaluate_context",
            next_after_evaluation,
            {"build_context": "build_context", "fallback_answer": END},
        )
        graph.add_edge("build_context", END)
        return graph.compile()

    def _finalize(self) -> CompiledWorkflow:
        graph = self._engine.new_graph(ChatState)
        self._add_finalization(graph)
        graph.add_node("finalize_answer", _unchanged)
        graph.set_entry_point("finalize_answer")
        graph.add_conditional_edges(
            "finalize_answer",
            next_after_evaluation,
            {"build_context": "validate_citations", "fallback_answer": "fallback_answer"},
        )
        return graph.compile()

    def _add_preparation(self, graph: WorkflowGraph) -> None:
        steps = self._retrieval
        nodes: tuple[tuple[str, ChatNode], ...] = (
            ("load_conversation_history", steps.load_conversation_history),
            ("persist_user_message", steps.persist_user_message),
            ("rewrite_question", steps.rewrite_question),
            ("retrieve_context", steps.retrieve_context),
            ("structural_context", steps.structural_context),
            ("rerank_context", steps.rerank_context),
            ("evaluate_context", steps.evaluate_context),
            ("build_context", self._answer.build_context),
        )
        for name, node in nodes:
            self._add_node(graph, name, node)
        # Da pergunta a avaliacao, em linha; depois dela, a aresta condicional.
        chain = [name for name, _ in nodes[:7]]
        for source, target in zip(chain, chain[1:]):
            graph.add_edge(source, target)

    def _add_finalization(self, graph: WorkflowGraph) -> None:
        answer = self._answer
        for name, node in (
            ("validate_citations", answer.validate_citations),
            ("fallback_answer", answer.fallback_answer),
            ("persist_assistant_message", answer.persist_assistant_message),
        ):
            self._add_node(graph, name, node)
        graph.add_conditional_edges(
            "validate_citations",
            next_after_validation,
            {
                "persist_assistant_message": "persist_assistant_message",
                "fallback_answer": "fallback_answer",
            },
        )
        graph.add_edge("fallback_answer", "persist_assistant_message")
        graph.add_edge("persist_assistant_message", END)

    def _add_node(self, graph: WorkflowGraph, name: str, node: ChatNode) -> None:
        """RF-56: cada no do grafo vira um trecho do rastreamento."""
        tracer = self._tracer

        def traced(state: ChatState) -> ChatState:
            with tracer.span(f"chat.{name}", {"graph.node": name}):
                return node(state)

        graph.add_node(name, traced)
