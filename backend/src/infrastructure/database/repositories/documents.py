"""Repositório de documentos (SPEC-023, D1)."""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.domain import (
    AssistantId,
    ConversationDocumentExistsError,
    ConversationId,
    Document,
    DocumentId,
    DocumentMetadata,
    DocumentStatus,
)

from ..models import DocumentModel
from ..transactions import commit_or_rollback


class PostgresDocumentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, document: Document) -> Document:
        model = _write_document(self._session, document)
        try:
            commit_or_rollback(self._session)
        except IntegrityError as error:
            # SPEC-018 (D8): dois envios simultaneos na mesma conversa.
            if "uq_documents_conversation_id" in str(error.orig):
                raise ConversationDocumentExistsError(
                    "the conversation already has a document."
                ) from error
            raise
        self._session.refresh(model)
        return _document_to_entity(model)

    def save_many(self, documents: list[Document]) -> None:
        """fix-5: uma transacao so; falha no meio nao deixa gravacao parcial."""
        for document in documents:
            _write_document(self._session, document)
        commit_or_rollback(self._session)

    def get_by_id(self, document_id: DocumentId) -> Document | None:
        model = self._session.get(DocumentModel, document_id.value)
        return _document_to_entity(model) if model else None

    def list_by_assistant(self, assistant_id: AssistantId) -> list[Document]:
        """Documentos vigentes; versoes substituidas ficam de fora (D5)."""
        stmt = (
            select(DocumentModel)
            .where(
                DocumentModel.assistant_id == assistant_id.value,
                DocumentModel.status != DocumentStatus.REPLACED.value,
            )
            .order_by(DocumentModel.created_at.desc())
        )
        return [
            _document_to_entity(item)
            for item in self._session.scalars(stmt).all()
        ]

    def find_by_hash(
        self,
        assistant_id: AssistantId,
        content_hash: str,
    ) -> Document | None:
        stmt = (
            select(DocumentModel)
            .where(
                DocumentModel.assistant_id == assistant_id.value,
                DocumentModel.content_hash == content_hash,
                DocumentModel.status != DocumentStatus.REPLACED.value,
            )
            .order_by(DocumentModel.created_at)
            .limit(1)
        )
        model = self._session.scalars(stmt).first()
        return _document_to_entity(model) if model else None

    def delete(self, document_id: DocumentId) -> bool:
        model = self._session.get(DocumentModel, document_id.value)
        if model is None:
            return False
        self._session.delete(model)
        commit_or_rollback(self._session)
        return True

    def get_personal_by_conversation(
        self, conversation_id: ConversationId
    ) -> Document | None:
        """SPEC-018 (D8): o indice unico garante no maximo um."""
        model = self._session.scalars(
            select(DocumentModel).where(
                DocumentModel.conversation_id == conversation_id.value
            )
        ).first()
        return _document_to_entity(model) if model else None

    def count_personal_since(self, owner_user_id: str, since: datetime) -> int:
        """SPEC-018 (RN-60, T8): lapides e falhas contam."""
        return int(
            self._session.scalar(
                select(func.count(DocumentModel.id)).where(
                    DocumentModel.owner_user_id == owner_user_id,
                    DocumentModel.created_at > since,
                )
            )
            or 0
        )

    def list_personal_indexed(self) -> list[Document]:
        """SPEC-018: so os indexados; as lapides nao voltam (T7)."""
        stmt = select(DocumentModel).where(
            DocumentModel.owner_user_id.is_not(None),
            DocumentModel.status == DocumentStatus.INDEXED.value,
        )
        return [_document_to_entity(item) for item in self._session.scalars(stmt).all()]

    def list_personal_to_expire(self, now: datetime, limit: int) -> list[Document]:
        """SPEC-018 (RF-120, T9): vencidos ainda nao expirados, mais antigos antes."""
        stmt = (
            select(DocumentModel)
            .where(
                DocumentModel.owner_user_id.is_not(None),
                DocumentModel.status != DocumentStatus.EXPIRED.value,
                DocumentModel.expires_at <= now,
            )
            .order_by(DocumentModel.expires_at)
            .limit(limit)
        )
        return [_document_to_entity(item) for item in self._session.scalars(stmt).all()]


def _write_document(session: Session, document: Document) -> DocumentModel:
    """Inclui ou atualiza o documento na sessao, sem confirmar a transacao."""
    model = session.get(DocumentModel, document.id.value)
    if model is None:
        model = DocumentModel(id=document.id.value, created_at=document.created_at)
        session.add(model)
    model.assistant_id = document.assistant_id.value
    model.source_name = document.source_name
    model.content_hash = document.content_hash
    model.metadata_json = json.dumps(document.metadata.values)
    model.embedding_model = document.embedding_model
    model.pipeline_version = document.pipeline_version
    model.chunk_count = document.chunk_count
    model.storage_key = document.storage_key
    model.status = document.status.value
    model.failure_reason = document.failure_reason
    model.attempts = document.attempts
    model.size_bytes = document.size_bytes
    model.version = document.version
    model.replaces_document_id = (
        document.replaces_document_id.value if document.replaces_document_id else None
    )
    model.uploaded_by = document.uploaded_by
    model.owner_user_id = document.owner_user_id
    model.conversation_id = (
        document.conversation_id.value if document.conversation_id else None
    )
    model.expires_at = document.expires_at
    return model


def _document_to_entity(model: DocumentModel) -> Document:
    metadata = json.loads(model.metadata_json)
    return Document(
        id=DocumentId(model.id),
        assistant_id=AssistantId(model.assistant_id),
        source_name=model.source_name,
        content_hash=model.content_hash,
        metadata=DocumentMetadata.from_dict(metadata),
        created_at=model.created_at,
        embedding_model=model.embedding_model,
        pipeline_version=model.pipeline_version,
        chunk_count=model.chunk_count,
        storage_key=model.storage_key,
        status=DocumentStatus(model.status),
        failure_reason=model.failure_reason,
        attempts=model.attempts,
        size_bytes=model.size_bytes,
        version=model.version,
        replaces_document_id=(
            DocumentId(model.replaces_document_id)
            if model.replaces_document_id
            else None
        ),
        uploaded_by=model.uploaded_by,
        owner_user_id=model.owner_user_id,
        conversation_id=(
            ConversationId(model.conversation_id) if model.conversation_id else None
        ),
        expires_at=model.expires_at,
    )
