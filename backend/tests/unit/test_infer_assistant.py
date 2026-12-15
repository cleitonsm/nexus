"""CT-168 (SPEC-021): inferência do assistente pela porta ``WorkflowEngine``.

Antes da SPEC o arquivo não tinha teste: nenhum dos 21 mutantes era coberto.
"""
from __future__ import annotations

import json
import unittest

from chat_doubles import ScriptedLLM
from workflow_doubles import SequentialWorkflowEngine

from src.application.use_cases.infer_assistant import InferAssistantInput, InferAssistantUseCase
from src.domain import WorkflowEngine

CATALOG = [
    {"id": "a1", "name": "Jurídico", "description": "Contratos", "initial_prompt": None},
    {"id": "b2", "name": "RH", "description": "Férias", "initial_prompt": "Seja breve"},
]


def run(answer: str, *, question: str = "Como tiro férias?", assistants=CATALOG):
    llm = ScriptedLLM(answer)
    engine = SequentialWorkflowEngine()
    use_case = InferAssistantUseCase(llm, workflow_engine=engine)
    output = use_case.execute(InferAssistantInput(question=question, assistants=list(assistants)))
    return output.assistant_id, llm, engine


class InferAssistantTest(unittest.TestCase):
    def test_returns_the_assistant_the_llm_chose(self) -> None:
        assistant_id, llm, engine = run(json.dumps({"assistant_id": "b2"}))
        self.assertEqual(assistant_id, "b2")
        self.assertEqual(len(llm.calls), 1)
        self.assertEqual(len(engine.graphs), 1)  # o grafo é montado pela porta

    def test_id_with_spaces_is_trimmed_before_validation(self) -> None:
        self.assertEqual(run('{"assistant_id": "  a1 "}')[0], "a1")

    def test_invalid_or_missing_choice_returns_none(self) -> None:
        cases = {
            "id fora do catálogo": '{"assistant_id": "zz9"}',
            "null": '{"assistant_id": null}',
            "vazio": '{"assistant_id": "   "}',
            "número": '{"assistant_id": 7}',
            "sem a chave": '{"outro": "a1"}',
            "texto livre": "o assistente certo é o a1",
            "JSON que não é objeto": '["a1"]',
            "resposta vazia": "",
        }
        for label, answer in cases.items():
            with self.subTest(label):
                self.assertIsNone(run(answer)[0])

    def test_prompt_carries_question_and_catalog(self) -> None:
        _, llm, _ = run('{"assistant_id": "a1"}', question="  Quem cuida de contratos?  ")
        call = llm.calls[0]
        self.assertIn("Quem cuida de contratos?", call["prompt"])
        self.assertNotIn("  Quem cuida", call["prompt"])  # pergunta sem espaços nas pontas
        self.assertIn('"id": "b2"', call["prompt"])
        self.assertIn("Seja breve", call["prompt"])
        self.assertEqual((call["context_chunks"], call["conversation_history"]), ([], []))
        self.assertIn("Jur\\u00eddico", call["prompt"])  # catálogo em ASCII escapado

    def test_input_and_output_are_immutable(self) -> None:
        import dataclasses

        from src.application.use_cases.infer_assistant import InferAssistantOutput

        data = InferAssistantInput(question="q", assistants=[])
        with self.assertRaises(dataclasses.FrozenInstanceError):
            data.question = "x"  # type: ignore[misc]
        with self.assertRaises(dataclasses.FrozenInstanceError):
            InferAssistantOutput(assistant_id=None).assistant_id = "a1"  # type: ignore[misc]

    def test_empty_question_is_rejected(self) -> None:
        for question in ("", "   "):
            with self.subTest(question=repr(question)):
                with self.assertRaises(ValueError):
                    run('{"assistant_id": "a1"}', question=question)

    def test_without_assistants_the_llm_is_not_called(self) -> None:
        assistant_id, llm, _ = run('{"assistant_id": "a1"}', assistants=[])
        self.assertIsNone(assistant_id)
        self.assertEqual(llm.calls, [])

    def test_engine_satisfies_the_domain_port(self) -> None:
        self.assertIsInstance(SequentialWorkflowEngine(), WorkflowEngine)


if __name__ == "__main__":
    unittest.main()
