"""CT-167 (SPEC-021): o adaptador LangGraph cumpre o mesmo contrato do dublê (CT-166).

Não precisa de PostgreSQL nem Qdrant; precisa do ``langgraph`` real, que está no
container do backend.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unit"))

from workflow_contract import WorkflowContract  # noqa: E402

from src.infrastructure.langgraph.workflow_engine import LangGraphWorkflowEngine  # noqa: E402


class LangGraphEngineContractTest(WorkflowContract, unittest.TestCase):
    def make_engine(self):
        return LangGraphWorkflowEngine()


if __name__ == "__main__":
    unittest.main()
