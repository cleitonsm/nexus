"""Cobertura de linhas por modulo de teste, so com a biblioteca padrao (3.12+).

Uso (de dentro de backend/): python3 covmap.py <saida.json> [prefixo=src/] [--resumo cobertura.json]
Roda os testes unitarios que importam neste ambiente e registra, com
sys.monitoring (evento LINE), quais linhas de src/ cada modulo de teste
executa. Linhas executaveis = linhas que o compilador associa a bytecode
(co_lines), sem docstrings. Usado para (1) cobertura de linhas do subconjunto
de testes que roda sem o langgraph e (2) escolher, no mutation testing, so os
testes que passam pela linha mutada.
"""
import json
import os
import sys
import types
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path.cwd()
ARGS = [a for a in sys.argv[1:]]
RESUMO = None
if "--resumo" in ARGS:  # cobertura por camada, lida pelo compare.py (SPEC-020)
    _i = ARGS.index("--resumo")
    RESUMO = ARGS[_i + 1]
    del ARGS[_i:_i + 2]
PREFIX = ARGS[1] if len(ARGS) > 1 else "src/"
TOOL = sys.monitoring.COVERAGE_ID
current = {"mod": None}
hits = defaultdict(lambda: defaultdict(set))  # arquivo -> linha -> {modulos de teste}


def rel(path):
    try:
        r = Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None
    return r if r.startswith(PREFIX) else None


relcache = {}


def on_line(code, line):
    f = relcache.get(code.co_filename)
    if f is None:
        f = relcache[code.co_filename] = rel(code.co_filename) or ""
    if f:
        hits[f][line].add(current["mod"] or "<importacao>")
    return None


def executable_lines(path):
    src = path.read_text(encoding="utf-8")
    code = compile(src, str(path), "exec")
    lines = set()
    doc = set()
    import ast
    tree = ast.parse(src)
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
            doc.update(range(body[0].lineno, body[0].end_lineno + 1))

    def walk(co):
        for _, _, ln in co.co_lines():
            if ln:
                lines.add(ln)
        for c in co.co_consts:
            if isinstance(c, types.CodeType):
                walk(c)
    walk(code)
    return sorted(lines - doc)


failed_mods = set()


class Result(unittest.TextTestResult):
    def startTest(self, test):
        current["mod"] = type(test).__module__
        super().startTest(test)

    def addFailure(self, test, err):
        failed_mods.add(type(test).__module__)
        super().addFailure(test, err)

    def addError(self, test, err):
        failed_mods.add(type(test).__module__)
        super().addError(test, err)


def main():
    out = Path(ARGS[0])
    sys.monitoring.use_tool_id(TOOL, "covmap")
    sys.monitoring.register_callback(TOOL, sys.monitoring.events.LINE, on_line)
    sys.monitoring.set_events(TOOL, sys.monitoring.events.LINE)
    loader = unittest.TestLoader()
    sys.path.insert(0, str(ROOT))
    for extra in os.environ.get("COVMAP_EXTRA_PATH", "").split(os.pathsep):
        if extra:
            sys.path.insert(0, extra)
    suite = loader.discover("tests/unit")
    # descarta os modulos que nao importam neste ambiente (langgraph ausente)
    ok, broken = unittest.TestSuite(), []

    def flatten(s):
        for t in s:
            if isinstance(t, unittest.TestSuite):
                yield from flatten(t)
            else:
                yield t
    for t in flatten(suite):
        name = type(t).__module__
        if name.startswith("unittest.loader"):
            broken.append(t.id())
        else:
            ok.addTest(t)
    runner = unittest.TextTestRunner(resultclass=Result, verbosity=0, stream=open(os.devnull, "w"))
    res = runner.run(ok)
    sys.monitoring.set_events(TOOL, 0)
    files = {}
    for p in sorted((ROOT / PREFIX).rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        r = p.relative_to(ROOT).as_posix()
        ex = executable_lines(p)
        cov = {ln: sorted(hits[r][ln] - failed_mods) for ln in ex if hits[r].get(ln, set()) - failed_mods}
        files[r] = dict(executaveis=len(ex), cobertas=len(cov), linhas=cov,
                        nao_cobertas=[ln for ln in ex if ln not in cov])
    data = dict(testes_executados=res.testsRun, falhas=len(res.failures), erros=len(res.errors),
                pulados=len(res.skipped), modulos_com_falha=sorted(failed_mods),
                modulos_que_nao_importam=sorted(set(b.split(".")[-1] for b in broken)),
                arquivos=files)
    out.write_text(json.dumps(data), encoding="utf-8")
    if RESUMO:
        layers = {}
        for f, v in files.items():
            parts = f.split("/")
            if len(parts) > 2:
                c, e = layers.get(parts[1], (0, 0))
                layers[parts[1]] = (c + v["cobertas"], e + v["executaveis"])
        dc = sum(layers.get(k, (0, 0))[0] for k in ("domain", "application"))
        de = sum(layers.get(k, (0, 0))[1] for k in ("domain", "application"))
        resumo = dict(dominio_mais_aplicacao_pct=round(100 * dc / de, 1) if de else None,
                      por_camada={k: round(100 * c / e, 1) if e else None for k, (c, e) in sorted(layers.items())},
                      testes_executados=data["testes_executados"], falhas=data["falhas"], erros=data["erros"])
        Path(RESUMO).write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: data[k] for k in ("testes_executados", "falhas", "erros", "pulados")}),
          len(data["modulos_que_nao_importam"]), "modulos sem importar")


if __name__ == "__main__":
    main()
