# Validação da SPEC-022, PR 6 (#90) — 2026-12-17

Branch `feat/spec-022-conversations`, commit `b07be8ae`: fatia `conversations`, `store/index.ts` e fim de `nexus.*`. A pilha Docker rodou no computador do autor com `scripts/validation/spec-022.ps1 -Tag "-pr6"` ([resumo](resumo.md)).

| CT | O que verifica | Resultado |
|---|---|---|
| CT-176 a CT-178, CT-181 | Reducers, effects, seletores públicos e matriz de visibilidade | **267 testes OK** em 36 arquivos ([log](01-vitest.log)) |
| CT-179 | Zero violação de pasta no `ts_static.cjs` | OK: 0 violações ([log](03-metricas.log)) |
| CT-180 | Arquivo de fatia ≤ 400 linhas; ciclomática ≤ 10 e cognitiva ≤ 15 | Funções: OK (ciclomática máxima 10, 0 acima de 15). Maior arquivo da store: 322 (`conversations.reducer.ts`) — OK |
| CT-182 | Build de produção com `strictTemplates` | OK ([log](02-build-producao.log)) |
| CT-183 | Suíte Playwright completa (28 casos) | 26 passam, 1 pulado; falha só o CT-88 ([log](04-e2e.log)) |
| CT-184 | Conferência visual: chat: nova conversa, resposta em streaming, cancelar, avaliar, excluir e inferência | ver abaixo |

## Playwright

- O CT-88 (seletor de idioma do Keycloak) é o defeito conhecido da issue #53. Falha igual em `main` desde a SPEC-021; a página é do Keycloak, fora do frontend. Passou na [rodada 2](../2026-12-17-spec-022-pr6-rodada2/LEIAME.md), depois que o inglês foi ativado no realm local, e a #53 foi fechada.
- Na rodada 2, o CT-151 falhou uma vez, de forma intermitente (issue #91).

## Conferência visual (CT-184)

A confirmar pelo autor.

## Achados

Nenhum teste revelou defeito desta entrega.
