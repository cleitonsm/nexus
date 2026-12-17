"""Portas de operação: grupos e tokens do provedor de identidade, auditoria, retenção e consumo (SPEC-023, D2)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from ..access import AuthenticatedUser
from ..audit import AuditEvent, AuditQuery
from ..usage import (
    UsageLimitDecision,
    UsageLimits,
    UsageQuery,
    UsageRecord,
    UsageSummary,
)


class GroupDirectory(Protocol):
    """Grupos existentes no provedor de identidade (PC-D6, ADR 0008)."""

    def list_groups(self) -> list[str]:
        """Nomes dos grupos, como chegam no token; levanta
        ``GroupDirectoryUnavailableError`` se o provedor nao responder."""
        ...


class TokenVerifier(Protocol):
    """Valida o token de acesso e devolve quem o apresentou (RNF-22)."""

    def verify(self, token: str) -> AuthenticatedUser:
        """Levanta ``AuthenticationError`` para qualquer token nao aceito."""
        ...


class AuditRetentionRepository(Protocol):
    """Remocao por retencao (RNF-24), separada da trilha usada pela aplicacao.

    So o comando de manutencao a recebe: nenhuma rota nem caso de uso de
    usuario consegue apagar eventos (RN-25).
    """

    def purge_older_than(self, cutoff: datetime) -> int:
        """Apaga os eventos anteriores a ``cutoff`` e devolve quantos eram."""
        ...


class AuditLogRepository(Protocol):
    """Trilha somente de inclusao: nao ha alteracao nem exclusao (RN-25)."""

    def append(self, event: AuditEvent) -> AuditEvent: ...

    def list_events(self, query: AuditQuery) -> list[AuditEvent]:
        """Eventos do mais recente para o mais antigo."""
        ...


class UsageRecordRepository(Protocol):
    """Perguntas feitas ao chat, com tokens e custo estimado (RF-57)."""

    def append(self, record: UsageRecord) -> UsageRecord: ...

    def summarize_by_user(self, query: UsageQuery) -> list[UsageSummary]: ...

    def summarize_by_conversation(self, query: UsageQuery) -> list[UsageSummary]: ...


class UsageLimiter(Protocol):
    """RN-32: decide se o usuario ainda pode perguntar na janela atual."""

    def check(
        self,
        user_id: str,
        limits: UsageLimits,
        now: datetime,
    ) -> UsageLimitDecision: ...


class UsageSettingsRepository(Protocol):
    """Limites definidos na tela; sem valor gravado, vale o do ambiente."""

    def get_limits(self) -> UsageLimits | None: ...

    def save_limits(self, limits: UsageLimits, *, updated_by: str) -> UsageLimits: ...
