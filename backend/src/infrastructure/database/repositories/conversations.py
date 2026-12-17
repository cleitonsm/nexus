"""Repositório de conversas, mensagens e citações (SPEC-023, D1)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, lazyload, selectinload

from src.domain import (
    AssistantId,
    ChatMessage,
    Citation,
    Conversation,
    ConversationId,
    DocumentId,
    MessageId,
    MessageRole,
)

from ..models import ConversationModel, MessageModel
from ..transactions import commit_or_rollback


class PostgresConversationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, conversation: Conversation) -> Conversation:
        model = self._session.get(ConversationModel, conversation.id.value)
        if model is None:
            model = ConversationModel(
                id=conversation.id.value,
                assistant_id=conversation.assistant_id.value,
                name=conversation.name,
                created_at=conversation.created_at,
                updated_at=conversation.updated_at,
                owner_user_id=conversation.owner_user_id,
            )
            self._session.add(model)
        else:
            # O dono e definido na criacao e nao muda depois (RF-44).
            model.assistant_id = conversation.assistant_id.value
            model.updated_at = conversation.updated_at
            if conversation.name is not None:
                model.name = conversation.name
        commit_or_rollback(self._session)
        return self.get_by_id(conversation.id) or conversation

    def get_by_id(
        self,
        conversation_id: ConversationId,
    ) -> Conversation | None:
        stmt = (
            select(ConversationModel)
            .where(ConversationModel.id == conversation_id.value)
            .options(selectinload(ConversationModel.messages))
        )
        model = self._session.scalars(stmt).first()
        if model is None:
            return None
        return _conversation_to_entity(model)

    def list_by_assistant(
        self,
        assistant_id: AssistantId,
        owner_user_id: str,
    ) -> list[Conversation]:
        """RN-24: o filtro pelo dono faz parte da consulta."""
        return self._summaries(
            ConversationModel.assistant_id == assistant_id.value,
            ConversationModel.owner_user_id == owner_user_id,
        )

    def list_archived(self) -> list[Conversation]:
        """PC-D5: conversas sem dono, anteriores a autenticacao."""
        return self._summaries(ConversationModel.owner_user_id.is_(None))

    def _summaries(self, *conditions: object) -> list[Conversation]:
        """fix-8: so as colunas da conversa e a contagem; sem carregar mensagens."""
        count = (
            select(func.count(MessageModel.id))
            .where(MessageModel.conversation_id == ConversationModel.id)
            .correlate(ConversationModel)
            .scalar_subquery()
        )
        stmt = (
            select(ConversationModel, count.label("message_total"))
            .where(*conditions)
            .options(lazyload(ConversationModel.messages))
            .order_by(ConversationModel.updated_at.desc())
        )
        return [
            Conversation(
                id=ConversationId(model.id),
                assistant_id=AssistantId(model.assistant_id),
                name=model.name,
                created_at=model.created_at,
                updated_at=model.updated_at,
                owner_user_id=model.owner_user_id,
                message_total=total,
            )
            for model, total in self._session.execute(stmt).all()
        ]

    def save_message(self, message: ChatMessage) -> ChatMessage:
        model = MessageModel(
            id=message.id.value,
            conversation_id=message.conversation_id.value,
            role=message.role.value,
            content=message.content,
            created_at=message.created_at,
            citations=_citations_to_json(message.citations),
        )
        self._session.add(model)
        conversation = self._session.get(
            ConversationModel, message.conversation_id.value
        )
        if conversation is not None:
            conversation.updated_at = message.created_at
            if conversation.name is None and message.role == MessageRole.USER:
                raw = message.content.strip()
                conversation.name = raw[:97] + "..." if len(raw) > 100 else raw
        commit_or_rollback(self._session)
        return _message_to_entity(model)

    def list_messages(
        self,
        conversation_id: ConversationId,
    ) -> list[ChatMessage]:
        stmt = (
            select(MessageModel)
            .where(MessageModel.conversation_id == conversation_id.value)
            .order_by(MessageModel.created_at.asc())
        )
        return [
            _message_to_entity(item)
            for item in self._session.scalars(stmt).all()
        ]

    def delete(self, conversation_id: ConversationId) -> bool:
        model = self._session.get(ConversationModel, conversation_id.value)
        if model is None:
            return False
        self._session.delete(model)
        commit_or_rollback(self._session)
        return True

    def get_message(self, message_id: str) -> ChatMessage | None:
        model = self._session.get(MessageModel, message_id)
        return _message_to_entity(model) if model is not None else None


def _conversation_to_entity(model: ConversationModel) -> Conversation:
    sorted_messages = sorted(model.messages, key=lambda item: item.created_at)
    return Conversation(
        id=ConversationId(model.id),
        assistant_id=AssistantId(model.assistant_id),
        name=model.name,
        created_at=model.created_at,
        updated_at=model.updated_at,
        messages=tuple(_message_to_entity(item) for item in sorted_messages),
        owner_user_id=model.owner_user_id,
    )


def _message_to_entity(model: MessageModel) -> ChatMessage:
    return ChatMessage(
        id=MessageId(model.id),
        conversation_id=ConversationId(model.conversation_id),
        role=MessageRole(model.role),
        content=model.content,
        created_at=model.created_at,
        citations=_citations_from_json(model.citations),
    )


def _citations_to_json(
    citations: tuple[Citation, ...],
) -> list[dict[str, object]] | None:
    if not citations:
        return None
    return [
        {
            "number": item.number,
            "document_id": item.document_id.value,
            "chunk_id": item.chunk_id,
            "source_name": item.source_name,
            "section_path": item.section_path,
            "page": item.page,
            "score": item.score,
            "excerpt": item.excerpt,
        }
        for item in citations
    ]


def _citations_from_json(
    raw: list[dict[str, object]] | None,
) -> tuple[Citation, ...]:
    return tuple(_citation_from_json(item) for item in raw or [])


def _citation_from_json(item: dict[str, object]) -> Citation:
    page = item.get("page")
    return Citation(
        number=int(str(item["number"])),
        document_id=DocumentId(str(item["document_id"])),
        chunk_id=str(item["chunk_id"]),
        source_name=str(item.get("source_name") or ""),
        section_path=str(item.get("section_path") or ""),
        page=page if isinstance(page, int) else None,
        score=float(str(item.get("score") or 0.0)),
        excerpt=str(item["excerpt"]),
    )
