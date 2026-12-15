"""Mostra os próximos números livres de SPEC, RF, RNF, RN, CT e ADR do Nexus.

Uso (de qualquer pasta do repositório): python3 .claude/skills/conducting-nexus-specs/scripts/proximos_ids.py

Varre docs/especificacao (inclusive SPECs em rascunho) e docs/arquitetura/adrs,
porque os requisitos novos nascem dentro das próprias SPECs.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def repo_root() -> Path:
    here = Path.cwd().resolve()
    for p in (here, *here.parents):
        if (p / "CLAUDE.md").exists() and (p / "docs" / "especificacao").is_dir():
            return p
    sys.exit("Raiz do Nexus não encontrada: rode dentro do repositório (pasta com CLAUDE.md e docs/especificacao).")


def main() -> None:
    root = repo_root()
    texts = [p.read_text(encoding="utf-8", errors="replace") for p in (root / "docs" / "especificacao").rglob("*.md")]
    allt = "\n".join(texts)
    out = {}
    for kind in ("RF", "RNF", "RN", "CT"):
        nums = [int(n) for n in re.findall(rf"\b{kind}-(\d+)\b", allt)]
        out[kind] = max(nums, default=0) + 1
    specs = [int(m.group(1)) for p in (root / "docs" / "especificacao" / "specs").glob("SPEC-*.md")
             if (m := re.match(r"SPEC-(\d+)-", p.name))]
    out["SPEC"] = max(specs, default=0) + 1
    adrs = [int(m.group(1)) for p in (root / "docs" / "arquitetura" / "adrs").glob("*.md")
            if (m := re.match(r"(\d{4})-", p.name))]
    out["ADR"] = max(adrs, default=0) + 1
    print(f"SPEC-{out['SPEC']:03d}  RF-{out['RF']}  RNF-{out['RNF']}  RN-{out['RN']}  CT-{out['CT']}  ADR {out['ADR']:04d}")
    print("Reserve só os números que a SPEC vai usar e cite a faixa no índice (docs/especificacao/specs/README.md).")


if __name__ == "__main__":
    main()
