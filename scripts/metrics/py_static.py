"""Metricas estaticas do backend do Nexus, so com a biblioteca padrao.

Uso: python3 py_static.py <raiz-do-backend> <pasta-de-saida>

Calcula, para cada funcao/metodo de ``src``:
  - complexidade ciclomatica (McCabe), com as regras do radon;
  - complexidade cognitiva (especificacao SonarSource, versao 1.7);
e, por modulo, o Indice de Manutenibilidade (formula do radon, 0-100) com
Halstead calculado sobre as expressoes. Por classe: WMC, DIT, NOC, CBO e LCOM4
(CK). Por pacote: Ca, Ce, I, A e D (Martin). Por fim, as violacoes das regras
de dependencia entre camadas (ADR 0002 e CLAUDE.md).

Escrito para a medicao de manutenibilidade do TCC porque o ambiente nao tem
rede para instalar radon, lizard ou import-linter. As regras de contagem estao
nos comentarios de cada funcao para poderem ser citadas.
"""
from __future__ import annotations

import ast
import io
import json
import math
import sys
import tokenize
from collections import defaultdict
from pathlib import Path

LAYERS = ["domain", "application", "infrastructure", "api", "cli"]
# Camada -> camadas internas que ela pode importar (api e cli sao a borda).
ALLOWED = {
    "domain": {"domain"},
    "application": {"application", "domain"},
    "infrastructure": {"infrastructure", "application", "domain"},
    "api": {"api", "infrastructure", "application", "domain"},
    "cli": {"cli", "infrastructure", "application", "domain"},
}
# Bibliotecas externas proibidas por camada.
FORBIDDEN_EXT = {
    "domain": {"fastapi", "starlette", "sqlalchemy", "alembic", "qdrant_client", "langgraph",
               "langchain", "sentence_transformers", "torch", "openai", "httpx", "requests",
               "pydantic", "psycopg"},
    "application": {"fastapi", "starlette", "sqlalchemy", "alembic", "qdrant_client",
                    "langgraph", "langchain", "sentence_transformers", "torch", "openai",
                    "psycopg"},
}


# ---------------------------------------------------------------- McCabe
class CyclomaticVisitor(ast.NodeVisitor):
    """CC = 1 + pontos de decisao. Regras do radon: if/elif, expressao
    condicional, for/while (+1 se tiverem else), except, cada for/if de
    compreensao, cada operando extra de and/or, assert, cada case de match."""

    def __init__(self):
        self.cc = 1

    def generic_visit(self, node):
        if isinstance(node, (ast.If, ast.IfExp, ast.Assert)):
            self.cc += 1
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            self.cc += 1 + (1 if node.orelse else 0)
        elif isinstance(node, ast.ExceptHandler):
            self.cc += 1
        elif isinstance(node, ast.comprehension):
            self.cc += 1 + len(node.ifs)
        elif isinstance(node, ast.BoolOp):
            self.cc += len(node.values) - 1
        elif isinstance(node, ast.match_case):
            self.cc += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            return  # funcoes internas sao medidas a parte
        super().generic_visit(node)


def cyclomatic(func: ast.AST) -> int:
    v = CyclomaticVisitor()
    for child in ast.iter_child_nodes(func):
        v.visit(child)
    return v.cc


