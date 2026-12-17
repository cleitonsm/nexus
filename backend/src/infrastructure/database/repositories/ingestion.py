"""Fila de ingestão e jobs de reindexação, com lease por dono (SPEC-023, D1)."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.domain import (
    AssistantId,
    Document,
    DocumentId,
    IngestionJob,
    IngestionJobKind,
    IngestionJobStatus,
    JobOwnershipLostError,
    ReindexInProgressError,
    ReindexJob,
    ReindexStatus,
)

from ..models import DocumentModel, IngestionJobModel, ReindexJobModel
from ..transactions import commit_or_rollback
from .documents import _write_document


class PostgresIngestionJobQueue:
    """Fila sobre a tabela ``ingestion_jobs`` (ADR 0009).

    A reserva usa ``FOR UPDATE SKIP LOCKED``: varios workers consultam ao
    mesmo tempo sem pegar o mesmo job. Conclusao, nova tentativa e falha
    gravam job e documento numa unica transacao.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def enqueue(self, job: IngestionJob) -> IngestionJob:
        model = IngestionJobModel(id=job.id, created_at=job.created_at)
        _apply_job(model, job)
        self._session.add(model)
        commit_or_rollback(self._session)
        return job

    def reserve_next(self, now: datetime) -> IngestionJob | None:
        reindexing = (
            select(ReindexJobModel.id)
            .where(
                ReindexJobModel.assistant_id == DocumentModel.assistant_id,
                ReindexJobModel.status == ReindexStatus.RUNNING.value,
            )
            .exists()
        )
        stmt = (
            select(IngestionJobModel)
            .join(DocumentModel, DocumentModel.id == IngestionJobModel.document_id)
            .where(
                IngestionJobModel.status == IngestionJobStatus.PENDING.value,
                IngestionJobModel.available_at <= now,
                ~reindexing,
            )
            .order_by(IngestionJobModel.available_at, IngestionJobModel.created_at)
            .limit(1)
            .with_for_update(skip_locked=True, of=IngestionJobModel)
        )
        model = self._session.scalars(stmt).first()
        if model is None:
            self._session.rollback()
            return None
        job = _ingestion_job_to_entity(model).reserve(now)
        _apply_job(model, job)
        commit_or_rollback(self._session)
        return job

    def renew(self, job: IngestionJob, now: datetime) -> bool:
        """UPDATE condicional: so o dono (id, tentativa, processando) renova."""
        result = self._session.execute(
            update(IngestionJobModel)
            .where(*_ingestion_owner(job))
            .values(reserved_at=now)
        )
        commit_or_rollback(self._session)
        return result.rowcount == 1

    def list_expired(self, reserved_before: datetime) -> list[IngestionJob]:
        stmt = select(IngestionJobModel).where(
            IngestionJobModel.status == IngestionJobStatus.PROCESSING.value,
            IngestionJobModel.reserved_at < reserved_before,
        )
        jobs = [
            _ingestion_job_to_entity(item)
            for item in self._session.scalars(stmt).all()
        ]
        self._session.rollback()
        return jobs

    def complete(
        self,
        job: IngestionJob,
        document: Document,
        replaced: Document | None = None,
    ) -> None:
        documents = [document] if replaced is None else [document, replaced]
        self._write(job, documents)

    def retry(self, job: IngestionJob, document: Document) -> None:
        self._write(job, [document])

    def fail(self, job: IngestionJob, document: Document) -> None:
        self._write(job, [document])

    def _write(self, job: IngestionJob, documents: list[Document]) -> None:
        try:
            # Gravacao condicionada ao dono: se outra tentativa assumiu o job,
            # nada e gravado (SPEC-007 fix-3).
            result = self._session.execute(
                update(IngestionJobModel)
                .where(*_ingestion_owner(job))
                .values(**_job_values(job))
            )
            if result.rowcount != 1:
                self._session.rollback()
                raise JobOwnershipLostError(job.id)
            for document in documents:
                # Documento excluido durante o processamento nao volta (C4).
                if self._session.get(DocumentModel, document.id.value) is not None:
                    _write_document(self._session, document)
            commit_or_rollback(self._session)
        except Exception:
            self._session.rollback()
            raise


class PostgresReindexJobRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, job: ReindexJob) -> ReindexJob:
        model = self._session.get(ReindexJobModel, job.id)
        if model is None:
            model = ReindexJobModel(
                id=job.id,
                assistant_id=job.assistant_id.value,
                started_at=job.started_at,
            )
            self._session.add(model)
        model.target_collection = job.target_collection
        model.status = job.status.value
        model.total_documents = job.total_documents
        model.processed_documents = job.processed_documents
        model.error = job.error
        model.finished_at = job.finished_at
        model.attempts = job.attempts
        model.lease_expires_at = job.lease_expires_at
        try:
            commit_or_rollback(self._session)
        except IntegrityError as exc:
            self._session.rollback()
            raise ReindexInProgressError(
                "a reindex is already in progress for this assistant."
            ) from exc
        self._session.refresh(model)
        return _reindex_job_to_entity(model)

    def get_by_id(self, job_id: str) -> ReindexJob | None:
        model = self._session.get(ReindexJobModel, job_id)
        return _reindex_job_to_entity(model) if model else None

    def get_latest(self, assistant_id: AssistantId) -> ReindexJob | None:
        stmt = (
            select(ReindexJobModel)
            .where(ReindexJobModel.assistant_id == assistant_id.value)
            .order_by(ReindexJobModel.started_at.desc())
            .limit(1)
        )
        model = self._session.scalars(stmt).first()
        return _reindex_job_to_entity(model) if model else None

    def get_running(self, assistant_id: AssistantId) -> ReindexJob | None:
        stmt = select(ReindexJobModel).where(
            ReindexJobModel.assistant_id == assistant_id.value,
            ReindexJobModel.status == ReindexStatus.RUNNING.value,
        )
        model = self._session.scalars(stmt).first()
        return _reindex_job_to_entity(model) if model else None

    def list_running(self) -> list[ReindexJob]:
        stmt = select(ReindexJobModel).where(
            ReindexJobModel.status == ReindexStatus.RUNNING.value
        )
        return [
            _reindex_job_to_entity(item)
            for item in self._session.scalars(stmt).all()
        ]

    def renew_lease(
        self,
        job_id: str,
        attempts: int,
        *,
        lease_expires_at: datetime,
        processed_documents: int,
    ) -> bool:
        result = self._session.execute(
            update(ReindexJobModel)
            .where(*_reindex_owner(job_id, attempts))
            .values(
                lease_expires_at=lease_expires_at,
                processed_documents=processed_documents,
            )
        )
        commit_or_rollback(self._session)
        return result.rowcount == 1

    def save_if_owner(self, job: ReindexJob, attempts: int) -> bool:
        result = self._session.execute(
            update(ReindexJobModel)
            .where(*_reindex_owner(job.id, attempts))
            .values(
                target_collection=job.target_collection,
                status=job.status.value,
                total_documents=job.total_documents,
                processed_documents=job.processed_documents,
                error=job.error,
                finished_at=job.finished_at,
                attempts=job.attempts,
                lease_expires_at=job.lease_expires_at,
            )
        )
        commit_or_rollback(self._session)
        return result.rowcount == 1

    def claim_next(self, now: datetime, lease: timedelta) -> ReindexJob | None:
        """PC-D4: reserva com ``FOR UPDATE SKIP LOCKED``, como a fila de ingestao."""
        stmt = (
            select(ReindexJobModel)
            .where(
                ReindexJobModel.status == ReindexStatus.RUNNING.value,
                or_(
                    ReindexJobModel.lease_expires_at.is_(None),
                    ReindexJobModel.lease_expires_at <= now,
                ),
            )
            .order_by(ReindexJobModel.started_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        model = self._session.scalars(stmt).first()
        if model is None:
            self._session.rollback()
            return None
        job = _reindex_job_to_entity(model).claim(now, lease)
        model.attempts = job.attempts
        model.lease_expires_at = job.lease_expires_at
        commit_or_rollback(self._session)
        self._session.refresh(model)
        return _reindex_job_to_entity(model)


def _reindex_owner(job_id: str, attempts: int) -> tuple:
    return (
        ReindexJobModel.id == job_id,
        ReindexJobModel.attempts == attempts,
        ReindexJobModel.status == ReindexStatus.RUNNING.value,
    )


def _ingestion_owner(job: IngestionJob) -> tuple:
    return (
        IngestionJobModel.id == job.id,
        IngestionJobModel.attempts == job.attempts,
        IngestionJobModel.status == IngestionJobStatus.PROCESSING.value,
    )


def _job_values(job: IngestionJob) -> dict[str, object]:
    return {
        "document_id": job.document_id.value,
        "kind": job.kind.value,
        "status": job.status.value,
        "attempts": job.attempts,
        "available_at": job.available_at,
        "reserved_at": job.reserved_at,
        "last_error": job.last_error,
    }


def _apply_job(model: IngestionJobModel, job: IngestionJob) -> None:
    model.document_id = job.document_id.value
    model.kind = job.kind.value
    model.status = job.status.value
    model.attempts = job.attempts
    model.available_at = job.available_at
    model.reserved_at = job.reserved_at
    model.last_error = job.last_error


def _ingestion_job_to_entity(model: IngestionJobModel) -> IngestionJob:
    return IngestionJob(
        id=model.id,
        document_id=DocumentId(model.document_id),
        kind=IngestionJobKind(model.kind),
        status=IngestionJobStatus(model.status),
        attempts=model.attempts,
        available_at=model.available_at,
        reserved_at=model.reserved_at,
        last_error=model.last_error,
        created_at=model.created_at,
    )


def _reindex_job_to_entity(model: ReindexJobModel) -> ReindexJob:
    return ReindexJob(
        id=model.id,
        assistant_id=AssistantId(model.assistant_id),
        target_collection=model.target_collection,
        status=ReindexStatus(model.status),
        total_documents=model.total_documents,
        processed_documents=model.processed_documents,
        error=model.error,
        started_at=model.started_at,
        finished_at=model.finished_at,
        attempts=model.attempts or 0,
        lease_expires_at=model.lease_expires_at,
    )
