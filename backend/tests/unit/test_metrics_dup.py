"""SPEC-023, D4: a duplicação do backend não conta as migrações Alembic.

Migração é histórico do esquema e não pode ser editada (ADR 0011), então
contá-la na meta de 3% por camada só puniria o passado. Testa o py_dup.py
numa árvore temporária.
"""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

BLOCK = "\n".join(
    f"def passo_{i}(valor, fator):\n    resultado = valor * fator + {i}\n    if resultado > 10:\n        return resultado - 1\n    return resultado + 1\n"
    for i in range(4)
)


def _load_py_dup():
    here = Path(__file__).resolve()
    for base in (*here.parents, Path("/")):
        folder = base / "scripts" / "metrics"
        if folder.is_dir():
            spec = importlib.util.spec_from_file_location("metrics_py_dup", folder / "py_dup.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            return module
    raise unittest.SkipTest("scripts/metrics indisponível neste ambiente.")


class DuplicationWithoutMigrationsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.py_dup = _load_py_dup()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, relative: str, text: str) -> None:
        path = self.root / "src" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_dup(self) -> dict:
        out = self.root / "saida"
        out.mkdir()
        return self.py_dup.main(self.root, out)

    def test_migrations_are_left_out_of_lines_and_sloc(self) -> None:
        self.write("infrastructure/database/alembic/versions/0001_a.py", BLOCK)
        self.write("infrastructure/database/alembic/versions/0002_b.py", BLOCK)
        self.write("infrastructure/database/models.py", "VALOR = 1\n")
        result = self.run_dup()
        self.assertEqual(result["por_camada"]["infrastructure"], {"linhas": 0, "sloc": 1, "pct": 0.0})
        self.assertEqual(result["ignorados"], ["src/infrastructure/database/alembic/versions"])

    def test_duplication_elsewhere_is_still_counted(self) -> None:
        self.write("api/routes/a.py", BLOCK)
        self.write("api/routes/b.py", BLOCK)
        self.write("infrastructure/database/alembic/versions/0001_a.py", BLOCK)
        result = self.run_dup()
        self.assertGreater(result["por_camada"]["api"]["linhas"], 0)
        self.assertNotIn("infrastructure", result["por_camada"])

    def test_migration_copy_does_not_mark_the_original(self) -> None:
        """Um trecho repetido só entre um arquivo comum e uma migração não é duplicação."""
        self.write("infrastructure/database/models.py", BLOCK)
        self.write("infrastructure/database/alembic/versions/0001_a.py", BLOCK)
        result = self.run_dup()
        self.assertEqual(result["por_camada"]["infrastructure"]["linhas"], 0)


if __name__ == "__main__":
    unittest.main()