# ---------------------------------------------------------------- cognitiva
def cognitive(func: ast.AST) -> int:
    """SonarSource: +1 (mais o nivel de aninhamento) para if, expressao
    condicional, match, for, while, except; +1 sem aninhamento para elif,
    else, cada sequencia de operadores logicos iguais e break/continue nao
    triviais (nao se aplica em Python sem rotulo, entao nao contam); funcoes
    internas e lambdas aumentam o aninhamento; recursao direta +1."""
    name = getattr(func, "name", None)
    total = 0

    def boolseq(node):
        # Conta sequencias: a and b and c = 1; a and b or c = 2.
        n = 0
        def walk(e, parent_op):
            nonlocal n
            if isinstance(e, ast.BoolOp):
                if type(e.op) is not parent_op:
                    n += 1
                for v in e.values:
                    walk(v, type(e.op))
            elif isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
                walk(e.operand, None)
        walk(node, None)
        return n

    def expr(e, nesting):
        nonlocal total
        if e is None:
            return
        for node in ast.walk(e):
            pass
        # percorre expressao procurando BoolOp, IfExp, Lambda, chamadas recursivas
        stack = [(e, nesting)]
        while stack:
            node, nst = stack.pop()
            if isinstance(node, ast.BoolOp):
                total += boolseq(node)
                # nao reprocessa BoolOps internos como sequencias novas
                for v in node.values:
                    stack.extend((c, nst) for c in iter_non_bool(v))
                continue
            if isinstance(node, ast.IfExp):
                total += 1 + nst
                stack.append((node.test, nst))
                stack.append((node.body, nst + 1))
                stack.append((node.orelse, nst + 1))
                continue
            if isinstance(node, ast.Lambda):
                stack.append((node.body, nst + 1))
                continue
            if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
                for g in node.generators:
                    total += 1 + nst  # cada for de compreensao como laco
                    stack.append((g.iter, nst))
                    for cond in g.ifs:
                        total += 1  # filtro: como if sem aninhamento adicional
                        stack.append((cond, nst + 1))
                elt = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
                stack.extend((x, nst + 1) for x in elt)
                continue
            if isinstance(node, ast.Call) and name and isinstance(node.func, ast.Name) and node.func.id == name:
                total += 1
            stack.extend((c, nst) for c in ast.iter_child_nodes(node))

    def iter_non_bool(v):
        if isinstance(v, ast.BoolOp):
            for x in v.values:
                yield from iter_non_bool(x)
        elif isinstance(v, ast.UnaryOp) and isinstance(v.op, ast.Not):
            yield from iter_non_bool(v.operand)
        else:
            yield v

    def stmts(body, nesting):
        for s in body:
            stmt(s, nesting)

    def if_chain(s, nesting, is_elif):
        nonlocal total
        total += 1 if is_elif else 1 + nesting
        expr(s.test, nesting)
        stmts(s.body, nesting + 1)
        if s.orelse:
            if len(s.orelse) == 1 and isinstance(s.orelse[0], ast.If):
                if_chain(s.orelse[0], nesting, True)
            else:
                total += 1  # else
                stmts(s.orelse, nesting + 1)

    def stmt(s, nesting):
        nonlocal total
        if isinstance(s, ast.If):
            if_chain(s, nesting, False)
        elif isinstance(s, (ast.For, ast.AsyncFor)):
            total += 1 + nesting
            expr(s.iter, nesting)
            stmts(s.body, nesting + 1)
            if s.orelse:
                total += 1
                stmts(s.orelse, nesting + 1)
        elif isinstance(s, ast.While):
            total += 1 + nesting
            expr(s.test, nesting)
            stmts(s.body, nesting + 1)
            if s.orelse:
                total += 1
                stmts(s.orelse, nesting + 1)
        elif isinstance(s, (ast.Try,) + ((ast.TryStar,) if hasattr(ast, "TryStar") else ())):
            stmts(s.body, nesting)
            for h in s.handlers:
                total += 1 + nesting
                stmts(h.body, nesting + 1)
            stmts(s.orelse, nesting)
            stmts(s.finalbody, nesting)
        elif isinstance(s, ast.Match):
            total += 1 + nesting
            expr(s.subject, nesting)
            for c in s.cases:
                if c.guard is not None:
                    expr(c.guard, nesting + 1)
                stmts(c.body, nesting + 1)
        elif isinstance(s, (ast.With, ast.AsyncWith)):
            for it in s.items:
                expr(it.context_expr, nesting)
            stmts(s.body, nesting)
        elif isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
            stmts(s.body, nesting + 1)  # funcao interna: soma na externa, aninhada
        elif isinstance(s, ast.ClassDef):
            stmts(s.body, nesting + 1)
        else:
            for child in ast.iter_child_nodes(s):
                if isinstance(child, ast.expr):
                    expr(child, nesting)

    stmts(func.body, 0)
    return total


# ---------------------------------------------------------------- Halstead/MI
def halstead_volume(tree: ast.AST) -> float:
    """Halstead como o radon: operadores = operadores binarios, unarios,
    logicos, de comparacao e atribuicao aumentada; operandos = os nos sobre
    os quais eles atuam (comparados pela forma textual)."""
    ops, operands = [], []

    def opnd(n):
        operands.append(ast.dump(n, annotate_fields=False)[:200])

    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp):
            ops.append(type(node.op).__name__); opnd(node.left); opnd(node.right)
        elif isinstance(node, ast.UnaryOp):
            ops.append(type(node.op).__name__); opnd(node.operand)
        elif isinstance(node, ast.BoolOp):
            ops.append(type(node.op).__name__)
            for v in node.values:
                opnd(v)
        elif isinstance(node, ast.Compare):
            for o in node.ops:
                ops.append(type(o).__name__)
            opnd(node.left)
            for c in node.comparators:
                opnd(c)
        elif isinstance(node, ast.AugAssign):
            ops.append(type(node.op).__name__); opnd(node.target); opnd(node.value)
    n1, n2 = len(set(ops)), len(set(operands))
    N = len(ops) + len(operands)
    voc = n1 + n2
    return N * math.log2(voc) if voc > 1 else 0.0


