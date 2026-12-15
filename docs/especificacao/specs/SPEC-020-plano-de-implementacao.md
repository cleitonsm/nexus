# Plano de Implementação — SPEC-020 Medição contínua de manutenibilidade e portão de qualidade

**Spec**: [SPEC-20261215-020](SPEC-020-medicao-continua-de-manutenibilidade.md) (Aprovada em 2026-12-15)
**Status do plano**: Em andamento
**Branch**: `feat/spec-020-medicao-continua` · **Issue**: #72
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## 0. Andamento

| Pacote | Situação | Verificado por |
|---|---|---|
| P0 Decisões | Entregue: D1 a D6 como recomendado (2026-12-15); ADR 0016 aceita | `verificar_spec.py --fase aprovada` OK |
| P1 Comparação | Entregue em 2026-12-15: `scripts/metrics/compare.py` (regras da D1, saída 1 no bloqueio, `--markdown` com a marca do comentário, `--estrito` para o uso local); `covmap.py --resumo` grava `cobertura.json`; o script da skill `measuring-nexus-maintainability` passou a usar o `compare.py` (uma só implementação das regras) | CT-159 a CT-162: 10 testes em `test_metrics_compare.py`; suíte unitária 1130 OK |
| P2 Job e comentário | Implementado em 2026-12-15: job `maintainability` (PR e `main`), linha de base do artefato `metricas-main` com reserva no relatório versionado, comentário com a marca editado a cada push, bloqueio só pela D1 | CT-163 e CT-164 no PR (F7) |
| P3 Mutação no job | Implementado em 2026-12-15: arquivos alterados de `domain`/`application`, 5 min, seção de mutação e comentário abaixo da meta (2 testes novos) | CT-163 no PR (F7) |
| P4 Perfil `qualidade` | Implementado em 2026-12-15: `sonarqube` e `sonar-scanner` com versões fixas, `sonar-project.properties`, `sonar.sh`, `SONARQUBE_PORT`; `compose config` com o perfil no CI | CT-200 no computador do autor (F7) |
| P5 Relatório da release | Implementado em 2026-12-15: seção 4 da skill `measuring-nexus-maintainability`, checklist de operação e README | CT-165 no computador do autor (F7) |
| P6 Verificação | Entregue em 2026-12-15: lint, 1139 testes, `check_skills.py`, `compose config` com os três perfis, CI verde no PR #74 | — |
| P7 Validação | Entregue em 2026-12-15: CT-159 a CT-165 e CT-200 aprovados, 6 achados corrigidos (`docs/qa/relatorios/2026-12-15-spec-020/LEIAME.md`) | todos |
| P8 Documentação | Entregue em 2026-12-15: SPEC, índice, estratégia de testes, requisitos, ADR 0016 na arquitetura, `CHANGELOG.md` | `verificar_spec.py --fase implementada` OK |
| P9 PR e merge | PR #74 pronto para revisão; merge pelo autor | CI |

## 1. Ordem de execução

```mermaid
flowchart LR
    P0[P0 Decisões] --> P1[P1 Comparação]
    P1 --> P2[P2 Job e comentário]
    P2 --> P3[P3 Mutação no job]
    P0 --> P4[P4 Perfil qualidade]
    P3 --> P5[P5 Relatório da release]
    P4 --> P5
    P5 --> P6[P6 Verificação]
    P6 --> P7[P7 Validação]
    P7 --> P8[P8 Documentação]
    P8 --> P9[P9 PR e merge]
```

## 2. Pacotes

| Pacote | Entrega | Arquivos | Testes (escritos antes) | Pronto quando |
|---|---|---|---|---|
| P0 Decisões | D1 a D6; SPEC Aprovada; ADR 0016 | SPEC, índice, `docs/arquitetura/adrs/0016-...md` | — | `verificar_spec.py --fase aprovada` OK |
| P1 Comparação | `scripts/metrics/compare.py`: lê duas pastas de medição (linha de base e nova), aplica as regras da D1 (bloqueia violação nova, cobertura dom+app < 80% e função nova com CC > 20; só comenta CC 11 a 20, cognitiva > 15 e MI), sai com 1 só no bloqueio e gera a tabela em Markdown (`--markdown`); `covmap.py --resumo` com a cobertura por camada | `scripts/metrics/compare.py`, `scripts/metrics/covmap.py` | CT-159 a CT-162 em `backend/tests/unit/test_metrics_compare.py` | `unittest` verde |
| P2 Job e comentário | Job `maintainability` no `ci.yml`: mede o PR e a `main`, baixa a linha de base do último run da `main` (D4), roda `compare.py`, publica `metricas` como artefato e comenta no PR pelo `github-script` com a marca `<!-- nexus-maintainability -->` (D6) | `.github/workflows/ci.yml` | CT-163, CT-164 | Job verde num PR de teste, em até 10 min; comentário editado a cada push |
| P3 Mutação no job | Arquivos alterados de `domain`/`application` → `mutate.py --alvo`, com `timeout` de 10 min, informativo (D3) | `.github/workflows/ci.yml` | CT-163 | Score dos módulos alterados no comentário |
| P4 Perfil `qualidade` | Serviços `sonarqube` e `sonar-scanner`, `sonar-project.properties`, `scripts/metrics/sonar.sh`, `SONAR_TOKEN` | `compose.yaml`, `sonar-project.properties`, `scripts/metrics/sonar.sh`, `.env.example`, `docs/infraestrutura/variaveis-ambiente.md` | CT-200 | `docker compose --profile qualidade config -q` no CI; análise manual gravando `sonar.json` |
| P5 Relatório da release | `collect.sh` + mutação + `sonar.json` + `resumo.md`; passo na skill `measuring-nexus-maintainability` e no checklist de operação | `.claude/skills/...`, `scripts/metrics/README.md` | CT-165 | Relatório gerado e versionado |
| P6 Verificação | ciclo verificar → corrigir → repetir | — | todos | lint, testes, `check_skills.py`, métricas sem regressão |
| P7 Validação | CT-163 e CT-164 no PR; CT-165 e CT-200 no computador do autor | `docs/qa/relatorios/AAAA-MM-DD-spec-020/LEIAME.md` | todos | relatório com todos os CTs aprovados |
| P8 Documentação | SPEC Implementada e validada, índice, estratégia de testes (CT-159 a CT-165, CT-200), requisitos, ADRs vigentes, `CHANGELOG.md` | `docs/...`, `.claude/skills/...` | — | `verificar_spec.py --fase implementada` OK |
| P9 PR e merge | PR com `Closes #72` | — | CI | CI verde; merge; horas realizadas na issue |

## 3. Riscos de execução

- A linha de base do primeiro PR não existe até o primeiro run da `main` com o job: na falta dela, o job usa o relatório versionado de 2026-12-15 e avisa no comentário.
- `download-artifact` de outro run precisa de `actions: read` e do `run-id` da `main`; se a API mudar, o job cai no relatório versionado, sem bloquear.
- O SonarQube exige memória e `vm.max_map_count` no host do Docker; o CT-200 registra o ajuste necessário no computador do autor.
