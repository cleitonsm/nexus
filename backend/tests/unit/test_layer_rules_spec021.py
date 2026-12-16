"""CT-172 e CT-173 (SPEC-021): camadas sem LangGraph e metas do chat (RNF-43, RNF-44).

Usa o mesmo ``scripts/metrics/py_static.py`` do job ``maintainability``.
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
CHAT_MODULE = "src.application.use_cases.chat_with_assistant"


def _load_py_static():
    for base in (*Path(__file__).resolve().parents, Path("/")):
        folder = base / "scripts" / "metrics"
        if folder.is_dir():
            spec = importlib.util.spec_from_file_location("metrics_py_static", folder / "py_static.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            return module
    raise unittest.SkipTest("scripts/metrics indisponível neste ambiente.")


class LayerAndChatMetricsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        py_static = _load_py_static()
        cls.out = Path(tempfile.mkdtemp())
        with redirect_stdout(io.StringIO()):
            py_static.main(BACKEND, cls.out)
        cls.static = json.loads((cls.out / "backend-estatico.json").read_text(encoding="utf-8"))

    def _rows(self, name: str) -> list[dict[str, str]]:
        with (self.out / name).open(encoding="utf-8") as fh:
            return list(csv.DictReader(fh, delimiter=";"))

    def test_no_layer_violation(self) -> None:
        """CT-172: nem a exceção do langgraph sobra (RNF-43)."""
        self.assertEqual(self.static["violacoes"], [])

    def test_chat_module_meets_rnf44(self) -> None:
        """CT-173: WMC ≤ 50 e MI ≥ 20 em chat_with_assistant.py."""
        module = next(r for r in self._rows("backend-modulos.csv") if r["modulo"] == CHAT_MODULE)
        self.assertGreaterEqual(float(module["mi"]), 20.0)
        classes = [r for r in self._rows("backend-classes-ck.csv") if r["classe"].startswith(CHAT_MODULE + ".")]
        self.assertTrue(classes)
        for row in classes:
            with self.subTest(classe=row["classe"]):
                self.assertLessEqual(int(row["wmc"]), 50)

    def test_chat_functions_within_limits(self) -> None:
        """CT-173: nenhuma função do arquivo passa de ciclomática 10 ou cognitiva 15."""
        for row in self._rows("backend-funcoes.csv"):
            if row["modulo"] == CHAT_MODULE:
                with self.subTest(funcao=row["funcao"]):
                    self.assertLessEqual(int(row["cc"]), 10)
                    self.assertLessEqual(int(row["cognitiva"]), 15)


if __name__ == "__main__":
    unittest.main()
