"""SPEC-020, CT-163 (achado do PR #74): o process.py acha a main também no checkout de um PR.

No checkout de pull_request do GitHub Actions só existe `origin/main` (HEAD destacado);
o process.py usava o nome `main` e falhava. Testa a resolução da referência num
repositório git temporário.
"""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def _load_process():
    here = Path(__file__).resolve()
    for base in (*here.parents, Path("/")):
        folder = base / "scripts" / "metrics"
        if folder.is_dir():
            spec = importlib.util.spec_from_file_location("metrics_process", folder / "process.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            return module
    raise unittest.SkipTest("scripts/metrics indisponível neste ambiente.")


process = _load_process()


@unittest.skipUnless(shutil.which("git"), "git indisponível")
class MainRefTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        run = lambda *a: subprocess.run(["git", "-C", str(self.repo), *a], check=True, capture_output=True)
        run("init", "-q", "-b", "main")
        run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "c1")
        self.run_git = run

    def test_local_main(self) -> None:
        """Com a branch main local, usa main."""
        self.assertEqual(process.main_ref(self.repo), "main")

    def test_only_origin_main_as_in_pull_request_checkout(self) -> None:
        """Só com origin/main (checkout de PR), usa origin/main."""
        self.run_git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.run_git("checkout", "-q", "--detach")
        self.run_git("branch", "-q", "-D", "main")
        self.assertEqual(process.main_ref(self.repo), "origin/main")

    def test_no_main_at_all_explains_how_to_fix(self) -> None:
        """Sem main nem origin/main, para com a correção na mensagem."""
        self.run_git("checkout", "-q", "-b", "outra")
        self.run_git("branch", "-q", "-D", "main")
        with self.assertRaises(SystemExit) as ctx:
            process.main_ref(self.repo)
        self.assertIn("fetch", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
