# SPEC-022 — Store NgRx por fatia e fronteiras do frontend

**ID**: SPEC-20261215-022
**Status**: **Implementada e validada** em 2026-12-18 ([validação do PR 6](../../qa/relatorios/2026-12-17-spec-022-pr6/LEIAME.md)): `nexus.*` dividido em 6 fatias, 0 violações de pasta, nenhuma função acima dos limites, maior arquivo da store com 322 linhas. Aprovada em 2026-12-17 por Cleiton Medeiros — D1 a D3 escolhidas pelo autor (as recomendações). Contexto conferido em 2026-12-17 sobre a `main` em `45e7d34`, depois das SPECs 021, 023 e 024 (que não tocaram o frontend).
**Origem**: medição de manutenibilidade de 2026-12-15 ([resumo](../../qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md)); [plano de melhoria](../../plano-de-melhoria-manutenibilidade.md), etapa 5.
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## Contexto e problema

1. O estado de assistentes, conversas, mensagens, documentos, acesso rápido, auditoria, uso e feedback mora numa fatia única `nexus.*`: `nexus.actions.ts` (um só `createActionGroup` com 100 eventos), `nexus.reducer.ts` (869 linhas, CC total 156), `nexus.effects.ts` (906 linhas, CC total 186, o arquivo mais complexo do frontend) e `nexus.selectors.ts` (141 linhas). Os testes dela somam 1.428 linhas (`nexus.reducer.spec.ts` e `nexus.effects.spec.ts`), e 18 imports fora de `store/` apontam para `store/nexus.*`.
2. Esses quatro arquivos e `core/services/nexus-api.service.ts` mudam juntos em **81% a 97%** dos commits que tocam um deles (acoplamento temporal). Toda SPEC com tela mexe nos cinco, o que aumenta o conflito entre branches e o custo de revisão.
3. As SPECs 013 e 018 já criaram fatias próprias (`llm-config.*` e `summarizer.*`) e são o padrão a seguir.
4. Há 2 violações das regras de pasta do `docs/arquitetura/frontend-angular-ngrx.md`: `core/services/nexus-api.service.ts` importa `shared/assistants/assistant-profile.ts` e `shared/chat/chat-stream.ts`.
5. Três funções passam dos limites da skill `developing-nexus-code`: `save` de `pages/llm-credentials-page.component.ts` (ciclomática 20, cognitiva 16, a pior do frontend), `summary` de `pages/audit-page.component.ts` (11 e 10) e `resolveHomeCards` de `shared/home/home-assistants.ts` (12 e 10). `pages/chat-page.component.ts` é hotspot (13 commits, CC total 107).

## Objetivo

Dividir a fatia `nexus.*` por assunto, sem mudar nenhuma tela, e zerar as violações de pasta do frontend.

## Escopo

- Dentro: fatias novas, seletores com os mesmos nomes públicos, effects divididos, serviços HTTP por assunto, as três funções acima dos limites e o `chat-page`.
- Fora: mudança visual ou de texto; `auth.*`, `llm-config.*` e `summarizer.*`.

## Decisões

| # | Questão | Opções | Recomendação | Escolha |
|---|---|---|---|---|
| D1 | Divisão das fatias | (a) `assistants`, `conversations` (conversas e mensagens), `documents`, `home`, `admin` (auditoria, uso, arquivadas, feedback); (b) uma por tela | **(a)**, por assunto: a tela de chat usa assistentes e conversas, e o assunto muda menos que a tela || Por assunto, uma fatia por PR (2026-12-17) |
| D2 | `nexus-api.service.ts` | dividir por assunto, como as fatias; manter um só | **Dividir**, para a mudança de uma fatia tocar um serviço só || Dividir por assunto (2026-12-17) |
| D3 | Onde ficam os tipos e funções hoje em `shared/assistants` e `shared/chat` usados pelo `core` | mover para `shared/models`; mover para `core` | **`shared/models`**, a exceção que a regra já permite || `shared/models` (2026-12-17) |

**Custo × benefício das recomendações**: D1 (a) cinco fatias por assunto, entregues uma por PR, reduzem o conflito entre branches; (b) uma por tela duplicaria estado entre telas que usam os mesmos dados. D2: dividir o serviço soma arquivos, mas faz a mudança de uma fatia tocar um serviço só. D3: mover os tipos para `shared/models` custa poucas linhas e usa a exceção que a regra já prevê.

