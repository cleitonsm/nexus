"""CT-166 (SPEC-021): contrato da porta ``WorkflowEngine`` com o dublê sequencial."""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

from workflow_contract import WorkflowContract
from workflow_doubles import SequentialWorkflowEngine

import src.domain.workflow as workflow_module


class SequentialEngineContractTest(WorkflowContract, unittest.TestCase):
    def make_engine(self):
        return SequentialWorkflowEngine()


class DomainPortTest(unittest.TestCase):
    def test_port_module_imports_no_framework(self) -> None:
        tree = ast.parse(Path(workflow_module.__file__).read_text(encoding="utf-8"))
        roots = {
            (node.module or "").split(".")[0] if isinstance(node, ast.ImportFrom) else alias.name.split(".")[0]
            for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
            for alias in node.names
        }
        self.assertFalse(roots & {"langgraph", "langchain", "fastapi", "sqlalchemy", "qdrant_client"}, roots)

    def test_port_is_exported_by_the_domain(self) -> None:
        from src.domain import END, WorkflowEngine  # noqa: F401


if __name__ == "__main__":
    unittest.main()
