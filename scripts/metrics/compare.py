"""Compara uma medição de manutenibilidade com a linha de base (SPEC-020).

Uso: python3 scripts/metrics/compare.py <pasta-linha-de-base> <pasta-nova> [--markdown arquivo]
       [--rotulo-base "texto"] [--estrito]

As pastas são as que scripts/metrics/collect.sh grava; a cobertura vem de
`cobertura.json` (covmap.py --resumo). Regras da D1 da SPEC-020:
- bloqueia: violação de camada que não está na linha de base, cobertura de
  domínio + aplicação abaixo de 80% (RNF-30) e função nova ou alterada com
  complexidade ciclomática acima de 20;
- só comenta: função nova ou alterada acima de 10 (ciclomática) ou 15
  (cognitiva), módulo que entra na faixa baixa de MI e duplicação que sobe.
Com --estrito (uso local, definição de pronto), o que seria comentário em função
também bloqueia. Sai com 1 quando há bloqueio; 0 caso contrário.
"""
from __future__ import annotations

import csv
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

# McCabe recomenda 10 por função; 15 é o padrão da regra de complexidade cognitiva
# do SonarQube. 20 é o teto da faixa de atenção do plano: acima dele o PR para.
CC_COMMENT, COG_COMMENT, CC_BLOCK = 10, 15, 20
COVERAGE_MIN = 80.0  # RNF-30: domínio + aplicação
COVERAGE_DROP_COMMENT = 1.0  # queda em pontos percentuais que vale comentar
MI_LOW = 10.0  # faixa baixa do radon (escala 0-100)
DUP_RISE_COMMENT = 0.5
MUTATION_DROP_COMMENT = 2.0  # pontos; queda maior entre releases vira comentário
RELEASE_MUTATION = {"src/domain/": "mutacao-dominio.json", "src/application/": "mutacao-aplicacao.json"}  # pontos percentuais de duplicação a mais que vale comentar
# Metas de mutação da SPEC-024 / skill developing-nexus-code; no CI só informam (D3).
MUTATION_GOAL = {"src/domain/": 85.0, "src/application/": 80.0}
MARKER = "<!-- nexus-maintainability -->"


@dataclass
class Result:
    blocking: list[str] = field(default_factory=list)
    comments: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    known: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    mutation: list[str] = field(default_factory=list)
    coverage: float | None = None

    @property
    def blocked(self) -> bool:
        return bool(self.blocking)


def _rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter=";"))


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def load(folder: Path) -> dict:
    """Lê uma pasta de medição. Funções por (arquivo, nome); violações por (origem, destino)."""
    folder = Path(folder)
    funcs: dict[tuple[str, str], tuple[int, int]] = {}
    for f in _rows(folder / "backend-funcoes.csv"):
        key = ("backend/" + f["modulo"].replace(".", "/") + ".py", f["funcao"])
        funcs[key] = _worst(funcs.get(key), (int(f["cc"]), int(f["cognitiva"])))
    for f in _rows(folder / "frontend-funcoes.csv"):
        key = ("frontend/" + f["arquivo"], f["funcao"])
        funcs[key] = _worst(funcs.get(key), (int(f["cc"]), int(f["cognitiva"])))
    be, fe = _json(folder / "backend-estatico.json"), _json(folder / "frontend-estatico.json")
    viol = {(v["origem"], v["destino"]) for v in be.get("violacoes", [])}
    viol |= {(v["origem"], v["destino"]) for v in fe.get("violacoes", []) if not v.get("informativa")}
    mods = {}
    for m in _rows(folder / "backend-modulos.csv"):
        arq = m["arquivo"] if m["arquivo"].startswith("backend/") else "backend/" + m["arquivo"]
        mods[arq] = float(m["mi"])
    cov = _json(folder / "cobertura.json").get("dominio_mais_aplicacao_pct")
    return dict(funcs=funcs, viol=viol, mods=mods, coverage=cov,
                dup=_json(folder / "backend-duplicacao.json").get("duplicacao_pct"),
                parts={"backend": (folder / "backend-estatico.json").exists(),
                       "frontend": (folder / "frontend-estatico.json").exists(),
                       "processo": (folder / "processo.json").exists()})


def _worst(old, new):
    # Nomes repetidos no mesmo arquivo (callbacks anônimos, métodos homônimos): vale o pior.
    return new if old is None else (max(old[0], new[0]), max(old[1], new[1]))


