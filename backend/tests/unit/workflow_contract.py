"""Contrato da porta ``WorkflowEngine`` (SPEC-021), igual para os dois motores.

A classe de teste concreta herda de ``WorkflowContract`` e de ``unittest.TestCase``
e define ``make_engine``: o dublê sequencial (CT-166, unitário) e o adaptador
LangGraph (CT-167, integração).
"""
from __future__ import annotations

from typing import TypedDict

from src.domain.workflow import END


class FlowState(TypedDict, total=False):
    question: str
    steps: list[str]
    count: int
    route: str
    answer: str


def _step(name: str, **extra):
    def node(state: FlowState) -> dict:
        return {"steps": [*state.get("steps", []), name], **extra}
    return node


class WorkflowContract:
    def make_engine(self):  # pragma: no cover - definido na classe concreta
        raise NotImplementedError

    def _graph(self):
        return self.make_engine().new_graph(FlowState)

    def test_nodes_run_in_order_and_partial_updates_merge(self) -> None:
        graph = self._graph()
        graph.add_node("first", _step("first", count=1))
        graph.add_node("second", lambda s: {"steps": [*s["steps"], "second"], "count": s["count"] + 1})
        graph.set_entry_point("first")
        graph.add_edge("first", "second")
        graph.add_edge("second", END)
        result = graph.compile().invoke({"question": "q"})
        self.assertEqual(result["steps"], ["first", "second"])
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["question"], "q")  # chave que nenhum nó devolveu continua

    def test_node_returning_full_state_keeps_every_key(self) -> None:
        graph = self._graph()
        graph.add_node("only", lambda s: {**s, "answer": "a"})
        graph.set_entry_point("only")
        graph.add_edge("only", END)
        result = graph.compile().invoke({"question": "q", "count": 7})
        self.assertEqual((result["question"], result["count"], result["answer"]), ("q", 7, "a"))

    def test_conditional_edge_follows_the_router_key(self) -> None:
        for route, expected in (("left", ["start", "left"]), ("right", ["start", "right"]), ("stop", ["start"])):
            with self.subTest(route=route):
                graph = self._graph()
                graph.add_node("start", _step("start"))
                graph.add_node("left", _step("left"))
                graph.add_node("right", _step("right"))
                graph.set_entry_point("start")
                graph.add_conditional_edges("start", lambda s: s["route"],
                                            {"left": "left", "right": "right", "stop": END})
                graph.add_edge("left", END)
                graph.add_edge("right", END)
                result = graph.compile().invoke({"route": route})
                self.assertEqual(result["steps"], expected)

    def test_router_sees_the_state_after_the_node(self) -> None:
        graph = self._graph()
        graph.add_node("decide", lambda s: {"route": "yes" if s["count"] > 1 else "no"})
        graph.add_node("yes", lambda s: {"answer": "yes"})
        graph.add_node("no", lambda s: {"answer": "no"})
        graph.set_entry_point("decide")
        graph.add_conditional_edges("decide", lambda s: s["route"], {"yes": "yes", "no": "no"})
        graph.add_edge("yes", END)
        graph.add_edge("no", END)
        compiled = graph.compile()
        # limite do roteador: 1 não passa, 2 passa
        self.assertEqual(compiled.invoke({"count": 1})["answer"], "no")
        self.assertEqual(compiled.invoke({"count": 2})["answer"], "yes")

    def test_compiled_graph_is_reusable_and_does_not_mutate_the_input(self) -> None:
        graph = self._graph()
        graph.add_node("count", lambda s: {"count": s.get("count", 0) + 1})
        graph.set_entry_point("count")
        graph.add_edge("count", END)
        compiled = graph.compile()
        initial = {"count": 10}
        self.assertEqual(compiled.invoke(initial)["count"], 11)
        self.assertEqual(compiled.invoke(initial)["count"], 11)
        self.assertEqual(initial, {"count": 10})

    def test_end_is_a_plain_string_from_the_domain(self) -> None:
        self.assertIsInstance(END, str)
