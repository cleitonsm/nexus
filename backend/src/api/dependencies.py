from __future__ import annotations

import logging
import os
from collections.abc import Callable, Generator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from src.application.services import (
    AccessControl,
    AssistantRuntime,
    AssistantRuntimeResolver,
    AuditTrail,
    LLMGatewayBuilder,
    build_assistant_runtime,
    resolve_default_llm,
    retrieval_defaults,
    ContextRetriever,
    DocumentIndexer,
    GroundedAnswerGenerator,
    RetrievalSettings,
    UsageGovernance,
    UsageSettings,
    PersonalDocumentRemover,
    SummarizerChat,
)
from src.application.use_cases.summary_documents import summarizer_capabilities
from src.domain import (
    Assistant,
    AuthenticatedUser,
    AuthenticationError,
    DocumentFileStorage,
    EmbeddingGateway,
    GroupDirectory,
    LLMConnection,
    LLMCredentialRepository,
    LLMGateway,
    MetricsRecorder,
    RetrievalDefaults,
    SecretCipher,
    SparseEncodingParameters,
    TokenCounter,
    TokenVerifier,
    Tracer,
    WorkflowEngine,
)
from src.infrastructure.composition import (
    UnconfiguredLLMGateway,
    build_llm_gateway_for,
    build_llm_test_gateway,
    build_document_indexer,
    build_embedding_gateway,
    build_file_storage,
    build_group_directory,
    build_metrics,
    build_tracer,
    build_workflow_engine,
    allow_insecure_llm_http,
    llm_connection_defaults,
    usage_settings,
    build_reranker_gateway,
    build_sparse_embedding_gateway,
    build_token_counter,
    build_token_verifier,
    default_sparse_encoding_parameters,
    max_file_bytes,
    retrieval_settings,
    sparse_encoding_parameters,
)
from src.infrastructure.database import (
    PostgresDocumentSummaryRepository,
    PostgresHomeAssistantPreferenceRepository,
    PostgresAssistantPermissionRepository,
    PostgresAssistantRepository,
    PostgresAuditLogRepository,
    PostgresConversationRepository,
    PostgresDocumentRepository,
    PostgresFeedbackRepository,
    PostgresIndexParametersRepository,
    PostgresIngestionJobQueue,
    PostgresReindexJobRepository,
    PostgresUsageLimiter,
    PostgresUsageRecordRepository,
    PostgresUsageSettingsRepository,
    get_db_session,
)
from src.infrastructure.database.llm_credential_repository import (
    PostgresLLMCredentialRepository,
)
from src.infrastructure.observability import (
    TracedTokenVerifier,
    TracedVectorStore,
)
from src.infrastructure.secrets import FernetSecretCipher
from src.infrastructure.vector_store import QdrantVectorStoreGateway

logger = logging.getLogger(__name__)


def get_session() -> Generator[Session, None, None]:
    yield from get_db_session()


def get_tracer() -> Tracer:
    return build_tracer()


def get_workflow_engine() -> WorkflowEngine:
    return build_workflow_engine()


def get_metrics() -> MetricsRecorder:
    return build_metrics()


def get_token_verifier() -> TokenVerifier:
    return TracedTokenVerifier(build_token_verifier(), build_tracer())


def get_current_user(
    authorization: str | None = Header(default=None),
    token_verifier: TokenVerifier = Depends(get_token_verifier),
) -> AuthenticatedUser:
    """RF-40: toda rota, exceto ``/health``, exige um token valido.

    O token nunca e registrado em log (RNF-25); so o motivo da recusa.
    """
    scheme, _, token = (authorization or "").strip().partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise _unauthenticated("authentication required")
    try:
        return token_verifier.verify(token.strip())
    except AuthenticationError as exc:
        logger.info("auth.token.rejected", extra={"reason": str(exc)})
        raise _unauthenticated("invalid or expired token") from exc


