"""SPEC-024: fronteiras das regras do domínio, no valor exato, um abaixo e um acima.

CT-192 (nomes e consultas), CT-193 (limites de uso) e CT-194 (resumo de
documento). Cada caso cita a regra que verifica.
"""
from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta

from src.domain import (
    AssistantId,
    AssistantName,
    AuditQuery,
    CollectionName,
    DocumentMetadata,
    DomainValidationError,
    TokenUsage,
    UsageLimits,
    UsageQuery,
)
from src.domain.document_summary import (
    DOCUMENT_TOO_LONG,
    SUMMARY_BATCH_MAX_TOKENS,
    SUMMARY_BATCH_MIN_TOKENS,
    SUMMARY_MAX_WORDS,
    SUMMARY_PARALLEL_CALLS,
    SUMMARY_TOKENS_PER_WORD_TARGET,
    SectionTokens,
    SummarizerCapabilities,
    SummaryProgress,
    SummaryStage,
    plan_consolidation_groups,
    plan_summary_batches,
    progress_markdown,
    target_summary_words,
)
from src.domain.usage import MAX_LIMIT_VALUE, UsageWindow, evaluate_usage_limits

NOW = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)


class NameBoundariesTest(unittest.TestCase):
    """CT-192."""

    def test_assistant_name_up_to_80_characters(self) -> None:
        """RF-01: nome do assistente com no máximo 80 caracteres."""
        for size, accepted in ((79, True), (80, True), (81, False)):
            with self.subTest(size=size):
                if accepted:
                    self.assertEqual(len(AssistantName("a" * size).value), size)
                else:
                    with self.assertRaises(DomainValidationError):
                        AssistantName("a" * size)

    def test_collection_name_up_to_63_characters(self) -> None:
        """ADR 0003: nome de collection do Qdrant com no máximo 63 caracteres."""
        for size, accepted in ((62, True), (63, True), (64, False)):
            with self.subTest(size=size):
                if accepted:
                    self.assertEqual(len(CollectionName("a" * size).value), size)
                else:
                    with self.assertRaises(DomainValidationError):
                        CollectionName("a" * size)

    def test_identifiers_print_as_their_value(self) -> None:
        """Logs e auditoria mostram o identificador, não o repr (RF-45)."""
        self.assertEqual(str(AssistantId("a-1")), "a-1")
        self.assertEqual(str(AssistantName("RH")), "RH")
        self.assertEqual(str(CollectionName("Assistant A1")), "assistant-a1")

    def test_metadata_from_nothing_is_empty(self) -> None:
        for raw in (None, {}):
            with self.subTest(raw=raw):
                self.assertEqual(DocumentMetadata.from_dict(raw).values, {})

    def test_audit_query_limit_and_period(self) -> None:
        """UC-13: página de pelo menos 1 evento; período em ordem; 50 por padrão."""
        self.assertEqual((AuditQuery().limit, AuditQuery().offset), (50, 0))
        self.assertEqual(AuditQuery(limit=1).limit, 1)
        with self.assertRaises(DomainValidationError):
            AuditQuery(limit=0)
        same = NOW
        self.assertEqual(AuditQuery(occurred_from=same, occurred_to=same).occurred_to, same)
        with self.assertRaises(DomainValidationError):
            AuditQuery(occurred_from=NOW + timedelta(seconds=1), occurred_to=NOW)


