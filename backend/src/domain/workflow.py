"""Porta de orquestração dos fluxos da aplicação (SPEC-021, ADR 0002 emendada).

O chat e a inferência do assistente montam seus grafos por esta porta, sem
importar o orquestrador. A implementação real (LangGraph) fica em
``infrastructure/langgraph``; os testes unitários usam um dublê sequencial.

Semântica que toda implementação cumpre (contrato dos CT-166 e CT-167):
o dicionário que o nó devolve se junta ao estado; a aresta condicional segue a
chave que o roteador devolve, olhando o estado depois do nó; ``END`` encerra; o
grafo compilado pode ser invocado várias vezes e não altera o estado recebido.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final, Protocol, runtime_checkable

END: Final = "__end__"

WorkflowNode = Callable[[Any], Mapping[str, Any]]
WorkflowRouter = Callable[[Any], str]


@runtime_checkable
class CompiledWorkflow(Protocol):
    def invoke(self, state: Mapping[str, Any]) -> dict[str, Any]: ...


@runtime_checkable
class WorkflowGraph(Protocol):
    def add_node(self, name: str, node: WorkflowNode) -> None: ...

    def add_edge(self, source: str, target: str) -> None: ...

    def add_conditional_edges(
        self, source: str, router: WorkflowRouter, mapping: Mapping[str, str]
    ) -> None: ...

    def set_entry_point(self, name: str) -> None: ...

    def compile(self) -> CompiledWorkflow: ...


@runtime_checkable
class WorkflowEngine(Protocol):
    def new_graph(self, state_schema: type) -> WorkflowGraph: ...
