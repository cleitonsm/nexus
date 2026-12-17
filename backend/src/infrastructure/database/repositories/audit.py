"""Trilha de auditoria e remoção por retenção (SPEC-023, D1)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from src.domain import AuditEvent, AuditQuery

from ..models import AuditEventModel
from ..transactions import commit_or_rollback


class PostgresAuditLogRepository:
    """So inclui e consulta: nao ha operacao de alteracao nem de exclusao."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def append(self, event: AuditEvent) -> AuditEvent:
        self._session.add(
            AuditEventModel(
                id=event.id,
                occurred_at=event.occurred_at,
                user_id=event.user_id,
                action=event.action,
                resource_type=event.resource_type,
                resource_id=event.resource_id,
                details=dict(event.details),
            )
        )
        commit_or_rollback(self._session)
        return event

    def list_events(self, query: AuditQuery) -> list[AuditEvent]:
        stmt = select(AuditEventModel)
        if query.user_id is not None:
            stmt = stmt.where(AuditEventModel.user_id == query.user_id)
        if query.action is not None:
            stmt = stmt.where(AuditEventModel.action == query.action)
        if query.assistant_id is not None:
            stmt = stmt.where(
                AuditEventModel.details["assistant_id"].as_string()
                == query.assistant_id
            )
        if query.occurred_from is not None:
            stmt = stmt.where(AuditEventModel.occurred_at >= query.occurred_from)
        if query.occurred_to is not None:
            stmt = stmt.where(AuditEventModel.occurred_at <= query.occurred_to)
        stmt = (
            stmt.order_by(AuditEventModel.occurred_at.desc(), AuditEventModel.id)
            .limit(query.limit)
            .offset(query.offset)
        )
        return [
            _audit_event_to_entity(item)
            for item in self._session.scalars(stmt).all()
        ]


class PostgresAuditRetentionRepository:
    """Limpeza por retencao (D6), usada so pelo comando de manutencao.

    O gatilho de ``audit_events`` recusa qualquer DELETE, exceto dentro de uma
    transacao que ligue ``nexus.audit_purge``; ``SET LOCAL`` vale so para ela.
    """

    PURGE_SETTING = "SET LOCAL nexus.audit_purge = 'on'"

    def __init__(self, session: Session) -> None:
        self._session = session

    def purge_older_than(self, cutoff: datetime) -> int:
        try:
            self._session.execute(text(self.PURGE_SETTING))
            result = self._session.execute(
                delete(AuditEventModel).where(AuditEventModel.occurred_at < cutoff)
            )
            commit_or_rollback(self._session)
        except Exception:
            self._session.rollback()
            raise
        return int(result.rowcount or 0)


def _audit_event_to_entity(model: AuditEventModel) -> AuditEvent:
    return AuditEvent(
        id=model.id,
        user_id=model.user_id,
        action=model.action,
        resource_type=model.resource_type,
        resource_id=model.resource_id,
        details=dict(model.details or {}),
        occurred_at=model.occurred_at,
    )