def raw_counts(text: str):
    """LOC, SLOC (linhas com codigo), linhas de comentario, linhas de
    docstring/string multilinha usada como comentario e linhas em branco."""
    lines = text.splitlines()
    loc = len(lines)
    blank = sum(1 for l in lines if not l.strip())
    comment_lines = set()
    code_lines = set()
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, IndentationError):
        toks = []
    for t in toks:
        if t.type == tokenize.COMMENT:
            comment_lines.add(t.start[0])
        elif t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                            tokenize.ENDMARKER, tokenize.ENCODING):
            for ln in range(t.start[0], t.end[0] + 1):
                code_lines.add(ln)
    multi = 0
    try:
        tree = ast.parse(text)
        for node in ast.walk(tree):
            body = getattr(node, "body", None)
            if isinstance(body, list):
                for s in body:
                    if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str):
                        multi += (s.end_lineno - s.lineno + 1)
                        for ln in range(s.lineno, s.end_lineno + 1):
                            code_lines.discard(ln)
    except SyntaxError:
        pass
    only_comment = len(comment_lines - code_lines)
    sloc = len(code_lines)
    return dict(loc=loc, sloc=sloc, comments=only_comment, multi=multi, blank=blank)


def mi_value(volume: float, cc_total: int, sloc: int, comment_pct: float) -> float:
    """Formula do radon (mi_compute): 171 - 5,2 ln V - 0,23 G - 16,2 ln SLOC
    + 50 sen(raiz(2,46 x radianos(%comentarios))), normalizada para 0-100."""
    if sloc <= 0:
        return 100.0
    v = math.log(volume) if volume > 0 else 0
    s = math.log(sloc)
    c = math.sin(math.sqrt(2.46 * math.radians(comment_pct)))
    mi = (171 - 5.2 * v - 0.23 * cc_total - 16.2 * s + 50 * c) * 100 / 171
    return max(0.0, min(100.0, mi))


# ---------------------------------------------------------------- helpers
def module_name(path: Path, src_root: Path) -> str:
    rel = path.relative_to(src_root.parent).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def layer_of(mod: str) -> str | None:
    parts = mod.split(".")
    if len(parts) >= 2 and parts[0] == "src" and parts[1] in LAYERS:
        return parts[1]
    return None


def package_of(mod: str, depth: int) -> str:
    parts = mod.split(".")
    return ".".join(parts[: 1 + depth])


def resolve_import(node, current_mod: str, is_pkg: bool):
    out = []
    if isinstance(node, ast.Import):
        for a in node.names:
            out.append(a.name)
    elif isinstance(node, ast.ImportFrom):
        base = node.module or ""
        if node.level:
            pkg = current_mod.split(".") if is_pkg else current_mod.split(".")[:-1]
            pkg = pkg[: len(pkg) - (node.level - 1)]
            base = ".".join(pkg + ([base] if base else []))
        for a in node.names:
            out.append(base + "." + a.name if a.name != "*" else base)
            out.append(base)
    return out


def percentile(values, p):
    if not values:
        return 0
    v = sorted(values)
    k = (len(v) - 1) * p
    f, c = math.floor(k), math.ceil(k)
    return v[f] if f == c else v[f] + (v[c] - v[f]) * (k - f)


def summarize(vals):
    return dict(n=len(vals), media=round(sum(vals) / len(vals), 2) if vals else 0,
                mediana=percentile(vals, .5), p90=round(percentile(vals, .9), 2),
                max=max(vals) if vals else 0)


