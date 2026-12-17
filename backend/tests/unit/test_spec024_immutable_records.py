"""SPEC-024 (CT-198, CT-199): os registros do domínio e da aplicação são imutáveis.

Regra da skill developing-nexus-code e da ADR 0002: entidade, objeto de valor,
``Input`` de caso de uso e DTO são ``dataclass(frozen=True, slots=True)``.
Imutável, um registro não muda no meio de um fluxo (a SPEC-013 depende disso
para resolver o runtime por pergunta), e ``slots`` impede atributo digitado
errado de passar em silêncio.

A medição de 2026-12-16 mostrou 316 mutantes sobreviventes que só trocam
``frozen=True`` ou ``slots=True`` por ``False``: nenhum teste verificava a
regra. Este teste a verifica em cada módulo, com as exceções declaradas.
"""
from __future__ import annotations

import dataclasses
import importlib
import pkgutil
import unittest

import src.application as application
import src.domain as domain

# Registros mutáveis de propósito, cada um com o motivo.
MUTABLE = {
    # SPEC-021: configuração e progresso da pergunta em curso, trocados por
    # pergunta (_apply_runtime) e lidos pelos nós do chat.
    "src.application.services.chat_state.ChatTurn": "estado da pergunta em curso",
}


def _records(package) -> list[tuple[str, type]]:
    found = []
    for info in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
        module = importlib.import_module(info.name)
        for name, obj in vars(module).items():
            if (
                isinstance(obj, type)
                and dataclasses.is_dataclass(obj)
                and obj.__module__ == module.__name__
            ):
                found.append((f"{module.__name__}.{name}", obj))
    return found


class ImmutableRecordsTest(unittest.TestCase):
    def _check(self, package) -> None:
        records = _records(package)
        self.assertGreater(len(records), 20, "a busca não achou os registros")
        for qualified, record in records:
            with self.subTest(record=qualified):
                self.assertIn("__slots__", record.__dict__, "slots=True")
                if qualified in MUTABLE:
                    self.assertFalse(record.__dataclass_params__.frozen, MUTABLE[qualified])
                else:
                    self.assertTrue(record.__dataclass_params__.frozen, "frozen=True")

    def test_domain_records_are_frozen_with_slots(self) -> None:
        self._check(domain)

    def test_application_records_are_frozen_with_slots(self) -> None:
        self._check(application)

    def test_frozen_record_refuses_assignment(self) -> None:
        from src.domain import AssistantName

        name = AssistantName("RH")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            name.value = "outro"  # type: ignore[misc]
        with self.assertRaises((AttributeError, TypeError)):
            name.extra = 1  # type: ignore[attr-defined]


if __name__ == "__main__":
    unittest.main()
