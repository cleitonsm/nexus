"""Portas de persistência: assistentes, documentos, resumos, conversas, permissões e feedback (SPEC-023, D2)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from ..citations import Citation
from ..document_summary import SummaryStage
from ..entities import (
    Assistant,
    ChatMessage,
    Conversation,
    Document,
    DocumentSummary,
    DocumentSummarySection,
)
from ..feedback import FeedbackQuery, MessageFeedback
from ..home_assistants import HomeAssistantSelection
from ..retrieval_profile import RetrievalProfile
from ..value_objects import (
    AssistantId,
    AssistantName,
    ConversationId,
    DocumentId,
    LLMCredentialId,
)


class HomeAssistantPreferenceRepository(Protocol):
    """SPEC-016: acesso rapido da tela inicial, por usuario (RF-106)."""

    def get(self, owner_user_id: str) -> HomeAssistantSelection | None:
        """Selecao gravada, sem filtro de acesso; ``None`` se nunca gravou."""
        ...

    def replace(self, owner_user_id: str, selection: HomeAssistantSelection) -> None:
        """Troca a selecao inteira do usuario numa transacao."""
        ...


class AssistantRepository(Protocol):
    def save(self, assistant: Assistant) -> Assistant:
        """Cria ou altera nome, descricao e prompt; credencial, modelo e perfil
        so entram na criacao (os metodos abaixo os alteram, sem atualizacao perdida)."""
        ...

    def update_profile(
        self,
        assistant_id: AssistantId,
        *,
        name: AssistantName,
        description: str | None,
        initial_prompt: str | None,
    ) -> Assistant | None:
        """SPEC-017 (RN-54): grava so nome, descricao e prompt; ``None`` se o
        assistente nao existe (nunca o recria)."""
        ...

    def update_llm_choice(
        self,
        assistant_id: AssistantId,
        *,
        credential_id: LLMCredentialId | None,
        model: str | None,
    ) -> Assistant | None:
        """SPEC-013: grava so credencial e modelo; ``None`` se o assistente nao existe."""
        ...

    def update_retrieval_profile(
        self, assistant_id: AssistantId, profile: RetrievalProfile
    ) -> Assistant | None:
        """SPEC-013: grava so o perfil de recuperacao."""
        ...

    def list_all(self) -> list[Assistant]: ...

    def get_by_id(self, assistant_id: AssistantId) -> Assistant | None: ...

    def delete(self, assistant_id: AssistantId) -> bool: ...


class DocumentRepository(Protocol):
    def save(self, document: Document) -> Document: ...

    def save_many(self, documents: list[Document]) -> None:
        """Grava todos os documentos em uma unica transacao (tudo ou nada)."""
        ...

    def get_by_id(self, document_id: DocumentId) -> Document | None: ...

    def list_by_assistant(
        self,
        assistant_id: AssistantId,
    ) -> list[Document]:
        """Documentos vigentes; versoes substituidas ficam de fora (D5)."""
        ...

    def find_by_hash(
        self,
        assistant_id: AssistantId,
        content_hash: str,
    ) -> Document | None:
        """Documento vigente do assistente com o mesmo conteudo (RN-26)."""
        ...

    def delete(self, document_id: DocumentId) -> bool: ...

    def get_personal_by_conversation(
        self, conversation_id: ConversationId
    ) -> Document | None:
        """SPEC-018 (RN-58, D8): o documento pessoal da conversa, se houver."""
        ...

    def count_personal_since(self, owner_user_id: str, since: datetime) -> int:
        """SPEC-018 (RN-60, T8): envios do usuario desde ``since``, lapides inclusas."""
        ...

    def list_personal_indexed(self) -> list[Document]:
        """SPEC-018: pessoais indexados (no maximo 30 dias de envios); sem lapides."""
        ...

    def list_personal_to_expire(self, now: datetime, limit: int) -> list[Document]:
        """SPEC-018 (RF-120): pessoais ainda nao expirados com ``expires_at <= now``."""
        ...


class DocumentSummaryRepository(Protocol):
    """SPEC-018 (D30): resumo consolidado, mini-resumos e andamento."""

    def create(self, summary: DocumentSummary) -> DocumentSummary: ...

    def get(self, document_id: DocumentId) -> DocumentSummary | None: ...

    def set_stage(
        self,
        document_id: DocumentId,
        stage: SummaryStage,
        *,
        batches_done: int = 0,
        batches_total: int = 0,
        document_tokens: int | None = None,
    ) -> None:
        """Grava a etapa e o andamento (D36); limpa a falha anterior."""
        ...

    def save_section(self, section: DocumentSummarySection) -> None:
        """Grava um mini-resumo; repetir a mesma posicao substitui (nova tentativa)."""
        ...

    def list_sections(self, document_id: DocumentId) -> list[DocumentSummarySection]:
        """Mini-resumos na ordem de ``position``."""
        ...

    def complete(
        self,
        document_id: DocumentId,
        *,
        content: str,
        citations: tuple[Citation, ...],
        prompt_version: str,
        model: str,
    ) -> None:
        """Resumo pronto (``stage = pronto``)."""
        ...

    def fail(self, document_id: DocumentId, failure_code: str) -> None: ...

    def delete_content(self, document_id: DocumentId) -> None:
        """Apaga mini-resumos e o consolidado; mantem a linha sem conteudo (D10)."""
        ...


class ConversationRepository(Protocol):
    def save(self, conversation: Conversation) -> Conversation: ...

    def get_by_id(
        self,
        conversation_id: ConversationId,
    ) -> Conversation | None: ...

    def list_by_assistant(
        self,
        assistant_id: AssistantId,
        owner_user_id: str,
    ) -> list[Conversation]:
        """Conversas do assistente que pertencem ao usuario (RN-24)."""
        ...

    def save_message(self, message: ChatMessage) -> ChatMessage: ...

    def list_messages(
        self,
        conversation_id: ConversationId,
    ) -> list[ChatMessage]: ...

    def delete(self, conversation_id: ConversationId) -> bool: ...

    def list_archived(self) -> list[Conversation]:
        """Conversas sem dono (anteriores a autenticacao), mais recentes antes.

        So o administrador as consulta (decisao PC-D5)."""
        ...

    def get_message(self, message_id: str) -> ChatMessage | None:
        """Mensagem pelo id, de qualquer conversa; quem chama confere o dono."""
        ...


class AssistantPermissionRepository(Protocol):
    """Vinculos de assistentes e de documentos com grupos (RF-42, RF-43)."""

    def get_assistant_groups(self, assistant_id: AssistantId) -> frozenset[str]: ...

    def list_assistant_groups(self) -> dict[str, frozenset[str]]:
        """Grupos por id de assistente; assistentes sem grupo ficam de fora."""
        ...

    def set_assistant_groups(
        self,
        assistant_id: AssistantId,
        groups: frozenset[str],
    ) -> None: ...

    def get_document_groups(self, document_id: DocumentId) -> frozenset[str]: ...

    def list_document_groups(
        self,
        assistant_id: AssistantId,
    ) -> dict[str, frozenset[str]]:
        """Grupos por id de documento do assistente; sem restricao fica de fora."""
        ...

    def set_document_groups(
        self,
        document_id: DocumentId,
        groups: frozenset[str],
    ) -> None: ...


class FeedbackRepository(Protocol):
    def save(self, feedback: MessageFeedback) -> MessageFeedback: ...

    def get_by_id(self, feedback_id: str) -> MessageFeedback | None: ...

    def get_by_message(
        self,
        message_id: str,
        user_id: str,
    ) -> MessageFeedback | None: ...

    def list_feedback(self, query: FeedbackQuery) -> list[MessageFeedback]:
        """Da mais recente para a mais antiga."""
        ...
