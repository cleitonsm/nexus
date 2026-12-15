"""Confere as skills do Nexus contra as regras de Agent Skills e o espelho do Cursor.

Uso (da raiz do repositório): python3 scripts/validation/check_skills.py

Regras (guia de boas práticas de Agent Skills da Anthropic):
- name: até 64 caracteres, só minúsculas, números e hífens, sem "anthropic" nem
  "claude", igual ao nome da pasta;
- description: não vazia, até 1024 caracteres, sem tags XML;
- corpo do SKILL.md com menos de 500 linhas;
- links relativos do SKILL.md apontam para arquivos que existem;
- .cursor/skills é cópia exata de .claude/skills (a cópia ficou defasada uma vez).
Sai com código 1 e lista cada problema; 0 quando está tudo certo.
"""
from __future__ import annotations

import filecmp
import re
import sys
from pathlib import Path

MAX_NAME, MAX_DESC, MAX_LINES = 64, 1024, 500


def frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip().strip('"')
    return out


def check_skill(d: Path, errors: list[str]) -> None:
    md = d / "SKILL.md"
    if not md.exists():
        errors.append(f"{d}: falta SKILL.md")
        return
    text = md.read_text(encoding="utf-8")
    fm = frontmatter(text)
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not re.fullmatch(r"[a-z0-9-]{1,%d}" % MAX_NAME, name):
        errors.append(f"{md}: name '{name}' fora do padrão (minúsculas, números e hífens, até {MAX_NAME})")
    if "anthropic" in name or "claude" in name:
        errors.append(f"{md}: name não pode conter 'anthropic' nem 'claude'")
    if name != d.name:
        errors.append(f"{md}: name '{name}' diferente da pasta '{d.name}'")
    if not desc or len(desc) > MAX_DESC:
        errors.append(f"{md}: description vazia ou com mais de {MAX_DESC} caracteres ({len(desc)})")
    if re.search(r"<[a-zA-Z/][^>]*>", desc):
        errors.append(f"{md}: description com tag XML")
    body = text.split("\n---\n", 1)[-1]
    if len(body.splitlines()) >= MAX_LINES:
        errors.append(f"{md}: corpo com {len(body.splitlines())} linhas (limite {MAX_LINES}); mova detalhes para reference/")
    for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", text):
        if link.startswith(("http://", "https://")):
            continue
        if not (d / link).resolve().exists():
            errors.append(f"{md}: link quebrado para {link}")


def main() -> int:
    root = Path.cwd()
    src, mirror = root / ".claude" / "skills", root / ".cursor" / "skills"
    if not src.is_dir():
        print("Rode da raiz do repositório (pasta com .claude/skills).")
        return 2
    errors: list[str] = []
    skills = sorted(p for p in src.iterdir() if p.is_dir())
    for d in skills:
        check_skill(d, errors)
    cmp = filecmp.dircmp(src, mirror, ignore=["__pycache__"]) if mirror.is_dir() else None

    def walk(c, rel=""):
        for f in c.left_only:
            errors.append(f".cursor/skills/{rel}{f} ausente (copie de .claude/skills)")
        for f in c.right_only:
            errors.append(f".cursor/skills/{rel}{f} não existe em .claude/skills (remova)")
        for f in c.diff_files:
            errors.append(f".cursor/skills/{rel}{f} diferente de .claude/skills/{rel}{f}")
        for sub, sc in c.subdirs.items():
            walk(sc, f"{rel}{sub}/")
    if cmp is None:
        errors.append(".cursor/skills não existe: copie .claude/skills para lá")
    else:
        walk(cmp)
    for e in errors:
        print(f"ERRO: {e}")
    if errors:
        print("Corrija em .claude/skills e espelhe com: rm -rf .cursor/skills && cp -r .claude/skills .cursor/skills")
        return 1
    print(f"OK: {len(skills)} skills válidas e espelho do Cursor idêntico.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
