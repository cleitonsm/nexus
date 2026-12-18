# Validação da SPEC-022, PR 6 (#90), rodada 2 — 2026-12-17

Branch `feat/spec-022-conversations`, commit `69d076e5`. Só a etapa do Playwright (CT-183) rodou de novo, com `scripts/validation/spec-022.ps1 -Tag "-pr6-rodada2" -Skip build,unit,prod,metrics` ([resumo](resumo.md)). Antes da rodada, o autor ativou a internacionalização e o inglês no realm do Keycloak local.

| Caso | Resultado |
|---|---|
| CT-88 (troca para inglês no login) | **passou**, com os outros 3 casos do tema de login ([log](04-e2e.log)) |
| Suíte completa | 26 passam, 1 pulado (resumidor na pilha real, que pede arquivo); falha o CT-151 |

- **CT-88:** o realm local tinha sido criado antes de `infra/keycloak/nexus-realm.json` ganhar os idiomas. O Keycloak só importa esse arquivo na primeira subida. Com o realm agora igual ao arquivo, o teste passa. A issue #53 foi fechada.
- **CT-151:** o indicador de envio do resumidor não apareceu em 500 ms. É a mesma falha intermitente da rodada do PR 2 e da rodada 1 da SPEC-023, esta anterior à SPEC-022. O teste passou na rodada 1 deste PR com o mesmo código. A causa provável está no mock do próprio teste e ficou registrada na issue #91.
