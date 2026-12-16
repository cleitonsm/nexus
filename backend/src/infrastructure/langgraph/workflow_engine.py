"""Adaptador LangGraph da porta ``WorkflowEngine`` (SPEC-021).

É o único módulo do backend que importa o ``langgraph``. Trocar o orquestrador
muda este arquivo e ``infrastructure/composition.py``, nada mais (RNF-43).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from langgraph.graph import END as LANGGRAPH_END  # type: ignore[import-untyped]
from langgraph.graph import StateGraph  # type: ignore[import-untyped]

from src.domain.workflow import END, WorkflowNode, WorkflowRouter


def _target(name: str) -> str:
    return LANGGRAPH_END if name == END else name


class _CompiledLangGraph:
    def __init__(self, compiled: Any) -> None:
        self._compiled = compiled

    def invoke(self, state: Mapping[str, Any]) -> dict[str, Any]:
        return dict(self._compiled.invoke(dict(state)))


class _LangGraphGraph:
    def __init__(self, state_schema: type) -> None:
        self._graph = StateGraph(state_schema)

    def add_node(self, name: str, node: WorkflowNode) -> None:
        self._graph.add_node(name, node)

    def add_edge(self, source: str, target: str) -> None:
        self._graph.add_edge(source, _target(target))

    def add_conditional_edges(
        self, source: str, router: WorkflowRouter, mapping: Mapping[str, str]
    ) -> None:
        self._graph.add_conditional_edges(
            source, router, {key: _target(value) for key, value in mapping.items()}
        )

    def set_entry_point(self, name: str) -> None:
        self._graph.set_entry_point(name)

    def compile(self) -> _CompiledLangGraph:
        return _CompiledLangGraph(self._graph.compile())


class LangGraphWorkflowEngine:
    def new_graph(self, state_schema: type) -> _LangGraphGraph:
        return _LangGraphGraph(state_schema)
