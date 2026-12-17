"""Portas do domínio, reexportadas de `src.domain.ports` (SPEC-023, D2).

Cada porta mora no módulo do seu assunto; este arquivo mantém os imports antigos.
"""
from .ports.persistence import (
    HomeAssistantPreferenceRepository,
    AssistantRepository,
    DocumentRepository,
    DocumentSummaryRepository,
    ConversationRepository,
    AssistantPermissionRepository,
    FeedbackRepository,
)
from .ports.retrieval import (
    EmbeddingGateway,
    SparseVector,
    SparseEmbeddingGateway,
    SparseEncodingParameters,
    IndexParametersRepository,
    VectorChunk,
    SearchResult,
    VectorStoreGateway,
    TokenCounter,
    RerankerGateway,
)
from .ports.llm import (
    SecretCipher,
    LLMCredentialRepository,
    LLMGateway,
    AnswerJudge,
)
from .ports.ingestion import (
    IngestionJobQueue,
    ReindexJobRepository,
    SummarySectionSplitter,
    DocumentChunker,
    DocumentExtractor,
    DocumentFileStorage,
    IngestionPauseRepository,
)
from .ports.operations import (
    GroupDirectory,
    TokenVerifier,
    AuditRetentionRepository,
    AuditLogRepository,
    UsageRecordRepository,
    UsageLimiter,
    UsageSettingsRepository,
)

__all__ = [
    "AnswerJudge",
    "AssistantPermissionRepository",
    "AssistantRepository",
    "AuditLogRepository",
    "AuditRetentionRepository",
    "ConversationRepository",
    "DocumentChunker",
    "DocumentExtractor",
    "DocumentFileStorage",
    "DocumentRepository",
    "DocumentSummaryRepository",
    "EmbeddingGateway",
    "FeedbackRepository",
    "GroupDirectory",
    "HomeAssistantPreferenceRepository",
    "IndexParametersRepository",
    "IngestionJobQueue",
    "IngestionPauseRepository",
    "LLMCredentialRepository",
    "LLMGateway",
    "ReindexJobRepository",
    "RerankerGateway",
    "SearchResult",
    "SecretCipher",
    "SparseEmbeddingGateway",
    "SparseEncodingParameters",
    "SparseVector",
    "SummarySectionSplitter",
    "TokenCounter",
    "TokenVerifier",
    "UsageLimiter",
    "UsageRecordRepository",
    "UsageSettingsRepository",
    "VectorChunk",
    "VectorStoreGateway",
]
