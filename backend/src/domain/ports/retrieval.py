"""Portas da busca: embeddings densos e esparsos, parâmetros do BM25, Qdrant, reranker e contagem de tokens (SPEC-023, D2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..document_summary import PersonalScope
from ..errors import DomainValidationError
from ..value_objects import AssistantId, CollectionName, DocumentId


class EmbeddingGateway(Protocol):
    """Vetoriza localmente; documentos e consultas tem entradas distintas."""

    @property
    def model_name(self) -> str: ...

    @property
    def dimension(self) -> int: ...

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


@dataclass(frozen=True, slots=True)
class SparseVector:
    """Vetor esparso: pesos de termos em posicoes de um vocabulario aberto."""

    indices: tuple[int, ...] = ()
    values: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        if len(self.indices) != len(self.values):
            raise DomainValidationError(
                "sparse vector indices and values must have the same length."
            )
        if len(set(self.indices)) != len(self.indices):
            raise DomainValidationError("sparse vector indices must be unique.")

    @property
    def is_empty(self) -> bool:
        return not self.indices


class SparseEmbeddingGateway(Protocol):
    """Gera vetores esparsos localmente (RNF-26); o IDF fica com o indice.

    Adaptadores que dependem de parametros (BM25) os expoem em
    ``parameters`` (``SparseEncodingParameters``), para que a mudanca deles
    seja detectada (PC-D2).
    """

    def embed_documents(self, texts: list[str]) -> list[SparseVector]: ...

    def embed_query(self, text: str) -> SparseVector: ...


_PARAMETER_TOLERANCE = 1e-9


@dataclass(frozen=True, slots=True)
class SparseEncodingParameters:
    """Parametros do BM25 com que os vetores esparsos foram gerados (PC-D2).

    Os vetores gravados nao mudam quando o ambiente muda: comparar o que foi
    usado na collection com o vigente revela a necessidade de reindexar.
    """

    k1: float
    b: float
    average_length: float

    def __post_init__(self) -> None:
        if self.k1 < 0 or not 0.0 <= self.b <= 1.0 or self.average_length <= 0:
            raise DomainValidationError("invalid sparse encoding parameters.")

    def matches(self, other: "SparseEncodingParameters") -> bool:
        return (
            abs(self.k1 - other.k1) <= _PARAMETER_TOLERANCE
            and abs(self.b - other.b) <= _PARAMETER_TOLERANCE
            and abs(self.average_length - other.average_length)
            <= _PARAMETER_TOLERANCE
        )

    def as_dict(self) -> dict[str, float]:
        return {"k1": self.k1, "b": self.b, "average_length": self.average_length}


class IndexParametersRepository(Protocol):
    """Parametros de codificacao registrados por collection (PC-D2)."""

    def get_sparse_parameters(
        self, collection_name: CollectionName
    ) -> SparseEncodingParameters | None: ...

    def save_sparse_parameters(
        self,
        collection_name: CollectionName,
        parameters: SparseEncodingParameters,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class VectorChunk:
    id: str
    document_id: DocumentId
    assistant_id: AssistantId
    chunk_index: int
    source_name: str
    content_hash: str
    text: str
    vector: list[float]
    section_path: str = ""
    page: int | None = None
    embedding_model: str = ""
    pipeline_version: str = ""
    sparse_vector: SparseVector | None = None
    # Grupos a que o documento esta restrito; vazio segue o assistente (RF-43).
    allowed_groups: tuple[str, ...] = ()
    # Trecho fora das buscas ate o documento terminar de ser indexado
    # (RN-27, RN-28).
    active: bool = True
    # Artigo de documento normativo a que o trecho pertence ("5", "5-A");
    # None fora de artigo (SPEC-012, RF-83).
    legal_article: str | None = None
    # SPEC-018 (RN-59): dono e conversa do documento pessoal; None na base.
    owner_user_id: str | None = None
    conversation_id: str | None = None


@dataclass(frozen=True, slots=True)
class SearchResult:
    """Trecho recuperado; ``score`` e a nota da etapa que o produziu."""

    chunk_id: str
    document_id: DocumentId
    score: float
    text: str
    source_name: str = ""
    section_path: str = ""
    page: int | None = None
    # Posicao do trecho no documento; preenchida pela leitura de artigo
    # (SPEC-012), que precisa devolver os trechos em ordem.
    chunk_index: int | None = None


class VectorStoreGateway(Protocol):
    def ensure_collection(
        self,
        collection_name: CollectionName,
        vector_size: int,
    ) -> None: ...

    def upsert_chunks(
        self,
        collection_name: CollectionName,
        chunks: list[VectorChunk],
    ) -> None: ...

    def hybrid_search(
        self,
        collection_name: CollectionName,
        dense_vector: list[float],
        sparse_vector: SparseVector,
        limit: int,
        payload_filter: dict[str, str] | None = None,
        *,
        user_groups: frozenset[str] | None,
        personal_scope: PersonalScope | None = None,
    ) -> list[SearchResult]:
        """Busca densa e esparsa com fusao RRF (RF-33).

        SPEC-018 (RN-59, falha fechada): na collection do resumidor
        (``is_summarizer_collection``), ``personal_scope`` e obrigatorio e
        restringe a busca ao dono e a conversa; sem ele, levanta ``ValueError``
        antes de consultar. Documento pessoal so e gravado nessa collection.

        ``user_groups`` e obrigatorio e aplica, dentro da consulta, a restricao
        por documento (RF-43, RNF-23): so voltam trechos sem restricao ou
        restritos a algum desses grupos. ``None`` desliga a restricao e e
        reservado a processos sem usuario, como a avaliacao.

        ``payload_filter`` restringe os candidatos por igualdade de campos do
        payload. Trechos inativos (documento ainda em processamento) nunca
        voltam (RN-27). Collection inexistente devolve lista vazia. Collection
        anterior a busca hibrida e consultada so pelo vetor denso; se nem isso
        for possivel, levanta ``IndexOutdatedError``.
        """
        ...

    def fetch_article(
        self,
        collection_name: CollectionName,
        article: str,
        limit: int,
        *,
        user_groups: frozenset[str] | None,
    ) -> list[SearchResult]:
        """Trechos marcados com o artigo, por documento e ``chunk_index`` (RF-83).

        Mesmos filtros da busca hibrida: acesso por ``user_groups`` (RF-43) e
        so trechos ativos (RN-27). Na collection do resumidor levanta
        ``ValueError``: ela nao tem artigos e exige escopo pessoal (RN-59). ``score`` e 1,0: a correspondencia e exata.
        Collection inexistente devolve lista vazia.
        """
        ...

    def set_document_groups(
        self,
        collection_name: CollectionName,
        document_id: DocumentId,
        groups: frozenset[str],
    ) -> None:
        """Regrava a restricao nos trechos do documento, sem reindexar vetores.

        Collection inexistente nao e erro: o documento ainda nao tem trechos.
        """
        ...

    def delete_by_document(
        self,
        collection_name: CollectionName,
        document_id: DocumentId,
    ) -> None:
        """Remove todos os trechos do documento; collection inexistente nao e erro."""
        ...

    def set_document_active(
        self,
        collection_name: CollectionName,
        document_id: DocumentId,
        active: bool,
    ) -> None:
        """Inclui ou retira das buscas os trechos do documento (RN-28)."""
        ...

    def delete_collection(self, collection_name: CollectionName) -> None: ...

    def collection_exists(self, collection_name: CollectionName) -> bool:
        """Indica se existe uma collection fisica com esse nome (nao um alias)."""
        ...

    def count_points(self, collection_name: CollectionName) -> int: ...

    def count_points_by_document(
        self, collection_name: CollectionName
    ) -> dict[str, int]:
        """Pontos por ``document_id`` na collection, ativos ou nao (R18, PC-D3)."""
        ...

    def resolve_alias(self, alias: CollectionName) -> CollectionName | None:
        """Collection para a qual o alias aponta, ou None se nao existir."""
        ...

    def point_alias(
        self,
        alias: CollectionName,
        collection_name: CollectionName,
    ) -> None:
        """Cria o alias ou o troca de forma atomica."""
        ...


class TokenCounter(Protocol):
    """Mede textos com o tokenizador do modelo de embedding."""

    @property
    def max_tokens(self) -> int:
        """Limite de sequencia do modelo, incluidos os tokens especiais."""
        ...

    def count(self, text: str) -> int:
        """Tokens que o modelo consome para o texto, incluidos os especiais."""
        ...


class RerankerGateway(Protocol):
    """Reordena candidatos localmente com uma nota de relevancia (RF-34)."""

    @property
    def model_name(self) -> str: ...

    def rerank(
        self,
        query: str,
        candidates: list[SearchResult],
    ) -> list[SearchResult]:
        """Devolve os candidatos com ``score`` entre 0 e 1, do maior ao menor."""
        ...