def _unauthenticated(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_permission_repository(
    session: Session = Depends(get_session),
) -> PostgresAssistantPermissionRepository:
    return PostgresAssistantPermissionRepository(session=session)


def get_audit_log_repository(
    session: Session = Depends(get_session),
) -> PostgresAuditLogRepository:
    return PostgresAuditLogRepository(session=session)


def get_access_control(
    permission_repository: PostgresAssistantPermissionRepository = Depends(
        get_permission_repository
    ),
    audit_log_repository: PostgresAuditLogRepository = Depends(
        get_audit_log_repository
    ),
) -> AccessControl:
    return AccessControl(
        permission_repository=permission_repository,
        audit_trail=AuditTrail(audit_log_repository),
    )


def get_assistant_repository(
    session: Session = Depends(get_session),
) -> PostgresAssistantRepository:
    return PostgresAssistantRepository(session=session)


def get_home_assistant_repository(
    session: Session = Depends(get_session),
) -> PostgresHomeAssistantPreferenceRepository:
    """SPEC-016: acesso rapido da tela inicial."""
    return PostgresHomeAssistantPreferenceRepository(session=session)


def get_conversation_repository(
    session: Session = Depends(get_session),
) -> PostgresConversationRepository:
    return PostgresConversationRepository(session=session)


def get_document_repository(
    session: Session = Depends(get_session),
) -> PostgresDocumentRepository:
    return PostgresDocumentRepository(session=session)


def get_secret_cipher() -> FernetSecretCipher:
    master_key = os.getenv("NEXUS_SECRETS_KEY", "")
    return FernetSecretCipher(master_key=master_key)


def get_reindex_job_repository(
    session: Session = Depends(get_session),
) -> PostgresReindexJobRepository:
    return PostgresReindexJobRepository(session=session)


def build_index_parameters_repository(
    session: Session,
) -> PostgresIndexParametersRepository:
    """PC-D2: collections sem registro assumem os parametros padrao do BM25."""
    return PostgresIndexParametersRepository(
        session=session,
        assumed_when_missing=default_sparse_encoding_parameters(),
    )


def get_index_parameters_repository(
    session: Session = Depends(get_session),
) -> PostgresIndexParametersRepository:
    return build_index_parameters_repository(session)


def get_group_directory() -> GroupDirectory:
    return build_group_directory()


def get_sparse_encoding_parameters() -> SparseEncodingParameters:
    return sparse_encoding_parameters()


def get_ingestion_job_queue(
    session: Session = Depends(get_session),
) -> PostgresIngestionJobQueue:
    return PostgresIngestionJobQueue(session=session)


def get_embedding_gateway() -> EmbeddingGateway:
    """O modelo e carregado uma unica vez por processo."""
    return build_embedding_gateway()


def get_document_indexer() -> DocumentIndexer:
    return build_document_indexer()


def get_file_storage() -> DocumentFileStorage:
    return build_file_storage()


def get_max_file_bytes() -> int:
    return max_file_bytes()



def get_vector_store_gateway() -> QdrantVectorStoreGateway:
    qdrant_url = os.getenv("QDRANT_URL", "http://qdrant:6333")
    qdrant_api_key = os.getenv("QDRANT_API_KEY", "") or None
    return QdrantVectorStoreGateway(url=qdrant_url, api_key=qdrant_api_key)


def get_token_counter() -> TokenCounter:
    return build_token_counter()


def get_context_retriever(
    embedding_gateway: EmbeddingGateway = Depends(get_embedding_gateway),
    vector_store_gateway: QdrantVectorStoreGateway = Depends(
        get_vector_store_gateway
    ),
) -> ContextRetriever:
    """Os modelos locais sao carregados uma unica vez por processo."""
    return build_context_retriever(embedding_gateway, vector_store_gateway)


def build_context_retriever(
    embedding_gateway: EmbeddingGateway,
    vector_store_gateway: QdrantVectorStoreGateway,
) -> ContextRetriever:
    return ContextRetriever(
        embedding_gateway=embedding_gateway,
        sparse_embedding_gateway=build_sparse_embedding_gateway(),
        vector_store_gateway=TracedVectorStore(vector_store_gateway, build_tracer()),
        reranker_gateway=build_reranker_gateway(),
        settings=retrieval_settings(),
    )


def get_llm_connection_default() -> LLMConnection:
    return llm_connection_defaults()


def get_llm_insecure_http_allowed() -> bool:
    return allow_insecure_llm_http()


def get_llm_credential_repository(
    session: Session = Depends(get_session),
) -> PostgresLLMCredentialRepository:
    return PostgresLLMCredentialRepository(session=session)


def get_llm_gateway_builder() -> LLMGatewayBuilder:
    """Ponto de troca do LLM nos testes de integracao."""
    return build_llm_gateway_for


def build_assistant_runtime_resolver(
    *,
    base_settings: RetrievalSettings,
    credentials: LLMCredentialRepository,
    cipher: SecretCipher,
    gateway_builder: LLMGatewayBuilder,
) -> AssistantRuntimeResolver:
    """RN-40/RN-41 a cada pergunta, sobre o padrao do ambiente."""
    environment = llm_connection_defaults()
    currency = usage_settings().pricing.currency

    def resolve(assistant: Assistant) -> AssistantRuntime:
        return build_assistant_runtime(
            assistant,
            base_settings=base_settings,
            credentials=credentials,
            cipher=cipher,
            environment=environment,
            currency=currency,
            gateway_builder=gateway_builder,
        )

    return resolve


def get_assistant_runtime_resolver(
    context_retriever: ContextRetriever = Depends(get_context_retriever),
    credentials: PostgresLLMCredentialRepository = Depends(
        get_llm_credential_repository
    ),
    cipher: FernetSecretCipher = Depends(get_secret_cipher),
    gateway_builder: LLMGatewayBuilder = Depends(get_llm_gateway_builder),
) -> AssistantRuntimeResolver:
    return build_assistant_runtime_resolver(
        base_settings=context_retriever.settings,
        credentials=credentials,
        cipher=cipher,
        gateway_builder=gateway_builder,
    )


LLMTestGatewayFactory = Callable[[LLMConnection, str], LLMGateway]


def get_llm_test_gateway_factory() -> LLMTestGatewayFactory:
    return build_llm_test_gateway


def get_retrieval_defaults() -> RetrievalDefaults:
    """Padrao global (ambiente) dos parametros de recuperacao (RN-41)."""
    return retrieval_defaults(retrieval_settings())


def get_default_llm_gateway(
    credentials: PostgresLLMCredentialRepository = Depends(
        get_llm_credential_repository
    ),
    cipher: FernetSecretCipher = Depends(get_secret_cipher),
    gateway_builder: LLMGatewayBuilder = Depends(get_llm_gateway_builder),
) -> LLMGateway:
    """LLM da credencial padrao, para o que nao pertence a um assistente."""
    return gateway_builder(
        resolve_default_llm(
            credentials=credentials,
            cipher=cipher,
            environment=llm_connection_defaults(),
            currency=usage_settings().pricing.currency,
        )
    )


def get_usage_settings() -> UsageSettings:
    """Precos e modelo do ambiente; o chat registra o modelo e o preco do
    assistente quando houver (SPEC-013, D8)."""
    return usage_settings()


def get_usage_record_repository(
    session: Session = Depends(get_session),
) -> PostgresUsageRecordRepository:
    return PostgresUsageRecordRepository(session=session)


def get_usage_settings_repository(
    session: Session = Depends(get_session),
) -> PostgresUsageSettingsRepository:
    return PostgresUsageSettingsRepository(session=session)


def get_feedback_repository(
    session: Session = Depends(get_session),
) -> PostgresFeedbackRepository:
    return PostgresFeedbackRepository(session=session)


def build_usage_governance(session: Session) -> UsageGovernance:
    return UsageGovernance(
        limiter=PostgresUsageLimiter(session=session),
        record_repository=PostgresUsageRecordRepository(session=session),
        settings_repository=PostgresUsageSettingsRepository(session=session),
        settings=usage_settings(),
        metrics=build_metrics(),
    )


def get_usage_governance(
    session: Session = Depends(get_session),
) -> UsageGovernance:
    return build_usage_governance(session)


def get_answer_generator() -> GroundedAnswerGenerator:
    """Base do chat sem assistente resolvido; com assistente, vale o
    ``get_assistant_runtime_resolver`` (SPEC-013)."""
    return GroundedAnswerGenerator(llm_gateway=UnconfiguredLLMGateway())



# --- SPEC-018: resumidor de documentos ---------------------------------------


def get_document_summary_repository(
    session: Session = Depends(get_session),
) -> PostgresDocumentSummaryRepository:
    return PostgresDocumentSummaryRepository(session=session)


def get_personal_document_remover(
    documents: PostgresDocumentRepository = Depends(get_document_repository),
    summaries: PostgresDocumentSummaryRepository = Depends(get_document_summary_repository),
    vector_store: QdrantVectorStoreGateway = Depends(get_vector_store_gateway),
    file_storage: DocumentFileStorage = Depends(get_file_storage),
    access_control: AccessControl = Depends(get_access_control),
) -> PersonalDocumentRemover:
    """RF-120: a exclusao da conversa apaga o documento pessoal antes."""
    return PersonalDocumentRemover(
        documents=documents,
        summaries=summaries,
        vector_store=vector_store,
        file_storage=file_storage,
        access_control=access_control,
    )


def get_summarizer_chat(
    documents: PostgresDocumentRepository = Depends(get_document_repository),
    summaries: PostgresDocumentSummaryRepository = Depends(get_document_summary_repository),
    max_bytes: int = Depends(get_max_file_bytes),
) -> SummarizerChat:
    """RN-61: roteamento da conversa do resumidor no chat."""
    return SummarizerChat(
        documents=documents,
        summaries=summaries,
        capabilities=summarizer_capabilities(max_bytes),
    )
