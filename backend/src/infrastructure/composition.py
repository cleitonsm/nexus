"""Montagem dos adaptadores de indexacao e de recuperacao.

Usada pelos pontos de entrada (API e comando de avaliacao), para que ambos
indexem e recuperem com exatamente o mesmo pipeline e os mesmos parametros.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from decimal import Decimal, InvalidOperation
from functools import lru_cache

from src.application.services import (
    DocumentIndexer,
    IngestionSettings,
    ResolvedLLM,
    RetrievalSettings,
    UsageSettings,
)
from src.application.use_cases.reindex_assistant import ReindexSettings
from src.domain import (
    PROVIDER_ENDPOINTS,
    ChatMessage,
    ContextChunk,
    LLMCompletion,
    LLMConnection,
    LLMGateway,
    LLMPricing,
    LLMStreamChunk,
    LLMProvider,
    SparseEncodingParameters,
    UsageLimits,
    WorkflowEngine,
)
from src.infrastructure.auth import (
    KeycloakGroupDirectory,
    KeycloakTokenVerifier,
    http_jwks_fetcher,
    issuer_url,
)
from src.infrastructure.chunking import StructuralDocumentChunker
from src.infrastructure.documents import (
    DEFAULT_OCR_LANGUAGES,
    DEFAULT_OCR_MAX_PAGES,
    SupportedDocumentExtractor,
    TesseractPdfOcr,
)
from src.infrastructure.embeddings import (
    DEFAULT_BM25_AVERAGE_LENGTH,
    DEFAULT_BM25_B,
    DEFAULT_BM25_K1,
    Bm25SparseEmbeddingGateway,
    SentenceTransformerEmbeddingGateway,
    SentenceTransformerTokenCounter,
)
from src.infrastructure.llm import HttpChatCompletionsLLM
from src.infrastructure.observability import (
    MetricsRegistry,
    OtlpJsonSpanExporter,
    SpanTracer,
    TracedLLMGateway,
)
from src.infrastructure.reranking import CrossEncoderRerankerGateway
from src.infrastructure.storage import LocalDocumentFileStorage

logger = logging.getLogger(__name__)

DEFAULT_EMBEDDING_MODEL = (
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
DEFAULT_VECTOR_SIZE = 384
DEFAULT_OVERLAP_SENTENCES = 1
DEFAULT_PREFIX_MAX_TOKENS = 32
# RN-30 e D3: 25 MB (decisao de 2026-10-08; a Fase 2 usava 20 MB).
DEFAULT_MAX_FILE_BYTES = 25 * 1024 * 1024
DEFAULT_DOCUMENTS_DIR = "/app/data/documents"
DEFAULT_RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
DEFAULT_KEYCLOAK_URL = "http://localhost:8080"
DEFAULT_KEYCLOAK_REALM = "nexus"
DEFAULT_OIDC_AUDIENCE = "nexus-api"
DEFAULT_BACKEND_CLIENT_ID = "nexus-backend"
DEFAULT_CORS_ALLOWED_ORIGINS = "http://localhost:4200"
DEFAULT_AUDIT_RETENTION_DAYS = 365
JWKS_PATH = "/protocol/openid-connect/certs"
DEFAULT_LLM_MODEL = "gpt-4o-mini"
# SPEC-006 D3 (decisao de 2026-10-08): 20 perguntas por minuto e 500 por dia.
DEFAULT_RATE_LIMIT_PER_MINUTE = 20
DEFAULT_RATE_LIMIT_PER_DAY = 500
# Precos de tabela do gpt-4o-mini, em USD por mil tokens (estimativa).
DEFAULT_LLM_PRICE_INPUT_PER_1K = "0.00015"
DEFAULT_LLM_PRICE_OUTPUT_PER_1K = "0.0006"
DEFAULT_LLM_PRICE_CURRENCY = "USD"
DEFAULT_OTEL_SERVICE_NAME = "nexus-backend"


def embedding_model_name() -> str:
    return os.getenv("EMBEDDING_MODEL_NAME", "").strip() or DEFAULT_EMBEDDING_MODEL


@lru_cache(maxsize=1)
def build_embedding_gateway() -> SentenceTransformerEmbeddingGateway:
    return SentenceTransformerEmbeddingGateway(
        model_name=embedding_model_name(),
        expected_dimension=_int_env("EMBEDDING_VECTOR_SIZE", DEFAULT_VECTOR_SIZE),
    )


@lru_cache(maxsize=1)
def build_token_counter() -> SentenceTransformerTokenCounter:
    """Tokenizador do modelo de embedding.

    Mede os chunks e, por aproximacao, os orcamentos de contexto e de
    historico: o tokenizador do provedor de LLM nao esta disponivel localmente.
    """
    return SentenceTransformerTokenCounter(model_name=embedding_model_name())


@lru_cache(maxsize=1)
def build_sparse_embedding_gateway() -> Bm25SparseEmbeddingGateway:
    """Mudar estes parametros exige reindexar: os vetores ja gravados nao mudam.

    A mudanca e detectada (PC-D2): cada collection registra os parametros com
    que foi gerada, e a diferenca aparece no estado do indice e no log.
    """
    return Bm25SparseEmbeddingGateway(**bm25_parameters())


def bm25_parameters() -> dict[str, float]:
    return {
        "k1": _float_env("BM25_K1", DEFAULT_BM25_K1),
        "b": _float_env("BM25_B", DEFAULT_BM25_B),
        "average_length": _float_env(
            "BM25_AVG_LENGTH", DEFAULT_BM25_AVERAGE_LENGTH
        ),
    }


def sparse_encoding_parameters() -> SparseEncodingParameters:
    """Parametros do BM25 vigentes no ambiente."""
    return SparseEncodingParameters(**bm25_parameters())


def default_sparse_encoding_parameters() -> SparseEncodingParameters:
    """Parametros assumidos para collections anteriores ao registro (PC-D2)."""
    return SparseEncodingParameters(
        k1=DEFAULT_BM25_K1,
        b=DEFAULT_BM25_B,
        average_length=DEFAULT_BM25_AVERAGE_LENGTH,
    )


def reranker_model_name() -> str:
    return os.getenv("RERANKER_MODEL_NAME", "").strip() or DEFAULT_RERANKER_MODEL


@lru_cache(maxsize=1)
def build_reranker_gateway() -> CrossEncoderRerankerGateway:
    return CrossEncoderRerankerGateway(model_name=reranker_model_name())


def retrieval_settings() -> RetrievalSettings:
    """Parametros da SPEC-003; os padroes estao em ``RetrievalSettings``."""
    defaults = RetrievalSettings()
    return RetrievalSettings(
        candidates=_int_env("RETRIEVAL_CANDIDATES", defaults.candidates),
        top_n=_int_env("RERANK_TOP_N", defaults.top_n),
        min_score=_float_env("RELEVANCE_MIN_SCORE", defaults.min_score),
        context_token_budget=_int_env(
            "CONTEXT_TOKEN_BUDGET", defaults.context_token_budget
        ),
        history_token_budget=_int_env(
            "HISTORY_TOKEN_BUDGET", defaults.history_token_budget
        ),
        structural_context_token_budget=_int_env(
            "STRUCTURAL_CONTEXT_TOKEN_BUDGET",
            defaults.structural_context_token_budget,
        ),
    )


@lru_cache(maxsize=1)
def build_document_chunker() -> StructuralDocumentChunker:
    """``CHUNK_MAX_TOKENS`` vazio significa o limite do modelo carregado."""
    token_counter = build_token_counter()
    return StructuralDocumentChunker(
        token_counter=token_counter,
        max_tokens=_int_env("CHUNK_MAX_TOKENS", token_counter.max_tokens),
        overlap_sentences=_int_env(
            "CHUNK_OVERLAP_SENTENCES", DEFAULT_OVERLAP_SENTENCES
        ),
        max_prefix_tokens=_int_env(
            "CHUNK_PREFIX_MAX_TOKENS", DEFAULT_PREFIX_MAX_TOKENS
        ),
    )


def build_ocr() -> TesseractPdfOcr:
    """RF-53, D2: Tesseract local; ``OCR_LANGUAGES`` no formato ``por+eng``."""
    return TesseractPdfOcr(
        languages=_text_env("OCR_LANGUAGES", DEFAULT_OCR_LANGUAGES),
        max_pages=_int_env("OCR_MAX_PAGES", DEFAULT_OCR_MAX_PAGES),
    )


@lru_cache(maxsize=1)
def build_document_indexer() -> DocumentIndexer:
    return DocumentIndexer(
        extractor=SupportedDocumentExtractor(ocr=build_ocr()),
        chunker=build_document_chunker(),
        embedding_gateway=build_embedding_gateway(),
        sparse_embedding_gateway=build_sparse_embedding_gateway(),
    )


@lru_cache(maxsize=1)
def build_token_verifier() -> KeycloakTokenVerifier:
    """Verificador unico por processo: guarda as chaves publicas do Keycloak.

    ``KEYCLOAK_URL`` e o endereco pelo qual o navegador chega ao Keycloak e,
    por isso, o emissor que vem no token. ``KEYCLOAK_INTERNAL_URL`` e o
    endereco pelo qual a API busca as chaves; vazio, vale o mesmo endereco.
    """
    public_url = _text_env("KEYCLOAK_URL", DEFAULT_KEYCLOAK_URL)
    internal_url = _text_env("KEYCLOAK_INTERNAL_URL", public_url)
    realm = _text_env("KEYCLOAK_REALM", DEFAULT_KEYCLOAK_REALM)
    return KeycloakTokenVerifier(
        issuer=issuer_url(public_url, realm),
        audience=_text_env("OIDC_AUDIENCE", DEFAULT_OIDC_AUDIENCE),
        jwks_fetcher=http_jwks_fetcher(issuer_url(internal_url, realm) + JWKS_PATH),
    )


@lru_cache(maxsize=1)
def build_group_directory() -> KeycloakGroupDirectory:
    """PC-D6: cliente de servico so de leitura; sem segredo, fica desligado."""
    public_url = _text_env("KEYCLOAK_URL", DEFAULT_KEYCLOAK_URL)
    return KeycloakGroupDirectory(
        base_url=_text_env("KEYCLOAK_INTERNAL_URL", public_url),
        realm=_text_env("KEYCLOAK_REALM", DEFAULT_KEYCLOAK_REALM),
        client_id=_text_env("KEYCLOAK_BACKEND_CLIENT_ID", DEFAULT_BACKEND_CLIENT_ID),
        client_secret=os.getenv("KEYCLOAK_BACKEND_CLIENT_SECRET", "").strip(),
    )


def cors_allowed_origins() -> list[str]:
    """Origens do frontend, separadas por virgula; nunca ``*``."""
    raw = _text_env("CORS_ALLOWED_ORIGINS", DEFAULT_CORS_ALLOWED_ORIGINS)
    origins = [item.strip().rstrip("/") for item in raw.split(",")]
    return [item for item in origins if item and item != "*"]


def audit_retention_days() -> int:
    """RNF-24: retencao da trilha de auditoria, padrao de 12 meses."""
    return _int_env("AUDIT_RETENTION_DAYS", DEFAULT_AUDIT_RETENTION_DAYS)


def api_docs_enabled() -> bool:
    """A documentacao interativa nao exige token: so existe no ambiente local."""
    return _text_env("APP_ENV", "") == "local"


def build_file_storage() -> LocalDocumentFileStorage:
    """D3: ``DOCUMENTS_STORAGE_PATH``; ``DOCUMENTS_DIR`` ainda e aceito."""
    return LocalDocumentFileStorage(
        base_dir=_first_text_env(
            ("DOCUMENTS_STORAGE_PATH", "DOCUMENTS_DIR"), DEFAULT_DOCUMENTS_DIR
        )
    )


def max_file_bytes() -> int:
    """D3: ``UPLOAD_MAX_BYTES``; ``DOCUMENT_MAX_FILE_BYTES`` ainda e aceito."""
    for name in ("UPLOAD_MAX_BYTES", "DOCUMENT_MAX_FILE_BYTES"):
        if os.getenv(name, "").strip():
            return _int_env(name, DEFAULT_MAX_FILE_BYTES)
    return DEFAULT_MAX_FILE_BYTES


def ingestion_settings() -> IngestionSettings:
    """D7: tentativas e tempo limite do job; as esperas sao fixas (30 s e 120 s)."""
    defaults = IngestionSettings()
    return IngestionSettings(
        max_attempts=_int_env("INGESTION_MAX_ATTEMPTS", defaults.max_attempts),
        retry_delays_seconds=defaults.retry_delays_seconds,
        job_timeout_seconds=_int_env(
            "INGESTION_JOB_TIMEOUT_SECONDS", defaults.job_timeout_seconds
        ),
    )


def reindex_settings() -> ReindexSettings:
    """PC-D4: mesmas tentativas e prazo da ingestao (D7), por documento."""
    ingestion = ingestion_settings()
    return ReindexSettings(
        max_attempts=ingestion.max_attempts,
        lease_seconds=ingestion.job_timeout_seconds,
    )


def llm_model_name() -> str:
    model = os.getenv("LLM_MODEL", "").strip()
    if not model or model == "placeholder":
        return DEFAULT_LLM_MODEL
    return model


def llm_connection_defaults() -> LLMConnection:
    """SPEC-008 D2: padrao do ambiente; a tela de administracao o substitui."""
    return LLMConnection.from_environment(
        model=llm_model_name(),
        api_url=os.getenv("LLM_API_URL", "").strip()
        or PROVIDER_ENDPOINTS[LLMProvider.OPENAI],
    )


def allow_insecure_llm_http() -> bool:
    """SPEC-008 D3: URL ``http`` do LLM so no ambiente local."""
    return api_docs_enabled()


def usage_settings(model: str | None = None) -> UsageSettings:
    """D3: limites padrao do ambiente; a tela de administracao os substitui."""
    return UsageSettings(
        default_limits=UsageLimits(
            per_minute=_int_env(
                "RATE_LIMIT_PER_MINUTE", DEFAULT_RATE_LIMIT_PER_MINUTE
            ),
            per_day=_int_env("RATE_LIMIT_PER_DAY", DEFAULT_RATE_LIMIT_PER_DAY),
        ),
        pricing=LLMPricing(
            input_per_1k=_decimal_env(
                "LLM_PRICE_INPUT_PER_1K", DEFAULT_LLM_PRICE_INPUT_PER_1K
            ),
            output_per_1k=_decimal_env(
                "LLM_PRICE_OUTPUT_PER_1K", DEFAULT_LLM_PRICE_OUTPUT_PER_1K
            ),
            currency=_text_env("LLM_PRICE_CURRENCY", DEFAULT_LLM_PRICE_CURRENCY),
        ),
        model=model or llm_model_name(),
    )


@lru_cache(maxsize=1)
def build_metrics() -> MetricsRegistry:
    """Um registro por processo, exposto em ``/metrics``."""
    return MetricsRegistry()


@lru_cache(maxsize=1)
def build_workflow_engine() -> WorkflowEngine:
    """SPEC-021: orquestrador do chat e da inferencia, atras da porta do dominio.

    Import local: quem so le configuracao de ``composition`` (testes unitarios,
    D2) nao passa a depender do ``langgraph``.
    """
    from src.infrastructure.langgraph import LangGraphWorkflowEngine

    return LangGraphWorkflowEngine()


@lru_cache(maxsize=1)
def build_tracer() -> SpanTracer:
    """D1/D2: sem ``OTEL_EXPORTER_OTLP_ENDPOINT``, os trechos so geram metricas."""
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
    exporter = (
        OtlpJsonSpanExporter(
            endpoint=endpoint,
            service_name=_text_env("OTEL_SERVICE_NAME", DEFAULT_OTEL_SERVICE_NAME),
        )
        if endpoint
        else None
    )
    return SpanTracer(exporter=exporter, metrics=build_metrics())


def _decimal_env(name: str, default: str) -> Decimal:
    raw = os.getenv(name, "").strip() or default
    try:
        return Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"{name} must be a number.") from exc


def _first_text_env(names: tuple[str, ...], default: str) -> str:
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return default


def _text_env(name: str, default: str) -> str:
    return os.getenv(name, "").strip() or default


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc


# SPEC-012 D14: tempo limite das chamadas ao LLM no chat e na avaliacao. A
# resposta com um artigo inteiro (dezenas de incisos) pode levar mais de 30 s
# ate o primeiro trecho; o teste da chave na administracao mantem 15 s.
DEFAULT_LLM_TIMEOUT_SECONDS = 30.0


def llm_timeout_seconds() -> float:
    value = _float_env("LLM_TIMEOUT_SECONDS", DEFAULT_LLM_TIMEOUT_SECONDS)
    if value <= 0:
        raise ValueError("LLM_TIMEOUT_SECONDS must be positive.")
    return value


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number.") from exc


# --- SPEC-013: gateways de LLM a partir da credencial resolvida -------------


class UnconfiguredLLMGateway(LLMGateway):
    MESSAGE = (
        "No LLM credential with an API key is configured. "
        "Register one in /admin/llm-credentials first."
    )

    def generate(
        self,
        *,
        prompt: str,
        context_chunks: list[ContextChunk],
        conversation_history: list[ChatMessage],
    ) -> str:
        raise ValueError(self.MESSAGE)

    def generate_with_usage(self, **kwargs: object) -> LLMCompletion:
        raise ValueError(self.MESSAGE)

    def generate_stream(self, **kwargs: object) -> Iterator[LLMStreamChunk]:
        raise ValueError(self.MESSAGE)


def build_llm_gateway_for(resolved: ResolvedLLM) -> LLMGateway:
    """SPEC-013: gateway da credencial resolvida; a chave so vive em memoria."""
    connection = resolved.connection
    logger.info(
        "llm.gateway.resolved",
        extra={
            "has_llm_credential": bool(resolved.api_key),
            "llm_source": resolved.source.value,
            "llm_credential_id": resolved.credential_id or "",
            "llm_provider": connection.provider.value,
            "llm_model": connection.model,
            "llm_model_fell_back": resolved.model_fell_back,
        },
    )
    if not resolved.api_key or not connection.model:
        return UnconfiguredLLMGateway()
    return TracedLLMGateway(
        HttpChatCompletionsLLM(
            api_url=connection.api_url,
            model=connection.model,
            api_key=resolved.api_key,
            timeout_seconds=llm_timeout_seconds(),
        ),
        build_tracer(),
        model=connection.model,
    )


def build_llm_test_gateway(connection: LLMConnection, api_key: str) -> LLMGateway:
    """RF-89: chamada curta, sem novas tentativas longas."""
    return HttpChatCompletionsLLM(
        api_url=connection.api_url,
        model=connection.model,
        api_key=api_key,
        timeout_seconds=15.0,
    )
