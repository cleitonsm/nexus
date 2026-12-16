"""Dublê sequencial da porta ``WorkflowEngine`` (SPEC-021, D2).

Executa o grafo em sequência, com a mesma semântica do LangGraph que o chat e
a inferência usam: o dicionário devolvido pelo nó se junta ao estado, a aresta
condicional escolhe o próximo nó pela chave que o roteador devolve e ``END``
encerra. O contrato dos dois motores é o mesmo (``workflow_contract.py``):
CT-166 aqui, CT-167 no adaptador real.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping

from src.domain.workflow import END

MAX_STEPS = 100  # proteção contra laço; o chat percorre no máximo 13 nós


class _CompiledSequence:
    def __init__(self, entry: str, nodes: dict, edges: dict, branches: dict) -> None:
        self._entry, self._nodes, self._edges, self._branches = entry, nodes, edges, branches

    def invoke(self, state: Mapping[str, object]) -> dict[str, object]:
        current, data = self._entry, dict(state)
        for _ in range(MAX_STEPS):
            if current == END:
                return data
            data.update(self._nodes[current](dict(data)) or {})
            current = self._next(current, data)
        raise RuntimeError(f"grafo passou de {MAX_STEPS} passos")

    def _next(self, current: str, data: dict[str, object]) -> str:
        if current in self._edges:
            return self._edges[current]
        router, mapping = self._branches[current]
        return mapping[router(data)]


class _SequentialGraph:
    def __init__(self) -> None:
        self._nodes: dict[str, Callable] = {}
        self._edges: dict[str, str] = {}
        self._branches: dict[str, tuple[Callable, Mapping[str, str]]] = {}
        self._entry: str | None = None

    def add_node(self, name: str, node: Callable) -> None:
        self._nodes[name] = node

    def add_edge(self, source: str, target: str) -> None:
        self._edges[source] = target

    def add_conditional_edges(self, source: str, router: Callable, mapping: Mapping[str, str]) -> None:
        self._branches[source] = (router, dict(mapping))

    def set_entry_point(self, name: str) -> None:
        self._entry = name

    def compile(self) -> _CompiledSequence:
        if self._entry is None or self._entry not in self._nodes:
            raise ValueError("grafo sem ponto de entrada válido")
        # Mais estrito que preciso: ambiguidade que o LangGraph resolveria em paralelo.
        both = set(self._edges) & set(self._branches)
        if both:
            raise ValueError(f"nó com aresta simples e condicional: {sorted(both)}")
        unknown = {t for t in self._edges.values() if t != END and t not in self._nodes}
        unknown |= {t for _, m in self._branches.values() for t in m.values() if t != END and t not in self._nodes}
        if unknown:
            raise ValueError(f"aresta para nó inexistente: {sorted(unknown)}")
        return _CompiledSequence(self._entry, dict(self._nodes), dict(self._edges), dict(self._branches))


class SequentialWorkflowEngine:
    """Implementa ``WorkflowEngine`` sem dependência externa."""

    def __init__(self) -> None:
        self.graphs: list[type] = []  # esquemas pedidos, para o teste conferir

    def new_graph(self, state_schema: type) -> _SequentialGraph:
        self.graphs.append(state_schema)
        return _SequentialGraph()
