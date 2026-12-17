"""SPEC-023: saídas antes do processamento, extraídas de ProcessNextIngestionJobUseCase.

Documento excluído antes da reserva encerra sem tocar na fila; documento pessoal
expirado (lápide, SPEC-018) encerra o job sem regravar o documento.
"""
from __future__ import annotations

import unittest

from src.application.use_cases.process_ingestion import _finished_before_start
from src.domain import AssistantId, Document, DocumentId, DocumentStatus, IngestionJob


class RecordingQueue:
    def __init__(self) -> None:
        self.completed = []

    def complete(self, job, document, result):
        self.completed.append((job, document, result))


def document(status: DocumentStatus) -> Document:
    return Document(
        id=DocumentId("d1"), assistant_id=AssistantId("a1"), source_name="a.txt",
        content_hash="h", status=status,
    )


class FinishedBeforeStartTest(unittest.TestCase):
    def setUp(self) -> None:
        self.queue = RecordingQueue()
        self.job = IngestionJob(id="j1", document_id=DocumentId("d1"))

    def test_deleted_document_ends_without_touching_the_queue(self) -> None:
        self.assertIs(_finished_before_start(self.queue, self.job, None), True)
        self.assertEqual(self.queue.completed, [])

    def test_expired_document_completes_the_job(self) -> None:
        expired = document(DocumentStatus.EXPIRED)
        self.assertIs(_finished_before_start(self.queue, self.job, expired), True)
        [(job, saved, result)] = self.queue.completed
        self.assertEqual((job.id, saved, result), ("j1", expired, None))

    def test_pending_document_goes_on(self) -> None:
        self.assertIs(_finished_before_start(self.queue, self.job, document(DocumentStatus.PENDING)), False)
        self.assertEqual(self.queue.completed, [])


if __name__ == "__main__":
    unittest.main()
