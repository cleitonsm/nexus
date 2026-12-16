"""SPEC-021: os serviços do chat isolados (CT-171 e reforço da mutação dos nós).

O comportamento de ponta a ponta continua coberto por test_chat_flow,
test_operations, test_access_control, test_summarizer_chat e
test_assistant_runtime (CT-169, CT-170), que não mudaram.
"""
from __future__ import annotations

import dataclasses
import time
import unittest
from contextlib import contextmanager

from workflow_doubles import SequentialWorkflowEngine

from src.application.services.chat_graphs import ChatGraphBuilder, ChatGraphs
from src.application.services.chat_retrieval_steps import elapsed_ms
from src.application.services.chat_turn_records import ChatTurnRecorder, retrieved
from src.application.use_cases.chat_with_assistant import ChatWithAssistantInput
from src.domain import (
    AssistantId,
    AuthenticatedUser,
    ChatMessage,
    ConversationId,
    DocumentId,
    MessageId,
    MessageRole,
    SearchResult,
    TokenUsage,
)

USER = AuthenticatedUser(id="ana", groups=frozenset({"rh"}))
CONVERSATION = ConversationId("c1")
ASSISTANT = AssistantId("a1")


class RecordingTracer:
    def __init__(self) -> None:
        self.names: list[str] = []
        self.attributes: list[dict] = []

    @contextmanager
    def span(self, name: str, attributes: dict | None = None):
        self.names.append(name)
        self.attributes.append(dict(attributes or {}))
        yield self


class FakeSteps:
    """Nós que só registram a passagem; decidem o caminho pelas flags do estado."""

    def __init__(self, *, relevant: bool, cited: bool) -> None:
        self.relevant, self.cited = relevant, cited

    def __getattr__(self, name: str):
        def node(state):
            update = {}
            if name == "evaluate_context":
                update["fallback_used"] = not self.relevant
            if name == "validate_citations":
                update["fallback_used"] = not self.cited
            return update
        return node


PREPARATION = ["load_conversation_history", "persist_user_message", "rewrite_question",
               "retrieve_context", "structural_context", "rerank_context", "evaluate_context"]


def run(graph_name: str, *, relevant: bool, cited: bool, state: dict | None = None) -> list[str]:
    tracer = RecordingTracer()
    steps = FakeSteps(relevant=relevant, cited=cited)
    graphs = ChatGraphBuilder(SequentialWorkflowEngine(), tracer, steps, steps).build()
    # Estado nunca vazio: o LangGraph recusa entrada vazia.
    getattr(graphs, graph_name).invoke({"question": "q", **(state or {})})
    return [name.removeprefix("chat.") for name in tracer.names]


class ChatGraphsTest(unittest.TestCase):
    """CT-171: um trecho ``chat.<nó>`` por nó, nos caminhos dos três grafos."""

    def test_full_graph_answered(self) -> None:
        self.assertEqual(
            run("full", relevant=True, cited=True),
            [*PREPARATION, "build_context", "generate_answer", "validate_citations",
             "persist_assistant_message"],
        )

    def test_full_graph_falls_back_before_the_llm(self) -> None:
        path = run("full", relevant=False, cited=True)
        self.assertEqual(path, [*PREPARATION, "fallback_answer", "persist_assistant_message"])
        self.assertNotIn("generate_answer", path)

    def test_full_graph_falls_back_after_invalid_citations(self) -> None:
        self.assertEqual(
            run("full", relevant=True, cited=False),
            [*PREPARATION, "build_context", "generate_answer", "validate_citations",
             "fallback_answer", "persist_assistant_message"],
        )

    def test_prepare_graph_stops_before_generation(self) -> None:
        self.assertEqual(run("prepare", relevant=True, cited=True), [*PREPARATION, "build_context"])
        self.assertEqual(run("prepare", relevant=False, cited=True), PREPARATION)

    def test_finalize_graph_paths(self) -> None:
        # ``finalize_answer`` não gera trecho: só decide o caminho pelo estado.
        self.assertEqual(
            run("finalize", relevant=True, cited=True, state={"fallback_used": False}),
            ["validate_citations", "persist_assistant_message"],
        )
        self.assertEqual(
            run("finalize", relevant=True, cited=True, state={"fallback_used": True}),
            ["fallback_answer", "persist_assistant_message"],
        )

    def test_span_carries_the_node_name(self) -> None:
        tracer = RecordingTracer()
        steps = FakeSteps(relevant=True, cited=True)
        ChatGraphBuilder(SequentialWorkflowEngine(), tracer, steps, steps).build().prepare.invoke({"question": "q"})
        self.assertEqual(tracer.attributes[0], {"graph.node": "load_conversation_history"})

    def test_graph_set_is_immutable(self) -> None:
        graphs = ChatGraphs(full=object(), prepare=object(), finalize=object())
        with self.assertRaises(dataclasses.FrozenInstanceError):
            graphs.full = object()  # type: ignore[misc]