def compare(base_dir: Path, new_dir: Path, *, strict: bool = False) -> Result:
    b, n = load(base_dir), load(new_dir)
    r = Result(coverage=n["coverage"])
    for part, what in (("backend", "backend"), ("frontend", "frontend"), ("processo", "processo (churn e hotspots)")):
        if not n["parts"][part]:
            r.warnings.append(f"{what} não foi medido nesta execução: a comparação dessa parte não vale")
    for o, d in sorted(n["viol"] - b["viol"]):
        r.blocking.append(f"violação de camada nova: `{o}` → `{d}`")
    for o, d in sorted(n["viol"] & b["viol"]):
        r.known.append(f"`{o}` → `{d}`")
    for o, d in sorted(b["viol"] - n["viol"]):
        r.improvements.append(f"violação removida: `{o}` → `{d}`")

    if n["coverage"] is None:
        r.warnings.append("cobertura de domínio + aplicação não foi medida (cobertura.json ausente)")
    else:
        if n["coverage"] < COVERAGE_MIN:
            r.blocking.append(f"cobertura de domínio + aplicação {n['coverage']:.1f}% (mínimo {COVERAGE_MIN:.0f}%, RNF-30)")
        if b["coverage"] is not None and b["coverage"] - n["coverage"] >= COVERAGE_DROP_COMMENT:
            r.comments.append(f"cobertura caiu de {b['coverage']:.1f}% para {n['coverage']:.1f}%")

    for key, (cc, cog) in sorted(n["funcs"].items()):
        old = b["funcs"].get(key)
        if old == (cc, cog):
            continue  # inalterada: não volta ao comentário
        label = f"`{key[0]}::{key[1]}` (ciclomática {cc}, cognitiva {cog}" + (f"; antes {old[0]}/{old[1]})" if old else "; nova)")
        if cc > CC_BLOCK:
            r.blocking.append(f"função acima de {CC_BLOCK}: {label}")
        elif cc > CC_COMMENT or cog > COG_COMMENT:
            (r.blocking if strict else r.comments).append(f"função acima dos limites: {label}")
        elif old and (old[0] > CC_COMMENT or old[1] > COG_COMMENT):
            r.improvements.append(f"função voltou aos limites: `{key[0]}::{key[1]}`")

    for arq, mi in sorted(n["mods"].items()):
        if mi < MI_LOW and b["mods"].get(arq, 100.0) >= MI_LOW:
            r.comments.append(f"módulo entrou na faixa baixa de MI: `{arq}` ({mi:.1f})")
    for arq, info in sorted(_json(Path(new_dir) / "mutacao.json").get("por_arquivo", {}).items()):
        goal = next((g for prefix, g in MUTATION_GOAL.items() if arq.startswith(prefix)), None)
        score = info.get("score")
        r.mutation.append(f"`{arq}`: {score}% de {info.get('mutantes', '?')} mutantes"
                          + (f" (meta {goal:.0f}%)" if goal else ""))
        if goal is not None and score is not None and score < goal:
            r.comments.append(f"mutação abaixo da meta: `{arq}` {score}% (meta {goal:.0f}%); "
                              "veja os sobreviventes no artefato `mutacao.json`")
    # Release: um arquivo por camada (skill measuring-nexus-maintainability, seção 4).
    for prefix, nome in RELEASE_MUTATION.items():
        score = _json(Path(new_dir) / nome).get("score")
        if score is None:
            continue
        goal = MUTATION_GOAL[prefix]
        before = _json(Path(base_dir) / nome).get("score")
        r.mutation.append(f"`{prefix}`: {score}% (antes {before}%; meta {goal:.0f}%)" if before is not None
                          else f"`{prefix}`: {score}% (meta {goal:.0f}%; sem medição anterior)")
        if score < goal:
            r.comments.append(f"mutação abaixo da meta: `{prefix}` {score}% (meta {goal:.0f}%); "
                              f"sobreviventes em `{nome}`")
        if before is not None and before - score > MUTATION_DROP_COMMENT:
            r.comments.append(f"mutação caiu: `{prefix}` de {before}% para {score}%")
    if b["dup"] is not None and n["dup"] is not None and n["dup"] - b["dup"] > DUP_RISE_COMMENT:
        r.comments.append(f"duplicação do backend subiu de {b['dup']}% para {n['dup']}%")
    return r


def markdown(r: Result, base_name: str) -> str:
    status = "❌ bloqueado" if r.blocked else ("⚠️ sem bloqueio, com comentários" if r.comments else "✅ sem regressão")
    out = [MARKER, "## Manutenibilidade (SPEC-020)", "",
           f"**Resultado**: {status}. Linha de base: `{base_name}`.", ""]
    if r.coverage is not None:
        out += [f"Cobertura de domínio + aplicação: **{r.coverage:.1f}%** (mínimo {COVERAGE_MIN:.0f}%).", ""]
    for title, items in (("Bloqueia o merge", r.blocking), ("Comentários", r.comments),
                         ("Avisos", r.warnings), ("Mutação", r.mutation),
                         ("Melhoras", r.improvements),
                         ("Exceções conhecidas (presentes na linha de base)", r.known)):
        if items:
            out += [f"### {title}", ""] + [f"- {i}" for i in items] + [""]
    out.append("Regras: bloqueia violação nova, cobertura < 80% e função > 20 de ciclomática; "
               "comenta função > 10 (ciclomática) ou > 15 (cognitiva). Como corrigir: skill `measuring-nexus-maintainability`.")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    strict = "--estrito" in args
    md_path, label = None, None
    if "--markdown" in args:
        i = args.index("--markdown")
        md_path = Path(args[i + 1])
        del args[i:i + 2]
    if "--rotulo-base" in args:  # origem real da linha de base (run da main ou relatório)
        i = args.index("--rotulo-base")
        label = args[i + 1]
        del args[i:i + 2]
    args = [a for a in args if a != "--estrito"]
    if len(args) != 2:
        print(__doc__)
        return 2
    base, new = Path(args[0]), Path(args[1])
    for folder in (base, new):
        if not (folder / "backend-estatico.json").exists():
            print(f"{folder} não é uma pasta de medição (falta backend-estatico.json). Gere com scripts/metrics/collect.sh.")
            return 2
    r = compare(base, new, strict=strict)
    text = markdown(r, label or base.name)
    if md_path:
        md_path.write_text(text, encoding="utf-8")
    print(text)
    return 1 if r.blocked else 0


if __name__ == "__main__":
    sys.exit(main())
