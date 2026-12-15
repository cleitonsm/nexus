"""SPEC-020, CT-159 a CT-162: comparação da medição de um PR com a linha de base.

Testa `scripts/metrics/compare.py` com pastas de medição mínimas, no formato que
`collect.sh` grava. Regras da D1: bloqueia violação de camada nova, cobertura de
domínio + aplicação abaixo de 80% e função nova (ou que passou) acima de
complexidade ciclomática 20; só comenta o que passa de 10 (ciclomática) ou 15
(cognitiva).
"""
from __future__ import annotations

import csv
import importlib.util
import io
import sys
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


def _load_compare():
    here = Path(__file__).resolve()
    for base in (*here.parents, Path("/")):
        folder = base / "scripts" / "metrics"
        if folder.is_dir():
            cand = folder / "compare.py"
            if not cand.exists():  # pasta montada sem o script: falha, não pula
                raise ImportError(f"{cand} não existe")
            spec = importlib.util.spec_from_file_location("metrics_compare", cand)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module  # dataclass precisa do módulo registrado
            spec.loader.exec_module(module)
            return module
    # Só o container sem o volume de scripts/ chega aqui (mesmo padrão de test_perf_tools).
    raise unittest.SkipTest("scripts/metrics indisponível neste ambiente.")


compare = _load_compare()

LANGGRAPH = {"tipo": "biblioteca", "origem": "src.application.use_cases.chat_with_assistant",
             "destino": "langgraph", "regra": "application -> langgraph"}


