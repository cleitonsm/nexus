"""Portas do LLM: credenciais cifradas, geração de resposta e juiz de fidelidade (SPEC-023, D2)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Protocol

from ..citations import ContextChunk
from ..entities import ChatMessage
from ..llm_credentials import LLMCredential
from ..usage import LLMCompletion, LLMStreamChunk
from ..value_objects import LLMCredentialId


class SecretCipher(Protocol):
    """Cifra e decifra segredos (ADR 0005); so a infraestrutura conhece a chave mestra."""

    def encrypt(self, plaintext: str) -> str: ...

    def decrypt(self, ciphertext: str) -> str: ...


class LLMCredentialRepository(Protocol):
    """Credenciais de LLM (SPEC-013); a chave so entra e sai cifrada (RN-39)."""

    def list_all(self) -> list[LLMCredential]: ...

    def get(self, credential_id: LLMCredentialId) -> LLMCredential | None: ...

    def get_default(self) -> LLMCredential | None: ...

    def get_encrypted_key(self, credential_id: LLMCredentialId) -> str | None: ...

    def save(
        self,
        credential: LLMCredential,
        *,
        encrypted_key: str | None,
        updated_by: str,
    ) -> LLMCredential:
        """Cria ou altera; ``encrypted_key=None`` mantem a chave gravada."""
        ...

    def set_default(self, credential_id: LLMCredentialId, *, updated_by: str) -> None:
        """RN-37: marca a padrao e desmarca as outras na mesma transacao."""
        ...

    def delete(self, credential_id: LLMCredentialId) -> bool: ...


class LLMGateway(Protocol):
    def generate(
        self,
        *,
        prompt: str,
        context_chunks: list[ContextChunk],
        conversation_history: list[ChatMessage],
    ) -> str: ...

    def generate_with_usage(
        self,
        *,
        prompt: str,
        context_chunks: list[ContextChunk],
        conversation_history: list[ChatMessage],
        system_instruction: str | None = None,
    ) -> LLMCompletion:
        """Como ``generate``, com o consumo de tokens (RF-57).

        ``system_instruction`` vai nas instrucoes de sistema, separada dos
        trechos recuperados, que nunca chegam la (RN-31).
        """
        ...

    def generate_stream(
        self,
        *,
        prompt: str,
        context_chunks: list[ContextChunk],
        conversation_history: list[ChatMessage],
        system_instruction: str | None = None,
    ) -> Iterator[LLMStreamChunk]:
        """Resposta em partes (RF-58); o consumo vem na ultima, se houver."""
        ...


class AnswerJudge(Protocol):
    """Julga se uma resposta e sustentada pelo contexto recuperado."""

    def is_faithful(
        self,
        *,
        question: str,
        answer: str,
        context_chunks: list[str],
    ) -> bool: ...
