"""Repositórios PostgreSQL por agregado (SPEC-023, D1).

Os nomes de antes da divisão continuam importáveis deste pacote.
"""
from .assistants import (
    PostgresAssistantRepository,
    PostgresAssistantPermissionRepository,
)
from .conversations import (
    PostgresConversationRepository,
)
from .documents import (
    PostgresDocumentRepository,
)
from .ingestion import (
    PostgresIngestionJobQueue,
    PostgresReindexJobRepository,
)
from .audit import (
    PostgresAuditLogRepository,
    PostgresAuditRetentionRepository,
)

__all__ = [
    "PostgresAssistantRepository",
    "PostgresAssistantPermissionRepository",
    "PostgresConversationRepository",
    "PostgresDocumentRepository",
    "PostgresIngestionJobQueue",
    "PostgresReindexJobRepository",
    "PostgresAuditLogRepository",
    "PostgresAuditRetentionRepository",
]