class FakeAccess:
    def __init__(self) -> None:
        self.events: list[tuple] = []

    def audit(self, user, action, **kwargs) -> None:
        self.events.append((action, kwargs))


class FakeUsage:
    def __init__(self) -> None:
        self.records: list[dict] = []

    def record(self, user, **kwargs) -> None:
        self.records.append(kwargs)


class FakeMetrics:
    def __init__(self) -> None:
        self.increments: list[tuple] = []

    def increment(self, name, value=1.0, labels=None) -> None:
        self.increments.append((name, labels))


class FakeTurn:
    usage_model = "m"
    usage_pricing = None
    ranked_so_far: list = []
    usage_so_far = TokenUsage(7, 3)


def _message(role: MessageRole, text: str) -> ChatMessage:
    return ChatMessage(id=MessageId(text), conversation_id=CONVERSATION, role=role, content=text)


def _final_state(*, fallback_used: bool) -> dict:
    return {
        "user": USER,
        "conversation_id": CONVERSATION,
        "assistant_id": ASSISTANT,
        "fallback_used": fallback_used,
        "usage": TokenUsage(10, 2),
        "ranked": [],
        "citations": (),
        "user_message": _message(MessageRole.USER, "pergunta"),
        "assistant_message": _message(MessageRole.ASSISTANT, "resposta"),
        "context_chunks": ["c1", "c2"],
        "search_query": "pergunta reescrita",
    }


class ChatTurnRecorderTest(unittest.TestCase):
    def setUp(self) -> None:
        self.access, self.usage, self.metrics = FakeAccess(), FakeUsage(), FakeMetrics()
        self.recorder = ChatTurnRecorder(
            access_control=self.access, usage_governance=self.usage,
            metrics=self.metrics, turn=FakeTurn(),
        )

    def test_outcome_label_and_context_count(self) -> None:
        for fallback_used, outcome, chunks in ((False, "answered", 2), (True, "fallback", 0)):
            with self.subTest(outcome=outcome):
                result = self.recorder.finish_success(_final_state(fallback_used=fallback_used), mode="sync")
                self.assertEqual(self.metrics.increments[-1][1], {"mode": "sync", "outcome": outcome})
                self.assertEqual(result.used_context_chunks, chunks)
                self.assertEqual(self.usage.records[-1]["fallback_used"], fallback_used)

    def test_failure_records_progress_without_fallback(self) -> None:
        self.recorder.finish_failure(_final_state(fallback_used=False), RuntimeError("x"), mode="stream")
        record = self.usage.records[-1]
        self.assertEqual((record["failed"], record["fallback_used"]), (True, False))
        self.assertEqual(record["usage"], TokenUsage(7, 3))
        self.assertEqual(self.metrics.increments[-1][1], {"mode": "stream", "outcome": "failed"})
        details = self.access.events[-1][1]["details"]
        self.assertEqual((details["failed"], details["error_type"]), (True, "RuntimeError"))

    def test_retrieved_documents_keep_four_decimals(self) -> None:
        item = SearchResult(chunk_id="k", document_id=DocumentId("d"), score=0.123456, text="t", source_name="s.pdf")
        self.assertEqual(retrieved([item]),
                         [{"document_id": "d", "source_name": "s.pdf", "chunk_id": "k", "score": 0.1235}])


class SmallPiecesTest(unittest.TestCase):
    def test_elapsed_ms_rounds_milliseconds(self) -> None:
        self.assertAlmostEqual(elapsed_ms(time.perf_counter() - 0.25), 250, delta=20)

    def test_chat_input_is_immutable(self) -> None:
        data = ChatWithAssistantInput(user=USER, conversation_id="c1", question="q")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            data.question = "outra"  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