def write_measurement(folder: Path, *, violations=(), functions=(), coverage=None) -> Path:
    """Grava uma medição mínima. `functions` = (modulo, funcao, cc, cognitiva)."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "backend-estatico.json").write_text(
        json.dumps({"violacoes": list(violations), "total": {}}), encoding="utf-8")
    (folder / "frontend-estatico.json").write_text(json.dumps({"violacoes": [], "total": {}}), encoding="utf-8")
    with (folder / "backend-funcoes.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["modulo", "camada", "funcao", "linha", "linhas", "cc", "cognitiva"])
        for mod, name, cc, cog in functions:
            w.writerow([mod, mod.split(".")[1], name, 1, 10, cc, cog])
    (folder / "frontend-funcoes.csv").write_text(
        "arquivo;pacote;funcao;tipo;linha;linhas;cc;cognitiva\n", encoding="utf-8")
    (folder / "backend-modulos.csv").write_text(
        "modulo;arquivo;camada;loc;sloc;comentarios;docstrings;cc_total;halstead_volume;mi\n", encoding="utf-8")
    (folder / "backend-duplicacao.json").write_text(json.dumps({"duplicacao_pct": 2.0}), encoding="utf-8")
    if coverage is not None:
        (folder / "cobertura.json").write_text(
            json.dumps({"dominio_mais_aplicacao_pct": coverage}), encoding="utf-8")
    return folder


class CompareTestCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_compare(self, base_kwargs, new_kwargs):
        base = write_measurement(self.root / "base", **base_kwargs)
        new = write_measurement(self.root / "novo", **new_kwargs)
        return compare.compare(base, new)


class LayerViolationTest(CompareTestCase):
    def test_new_layer_violation_blocks(self) -> None:
        """CT-159: violação de camada que não está na linha de base bloqueia."""
        nova = {"tipo": "biblioteca", "origem": "src.application.services.usage",
                "destino": "sqlalchemy", "regra": "application -> sqlalchemy"}
        result = self.run_compare({"violations": [LANGGRAPH]}, {"violations": [LANGGRAPH, nova]})
        self.assertTrue(result.blocked)
        self.assertTrue(any("sqlalchemy" in item for item in result.blocking))

    def test_registered_langgraph_exception_does_not_block(self) -> None:
        """CT-160: a exceção registrada do langgraph (presente na linha de base) não bloqueia."""
        result = self.run_compare({"violations": [LANGGRAPH]}, {"violations": [LANGGRAPH]})
        self.assertFalse(result.blocked)
        self.assertTrue(any("langgraph" in item for item in result.known))

    def test_removed_violation_is_reported_as_improvement(self) -> None:
        """CT-160: violação que some aparece como melhora, sem bloquear."""
        result = self.run_compare({"violations": [LANGGRAPH]}, {"violations": []})
        self.assertFalse(result.blocked)
        self.assertTrue(any("langgraph" in item for item in result.improvements))


class CoverageTest(CompareTestCase):
    def test_coverage_boundary(self) -> None:
        """CT-161: cobertura de domínio + aplicação abaixo de 80% bloqueia; 80% em diante, não."""
        for pct, blocked in ((79.9, True), (80.0, False), (80.1, False)):
            with self.subTest(cobertura=pct):
                result = self.run_compare({"coverage": 96.0}, {"coverage": pct})
                self.assertEqual(result.blocked, blocked)

    def test_missing_coverage_is_a_warning_not_a_pass(self) -> None:
        """CT-161: sem cobertura medida, o resultado avisa em vez de aprovar em silêncio."""
        result = self.run_compare({"coverage": 96.0}, {})
        self.assertFalse(result.blocked)
        self.assertTrue(any("cobertura" in item.lower() for item in result.warnings))


class FunctionComplexityTest(CompareTestCase):
    MOD = "src.domain.usage"

    def test_new_function_cyclomatic_boundaries(self) -> None:
        """CT-162: função nova com ciclomática > 20 bloqueia; de 11 a 20 só comenta; até 10, nada."""
        cases = ((21, True, False), (20, False, True), (11, False, True), (10, False, False))
        for cc, blocked, commented in cases:
            with self.subTest(cc=cc):
                result = self.run_compare({}, {"functions": [(self.MOD, "nova", cc, 1)]})
                self.assertEqual(result.blocked, blocked)
                self.assertEqual(any("nova" in item for item in result.blocking), blocked)
                self.assertEqual(any("nova" in item for item in result.comments), commented)

    def test_cognitive_boundary_only_comments(self) -> None:
        """CT-162: cognitiva 16 comenta e não bloqueia; 15 não aparece."""
        for cog, commented in ((16, True), (15, False)):
            with self.subTest(cognitiva=cog):
                result = self.run_compare({}, {"functions": [(self.MOD, "nova", 5, cog)]})
                self.assertFalse(result.blocked)
                self.assertEqual(any("nova" in item for item in result.comments), commented)

    def test_existing_function_growing_past_20_blocks(self) -> None:
        """CT-162: função que já existia e passou de 20 bloqueia, como uma nova."""
        result = self.run_compare({"functions": [(self.MOD, "antiga", 15, 10)]},
                                  {"functions": [(self.MOD, "antiga", 21, 10)]})
        self.assertTrue(result.blocked)

    def test_unchanged_function_above_limit_is_not_reported_again(self) -> None:
        """CT-162: função acima do limite que não mudou fica fora do comentário."""
        result = self.run_compare({"functions": [(self.MOD, "antiga", 19, 28)]},
                                  {"functions": [(self.MOD, "antiga", 19, 28)]})
        self.assertFalse(result.blocked)
        self.assertEqual(result.comments, [])


class ReportTest(CompareTestCase):
    def test_missing_process_measurement_is_a_warning(self) -> None:
        """CT-163 (achado do PR #74): processo não medido aparece como aviso no comentário."""
        result = self.run_compare({}, {})
        self.assertTrue(any("processo" in item for item in result.warnings))

    def test_process_measured_has_no_warning(self) -> None:
        """CT-163: com processo.json na medição nova, não há aviso de processo."""
        base = write_measurement(self.root / "base")
        new = write_measurement(self.root / "novo")
        (new / "processo.json").write_text("{}", encoding="utf-8")
        result = compare.compare(base, new)
        self.assertFalse(any("processo" in item for item in result.warnings))

    def test_baseline_label_in_markdown(self) -> None:
        """CT-164 (achado do PR #74): o comentário mostra a origem real da linha de base."""
        base = write_measurement(self.root / "base")
        new = write_measurement(self.root / "novo")
        md = self.root / "c.md"
        with redirect_stdout(io.StringIO()):
            compare.main([str(base), str(new), "--markdown", str(md),
                          "--rotulo-base", "relatório versionado 2026-12-15-7af9e11"])
        self.assertIn("relatório versionado 2026-12-15-7af9e11", md.read_text(encoding="utf-8"))


class MutationTest(CompareTestCase):
    def write_mutation(self, folder: Path, per_file: dict) -> None:
        data = {"por_arquivo": {f: {"mutantes": 20, "score": score} for f, score in per_file.items()}}
        (folder / "mutacao.json").write_text(json.dumps(data), encoding="utf-8")

    def test_mutation_below_goal_only_comments(self) -> None:
        """CT-163 (D3): score abaixo da meta (85% domínio, 80% aplicação) comenta e nunca bloqueia."""
        cases = (("src/domain/usage.py", 84.9, True), ("src/domain/usage.py", 85.0, False),
                 ("src/application/services/usage.py", 79.9, True), ("src/application/services/usage.py", 80.0, False))
        for arquivo, score, commented in cases:
            with self.subTest(arquivo=arquivo, score=score):
                base = write_measurement(self.root / "base")
                new = write_measurement(self.root / f"novo-{score}")
                self.write_mutation(new, {arquivo: score})
                result = compare.compare(base, new, strict=True)
                self.assertFalse(result.blocked)
                self.assertEqual(any(arquivo in item for item in result.comments), commented)
                self.assertTrue(any(arquivo in item for item in result.mutation))

    def test_release_compares_mutation_by_layer(self) -> None:
        """CT-165: na release (mutacao-dominio.json e mutacao-aplicacao.json), o score de cada camada
        aparece com o anterior; abaixo da meta só comenta; queda maior que 2 pontos também comenta."""
        def write_layers(folder: Path, dominio: float, aplicacao: float) -> None:
            for nome, score in (("mutacao-dominio.json", dominio), ("mutacao-aplicacao.json", aplicacao)):
                (folder / nome).write_text(json.dumps({"score": score, "mutantes_possiveis": 100}), encoding="utf-8")
        cases = (  # (base domínio, base aplicação, novo domínio, novo aplicação, comentários esperados)
            (85.0, 80.0, 85.0, 80.0, 0),
            (85.0, 80.0, 84.9, 80.0, 1),
            (78.8, 72.5, 78.8, 72.5, 2),   # abaixo da meta, sem queda
            (90.0, 85.0, 87.9, 85.0, 1),   # queda de 2,1 pontos
            (90.0, 85.0, 88.0, 85.0, 0),   # queda de 2,0: tolerada
        )
        for i, (bd, ba, nd, na, expected) in enumerate(cases):
            with self.subTest(base=(bd, ba), novo=(nd, na)):
                base = write_measurement(self.root / f"base-{i}")
                new = write_measurement(self.root / f"novo-{i}")
                write_layers(base, bd, ba)
                write_layers(new, nd, na)
                result = compare.compare(base, new, strict=True)
                self.assertFalse(result.blocked)
                self.assertEqual(len([c for c in result.comments if "mutação" in c]), expected, result.comments)
                self.assertTrue(any("src/domain/" in m and f"{nd}%" in m and f"{bd}%" in m for m in result.mutation))
                self.assertTrue(any("src/application/" in m and f"{na}%" in m for m in result.mutation))

    def test_without_mutation_file_there_is_no_mutation_section(self) -> None:
        """CT-163 (D3): sem módulo alterado, não há seção de mutação."""
        result = self.run_compare({}, {})
        self.assertEqual(result.mutation, [])


class CommandLineTest(CompareTestCase):
    def test_exit_code_and_markdown(self) -> None:
        """CT-159 e CT-162: a linha de comando sai com 1 no bloqueio e grava o comentário em Markdown."""
        base = write_measurement(self.root / "base", violations=[LANGGRAPH], coverage=96.0)
        new = write_measurement(self.root / "novo", violations=[LANGGRAPH], coverage=95.0,
                                functions=[("src.domain.usage", "grande", 25, 30)])
        md = self.root / "comentario.md"
        with redirect_stdout(io.StringIO()):
            code = compare.main([str(base), str(new), "--markdown", str(md)])
        self.assertEqual(code, 1)
        text = md.read_text(encoding="utf-8")
        self.assertIn("<!-- nexus-maintainability -->", text)
        self.assertIn("grande", text)
        self.assertIn("95.0", text)


if __name__ == "__main__":
    unittest.main()
