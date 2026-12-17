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


if __name__ == "__main__":
    unittest.main()