# ---------------------------------------------------------------- main
def main(backend: Path, out: Path):
    src = backend / "src"
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in src.rglob("*.py") if "__pycache__" not in p.parts)
    modules = {}
    functions = []
    classes = {}
    imports = defaultdict(set)      # modulo -> modulos internos importados
    ext_imports = defaultdict(set)  # modulo -> pacotes externos
    violations = []
    reexports = defaultdict(dict)  # pacote -> nome -> alvo

    for p in files:
        text = p.read_text(encoding="utf-8")
        tree = ast.parse(text)
        mod = module_name(p, src)
        is_pkg = p.name == "__init__.py"
        layer = layer_of(mod)
        raw = raw_counts(text)
        cc_total = 0
        # funcoes
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                cc = cyclomatic(node)
                cog = cognitive(node)
                cc_total += cc
                functions.append(dict(modulo=mod, camada=layer, funcao=node.name, linha=node.lineno,
                                      linhas=node.end_lineno - node.lineno + 1, cc=cc, cognitiva=cog))
        vol = halstead_volume(tree)
        cpct = 100.0 * (raw["comments"] + raw["multi"]) / raw["sloc"] if raw["sloc"] else 0
        mi = mi_value(vol, cc_total, raw["sloc"], cpct)
        modules[mod] = dict(arquivo=str(p.relative_to(backend)), camada=layer, mi=round(mi, 2),
                            halstead_volume=round(vol, 1), cc_total=cc_total, **raw)
        if is_pkg:
            for node in tree.body:
                if isinstance(node, ast.ImportFrom):
                    for a in node.names:
                        src_mod = (node.module or "")
                        if node.level:
                            pkgp = mod.split(".")[: len(mod.split(".")) - (node.level - 1)]
                            src_mod = ".".join(pkgp + ([node.module] if node.module else []))
                        reexports[mod][a.asname or a.name] = src_mod + "." + a.name
        # imports
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for target in resolve_import(node, mod, is_pkg):
                    if target.startswith("src."):
                        imports[mod].add(target)
                    elif target and not (isinstance(node, ast.ImportFrom) and node.level):
                        ext_imports[mod].add(target.split(".")[0])
        # classes
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes[f"{mod}.{node.name}"] = dict(node=node, modulo=mod, camada=layer)

    # resolve imports para modulos existentes (from x import Nome -> modulo x).
    # Pacotes que reexportam nomes no __init__ sao seguidos ate o modulo que
    # define o nome, para o grafo apontar o modulo real e nao o pacote.
    known = set(modules)

    def nearest(t):
        while t and t not in known:
            t = t.rpartition(".")[0]
        return t

    def follow(t, depth=0):
        if t in known or depth > 5:
            return nearest(t)
        base, _, name = t.rpartition(".")
        if base in reexports and name in reexports[base]:
            return follow(reexports[base][name], depth + 1)
        return nearest(t)

    graph = defaultdict(set)
    for mod, targets in imports.items():
        for t in targets:
            cand = follow(t)
            if cand and cand != mod:
                graph[mod].add(cand)

    # violacoes de camadas
    for mod, deps in graph.items():
        lay = layer_of(mod)
        if not lay:
            continue
        for d in sorted(deps):
            dl = layer_of(d)
            if dl and dl not in ALLOWED[lay]:
                violations.append(dict(tipo="camada", origem=mod, destino=d, regra=f"{lay} -> {dl}"))
        for e in sorted(ext_imports.get(mod, ())):
            if e in FORBIDDEN_EXT.get(lay, set()):
                violations.append(dict(tipo="biblioteca", origem=mod, destino=e, regra=f"{lay} -> {e}"))

    # ---------- CK
    name_to_fq = defaultdict(set)
    for fq in classes:
        name_to_fq[fq.rsplit(".", 1)[1]].add(fq)

    def resolve_class(name, mod):
        cands = name_to_fq.get(name, set())
        if not cands:
            return None
        same = [c for c in cands if c.startswith(mod + ".")]
        if same:
            return same[0]
        # importado pelo modulo?
        for c in cands:
            if c.rsplit(".", 1)[0] in graph.get(mod, ()):
                return c
        return sorted(cands)[0] if len(cands) == 1 else None

    parents = {}
    abstract = {}
    for fq, info in classes.items():
        node = info["node"]
        bases = []
        is_abs = False
        for b in node.bases:
            bname = b.attr if isinstance(b, ast.Attribute) else getattr(b, "id", None)
            if isinstance(b, ast.Subscript):
                inner = b.value
                bname = inner.attr if isinstance(inner, ast.Attribute) else getattr(inner, "id", None)
            if bname in ("ABC", "Protocol", "ABCMeta"):
                is_abs = True
            r = resolve_class(bname, info["modulo"]) if bname else None
            bases.append(r if r else ("<externa>" if bname not in (None, "object") else None))
        for kw in node.keywords:
            if kw.arg == "metaclass":
                is_abs = True
        for s in node.body:
            if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for d in s.decorator_list:
                    dn = d.attr if isinstance(d, ast.Attribute) else getattr(d, "id", "")
                    if dn == "abstractmethod":
                        is_abs = True
        parents[fq] = [b for b in bases if b]
        abstract[fq] = is_abs

    def dit(fq, seen=()):
        ps = parents.get(fq, [])
        if not ps:
            return 0
        best = 0
        for p in ps:
            if p == "<externa>":
                best = max(best, 1)
            elif p not in seen:
                best = max(best, 1 + dit(p, seen + (fq,)))
        return best

    for p_list in parents.values():
        pass
    noc = defaultdict(int)
    for fq, ps in parents.items():
        for p in ps:
            if p != "<externa>":
                noc[p] += 1

    eff = defaultdict(set)
    for fq, info in classes.items():
        node, mod = info["node"], info["modulo"]
        for n in ast.walk(node):
            nm = n.id if isinstance(n, ast.Name) else (n.attr if isinstance(n, ast.Attribute) else None)
            if nm and nm in name_to_fq:
                r = resolve_class(nm, mod)
                if r and r != fq:
                    eff[fq].add(r)
    aff = defaultdict(set)
    for a, bs in eff.items():
        for b in bs:
            aff[b].add(a)

    ck_rows = []
    for fq, info in classes.items():
        node = info["node"]
        methods = [s for s in node.body if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))]
        wmc = sum(cyclomatic(m) for m in methods)
        inst = [m for m in methods if not any(
            getattr(d, "id", None) in ("staticmethod", "classmethod") for d in m.decorator_list)]
        # LCOM4: componentes conexos entre metodos ligados por atributo de self
        # compartilhado ou chamada self.metodo(). Metodos sem acesso a self
        # contam como componentes isolados, como no LCOM4 original; metodos
        # estaticos e de classe ficam fora (nao sao metodos de instancia).
        names = [m.name for m in inst]
        attrs = {}
        calls = {}
        for m in inst:
            a, c = set(), set()
            for n in ast.walk(m):
                if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self":
                    (c if n.attr in names else a).add(n.attr)
            attrs[m.name], calls[m.name] = a, c
        parent = {n: n for n in names}
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        def union(x, y):
            parent[find(x)] = find(y)
        for i, x in enumerate(names):
            for y in names[i + 1:]:
                if attrs[x] & attrs[y]:
                    union(x, y)
            for y in calls[x]:
                if y in parent:
                    union(x, y)
        lcom = len({find(n) for n in names}) if names else 0
        is_data = not methods or all(m.name.startswith("__") and m.name != "__call__" for m in methods)
        ck_rows.append(dict(classe=fq, camada=info["camada"], metodos=len(methods), wmc=wmc,
                            dit=dit(fq), noc=noc.get(fq, 0), cbo=len(eff[fq] | aff[fq]),
                            lcom4=lcom, abstrata=abstract[fq], so_dados=is_data))

    # ---------- Martin (por camada e por subpacote)
    def martin(depth):
        pkgs = defaultdict(set)
        for mod in modules:
            if layer_of(mod):
                pkgs[package_of(mod, depth)].add(mod)
        rows = []
        for pkg, mods in sorted(pkgs.items()):
            ce = {d for m in mods for d in graph.get(m, ()) if d not in mods}
            ca = {m for m, ds in graph.items() if m not in mods and ds & mods}
            cls = [c for c in classes if classes[c]["modulo"] in mods]
            na = sum(1 for c in cls if abstract[c])
            I = len(ce) / (len(ca) + len(ce)) if (ca or ce) else 0
            A = na / len(cls) if cls else 0
            rows.append(dict(pacote=pkg, modulos=len(mods), classes=len(cls), abstratas=na,
                             ca=len(ca), ce=len(ce), I=round(I, 3), A=round(A, 3),
                             D=round(abs(A + I - 1), 3)))
        return rows

    # ---------- agregados por camada
    by_layer = {}
    for lay in LAYERS:
        fs = [f for f in functions if f["camada"] == lay]
        ms = [m for m in modules.values() if m["camada"] == lay]
        cs = [c for c in ck_rows if c["camada"] == lay and not c["so_dados"]]
        sloc = sum(m["sloc"] for m in ms)
        by_layer[lay] = dict(
            modulos=len(ms), funcoes=len(fs), sloc=sloc, loc=sum(m["loc"] for m in ms),
            cc=summarize([f["cc"] for f in fs]),
            cc_acima_10=sum(1 for f in fs if f["cc"] > 10),
            cc_acima_20=sum(1 for f in fs if f["cc"] > 20),
            cognitiva=summarize([f["cognitiva"] for f in fs]),
            cognitiva_acima_15=sum(1 for f in fs if f["cognitiva"] > 15),
            cognitiva_acima_25=sum(1 for f in fs if f["cognitiva"] > 25),
            mi_media_ponderada=round(sum(m["mi"] * m["sloc"] for m in ms) / sloc, 2) if sloc else 0,
            mi_min=min((m["mi"] for m in ms), default=0),
            mi_faixa={"A(>=20)": sum(1 for m in ms if m["mi"] >= 20),
                      "B(10-19)": sum(1 for m in ms if 10 <= m["mi"] < 20),
                      "C(<10)": sum(1 for m in ms if m["mi"] < 10)},
            ck_classes=len(cs),
            wmc=summarize([c["wmc"] for c in cs]), cbo=summarize([c["cbo"] for c in cs]),
            lcom4=summarize([c["lcom4"] for c in cs]), dit=summarize([c["dit"] for c in cs]),
            lcom4_acima_1=sum(1 for c in cs if c["lcom4"] > 1),
        )
    allf = functions
    total_sloc = sum(m["sloc"] for m in modules.values() if m["camada"])
    result = dict(
        total=dict(modulos=len(modules), funcoes=len(allf), sloc=total_sloc,
                   cc=summarize([f["cc"] for f in allf]),
                   cc_acima_10=sum(1 for f in allf if f["cc"] > 10),
                   cc_acima_20=sum(1 for f in allf if f["cc"] > 20),
                   cognitiva_acima_15=sum(1 for f in allf if f["cognitiva"] > 15),
                   mi_media_ponderada=round(sum(m["mi"] * m["sloc"] for m in modules.values() if m["camada"]) / total_sloc, 2) if total_sloc else 0,
                   violacoes=len(violations)),
        por_camada=by_layer,
        martin_camadas=martin(1),
        martin_subpacotes=martin(2),
        violacoes=violations,
        top_cc=sorted(allf, key=lambda f: -f["cc"])[:15],
        top_cognitiva=sorted(allf, key=lambda f: -f["cognitiva"])[:15],
        piores_mi=sorted(({"modulo": k, **v} for k, v in modules.items() if v["camada"]), key=lambda m: m["mi"])[:10],
        top_cbo=sorted(ck_rows, key=lambda c: -c["cbo"])[:10],
        top_wmc=sorted(ck_rows, key=lambda c: -c["wmc"])[:10],
    )
    (out / "backend-estatico.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    with (out / "backend-funcoes.csv").open("w", encoding="utf-8") as fh:
        fh.write("modulo;camada;funcao;linha;linhas;cc;cognitiva\n")
        for f in functions:
            fh.write(f"{f['modulo']};{f['camada']};{f['funcao']};{f['linha']};{f['linhas']};{f['cc']};{f['cognitiva']}\n")
    with (out / "backend-modulos.csv").open("w", encoding="utf-8") as fh:
        fh.write("modulo;arquivo;camada;loc;sloc;comentarios;docstrings;cc_total;halstead_volume;mi\n")
        for k, m in modules.items():
            fh.write(f"{k};{m['arquivo']};{m['camada']};{m['loc']};{m['sloc']};{m['comments']};{m['multi']};{m['cc_total']};{m['halstead_volume']};{m['mi']}\n")
    with (out / "backend-classes-ck.csv").open("w", encoding="utf-8") as fh:
        fh.write("classe;camada;metodos;wmc;dit;noc;cbo;lcom4;abstrata;so_dados\n")
        for c in ck_rows:
            fh.write(";".join(str(c[k]) for k in ["classe", "camada", "metodos", "wmc", "dit", "noc", "cbo", "lcom4", "abstrata", "so_dados"]) + "\n")
    # arquivo -> cc total, para hotspots
    (out / "backend-cc-por-arquivo.json").write_text(json.dumps({m["arquivo"]: [m["cc_total"], m["sloc"]] for m in modules.values()}), encoding="utf-8")
    return result


if __name__ == "__main__":
    r = main(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps(r["total"], ensure_ascii=False))
