"""Duplicacao no backend: blocos de >= 50 tokens e >= 5 linhas repetidos.

Mesmos parametros padrao do jscpd (min-tokens 50, min-lines 5), tokens sem
comentarios nem espacos; conta todas as ocorrencias (criterio do SonarQube).
As migracoes Alembic ficam de fora (SPEC-023, D4): sao historico do esquema e nao
podem ser editadas (ADR 0011).
Uso: python3 py_dup.py <raiz-do-backend> <pasta-de-saida>
"""
import io
import json
import sys
import tokenize
from collections import defaultdict
from pathlib import Path

SKIP = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
        tokenize.ENCODING, tokenize.ENDMARKER}


IGNORED = ("src/infrastructure/database/alembic/versions",)


def tokens(text):
    out = []
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type not in SKIP:
            out.append((t.string, t.start[0]))
    return out


def main(backend, outdir, min_tokens=50, min_lines=5):
    files = sorted(
        p for p in (backend / "src").rglob("*.py")
        if "__pycache__" not in p.parts and not p.relative_to(backend).as_posix().startswith(IGNORED)
    )
    toks = {str(p.relative_to(backend)): tokens(p.read_text(encoding="utf-8")) for p in files}
    windows = defaultdict(list)
    for f, tk in toks.items():
        for i in range(len(tk) - min_tokens + 1):
            windows[hash(tuple(t[0] for t in tk[i:i + min_tokens]))].append((f, i))
    dup = defaultdict(set)
    for occ in windows.values():
        if len(occ) < 2:
            continue
        for f, i in occ:
            a, b = toks[f][i][1], toks[f][i + min_tokens - 1][1]
            if b - a + 1 >= min_lines:
                dup[f].update(range(a, b + 1))
    # SLOC como no py_static: linhas com tokens de codigo
    sloc = {f: len({ln for _, ln in tk}) for f, tk in toks.items()}
    by_layer = defaultdict(lambda: [0, 0])
    for f in toks:
        layer = Path(f).parts[1] if len(Path(f).parts) > 2 else "(raiz)"
        by_layer[layer][0] += len(dup.get(f, ()))
        by_layer[layer][1] += sloc[f]
    total_dup = sum(len(s) for s in dup.values())
    total = sum(sloc.values())
    res = dict(duplicacao_linhas=total_dup, sloc_tokens=total, duplicacao_pct=round(100 * total_dup / total, 2),
               por_camada={k: dict(linhas=v[0], sloc=v[1], pct=round(100 * v[0] / v[1], 2) if v[1] else 0)
                           for k, v in sorted(by_layer.items())},
               ignorados=list(IGNORED),
               por_arquivo=sorted(((f, len(s)) for f, s in dup.items()), key=lambda x: -x[1])[:15])
    (outdir / "backend-duplicacao.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps({k: r[k] for k in ("duplicacao_linhas", "sloc_tokens", "duplicacao_pct")}))
