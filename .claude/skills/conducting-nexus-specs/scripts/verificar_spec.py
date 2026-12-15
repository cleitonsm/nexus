"""Confere se uma SPEC do Nexus está pronta para a fase em que vai entrar.

Uso: python3 .claude/skills/conducting-nexus-specs/scripts/verificar_spec.py <arquivo da SPEC> [--fase rascunho|aprovada|implementada]

- rascunho: seções do modelo (reference/modelo-spec.md), Gherkin, tabela de CTs e
  estimativa coerente com o parâmetro do projeto.
- aprovada: além disso, toda decisão com a escolha preenchida e o status com data.
- implementada: além disso, o status cita o relatório de validação, e o relatório existe.

Sai com código 1 e lista cada problema com a correção; código 0 quando está tudo certo.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

# Parâmetro de estimativa do projeto (wiki Esforço e Planejamento): horas por CT
# medidas nas SPECs 010 a 019, e o fator do custo fixo da entrega (43% do total).
HORAS_POR_CT = 0.36
FATOR_ENTREGA = 1.75

SECOES = [
    ("contexto e problema", "## Contexto e problema"),
    ("objetivo", "## Objetivo"),
    ("escopo", "## Escopo (dentro e fora)"),
    ("decisoes", "## Decisões (tabela com Recomendação e Escolha)"),
    ("requisitos", "## Requisitos (RF, RNF, RN)"),
    ("criterios de aceite", "## Critérios de aceite (blocos ```gherkin)"),
    ("design", "## Design"),
    ("impacto arquitetural", "## Impacto arquitetural"),
    ("checklist transversal", "## Checklist transversal"),
    ("estrategia de testes", "## Estratégia de testes (tabela de CTs)"),
    ("riscos", "## Riscos"),
    ("estimativa", "## Estimativa"),
]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


def section(text: str, start: str) -> str:
    """Texto da seção cujo título começa com `start` (normalizado), até o próximo ##."""
    parts = re.split(r"(?m)^## ", text)
    for p in parts[1:]:
        if norm(p.splitlines()[0]).startswith(start):
            return p
    return ""


