"""Compara uma medição nova com a linha de base do Nexus, ou mostra a linha de base.

Uso (da raiz do repositório):
  python3 .claude/skills/measuring-nexus-maintainability/scripts/comparar_com_linha_de_base.py
      mostra a linha de base: violações conhecidas, hotspots e funções acima dos limites
  python3 ... --arquivos backend/src/x.py,frontend/src/app/y.ts
      mostra a situação desses arquivos na linha de base (hotspot? funções acima dos limites? MI?)
  python3 ... <pasta-da-medicao-nova>
      compara a pasta gerada por scripts/metrics/collect.sh com a linha de base;
      sai com código 1 se houver regressão (violação nova ou função nova acima dos limites)

Linha de base = a pasta mais recente em docs/qa/relatorios/manutenibilidade/ (nome começa pela data).
"""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

# Limites da skill developing-nexus-code: McCabe recomenda 10 por função;
# 15 é o padrão da regra de complexidade cognitiva do SonarQube; MI < 10 é a
# faixa baixa do radon (escala 0-100).
CC_MAX, COG_MAX, MI_MIN = 10, 15, 10


def root() -> Path:
    here = Path.cwd().resolve()
    for p in (here, *here.parents):
        if (p / "CLAUDE.md").exists() and (p / "scripts" / "metrics").is_dir():
            return p
    sys.exit("Raiz do Nexus não encontrada: rode dentro do repositório.")


def baseline_dir(r: Path) -> Path:
    base = r / "docs" / "qa" / "relatorios" / "manutenibilidade"
    dirs = sorted(d for d in base.glob("*") if d.is_dir() and (d / "backend-estatico.json").exists()) if base.is_dir() else []
    if not dirs:
        sys.exit(f"Nenhuma linha de base em {base}. Gere uma com scripts/metrics/collect.sh e versione o relatório.")
    return dirs[-1]


def load(d: Path):
    def rows(name):
        p = d / name
        return list(csv.DictReader(p.open(encoding="utf-8"), delimiter=";")) if p.exists() else []
    js = lambda n: json.loads((d / n).read_text(encoding="utf-8")) if (d / n).exists() else {}
    be, fe = js("backend-estatico.json"), js("frontend-estatico.json")
    funcs = {}
    for f in rows("backend-funcoes.csv"):
        funcs[("backend/" + f["modulo"].replace(".", "/") + ".py", f["funcao"])] = (int(f["cc"]), int(f["cognitiva"]))
    for f in rows("frontend-funcoes.csv"):
        key = ("frontend/" + f["arquivo"], f["funcao"])
        cc, cog = int(f["cc"]), int(f["cognitiva"])
        old = funcs.get(key, (0, 0))
        funcs[key] = (max(cc, old[0]), max(cog, old[1]))
    mods = {m["arquivo"] if m["arquivo"].startswith("backend/") else "backend/" + m["arquivo"]: float(m["mi"])
            for m in rows("backend-modulos.csv")}
    viol = {(v["origem"], v["destino"]) for v in be.get("violacoes", [])}
    viol |= {(v["origem"], v["destino"]) for v in fe.get("violacoes", []) if not v.get("informativa")}
    proc = js("processo.json")
    return dict(funcs=funcs, mods=mods, viol=viol, hot=proc.get("hotspots", []), be=be, fe=fe,
                dup=js("backend-duplicacao.json"))


def above(v):
    return v[0] > CC_MAX or v[1] > COG_MAX


def show_baseline(d: Path, b, arquivos):
    print(f"Linha de base: {d.name}")
    if arquivos:
        rank = {h["arquivo"]: i + 1 for i, h in enumerate(b["hot"])}
        for a in arquivos:
            print(f"\n{a}")
            print(f"  hotspot: {'sim, posição ' + str(rank[a]) if a in rank else 'não (fora do top 20)'}")
            if a in b["mods"]:
                print(f"  MI: {b['mods'][a]}")
            fs = [(k[1], v) for k, v in b["funcs"].items() if k[0] == a and above(v)]
            for name, (cc, cog) in fs:
                print(f"  acima do limite: {name} (ciclomática {cc}, cognitiva {cog}) — não deixe crescer")
            if not fs:
                print("  nenhuma função acima dos limites")
        return 0
    print("\nViolações conhecidas (exceções registradas):")
    for o, dst in sorted(b["viol"]):
        print(f"  {o} -> {dst}")
    print("\nHotspots (churn × complexidade), os 10 primeiros:")
    for h in b["hot"][:10]:
        print(f"  {h['arquivo']} ({h['commits']} commits, CC total {h['cc_total']})")
    n = sum(1 for v in b["funcs"].values() if above(v))
    print(f"\nFunções acima dos limites (ciclomática > {CC_MAX} ou cognitiva > {COG_MAX}): {n}")
    return 0


def compare(d: Path, new_dir: Path, r: Path) -> int:
    """Compara pela implementação única do CI (scripts/metrics/compare.py), no modo
    estrito da definição de pronto: função nova ou alterada acima de 10 (ciclomática)
    ou 15 (cognitiva) também conta como regressão."""
    if not (new_dir / "backend-estatico.json").exists():
        sys.exit(f"{new_dir} não tem backend-estatico.json. Gere com: scripts/metrics/collect.sh {new_dir}")
    spec = importlib.util.spec_from_file_location("metrics_compare", r / "scripts" / "metrics" / "compare.py")
    cmp = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = cmp
    spec.loader.exec_module(cmp)
    res = cmp.compare(d, new_dir, strict=True)
    if not (new_dir / "processo.json").exists():
        res.warnings.append("processo e hotspots não foram medidos (processo.json ausente)")
    if res.coverage is None:
        res.warnings = [w for w in res.warnings if "cobertura" not in w]  # cobertura é passo à parte (seção 3)
    print(f"Linha de base: {d.name}  |  medição nova: {new_dir}")
    for w in res.warnings:
        print(f"AVISO: {w}")
    for c in res.comments:
        print(f"COMENTÁRIO: {c}")
    for b in res.blocking:
        print(f"REGRESSÃO: {b}")
    if res.blocked:
        print(f"{len(res.blocking)} regressão(ões). Extraia funções ou mova a dependência para trás de uma porta, meça de novo e repita.")
        return 1
    print("Sem regressão em relação à linha de base.")
    return 0


def main() -> int:
    r = root()
    d = baseline_dir(r)
    b = load(d)
    args = sys.argv[1:]
    if "--arquivos" in args:
        return show_baseline(d, b, args[args.index("--arquivos") + 1].split(","))
    if args:
        return compare(d, Path(args[0]), r)
    return show_baseline(d, b, [])


if __name__ == "__main__":
    sys.exit(main())
