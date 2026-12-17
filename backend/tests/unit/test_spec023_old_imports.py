"""SPEC-023, CT-187: as divisões de `interfaces.py` e `repositories.py` não quebram import.

D2: as portas passam para `src/domain/ports/` e `src.domain.interfaces` só
reexporta. D1: os repositórios passam para `infrastructure/database/repositories/`,
por agregado, e o pacote reexporta os nomes de antes. O teste dos repositórios
lê os arquivos sem importar o SQLAlchemy; a importação de verdade roda onde ele
está instalado (CI e container).
"""
from __future__ import annotations

import ast
import importlib
import importlib.util
import unittest
from pathlib import Path

import src.domain as domain
import src.domain.interfaces as interfaces

BACKEND = Path(__file__).resolve().parents[2]
REPOSITORIES = BACKEND / "src/infrastructure/database/repositories"

PORTS = (
    "HomeAssistantPreferenceRepository", "AssistantRepository", "DocumentRepository",
    "DocumentSummaryRepository", "IngestionJobQueue", "ReindexJobRepository",
    "ConversationRepository", "SecretCipher", "LLMCredentialRepository", "EmbeddingGateway",
    "SparseVector", "SparseEmbeddingGateway", "SparseEncodingParameters",
    "IndexParametersRepository", "VectorChunk", "SearchResult", "VectorStoreGateway",
    "TokenCounter", "SummarySectionSplitter", "DocumentChunker", "DocumentExtractor",
    "DocumentFileStorage", "RerankerGateway", "LLMGateway", "AnswerJudge", "GroupDirectory",
    "TokenVerifier", "AssistantPermissionRepository", "AuditRetentionRepository",
    "AuditLogRepository", "UsageRecordRepository", "UsageLimiter", "UsageSettingsRepository",
    "FeedbackRepository", "IngestionPauseRepository",
)
PORT_MODULES = {"persistence", "retrieval", "llm", "ingestion", "operations"}

REPOSITORY_CLASSES = (
    "PostgresAssistantRepository", "PostgresConversationRepository", "PostgresDocumentRepository",
    "PostgresIngestionJobQueue", "PostgresReindexJobRepository",
    "PostgresAssistantPermissionRepository", "PostgresAuditLogRepository",
    "PostgresAuditRetentionRepository",
)
# usados por summary_repository.py, que os importa de repositories.conversations
REPOSITORY_HELPERS = ("_citations_from_json", "_citations_to_json")
REPOSITORY_MODULES = {"assistants", "conversations", "documents", "ingestion", "audit"}


class OldPortImportsTest(unittest.TestCase):
    def test_every_port_keeps_its_old_names(self) -> None:
        for name in PORTS:
            with self.subTest(port=name):
                port = getattr(interfaces, name)
                self.assertIs(getattr(domain, name), port)
                module = port.__module__.rsplit(".", 1)
                self.assertEqual(module[0], "src.domain.ports")
                self.assertIn(module[1], PORT_MODULES)

    def test_interfaces_only_reexports(self) -> None:
        tree = ast.parse((BACKEND / "src/domain/interfaces.py").read_text(encoding="utf-8"))
        defined = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))]
        self.assertEqual(defined, [])

    def test_parameter_tolerance_moves_with_the_bm25_parameters(self) -> None:
        retrieval = importlib.import_module("src.domain.ports.retrieval")
        self.assertEqual(retrieval._PARAMETER_TOLERANCE, 1e-9)


class OldRepositoryImportsTest(unittest.TestCase):
    def definitions(self) -> dict[str, str]:
        found = {}
        for module in REPOSITORY_MODULES:
            tree = ast.parse((REPOSITORIES / f"{module}.py").read_text(encoding="utf-8"))
            for node in tree.body:
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                    self.assertNotIn(node.name, found, f"{node.name} definido duas vezes")
                    found[node.name] = module
        return found

    def test_each_repository_is_defined_once_in_an_aggregate_module(self) -> None:
        self.assertFalse((BACKEND / "src/infrastructure/database/repositories.py").exists())
        found = self.definitions()
        for name in (*REPOSITORY_CLASSES, *REPOSITORY_HELPERS):
            with self.subTest(name=name):
                self.assertIn(name, found)

    def test_package_reexports_the_old_names(self) -> None:
        tree = ast.parse((REPOSITORIES / "__init__.py").read_text(encoding="utf-8"))
        exported = {alias.asname or alias.name for node in tree.body if isinstance(node, ast.ImportFrom)
                    for alias in node.names}
        for name in REPOSITORY_CLASSES:
            with self.subTest(name=name):
                self.assertIn(name, exported)
        self.assertFalse(exported & set(REPOSITORY_HELPERS), "nomes privados ficam fora do pacote")

    @unittest.skipUnless(importlib.util.find_spec("sqlalchemy"), "SQLAlchemy só no CI e no container")
    def test_real_imports(self) -> None:
        repositories = importlib.import_module("src.infrastructure.database.repositories")
        database = importlib.import_module("src.infrastructure.database")
        for name in REPOSITORY_CLASSES:
            with self.subTest(name=name):
                self.assertIs(getattr(database, name), getattr(repositories, name))


if __name__ == "__main__":
    unittest.main()
