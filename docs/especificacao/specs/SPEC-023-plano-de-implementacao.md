# Plano de Implementação — SPEC-023 Hotspots do backend

**Spec**: [SPEC-20261215-023](SPEC-023-hotspots-do-backend.md) (Aprovada em 2026-12-17)
**Status do plano**: Concluído (2026-12-17)
**Branch**: `feat/spec-023-hotspots-do-backend` · **Issue**: #81
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## 0. Andamento

| Pacote | Situação | Verificado por |
|---|---|---|
| P0 Decisões | Entregue: D1 por agregado, D2 `domain/ports/`, D3 as 28 funções, D4 duplicação sem as migrações (2026-12-17) | `verificar_spec.py --fase aprovada` OK |
| P1 Linha de base | Entregue: métricas de 2026-12-17 e mutação da SPEC-024 como referência | métricas de 2026-12-17, mutação de `document_summary` e `summarize_document`, eventos de auditoria do resumidor |
| P2 Duplicação sem migrações | Entregue: `py_dup.py` ignora `alembic/versions` | teste de `py_dup.py` |
| P3 Portas do domínio | Entregue: `domain/ports/`, 5 módulos | CT-185, CT-187 |
| P4 Repositórios | Entregue: `repositories/`, 5 módulos | CT-185, CT-186, CT-187 |
| P5 Funções do domínio (10) | Entregue: um commit por função | CT-185, CT-191 |
| P6 Funções da aplicação (10) | Entregue: um commit por função | CT-185, CT-190, CT-191 |
| P7 Funções da infraestrutura e da CLI (8) | Entregue: um commit por função | CT-185 |
| P8 Duplicação da `api` | Entregue: 5,83% → 2,17% | CT-185, CT-189 |
| P9 Verificação | Entregue: revisões de arquitetura e RAG sem bloqueante; mutação 92,5% e 88,5% | CT-188, CT-189, CT-191 |
| P10 Validação | Entregue: `docs/qa/relatorios/2026-12-17-spec-023/`, duas rodadas | todos, com o CT-186 na pilha Docker |
| P11 Documentação | Entregue | `verificar_spec.py --fase implementada` |
| P12 PR e merge | Entregue: PR #82 mesclado em 2026-12-17 | CI |

## 1. Ordem de execução

```mermaid
flowchart LR
    P0[P0 Decisões] --> P1[P1 Linha de base]
    P1 --> P2[P2 Duplicação sem migrações]
    P1 --> P3[P3 Portas do domínio]
    P3 --> P4[P4 Repositórios]
    P3 --> P5[P5 Funções do domínio]
    P5 --> P6[P6 Funções da aplicação]
    P4 --> P7[P7 Infraestrutura e CLI]
    P6 --> P8[P8 Duplicação da api]
    P7 --> P8
    P2 --> P9[P9 Verificação]
    P8 --> P9
    P9 --> P10[P10 Validação]
    P10 --> P11[P11 Documentação]
    P11 --> P12[P12 PR e merge]
```

As portas vêm antes dos repositórios porque os repositórios importam as portas; dividir as duas pontas ao mesmo tempo mistura dois diffs grandes no mesmo commit.

## 2. Pacotes

| Pacote | Entrega | Arquivos | Testes | Pronto quando |
|---|---|---|---|---|
| P1 Linha de base | Métricas do backend, mutação dos dois módulos do resumidor e os eventos de auditoria do resumidor gravados como referência | — | — | números guardados para comparar no P9 |
| P2 Duplicação sem migrações | `py_dup.py` ignora `alembic/versions` (D4) | `scripts/metrics/py_dup.py`, `scripts/metrics/README.md` | teste do script | infraestrutura medida sem as migrações |
| P3 Portas do domínio | `domain/ports/{persistence,retrieval,llm,ingestion,operations}.py`; `interfaces.py` só reexporta | `domain/interfaces.py`, `domain/ports/` | CT-187 (imports antigos), CT-185 | suíte sem mudança; `__all__` igual ao de antes |
| P4 Repositórios | `repositories/{assistants,conversations,documents,ingestion,audit}.py`; `repositories/__init__.py` reexporta | `infrastructure/database/repositories*` | CT-187, CT-186 | nenhum SQL mudou (diff só move linhas) |
| P5 Funções do domínio | Extração em `document_summary` (3), `home_assistants` (2), `llm_settings`, `entities` (2), `legal_references`, `evaluation` | `src/domain/*` | CT-185, CT-191 | cada função ≤ 10 de ciclomática e ≤ 15 de cognitiva |
| P6 Funções da aplicação | `_summarize` em passos nomeados; `configure_assistant`, `retrieval` (2), `seed_documents`, `process_ingestion`, `check_consistency`, `calibrate_relevance`, `manage_llm_credentials`, `reindex_assistant` | `src/application/*` | CT-185, CT-190, CT-191 | idem; eventos do resumidor iguais aos do P1 |
| P7 Infraestrutura e CLI | `structured_extraction` (2), `keycloak_group_directory`, `http_chat_llm`, `text_extraction`, `qdrant_store`; `calibration_report`, `evaluate` | `src/infrastructure/*`, `src/cli/*` | CT-185 | idem |
| P8 Duplicação da `api` | Trechos repetidos de `routes/conversations.py` em funções auxiliares | `src/api/routes/*` | CT-185 | `api` ≤ 3% |
| P9 Verificação | `collect.sh`, mutação, lint, suíte, `architecture-guard` | — | CT-188, CT-189, CT-191 | RNF-46 cumprido; mutação sem queda |
| P10 Validação | Integração dos repositórios no PostgreSQL 16 real; relatório | `docs/qa/relatorios/<data>-spec-023/LEIAME.md` | todos | todos os CTs aprovados |

Uma função por commit nos pacotes P5 a P7 (D3), com a suíte verde em cada um. Teste existente só muda em import.

## 3. Hotspots tocados

`repositories.py` (MI 3,5, 21 commits) e `interfaces.py` (30 commits) são os dois maiores hotspots do backend, e esta SPEC existe para dividi-los. `summarize_document.py` e `document_summary.py` estão entre os de maior complexidade. Nada além do que a SPEC lista é reorganizado.

## 4. Riscos de execução

- **Conflito com outras branches.** Os arquivos centrais mudam de lugar; não há outra branch de funcionalidade aberta, e a SPEC entra antes da SPEC-022.
- **Ciclo de import ao dividir as portas.** `domain/__init__.py` reexporta de `interfaces.py`; cada módulo de `ports/` importa só entidades e value objects, nunca outro módulo de `ports/` por meio do `__init__`.
- **Extração que muda comportamento sem querer.** A mutação do módulo é medida antes e depois (CT-191), e a suíte roda a cada commit.
- **Estimativa curta.** A conta dá 4,4 h, mas são duas divisões de arquivo e 28 extrações; o tempo real será comparado no fechamento.