def porte(cts: int, migracao: bool) -> str:
    if cts >= 11 or migracao:
        return "G"
    return "M" if cts >= 7 else "P"


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    path = Path(args[0])
    fase = args[args.index("--fase") + 1] if "--fase" in args else "rascunho"
    if fase not in ("rascunho", "aprovada", "implementada"):
        print(f"Fase desconhecida: {fase}. Use rascunho, aprovada ou implementada.")
        return 2
    if not path.exists():
        print(f"Arquivo não encontrado: {path}. As SPECs ficam em docs/especificacao/specs/SPEC-0NN-<titulo>.md.")
        return 2
    text = path.read_text(encoding="utf-8")
    erros: list[str] = []
    avisos: list[str] = []

    if not re.search(r"\*\*ID\*\*: SPEC-\d{8}-\d{3}", text):
        erros.append("Falta a linha '**ID**: SPEC-AAAAMMDD-NNN' no cabeçalho.")
    st = re.search(r"\*\*Status\*\*: (.+)", text)
    status = st.group(1) if st else ""
    if not st:
        erros.append("Falta a linha '**Status**:' no cabeçalho (Rascunho, Em revisão, Aprovada, Implementada...).")

    for chave, titulo in SECOES:
        if not section(text, chave):
            erros.append(f"Falta a seção {titulo}.")

    if "```gherkin" not in text:
        erros.append("Critérios de aceite sem bloco ```gherkin (Cenário / Dado / Quando / Então).")

    testes = section(text, "estrategia de testes")
    cts = sorted(set(re.findall(r"\|\s*(CT-\d+)\s*\|", testes)))
    if testes and not cts:
        erros.append("A estratégia de testes não tem tabela com CTs ('| CT-NNN | descrição | tipo |').")

    migracao = bool(re.search(r"migra[cç][aã]o\s+`?\d{4}", text, re.I)) and "sem migração" not in text.lower()
    if cts:
        horas = HORAS_POR_CT * len(cts) * FATOR_ENTREGA
        esperado = porte(len(cts), migracao)
        est = section(text, "estimativa")
        print(f"CTs: {len(cts)} ({cts[0]} a {cts[-1]}); estimativa {horas:.1f} h; porte {esperado}"
              + (" (com migração)" if migracao else ""))
        m = re.search(r"porte \*?\*?([PMG])\b", est)
        if m and m.group(1) != esperado and not (m.group(1) == "G" and "arquitetura" in est.lower()):
            avisos.append(f"Estimativa diz porte {m.group(1)}, mas {len(cts)} CTs dão porte {esperado}. Confira ou justifique.")

    tx = text.lower()
    if re.search(r"\b(parser|extrator|extra[cç][aã]o|regex)\b", tx) and "variante" not in tx:
        avisos.append("Menciona parser/extração sem catálogo de variantes de entrada (prevenção de retrabalho).")
    if re.search(r"\b(visibilidade|vis[ií]vel|papel|pap[eé]is)\b", tx) and "matriz" not in tx:
        avisos.append("Menciona papéis/visibilidade sem a matriz papel × tipo de assistente.")
    if re.search(r"\b(concorr|thread|cache|modelo local|simult)", tx) and "concorr" not in testes.lower():
        avisos.append("Menciona recurso compartilhado sem CT de concorrência.")
    checklist = section(text, "checklist transversal")
    if checklist and "segurança" not in checklist.lower() and "seguranca" not in norm(checklist):
        avisos.append("Checklist transversal sem o item Segurança (acesso, entrada não confiável, "
                      "prompt injection, segredos, dependências). Marque ou escreva 'não se aplica'.")
    reqs = section(text, "requisitos")
    vagos = sorted({w for w in re.findall(r"\b(rápid[oa]s?|fácil|fáceis|adequad[oa]s?|amigável|eficiente|robust[oa])\b",
                                          reqs, re.I)})
    if vagos:
        avisos.append(f"Requisito com termo vago sem número ({', '.join(vagos)}): torne-o mensurável e testável.")
    dec = section(text, "decisoes")
    if dec and re.search(r"\|\s*D\d+", dec) and "custo" not in dec.lower() and "esforço" not in dec.lower():
        avisos.append("Decisões sem custo × benefício das opções (esforço, risco ou custo) na recomendação.")

    if fase in ("aprovada", "implementada"):
        if not re.search(r"(Aprovada|Implementada).*\d{4}-\d{2}-\d{2}", status):
            erros.append("Status sem 'Aprovada em AAAA-MM-DD' e o responsável. Registre a aprovação do autor.")
        dec = section(text, "decisoes")
        linhas = [l for l in dec.splitlines() if re.match(r"\|\s*D\d+", l)]
        for l in linhas:
            cols = [c.strip() for c in l.strip().strip("|").split("|")]
            if not cols[-1]:
                erros.append(f"Decisão {cols[0]} sem escolha na última coluna. Peça a decisão ao autor (não escolha sozinho).")

    if fase == "implementada":
        rel = re.findall(r"\((\.\./\.\./qa/relatorios/[^)]+)\)", text)
        if "Implementada" not in status:
            erros.append("Status não está como Implementada.")
        if not rel:
            erros.append("Status não aponta o relatório de validação em docs/qa/relatorios/ (definição de pronto).")
        for r in rel:
            if not (path.parent / r).resolve().exists():
                erros.append(f"Relatório citado não existe: {r}")

    for a in avisos:
        print(f"AVISO: {a}")
    for e in erros:
        print(f"ERRO: {e}")
    if erros:
        print(f"{len(erros)} problema(s) para a fase '{fase}'. Corrija e rode de novo.")
        return 1
    print(f"OK para a fase '{fase}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
