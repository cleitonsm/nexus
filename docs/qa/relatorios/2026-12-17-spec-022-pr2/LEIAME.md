# Validação da SPEC-022, PR 2 (#86) — 2026-12-17

Branch `feat/spec-022-home`, commit `49d6115b`: fatia `home`. A pilha Docker rodou no computador do autor com `scripts/validation/spec-022.ps1 -Tag "-pr2"` ([resumo](resumo.md)).

| CT | O que verifica | Resultado |
|---|---|---|
| CT-176 a CT-178, CT-181 | Reducers, effects, seletores públicos e matriz de visibilidade | **262 testes OK** em 31 arquivos ([log](01-vitest.log)) |
| CT-179 | Zero violação de pasta no `ts_static.cjs` | OK: 0 violações ([log](03-metricas.log)) |
| CT-180 | Arquivo de fatia ≤ 400 linhas; ciclomática ≤ 10 e cognitiva ≤ 15 | Funções: OK (ciclomática máxima 10, 0 acima de 15). Maior arquivo da store: 814 (`nexus.effects.ts`, ainda não dividido) — parcial: a meta de 400 linhas fecha no PR 5, quando `nexus.*` termina de ser dividido |
| CT-182 | Build de produção com `strictTemplates` | OK ([log](02-build-producao.log)) |
| CT-183 | Suíte Playwright completa (28 casos) | 25 passam, 1 pulado; falham o CT-88 e o CT-151 ([log](04-e2e.log)) |
| CT-184 | Conferência visual: a tela inicial: acesso rápido, escolha de assistentes e assistente padrão | **aprovada** pelo autor |

## Playwright

- O CT-88 (seletor de idioma do Keycloak) é o defeito conhecido da issue #53. Falha igual em `main` desde a SPEC-021; a página é do Keycloak, fora do frontend.
- O CT-151 (tela do resumidor com respostas simuladas) estourou o prazo de 500 ms do indicador de envio. Passou nas rodadas dos PRs 3 a 6, que contêm o mesmo código, e já tinha oscilado assim na rodada 1 da SPEC-023.

## Conferência visual (CT-184)

Aprovada pelo autor em 2026-12-17: as telas funcionam como antes. A conferência foi feita no frontend do PR 6 (#90), que contém este PR e os anteriores.

## Achados

Nenhum teste revelou defeito desta entrega.