## Requisitos

- RNF-45: nenhuma fatia do NgRx passa de 400 linhas por arquivo; `core` não importa `shared` exceto `shared/models`; nenhuma função do frontend passa de complexidade ciclomática 10 ou cognitiva 15.
- Nenhuma mudança visível: mesmas rotas, telas, textos e chamadas HTTP.

## Critérios de aceite

```gherkin
Cenário: fronteiras do frontend
  Dado o código do frontend
  Quando scripts/metrics/ts_static.cjs roda
  Então a lista de violações está vazia

Cenário: telas preservadas
  Dado a suíte E2E do Playwright
  Quando ela roda depois da divisão
  Então os mesmos cenários passam, com exceção apenas do CT-88 já conhecido (issue #53)
```

## Design

- Uma pasta por fatia em `store/<assunto>/` com `actions`, `reducer`, `effects`, `selectors` e a spec Vitest, como `summarizer.*`.
- Os seletores usados pelos componentes continuam exportados com o mesmo nome por um `store/index.ts`, para a troca não tocar nos componentes de uma vez.
- `save` da tela de credenciais vira funções puras em `shared/llm/llm-config.ts`; `summary` da auditoria e `resolveHomeCards` são divididas em passos no próprio arquivo.

## Impacto arquitetural

Nenhum no backend. Atualiza `docs/arquitetura/frontend-angular-ngrx.md` e o C4 do frontend com as fatias novas; nenhuma ADR.

## Checklist transversal

Papéis: a matriz administrador / curador / usuário × assistente comum / de sistema dos seletores de visibilidade continua igual (CT-181). Mensagens e textos não mudam.

- Segurança: as telas continuam protegidas pelo `roleGuard` e o token segue só no fluxo de autenticação; nenhum segredo no frontend; `npm audit --omit=dev` sem vulnerabilidade alta nova (CT-182).

## Estratégia de testes

| CT | Descrição | Tipo |
|---|---|---|
| CT-176 | reducers das fatias novas com os mesmos estados dos testes atuais | Vitest |
| CT-177 | effects das fatias novas com as mesmas chamadas HTTP | Vitest |
| CT-178 | seletores públicos com o mesmo resultado | Vitest |
| CT-179 | zero violação no `ts_static.cjs` | métrica |
| CT-180 | nenhum arquivo de fatia acima de 400 linhas e nenhuma função acima dos limites | métrica |
| CT-181 | matriz de visibilidade por papel e tipo de assistente | Vitest |
| CT-182 | build de produção com `strictTemplates` | build |
| CT-183 | suíte E2E completa | E2E |
| CT-184 | conferência visual das telas principais | manual |

## Resultado

- `nexus.*` (100 eventos, reducer de 869 linhas, effects de 906) virou as fatias `ui`, `home`, `admin`, `documents`, `assistants` e `conversations`, cada uma em `store/<assunto>/` e com o serviço HTTP próprio em `core/services/<assunto>-api.service.ts` (D2). O `NexusApiService` ficou só com sessão, resumidor e LLM.
- `store/index.ts` reexporta as ações e os seletores públicos, com os nomes de antes; as telas importam dele. `clearError` passou para a fatia `ui`.
- Frontend: 0 violações de pasta (CT-179), ciclomática máxima 10, nenhuma função com cognitiva acima de 15; maior arquivo da store, `conversations.reducer.ts`, com 322 linhas (CT-180).
- Vitest: 267 testes; build de produção OK; Playwright com 26 casos aprovados e 1 pulado em cada um dos 6 PRs. O CT-88 passou na rodada 2, depois que o inglês foi ativado no realm local (issue #53 fechada). O CT-151 oscilou em 2 rodadas por causa do mock do próprio teste (issue #91).
- Conferência visual (CT-184) aprovada pelo autor em 2026-12-17.
- Entrega em 6 PRs empilhados (#85 a #90). Os PRs #86 a #90 foram mesclados nas branches de base, e o código chegou a `main` pelo #92, sem mudança.

## Riscos

- Divisão grande de uma vez: entregar uma fatia por PR, cada uma com a suíte completa.

## Estimativa

9 CTs → 0,36 × 9 × 1,75 ≈ **5,7 h**, porte **M**.
