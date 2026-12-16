"""CT-169 a CT-171 com o adaptador LangGraph real (SPEC-021, D2).

Os testes unitários do chat rodam com o dublê sequencial. Aqui as mesmas
classes rodam com ``LangGraphWorkflowEngine``, para garantir que o dublê e o
orquestrador real dão o mesmo resultado nos três grafos (sync, streaming,
fallback antes e depois da geração, resumidor). Não precisa de PostgreSQL nem
Qdrant; precisa do ``langgraph`` instalado (container do backend).
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unit"))

import test_assistant_runtime  # noqa: E402
import test_chat_flow  # noqa: E402
import test_chat_services_spec021  # noqa: E402
import test_operations  # noqa: E402
import test_structural_context  # noqa: E402
import test_summarizer_chat  # noqa: E402

from src.infrastructure.langgraph import LangGraphWorkflowEngine  # noqa: E402

MODULES = (
    test_chat_flow,
    test_operations,
    test_assistant_runtime,
    test_structural_context,
    test_summarizer_chat,
    test_chat_services_spec021,
)


def load_tests(loader: unittest.TestLoader, tests, pattern):  # noqa: ARG001
    for module in MODULES:
        # Os módulos importam o nome do dublê; aqui ele passa a ser o motor real.
        module.SequentialWorkflowEngine = LangGraphWorkflowEngine
    suite = unittest.TestSuite()
    for module in MODULES:
        suite.addTests(loader.loadTestsFromModule(module))
    return suite


if __name__ == "__main__":
    unittest.main()