class UsageBoundariesTest(unittest.TestCase):
    """CT-193 (SPEC-006 D3, RN-32)."""

    def test_limit_values_from_zero_to_the_ceiling(self) -> None:
        for value, accepted in ((-1, False), (0, True), (MAX_LIMIT_VALUE, True), (MAX_LIMIT_VALUE + 1, False)):
            with self.subTest(value=value):
                if accepted:
                    self.assertEqual(UsageLimits(per_minute=value).per_minute, value)
                else:
                    with self.assertRaises(DomainValidationError):
                        UsageLimits(per_minute=value)
        self.assertEqual(MAX_LIMIT_VALUE, 1_000_000)

    def test_zero_turns_a_window_off(self) -> None:
        self.assertFalse(UsageLimits(per_minute=0, per_day=0).enabled)
        self.assertTrue(UsageLimits(per_minute=1, per_day=0).enabled)
        self.assertTrue(UsageLimits(per_minute=0, per_day=1).enabled)
        self.assertEqual((UsageLimits().per_minute, UsageLimits().per_day), (20, 500))

    def test_minute_window_is_sliding_and_open_at_the_start(self) -> None:
        """RN-32: só contam as perguntas dos últimos 60 s, sem incluir a de 60 s atrás."""
        limits = UsageLimits(per_minute=2, per_day=0)
        older = [NOW - timedelta(seconds=60), NOW - timedelta(seconds=10)]
        self.assertTrue(evaluate_usage_limits(limits, older, NOW).allowed)
        inside = [NOW - timedelta(seconds=59), NOW - timedelta(seconds=10)]
        decision = evaluate_usage_limits(limits, inside, NOW)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.window, UsageWindow.MINUTE)
        self.assertEqual(decision.limit, 2)
        self.assertEqual(decision.retry_at, NOW - timedelta(seconds=59) + timedelta(seconds=60))

    def test_usage_query_limit_and_period(self) -> None:
        self.assertEqual(UsageQuery(occurred_from=NOW, occurred_to=NOW).limit, 100)
        self.assertEqual(UsageQuery(occurred_from=NOW, occurred_to=NOW, limit=1).limit, 1)
        with self.assertRaises(DomainValidationError):
            UsageQuery(occurred_from=NOW, occurred_to=NOW, limit=0)
        with self.assertRaises(DomainValidationError):
            UsageQuery(occurred_from=NOW + timedelta(seconds=1), occurred_to=NOW)

    def test_total_tokens_adds_input_and_output(self) -> None:
        """RF-57: o consumo soma entrada e saída."""
        self.assertEqual(TokenUsage(300, 40).total_tokens, 340)
        self.assertEqual((TokenUsage(1, 2) + TokenUsage(10, 20)), TokenUsage(11, 22))


def section(index: int, *tokens: int) -> SectionTokens:
    return SectionTokens(index=index, title=f"Seção {index}", paragraph_tokens=tokens)


class SummaryBoundariesTest(unittest.TestCase):
    """CT-194 (SPEC-018, RN-62, RN-63, D23, D27, D44)."""

    def test_constants_of_the_rules(self) -> None:
        self.assertEqual((SUMMARY_BATCH_MIN_TOKENS, SUMMARY_BATCH_MAX_TOKENS), (4_000, 8_000))
        self.assertEqual((SUMMARY_MAX_WORDS, SUMMARY_TOKENS_PER_WORD_TARGET), (1_000, 40))
        self.assertEqual(SUMMARY_PARALLEL_CALLS, 4)

    def test_target_words_clamped_between_300_and_1000(self) -> None:
        """RN-62: clamp(300, 1000, tokens / 40), com divisão inteira."""
        cases = {0: 300, 12_000: 300, 12_040: 301, 40_000: 1_000, 40_039: 1_000, 39_999: 999, 40_079: 1_000}
        for tokens, words in cases.items():
            with self.subTest(tokens=tokens):
                self.assertEqual(target_summary_words(tokens), words)
                self.assertIsInstance(target_summary_words(tokens), int)
        with self.assertRaises(DomainValidationError):
            target_summary_words(-1)

    def test_section_at_the_maximum_is_one_piece(self) -> None:
        """RN-63: seção até 8 mil tokens vira uma fatia só; acima, várias."""
        at_max = plan_summary_batches([section(0, 4_000, 4_000)])
        self.assertEqual(len(at_max[0].pieces), 1)
        above = plan_summary_batches([section(0, 4_000, 4_001)])
        self.assertEqual(sum(len(batch.pieces) for batch in above), 2)

    def test_last_small_batch_joins_the_previous_up_to_the_maximum(self) -> None:
        """RN-63: o último lote abaixo de 4 mil se junta ao anterior se couber em 8 mil."""
        joined = plan_summary_batches([section(0, 6_000), section(1, 2_000)])
        self.assertEqual(len(joined), 1)
        kept = plan_summary_batches([section(0, 6_000), section(1, 2_001)])
        self.assertEqual(len(kept), 2)  # 8 001 passa do máximo: o último fica sozinho
        apart = plan_summary_batches([section(0, 6_000), section(1, 4_000)])
        self.assertEqual(len(apart), 2)

    def test_empty_sections_are_skipped(self) -> None:
        batches = plan_summary_batches([section(0, 0), section(1, 500)])
        self.assertEqual([piece.section_index for piece in batches[0].pieces], [1])
        with self.assertRaises(DomainValidationError):
            plan_summary_batches([section(0, 0)])

    def test_consolidation_groups_fit_the_maximum(self) -> None:
        """D23: um grupo até 8 mil tokens de mini-resumos; acima, grupos que cabem."""
        self.assertEqual(plan_consolidation_groups([4_000, 4_000]), ((0, 1),))
        self.assertEqual(plan_consolidation_groups([4_000, 4_001]), ((0,), (1,)))
        self.assertEqual(plan_consolidation_groups([3_000, 5_000, 1]), ((0, 1), (2,)))
        self.assertEqual(plan_consolidation_groups([]), ())
        self.assertEqual(plan_consolidation_groups([0]), ((0,),))
        with self.assertRaises(DomainValidationError):
            plan_consolidation_groups([-1])

    def test_capabilities_limits_must_be_positive(self) -> None:
        ok = SummarizerCapabilities(formats=("pdf",), max_bytes=1, max_tokens=1, retention_days=1, daily_limit=0)
        self.assertEqual(ok.daily_limit, 0)
        for field, value in (("max_bytes", 0), ("max_tokens", 0), ("retention_days", 0), ("daily_limit", -1)):
            with self.subTest(field=field):
                with self.assertRaises(DomainValidationError):
                    SummarizerCapabilities(**{"formats": ("pdf",), "max_bytes": 10, field: value})
        self.assertEqual(SummarizerCapabilities(formats=("pdf",), max_bytes=10 * 1024 * 1024).max_megabytes_label, "10 MB")
        self.assertEqual(SummarizerCapabilities(formats=("pdf",), max_bytes=1536 * 1024).max_megabytes_label, "1,5 MB")


