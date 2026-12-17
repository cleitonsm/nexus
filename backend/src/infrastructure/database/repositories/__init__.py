"""Repositórios PostgreSQL por agregado (SPEC-023, D1).

Os nomes de antes da divisão continuam importáveis deste pacote.
"""
from .assistants import (
    PostgresAssistantRepository,
    PostgresAssistantPermissionRepository,
)
from .conversations import (
    PostgresConversationRepository,
    _citations_from_json,
    _citations_to_json,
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
    "_citations_from_json",
    "_citations_to_json",
    "PostgresDocumentRepository",
    "PostgresIngestionJobQueue",
    "PostgresReindexJobRepository",
    "PostgresAuditLogRepository",
    "PostgresAuditRetentionRepository",
]
