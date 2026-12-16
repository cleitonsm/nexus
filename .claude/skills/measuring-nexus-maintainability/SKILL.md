---
name: measuring-nexus-maintainability
description: Mede a manutenibilidade do Nexus (complexidade ciclomática e cognitiva, MI, CK, Martin, violações de camada, duplicação, cobertura, mutation score, churn e hotspots) e compara com a linha de base versionada em docs/qa/relatorios/manutenibilidade. Use na verificação de uma SPEC (fase F6), antes de mexer num arquivo suspeito de hotspot, na release ou quando o usuário pedir métricas, qualidade de código, dívida técnica ou mutação.
---

# Medindo a manutenibilidade do Nexus

Os scripts ficam em `scripts/metrics/` e usam só a biblioteca padrão do Python e o TypeScript de `frontend/node_modules`. Rode os comandos exatamente como estão, da raiz do repositório.

## 1. Antes de mexer: consultar a linha de base

```bash
python3 .claude/skills/measuring-nexus-maintainability/scripts/comparar_com_linha_de_base.py --arquivos <arq1>,<arq2>
```

O script diz se o arquivo é hotspot e quais funções dele já passam dos limites. Sem `--arquivos`, lista as violações conhecidas, os hotspots e o total de funções acima dos limites.

## 2. Na verificação (F6): medir e comparar

Ciclo: medir → comparar → corrigir → repetir até não haver regressão. No PR, o job `maintainability` do CI faz o mesmo contra o último resultado da `main` e comenta a variação; aqui a comparação é mais rígida (definição de pronto).

```bash
scripts/metrics/collect.sh /tmp/metricas
python3 .claude/skills/measuring-nexus-maintainability/scripts/comparar_com_linha_de_base.py /tmp/metricas
```

- Código de saída 1 = regressão: violação de camada nova, ou função nova ou alterada acima dos limites (ciclomática > 10 ou cognitiva > 15). Corrija e meça de novo.
- `AVISO: ... não foi medido`: a parte faltou no ambiente. Frontend sem `node_modules` → `cd frontend && npm ci`. Clone raso → `git fetch --unshallow`. Não declare "sem regressão" com parte faltando.

## 3. Mutação e cobertura dos módulos alterados

```bash
cd backend
python3 ../scripts/metrics/covmap.py /tmp/covmap.json
python3 ../scripts/metrics/mutate.py /tmp/covmap.json /tmp/mutacao.json --alvo src/domain/<modulo>.py,src/application/<pasta-ou-arquivo> --sempre test_spec024_immutable_records
```

- Metas: ≥ 85% em `domain` e ≥ 80% em `application`. Abaixo disso, leia os sobreviventes em `/tmp/mutacao.json` (`resultados`, com `status` "sobreviveu" e a linha), escreva o teste que os mata e rode de novo.
- Mutante equivalente (o comportamento não muda) entra na entrega com a justificativa, sem teste.
- Sem o pacote `langgraph` no ambiente, prefixe os dois comandos com `COVMAP_EXTRA_PATH=../scripts/metrics/stub_langgraph`. Módulo de teste que falhar com o substituto sai do mapa, então ele nunca faz um mutante parecer morto.
- Cobertura de domínio + aplicação: `covmap.py` imprime o total de testes; o resumo por arquivo está no JSON. O RNF-30 pede ≥ 80%.

## 4. Na release (F10): novo relatório

```bash
D=docs/qa/relatorios/manutenibilidade/$(date +%F)-$(git rev-parse --short HEAD)
scripts/metrics/collect.sh "$D"
cd backend
python3 ../scripts/metrics/covmap.py /tmp/covmap.json --resumo "../$D/cobertura.json"
python3 ../scripts/metrics/mutate.py /tmp/covmap.json "../$D/mutacao-dominio.json" --alvo src/domain --sempre test_spec024_immutable_records
python3 ../scripts/metrics/mutate.py /tmp/covmap.json "../$D/mutacao-aplicacao.json" --alvo src/application --sempre test_spec024_immutable_records
cd ..
SONAR_TOKEN=<token> scripts/metrics/sonar.sh "$D"   # SQALE e duplicação (perfil qualidade, ADR 0016)
python3 scripts/metrics/compare.py <relatório-anterior> "$D" --markdown "$D/comparacao.md"
```

Escreva o `resumo.md` no formato do relatório anterior, com a `comparacao.md` e o `sonar.json`. A mutação inteira leva cerca de 20 minutos. O relatório entra no PR da release. No CI, a linha de base dos PRs é o artefato `metricas-main` do último run da `main` (SPEC-020); o relatório versionado serve de reserva e de histórico.

## Interpretação

| Métrica | Verde | Atenção | Ação |
|---|---|---|---|
| Ciclomática por função | ≤ 10 | 11 a 20 | > 20: extrair antes do merge |
| Cognitiva por função | ≤ 15 | 16 a 25 | > 25: extrair antes do merge |
| MI do módulo (0 a 100) | ≥ 20 | 10 a 19 | < 10: dividir o módulo |
| Distância de Martin (D) | ≤ 0,3 | 0,3 a 0,5 | > 0,5: discutir na SPEC |
| Duplicação por camada | < 3% | 3% a 5% | > 5%: extrair função compartilhada |

O MI e as métricas CK em Python vêm de scripts próprios: compare releases do Nexus entre si, não com outro projeto. Limites conhecidos das métricas: `scripts/metrics/README.md`.
