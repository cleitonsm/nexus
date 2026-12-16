"""Mutation testing de uma camada do backend (padrao: src/domain), so com a biblioteca padrao.

Uso (de dentro de backend/):
  python3 mutate.py <covmap.json> <saida.json> [--alvo src/domain|arquivo.py[,outro.py]] [--amostra N]
                    [--sempre modulo_de_teste[,outro]]
                    [--semente S] [--workers W]

Operadores (os classicos do mutmut/PIT, aplicados um por mutante):
  AOR  aritmetico: + <-> -, * <-> /, // -> /, % -> *
  ROR  relacional: == <-> !=, < -> <=, <= -> <, > -> >=, >= -> >, in <-> not in, is <-> is not
  LCR  logico: and <-> or
  UOI  remove o not
  NEG  nega a condicao de if/while/expressao condicional/assert
  CRP  constante: True <-> False, inteiro n -> n + 1
  RVR  return expr -> return None
Docstrings, anotacoes de tipo e strings ficam de fora.

Cada mutante gera o modulo com ast.unparse e roda, com -f, so os modulos de
teste que passam pela linha mutada (mapa do covmap.py). Morto = algum teste
falha ou estoura o tempo; sobrevivente = todos passam; sem cobertura = nenhum
teste passa pela linha (conta como sobrevivente no score, como no mutmut).
"""
import ast
import copy
import json
import os
import random
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path.cwd()


class Finder(ast.NodeVisitor):
    """Enumera pontos de mutacao como (tipo, id do no, descricao, linha)."""

    def __init__(self):
        self.points = []
        self.skip = set()

    def add(self, node, op, desc):
        self.points.append((op, node, desc, getattr(node, "lineno", 0)))

    def visit_FunctionDef(self, node):
        for a in node.args.args + node.args.kwonlyargs + node.args.posonlyargs:
            if a.annotation:
                self.skip.update(id(n) for n in ast.walk(a.annotation))
        if node.returns:
            self.skip.update(id(n) for n in ast.walk(node.returns))
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_AnnAssign(self, node):
        self.skip.update(id(n) for n in ast.walk(node.annotation))
        self.generic_visit(node)

    def visit_BinOp(self, node):
        swap = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult,
                ast.FloorDiv: ast.Div, ast.Mod: ast.Mult}
        if type(node.op) in swap and id(node) not in self.skip:
            self.add(node, "AOR", f"{type(node.op).__name__}->{swap[type(node.op)].__name__}")
        self.generic_visit(node)

    def visit_Compare(self, node):
        swap = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE,
                ast.GtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
        if id(node) not in self.skip:
            for i, op in enumerate(node.ops):
                if type(op) in swap:
                    self.add(node, f"ROR:{i}", f"{type(op).__name__}->{swap[type(op)].__name__}")
        self.generic_visit(node)

    def visit_BoolOp(self, node):
        if id(node) not in self.skip:
            self.add(node, "LCR", "and<->or")
        self.generic_visit(node)

    def visit_UnaryOp(self, node):
        if isinstance(node.op, ast.Not) and id(node) not in self.skip:
            self.add(node, "UOI", "remove not")
        self.generic_visit(node)

    def _neg(self, node):
        if id(node) not in self.skip:
            self.add(node, "NEG", f"nega {type(node).__name__}")

    def visit_If(self, node):
        self._neg(node); self.generic_visit(node)

    def visit_While(self, node):
        self._neg(node); self.generic_visit(node)

    def visit_IfExp(self, node):
        self._neg(node); self.generic_visit(node)

    def visit_Assert(self, node):
        self._neg(node); self.generic_visit(node)

    def visit_Constant(self, node):
        if id(node) in self.skip:
            return
        v = node.value
        if isinstance(v, bool):
            self.add(node, "CRP", f"{v}->{not v}")
        elif isinstance(v, int):
            self.add(node, "CRP", f"{v}->{v + 1}")

    def visit_Return(self, node):
        if node.value is not None and not (isinstance(node.value, ast.Constant) and node.value.value is None):
            self.add(node, "RVR", "return None")
        self.generic_visit(node)

    def visit_Expr(self, node):
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            return  # docstring
        self.generic_visit(node)


