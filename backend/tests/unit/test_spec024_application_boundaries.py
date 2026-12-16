"""SPEC-024: fronteiras dos casos de uso, no valor exato, um abaixo e um acima.

CT-195 (auditoria), CT-196 (DTO da conversa) e CT-197 (consumo e resumo de
documento). Cada caso cita a regra que verifica.
"""
from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta

from access_doubles import AccessFixture, InMemoryAuditLog, admin

from src.application.dto.conversation_dto import CitationDTO
from src.application.services import AuditTrail, UsageSettings
from src.application.use_cases.audit_and_session import (
    MAX_AUDIT_PAGE_SIZE,
    ListAuditEventsInput,
    ListAuditEventsUseCase,
    PurgeAuditEventsInput,
    PurgeAuditEventsUseCase,
)
from src.application.use_cases.manage_usage import (
    DEFAULT_REPORT_DAYS,
    MAX_REPORT_ROWS,
    GetUsageReportInput,
    GetUsageReportUseCase,
)
from src.application.use_cases.summarize_document import _mini_words
from src.domain import Citation, DocumentId, DomainValidationError
from src.domain.document_summary import BatchPiece, SummaryBatch

NOW = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)


class RecordingAuditLog(InMemoryAuditLog):
    def __init__(self) -> None:
        super().__init__()
        self.queries = []

    def list_events(self, query):
        self.queries.append(query)
        return super().list_events(query)


class AuditPagingTest(unittest.TestCase):
    """CT-195 (UC-13, RF-45)."""

    def setUp(self) -> None:
        self.access = AccessFixture()
        self.log = RecordingAuditLog()

    def list(self, **filters):
        return ListAuditEventsUseCase(
            audit_log_repository=self.log, access_control=self.access.control
        ).execute(ListAuditEventsInput(user=admin(), **filters))

    def test_page_size_capped_at_200(self) -> None:
        self.assertEqual(MAX_AUDIT_PAGE_SIZE, 200)
        for asked, used in ((199, 199), (200, 200), (201, 200)):
            with self.subTest(asked=asked):
                self.list(limit=asked)
                self.assertEqual(self.log.queries[-1].limit, used)
        self.list()
        self.assertEqual(self.log.queries[-1].limit, 50)  # padrão

    def test_consultation_records_only_the_filters_used(self) -> None:
        """RF-45: a própria consulta entra na trilha, só com os filtros preenchidos."""
        self.list(user_id=" ana ", occurred_from=NOW)
        filters = lambda: {k: v for k, v in self.access.audit.events[-1].details.items() if k != "user_name"}
        self.assertEqual(filters(), {"filter_user_id": "ana", "from": NOW.isoformat()})
        self.list()
        self.assertEqual(filters(), {})


class RetentionRepository:
    def __init__(self) -> None:
        self.cutoffs = []

    def purge_older_than(self, cutoff):
        self.cutoffs.append(cutoff)
        return 3


class AuditRetentionBoundaryTest(unittest.TestCase):
    """CT-195 (RNF-24, D6): retenção de pelo menos um dia."""

    def test_retention_starts_at_one_day(self) -> None:
        repository = RetentionRepository()
        use_case = PurgeAuditEventsUseCase(
            retention_repository=repository,
            audit_trail=AuditTrail(InMemoryAuditLog()),
            clock=lambda: NOW,
        )
        result = use_case.execute(PurgeAuditEventsInput(retention_days=1))
        self.assertEqual((result.removed, result.cutoff), (3, NOW - timedelta(days=1)))
        with self.assertRaises(DomainValidationError):
            use_case.execute(PurgeAuditEventsInput(retention_days=0))


class UsageRecords:
    def __init__(self) -> None:
        self.queries = []

    def summarize_by_user(self, query):
        self.queries.append(query)
        return []

    def summarize_by_conversation(self, query):
        return []


class UsageReportBoundaryTest(unittest.TestCase):
    """CT-197 (SPEC-006): relatório de consumo com 1 a 500 linhas, 30 dias por padrão."""

    def report(self, **fields):
        self.records = UsageRecords()
        GetUsageReportUseCase(
            record_repository=self.records,
            access_control=AccessFixture().control,
            settings=UsageSettings(),
            clock=lambda: NOW,
        ).execute(GetUsageReportInput(user=admin(), **fields))
        return self.records.queries[-1]

    def test_rows_between_1_and_500(self) -> None:
        self.assertEqual(MAX_REPORT_ROWS, 500)
        for asked, used in ((0, 1), (1, 1), (2, 2), (499, 499), (500, 500), (501, 500)):
            with self.subTest(asked=asked):
                self.assertEqual(self.report(limit=asked).limit, used)
        self.assertEqual(self.report().limit, 100)

    def test_default_period_is_the_last_30_days(self) -> None:
        self.assertEqual(DEFAULT_REPORT_DAYS, 30)
        query = self.report()
        self.assertEqual((query.occurred_from, query.occurred_to), (NOW - timedelta(days=30), NOW))


class CitationAvailabilityTest(unittest.TestCase):
    """CT-196 (RN-29, D10): fonte de documento excluído aparece indisponível."""

    def test_document_available_unless_removed(self) -> None:
        citation = Citation(number=1, document_id=DocumentId("d1"), chunk_id="d1:0", source_name="a.pdf", excerpt="x")
        self.assertTrue(CitationDTO.from_entity(citation).document_available)
        self.assertTrue(CitationDTO.from_entity(citation, removed_documents=frozenset({"d2"})).document_available)
        self.assertFalse(CitationDTO.from_entity(citation, removed_documents=frozenset({"d1"})).document_available)


class MiniSummaryWordsTest(unittest.TestCase):
    """CT-197 (SPEC-018, D27): mini-resumo de 150 a 500 palavras, um a cada 15 tokens."""

    def words(self, tokens: int) -> int:
        piece = BatchPiece(section_index=0, title="S", paragraph_start=0, paragraph_end=1, tokens=tokens)
        return _mini_words(SummaryBatch(pieces=(piece,)))

    def test_clamped_between_150_and_500(self) -> None:
        cases = {0: 150, 2_250: 150, 2_265: 151, 2_279: 151, 7_499: 499, 7_500: 500, 7_515: 500}
        for tokens, words in cases.items():
            with self.subTest(tokens=tokens):
                self.assertEqual(self.words(tokens), words)
                self.assertIsInstance(self.words(tokens), int)


if __name__ == "__main__":
    unittest.main()
