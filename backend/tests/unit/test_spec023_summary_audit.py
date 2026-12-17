"""SPEC-023, CT-190: o evento de auditoria do resumidor fica igual depois da extração.

Referência gravada em 2026-12-17, antes de dividir `_summarize` (D3): mesma
ação, mesmo recurso, mesmo usuário de sistema e os mesmos detalhes, exceto a
duração, que depende do relógio.
"""
from __future__ import annotations

import unittest

from test_summary_worker import WorkerScenario, document_text

from src.domain import AuditAction

EXPECTED_DETAILS = {
    "user_name": "Processamento de documentos (worker)",
    "owner_user_id": "ana",
    "batches": 2,
    "input_tokens": 30,
    "output_tokens": 15,
    "model": "modelo-ficticio",
    "prompt_version": "2026-10-30.1",
    "injection_flags": 0,
}


class SummaryAuditEventUnchangedTest(unittest.TestCase):
    def test_summarized_event_matches_the_reference(self) -> None:
        scenario = WorkerScenario(document_text(3, 3_000))  # dois lotes
        scenario.run()
        scenario.run()
        event = scenario.access.audit.events[-1]
        self.assertEqual(event.action, AuditAction.SUMMARY_DOCUMENT_SUMMARIZED.value)
        self.assertEqual((event.resource_type, event.resource_id, event.user_id), ("document", "d1", "system:worker"))
        details = dict(event.details)
        self.assertIsInstance(details.pop("duration_ms"), int)
        self.assertEqual(details, EXPECTED_DETAILS)



class SummaryResumeTest(unittest.TestCase):
    """Revisão do RAG (SPEC-023): na retomada, só os lotes que faltam chamam o LLM."""

    def test_resume_summarizes_only_missing_batches_and_counts_their_usage(self) -> None:
        from test_summary_worker import FailingLLM

        llm = FailingLLM("mini [1]", "mini [1]", "## Visão geral\nFinal [1].", fail_on=(2,))
        scenario = WorkerScenario(document_text(3, 3_000), llm=llm)  # dois lotes
        scenario.run()  # indexa
        scenario.run()  # um mini-resumo salvo, o outro falha
        self.assertEqual(len(scenario.summaries.list_sections(scenario.document.id)), 1)
        scenario.later()
        scenario.run()  # retomada: o mini que falta e a consolidação
        self.assertEqual(llm.count, 4)
        self.assertEqual(len(scenario.summaries.list_sections(scenario.document.id)), 2)
        event = scenario.access.audit.events[-1]
        self.assertEqual(event.action, AuditAction.SUMMARY_DOCUMENT_SUMMARIZED.value)
        self.assertEqual(event.details["batches"], 2)
        self.assertEqual((event.details["input_tokens"], event.details["output_tokens"]), (20, 10))


if __name__ == "__main__":
    unittest.main()