def mutate_tree(tree, k):
    """Devolve uma copia da arvore com o k-esimo ponto mutado."""
    t = copy.deepcopy(tree)
    f = Finder()
    f.visit(t)
    op, node, desc, line = f.points[k]
    kind = op.split(":")[0]
    if kind == "AOR":
        swap = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult,
                ast.FloorDiv: ast.Div, ast.Mod: ast.Mult}
        node.op = swap[type(node.op)]()
    elif kind == "ROR":
        i = int(op.split(":")[1])
        swap = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE,
                ast.GtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
        node.ops[i] = swap[type(node.ops[i])]()
    elif kind == "LCR":
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    elif kind == "UOI":
        target = node

        class Repl(ast.NodeTransformer):
            def visit_UnaryOp(self, n):
                self.generic_visit(n)
                if n is target:  # not x -> bool(x)
                    return ast.copy_location(ast.Call(func=ast.Name(id="bool", ctx=ast.Load()),
                                                      args=[n.operand], keywords=[]), n)
                return n
        t = Repl().visit(t)
    elif kind == "NEG":
        node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
    elif kind == "CRP":
        node.value = (not node.value) if isinstance(node.value, bool) else node.value + 1
    elif kind == "RVR":
        node.value = ast.Constant(value=None)
    ast.fix_missing_locations(t)
    return t, op, desc, line


# Carrega cada modulo de teste pelo nome; modulo que se pula na importacao
# (SkipTest no topo, como no discover) e ignorado. Para no primeiro erro (-f).
RUNNER = (
    "import sys, unittest\n"
    "loader, suite = unittest.TestLoader(), unittest.TestSuite()\n"
    "for name in sys.argv[1:]:\n"
    "    try:\n"
    "        suite.addTests(loader.loadTestsFromName(name))\n"
    "    except unittest.SkipTest:\n"
    "        pass\n"
    "res = unittest.TextTestRunner(failfast=True, verbosity=0).run(suite)\n"
    "sys.exit(0 if res.wasSuccessful() else 1)\n"
)


def run_tests(work, mods, timeout):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [f"{work}/tests/unit", str(work), os.environ.get("COVMAP_EXTRA_PATH", "")])), PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run([sys.executable, "-c", RUNNER, *mods], cwd=work, env=env,
                           capture_output=True, text=True, timeout=timeout)
        return "sobreviveu" if r.returncode == 0 else "morto"
    except subprocess.TimeoutExpired:
        return "morto(tempo)"


