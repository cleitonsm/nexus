# Plano de Implementação — SPEC-022 Store NgRx por fatia e fronteiras do frontend

**Spec**: [SPEC-20261215-022](SPEC-022-store-ngrx-por-fatia-e-fronteiras-do-frontend.md) (Aprovada em 2026-12-17)
**Status do plano**: Concluído em 2026-12-18 (PRs #85 a #90, levados a `main` pelo #92)
**Branch**: `feat/spec-022-store-por-fatia` (uma branch por PR, `feat/spec-022-<fatia>`) · **Issue**: #84
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## 0. Andamento

| Pacote | PR | Situação | Verificado por |
|---|---|---|---|
| P0 Decisões | — | Entregue: D1 por assunto e uma fatia por PR, D2 serviço dividido, D3 `shared/models` (2026-12-17) | `verificar_spec.py --fase aprovada` OK |
| P1 Fronteiras, funções e mensagens | #85 | Entregue: 0 violações, 0 funções acima dos limites, fatia `ui` (mesclado 2026-12-17) | CT-179, CT-180, CT-176 |
| P2 Fatia `home` | #86 | Entregue: `HomeApiService` e 8 eventos | CT-176 a CT-178 |
| P3 Fatia `admin` (auditoria, uso, arquivadas, feedback do curador) | #87 | Entregue: `AdminApiService`, 31 eventos e 10 efeitos | CT-176 a CT-178 |
| P4 Fatia `documents` | #88 | Entregue: `DocumentsApiService`, 25 eventos e 12 efeitos | CT-176 a CT-178 |
| P5 Fatia `assistants` | #89 | Entregue: `AssistantsApiService`, 20 eventos; o efeito de exclusão calcula o assistente que assume | CT-176 a CT-178, CT-181 |
| P6 Fatia `conversations` (conversas, mensagens, streaming, feedback da mensagem) e fim de `nexus.*` | #90 | Entregue: `ConversationsApiService`, `store/index.ts`, `clearError` na fatia `ui`; maior arquivo da store com 322 linhas | CT-176 a CT-178, CT-180 |
| P7 Validação | cada PR | Entregue: 6 rodadas na pilha e rodada 2 do PR 6 (`docs/qa/relatorios/2026-12-17-spec-022-pr*`); CT-184 aprovado pelo autor | CT-182, CT-183, CT-184 |
| P8 Documentação | docs | Entregue: SPEC, CTs, RNF-45, arquitetura, C4, skill e CHANGELOG (2026-12-18) | `verificar_spec.py --fase implementada` |

## 1. Como cada PR é verificado

Esta sessão não instala pacotes (rede desligada), então o Vitest e o build do Angular rodam no CI a cada push (decisão do autor, 2026-12-17). Antes do push roda aqui uma checagem de tipos parcial com o TypeScript global (sem os tipos do Angular e do NgRx) e o `ts_static.cjs`. Antes de cada merge, o autor roda `scripts/validation/spec-022.ps1 -Tag "-prN"`: reconstrói o frontend, roda Vitest, build de produção, métricas e a suíte Playwright na pilha (CT-183); depois confere as telas da fatia (CT-184).

## 2. Pacotes

| Pacote | Entrega | Arquivos | Pronto quando |
|---|---|---|---|
| P1 | D3: `ServerSentEventsReader` e `AssistantProfileInput` em `shared/models`, com reexportação nos arquivos de antes; as três funções acima dos limites divididas; fatia `ui` com `error` e `notice`, que hoje todas as telas compartilham. Os nomes públicos continuam exportados por `nexus.selectors.ts` até o P6, que cria `store/index.ts` | `shared/models/*`, `shared/chat/chat-stream.ts`, `shared/assistants/assistant-profile.ts`, `pages/llm-credentials-page`, `pages/audit-page`, `shared/home/home-assistants.ts`, `store/ui/*` | 0 violações; 0 funções acima dos limites; mesmas mensagens de erro e aviso |
| P2 a P6 | Uma fatia por PR em `store/<assunto>/` (`actions`, `reducer`, `effects`, `selectors`, spec) e o serviço HTTP dela em `core/services/<assunto>-api.service.ts` (D2); os eventos e o estado saem de `nexus.*` | `store/<assunto>/*`, `core/services/*`, `main.ts` | testes da fatia com os mesmos cenários dos de antes; nenhum arquivo de fatia acima de 400 linhas |

### Mensagens compartilhadas (fatia `ui`)

Hoje `error` e `notice` ficam na fatia `nexus` e quase todo evento de início ou de falha mexe neles: o início de uma ação apaga o erro de outra tela, e `clearError` apaga os dois. Se cada fatia nova tivesse o próprio `error`, um erro antigo continuaria na tela depois do início de uma ação de outra fatia, o que é mudança visível. Por isso P1 cria a fatia `ui`, que ouve os mesmos eventos e grava `error` e `notice` como hoje. As fatias novas não guardam erro geral; erros locais (do acesso rápido, da inferência, do feedback de uma mensagem) ficam na fatia dona, como hoje.

## 3. Hotspots tocados

`nexus.effects.ts` (CC total 186) e `nexus.reducer.ts` (156) são os maiores do frontend e somem ao fim do P6. `chat-page.component.ts` (13 commits) só troca imports.

## 4. Riscos de execução

- **Ciclo lento de verificação.** Cada passo depende do CI; os pacotes são pequenos para um erro aparecer cedo.
- **Mudança de semântica do erro geral.** Coberta pela fatia `ui` e por testes que comparam o erro antes e depois de cada evento.
- **Tipos das ações.** As strings de tipo mudam (`[Nexus] ...` para `[Home] ...`); nenhuma tela nem teste E2E depende delas.
