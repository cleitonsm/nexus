"""Portas da ingestão: fila, reindexação, extração, fatiamento, seções do resumo, arquivo original e pausa (SPEC-023, D2)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Protocol

from ..chunking import DocumentChunk, ExtractedDocument
from ..document_summary import SectionText
from ..entities import Document, IngestionJob, ReindexJob
from ..maintenance import IngestionPause
from ..value_objects import AssistantId, DocumentId


class IngestionJobQueue(Protocol):
    """Fila de processamento de documentos consumida pelo worker (RF-48)."""

    def enqueue(self, job: IngestionJob) -> IngestionJob: ...

    def reserve_next(self, now: datetime) -> IngestionJob | None:
        """Reserva o proximo job disponivel, sem disputa entre workers.

        Jobs de assistentes com reindexacao em curso nao sao reservados (D8).
        """
        ...

    def renew(self, job: IngestionJob, now: datetime) -> bool:
        """Estende a reserva do job; ``False`` se este worker deixou de ser o dono.

        Dono = mesmo ``id``, mesmo numero de tentativa e ainda ``processando``
        (SPEC-007 fix-3). Atomico no armazenamento.
        """
        ...

    def list_expired(self, reserved_before: datetime) -> list[IngestionJob]:
        """Jobs em processamento reservados antes do instante informado."""
        ...

    def complete(
        self,
        job: IngestionJob,
        document: Document,
        replaced: Document | None = None,
    ) -> None:
        """Conclui o job e grava o documento (e a versao substituida) juntos.

        Levanta ``JobOwnershipLostError`` se o job ja pertence a outra tentativa.
        """
        ...

    def retry(self, job: IngestionJob, document: Document) -> None:
        """Devolve o job a fila e o documento a pendente, na mesma transacao."""
        ...

    def fail(self, job: IngestionJob, document: Document) -> None:
        """Encerra o job com falha e grava o documento falho juntos."""
        ...


class ReindexJobRepository(Protocol):
    def save(self, job: ReindexJob) -> ReindexJob: ...

    def get_by_id(self, job_id: str) -> ReindexJob | None: ...

    def get_latest(self, assistant_id: AssistantId) -> ReindexJob | None: ...

    def get_running(self, assistant_id: AssistantId) -> ReindexJob | None: ...

    def list_running(self) -> list[ReindexJob]: ...

    def claim_next(self, now: datetime, lease: timedelta) -> ReindexJob | None:
        """PC-D4: reserva o job em curso mais antigo sem prazo valido.

        Concorrencia segura entre workers (``FOR UPDATE SKIP LOCKED``)."""
        ...

    def renew_lease(
        self,
        job_id: str,
        attempts: int,
        *,
        lease_expires_at: datetime,
        processed_documents: int,
    ) -> bool:
        """Renova a reserva e o progresso so se o job segue com esta tentativa."""
        ...

    def save_if_owner(self, job: ReindexJob, attempts: int) -> bool:
        """Grava o resultado final so se o job segue com esta tentativa."""
        ...


class SummarySectionSplitter(Protocol):
    """SPEC-018 (T5): secoes inteiras do documento para o resumo, na ordem.

    Cada paragrafo volta com no maximo ``SUMMARY_BATCH_MAX_TOKENS`` (o
    paragrafo enorme e dividido por frases), como ``plan_summary_batches`` exige.
    """

    def split(self, document: ExtractedDocument) -> tuple[SectionText, ...]: ...


class DocumentChunker(Protocol):
    def chunk(self, document: ExtractedDocument) -> list[DocumentChunk]: ...


class DocumentExtractor(Protocol):
    """Converte o arquivo enviado em blocos; ValueError para arquivo invalido."""

    def supports(self, *, filename: str | None, content_type: str | None) -> bool:
        """Indica, sem ler o conteudo, se o formato e aceito."""
        ...

    def extract(
        self,
        *,
        filename: str | None,
        content_type: str | None,
        raw_content: bytes,
    ) -> ExtractedDocument: ...


class DocumentFileStorage(Protocol):
    """Guarda o arquivo original para reprocessamento."""

    def save(
        self,
        *,
        assistant_id: AssistantId,
        document_id: DocumentId,
        filename: str,
        content: bytes,
    ) -> str:
        """Grava o arquivo e devolve a chave de armazenamento."""
        ...

    def load(self, storage_key: str) -> bytes: ...

    def delete(self, storage_key: str) -> None:
        """Remove o arquivo; chave sem arquivo nao e erro (RN-29)."""
        ...


class IngestionPauseRepository(Protocol):
    """Pausa da ingestao gravada pelo backup (SPEC-006 D10); ``None`` sem pausa."""

    def current(self) -> IngestionPause | None: ...
