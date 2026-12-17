"""Repositórios de assistentes e dos vínculos com grupos (SPEC-023, D1)."""

from __future__ import annotations

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.domain import (
    Assistant,
    AssistantId,
    AssistantName,
    ConcurrentChangeError,
    DocumentId,
    LLMCredentialId,
    RetrievalProfile,
)
from src.infrastructure.llm_credential_mapping import profile_from_json, profile_to_json

from ..models import (
    AssistantGroupModel,
    AssistantModel,
    DocumentGroupModel,
    DocumentModel,
)
from ..transactions import commit_or_rollback


class PostgresAssistantRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, assistant: Assistant) -> Assistant:
        model = self._session.get(AssistantModel, assistant.id.value)
        if model is None:
            model = AssistantModel(
                id=assistant.id.value,
                name=assistant.name.value,
                description=assistant.description,
                initial_prompt=assistant.initial_prompt,
                created_at=assistant.created_at,
                # SPEC-013: so na criacao; depois, pelos metodos proprios.
                llm_credential_id=(
                    assistant.llm_credential_id.value
                    if assistant.llm_credential_id is not None
                    else None
                ),
                llm_model=assistant.llm_model,
                retrieval_profile=profile_to_json(assistant.retrieval_profile),
                system_kind=assistant.system_kind,
            )
            self._session.add(model)
        else:
            model.name = assistant.name.value
            model.description = assistant.description
            model.initial_prompt = assistant.initial_prompt
        commit_or_rollback(self._session)
        self._session.refresh(model)
        return _assistant_to_entity(model)

    def update_llm_choice(
        self,
        assistant_id: AssistantId,
        *,
        credential_id: LLMCredentialId | None,
        model: str | None,
    ) -> Assistant | None:
        """So as duas colunas: nao desfaz o perfil gravado ao mesmo tempo."""
        values = {
            "llm_credential_id": credential_id.value if credential_id else None,
            "llm_model": model,
        }
        try:
            return self._update_columns(assistant_id, values)
        except IntegrityError as exc:
            # A credencial foi excluida entre a conferencia e a gravacao.
            raise ConcurrentChangeError("credential changed concurrently.") from exc

    def update_profile(
        self,
        assistant_id: AssistantId,
        *,
        name: AssistantName,
        description: str | None,
        initial_prompt: str | None,
    ) -> Assistant | None:
        """SPEC-017 (RN-54): so as tres colunas; sem linha, ``None`` (nao recria)."""
        return self._update_columns(
            assistant_id,
            {
                "name": name.value,
                "description": description,
                "initial_prompt": initial_prompt,
            },
        )

    def update_retrieval_profile(
        self, assistant_id: AssistantId, profile: RetrievalProfile
    ) -> Assistant | None:
        return self._update_columns(
            assistant_id, {"retrieval_profile": profile_to_json(profile)}
        )

    def _update_columns(
        self, assistant_id: AssistantId, values: dict[str, object]
    ) -> Assistant | None:
        try:
            result = self._session.execute(
                update(AssistantModel)
                .where(AssistantModel.id == assistant_id.value)
                .values(**values)
            )
        except BaseException:
            self._session.rollback()
            raise
        commit_or_rollback(self._session)
        if result.rowcount == 0:
            return None
        model = self._session.get(AssistantModel, assistant_id.value)
        self._session.refresh(model)
        return _assistant_to_entity(model)

    def list_all(self) -> list[Assistant]:
        stmt = select(AssistantModel).order_by(
            AssistantModel.created_at.desc()
        )
        return [
            _assistant_to_entity(item)
            for item in self._session.scalars(stmt).all()
        ]

    def get_by_id(self, assistant_id: AssistantId) -> Assistant | None:
        model = self._session.get(AssistantModel, assistant_id.value)
        if model is None:
            return None
        return _assistant_to_entity(model)

    def delete(self, assistant_id: AssistantId) -> bool:
        model = self._session.get(AssistantModel, assistant_id.value)
        if model is None:
            return False
        self._session.delete(model)
        commit_or_rollback(self._session)
        return True


class PostgresAssistantPermissionRepository:
    """Vinculos de assistentes e de documentos com grupos (RF-42, RF-43)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_assistant_groups(self, assistant_id: AssistantId) -> frozenset[str]:
        stmt = select(AssistantGroupModel.group_name).where(
            AssistantGroupModel.assistant_id == assistant_id.value
        )
        return frozenset(self._session.scalars(stmt).all())

    def list_assistant_groups(self) -> dict[str, frozenset[str]]:
        stmt = select(
            AssistantGroupModel.assistant_id,
            AssistantGroupModel.group_name,
        )
        return _group_by_owner(self._session.execute(stmt).all())

    def set_assistant_groups(
        self,
        assistant_id: AssistantId,
        groups: frozenset[str],
    ) -> None:
        self._session.execute(
            delete(AssistantGroupModel).where(
                AssistantGroupModel.assistant_id == assistant_id.value
            )
        )
        self._session.add_all(
            AssistantGroupModel(assistant_id=assistant_id.value, group_name=group)
            for group in sorted(groups)
        )
        commit_or_rollback(self._session)

    def get_document_groups(self, document_id: DocumentId) -> frozenset[str]:
        stmt = select(DocumentGroupModel.group_name).where(
            DocumentGroupModel.document_id == document_id.value
        )
        return frozenset(self._session.scalars(stmt).all())

    def list_document_groups(
        self,
        assistant_id: AssistantId,
    ) -> dict[str, frozenset[str]]:
        stmt = (
            select(DocumentGroupModel.document_id, DocumentGroupModel.group_name)
            .join(DocumentModel, DocumentModel.id == DocumentGroupModel.document_id)
            .where(DocumentModel.assistant_id == assistant_id.value)
        )
        return _group_by_owner(self._session.execute(stmt).all())

    def set_document_groups(
        self,
        document_id: DocumentId,
        groups: frozenset[str],
    ) -> None:
        self._session.execute(
            delete(DocumentGroupModel).where(
                DocumentGroupModel.document_id == document_id.value
            )
        )
        self._session.add_all(
            DocumentGroupModel(document_id=document_id.value, group_name=group)
            for group in sorted(groups)
        )
        commit_or_rollback(self._session)


def _assistant_to_entity(model: AssistantModel) -> Assistant:
    return Assistant(
        id=AssistantId(model.id),
        name=AssistantName(model.name),
        description=model.description,
        initial_prompt=model.initial_prompt,
        created_at=model.created_at,
        llm_credential_id=(
            LLMCredentialId(model.llm_credential_id)
            if model.llm_credential_id
            else None
        ),
        llm_model=model.llm_model,
        retrieval_profile=profile_from_json(
            model.retrieval_profile, assistant_id=model.id
        ),
        system_kind=model.system_kind,
    )


def _group_by_owner(rows: object) -> dict[str, frozenset[str]]:
    grouped: dict[str, set[str]] = {}
    for owner_id, group_name in rows:  # type: ignore[attr-defined]
        grouped.setdefault(owner_id, set()).add(group_name)
    return {owner_id: frozenset(names) for owner_id, names in grouped.items()}
