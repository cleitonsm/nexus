# Validação da SPEC-022, PR 1 (#85) — 2026-12-17

Branch `feat/spec-022-store-por-fatia`, commit `e49c5a2d`: limites de pasta, as 3 funções acima dos limites e a fatia `ui`. A pilha Docker rodou no computador do autor com `scripts/validation/spec-022.ps1 -Tag "-pr1"` ([resumo](resumo.md)).

| CT | O que verifica | Resultado |
|---|---|---|
| CT-176 a CT-178, CT-181 | Reducers, effects, seletores públicos e matriz de visibilidade | **260 testes OK** em 30 arquivos ([log](01-vitest.log)) |
| CT-179 | Zero violação de pasta no `ts_static.cjs` | OK: 0 violações ([log](03-metricas.log)) |
| CT-180 | Arquivo de fatia ≤ 400 linhas; ciclomática ≤ 10 e cognitiva ≤ 15 | Funções: OK (ciclomática máxima 10, 0 acima de 15). Maior arquivo da store: 906 (`nexus.effects.ts`, ainda não dividido) — parcial: a meta de 400 linhas fecha no PR 5, quando `nexus.*` termina de ser dividido |
| CT-182 | Build de produção com `strictTemplates` | OK ([log](02-build-producao.log)) |
| CT-183 | Suíte Playwright completa (28 casos) | 26 passam, 1 pulado; falha só o CT-88 ([log](04-e2e.log)) |
| CT-184 | Conferência visual: credenciais de LLM, auditoria, acesso rápido e um aviso de erro | **aprovada** pelo autor |

## Playwright

- O CT-88 (seletor de idioma do Keycloak) é o defeito conhecido da issue #53. Falha igual em `main` desde a SPEC-021; a página é do Keycloak, fora do frontend.

## Conferência visual (CT-184)

Aprovada pelo autor em 2026-12-17: as telas funcionam como antes. A conferência foi feita no frontend do PR 6 (#90), que contém este PR e os anteriores.

## Achados

Nenhum teste revelou defeito desta entrega.