def main():
    args = sys.argv[1:]
    cov = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    out = Path(args[1])
    sample = int(args[args.index("--amostra") + 1]) if "--amostra" in args else 0
    seed = int(args[args.index("--semente") + 1]) if "--semente" in args else 20261215
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 2
    # modulos de teste de regra (ex.: registros imutaveis) que verificam linhas
    # executadas so na importacao sem passar por elas, como os decoradores
    always = [m for m in (args[args.index("--sempre") + 1].split(",") if "--sempre" in args else []) if m]

    alvo = args[args.index("--alvo") + 1] if "--alvo" in args else "src/domain"
    alvos = [a for a in alvo.split(",") if a]
    targets = []
    for a in alvos:  # pasta ou arquivo; varios separados por virgula
        base = ROOT / a
        if base.is_file():
            targets.append(base.relative_to(ROOT).as_posix())
        elif base.is_dir():
            targets += [p.relative_to(ROOT).as_posix() for p in base.rglob("*.py")
                        if p.name != "__init__.py" and "__pycache__" not in p.parts]
        else:
            raise SystemExit(f"--alvo {a} nao existe a partir de {ROOT} (rode de dentro de backend/)")
    targets = sorted(set(targets))
    mutants = []
    trees = {}
    for f in targets:
        tree = ast.parse((ROOT / f).read_text(encoding="utf-8"))
        trees[f] = tree
        fd = Finder()
        fd.visit(tree)
        for k, (op, node, desc, line) in enumerate(fd.points):
            mutants.append((f, k, op.split(":")[0], desc, line))
    total = len(mutants)
    rng = random.Random(seed)
    chosen = rng.sample(mutants, sample) if sample and sample < total else mutants

    # copias de trabalho (uma por worker)
    # copia o repositorio sem frontend nem .git: alguns testes leem scripts/ e docs/
    works = []
    for i in range(workers):
        base = Path(f"/tmp/mutwork{i}")
        if base.exists():
            shutil.rmtree(base)
        shutil.copytree(ROOT.parent, base, ignore=shutil.ignore_patterns(
            "__pycache__", ".pytest_cache", ".git", "node_modules", "frontend"))
        works.append(base / ROOT.name)

    # sanidade: o modulo reescrito por ast.unparse, sem mutacao, passa nos testes
    t0 = time.time()
    for f in targets:
        mods = sorted({m for ms in cov["arquivos"][f]["linhas"].values() for m in ms if m != "<importacao>"})
        if not mods:
            continue
        (works[0] / f).write_text(ast.unparse(trees[f]), encoding="utf-8")
        st = run_tests(works[0], mods, 300)
        (works[0] / f).write_text((ROOT / f).read_text(encoding="utf-8"), encoding="utf-8")
        if st != "sobreviveu":
            raise SystemExit(f"linha de base falhou para {f} reescrito pelo ast.unparse")
    base_time = time.time() - t0

    import threading
    free = list(range(workers))
    lock = threading.Lock()

    def job(m):
        f, k, op, desc, line = m
        lines = cov["arquivos"][f]["linhas"]
        mods = [x for x in lines.get(str(line), []) if x != "<importacao>"]
        if not mods and str(line) in lines:  # linha so executada na importacao
            mods = sorted({x for ms in lines.values() for x in ms if x != "<importacao>"} | set(always))
        if not mods:
            return dict(arquivo=f, op=op, desc=desc, linha=line, status="sem_cobertura", testes=0)
        with lock:
            wi = free.pop()
        try:
            w = works[wi]
            mt, *_ = mutate_tree(trees[f], k)
            (w / f).write_text(ast.unparse(mt), encoding="utf-8")
            t = time.time()
            st = run_tests(w, mods, 120)
            dt = time.time() - t
            (w / f).write_text((ROOT / f).read_text(encoding="utf-8"), encoding="utf-8")
        finally:
            with lock:
                free.append(wi)
        return dict(arquivo=f, op=op, desc=desc, linha=line, status=st, testes=len(mods), segundos=round(dt, 2))

    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        results = list(ex.map(job, chosen))
    elapsed = time.time() - t0

    def score(rs):
        killed = sum(1 for r in rs if r["status"].startswith("morto"))
        return round(100 * killed / len(rs), 1) if rs else 0

    covered = [r for r in results if r["status"] != "sem_cobertura"]
    by_file = {}
    for f in targets:
        rs = [r for r in results if r["arquivo"] == f]
        if rs:
            by_file[f] = dict(mutantes=len(rs), mortos=sum(1 for r in rs if r["status"].startswith("morto")),
                              sobreviventes=sum(1 for r in rs if r["status"] == "sobreviveu"),
                              sem_cobertura=sum(1 for r in rs if r["status"] == "sem_cobertura"), score=score(rs))
    by_op = {}
    for op in sorted({r["op"] for r in results}):
        rs = [r for r in results if r["op"] == op]
        by_op[op] = dict(mutantes=len(rs), score=score(rs))
    res = dict(mutantes_possiveis=total, avaliados=len(results), semente=seed, amostra=bool(sample),
               score=score(results), score_cobertos=score(covered),
               mortos=sum(1 for r in results if r["status"].startswith("morto")),
               sobreviventes=sum(1 for r in results if r["status"] == "sobreviveu"),
               sem_cobertura=sum(1 for r in results if r["status"] == "sem_cobertura"),
               tempo_s=round(elapsed, 1), sanidade_s=round(base_time, 1),
               por_arquivo=by_file, por_operador=by_op, resultados=results)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("mutantes_possiveis", "avaliados", "score", "score_cobertos",
                                          "mortos", "sobreviventes", "sem_cobertura", "tempo_s")}))


if __name__ == "__main__":
    main()