class ProgressMessageTest(unittest.TestCase):
    """CT-194: D34 e D36, a resposta sem LLM em cada etapa do resumo."""

    def message(self, stage: SummaryStage, **fields) -> str:
        return progress_markdown(SummaryProgress(stage=stage, **fields), "contrato.pdf")

    def test_one_message_per_stage(self) -> None:
        expected = {
            SummaryStage.UPLOADED: "Recebi **contrato.pdf**. O processamento começa em instantes.",
            SummaryStage.EXTRACTING: "Estou lendo **contrato.pdf**.",
            SummaryStage.INDEXING: "Estou preparando **contrato.pdf** para as perguntas.",
            SummaryStage.READY: "O resumo de **contrato.pdf** está pronto.",
            SummaryStage.EXPIRED: "O documento **contrato.pdf** expirou e foi apagado.",
        }
        for stage, start in expected.items():
            with self.subTest(stage=stage):
                self.assertTrue(self.message(stage).startswith(start), self.message(stage))

    def test_summarizing_shows_the_part_only_with_a_total(self) -> None:
        self.assertIn("Estou resumindo **contrato.pdf**: parte 2 de 5.", self.message(SummaryStage.SUMMARIZING, done=2, total=5))
        self.assertIn("Estou resumindo **contrato.pdf**. O resumo", self.message(SummaryStage.SUMMARIZING))

    def test_failures(self) -> None:
        retry = self.message(SummaryStage.FAILED, questions_available=True)
        self.assertIn("Tentar resumir de novo", retry)
        too_long = self.message(SummaryStage.FAILED, failure_code=DOCUMENT_TOO_LONG, failure_detail=" Tem 90 mil tokens. ")
        self.assertEqual(too_long, "Tem 90 mil tokens. Envie um documento menor em uma **Nova conversa**.")
        with_reason = self.message(SummaryStage.FAILED, failure_detail="Arquivo corrompido.")
        self.assertIn("Não consegui processar **contrato.pdf**. Arquivo corrompido. Envie", with_reason)
        without = self.message(SummaryStage.FAILED)
        self.assertIn("Não consegui processar **contrato.pdf**. Envie", without)
        too_long_without_detail = self.message(SummaryStage.FAILED, failure_code=DOCUMENT_TOO_LONG)
        self.assertIn("Não consegui processar", too_long_without_detail)


if __name__ == "__main__":
    unittest.main()
