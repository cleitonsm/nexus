# SPEC-021 — LangGraph atrás de uma porta e decomposição do chat

**ID**: SPEC-20261215-021
**Status**: **Implementada e validada** em 2026-12-16 — CT-166 a CT-175 aprovados, 5 achados corrigidos antes do merge ([relatório](../../qa/relatorios/2026-12-15-spec-021/LEIAME.md)). Aprovada em 2026-12-15 por Cleiton Medeiros — D1 a D4 escolhidas pelo autor (as recomendações); D5 decidida na implementação, também como recomendado.
**Origem**: ressalva do RNF-11 na validação final (rc8/rc9), risco R23, issue #60 (Ciclo 2) e medição de manutenibilidade de 2026-12-15 ([resumo](../../qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md)); [plano de melhoria](../../plano-de-melhoria-manutenibilidade.md), etapa 4.
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## Contexto e problema

1. As duas únicas violações de camada do backend são `from langgraph.graph import END, StateGraph` em `application/use_cases/chat_with_assistant.py` e em `infer_assistant.py`. A primeira existe desde o MVP (v1.0.0); a segunda, desde a v2.0.0. Por elas o RNF-11 foi aprovado com ressalva: trocar o orquestrador hoje exige mudar a aplicação.
2. `ChatWithAssistantUseCase` é o maior hotspot da aplicação: 893 SLOC, 46 funções, **WMC 98** (era 20 na v1.0.0), MI 14,4 (faixa moderada), CBO 34 e 13 commits. Cada SPEC do RAG (002, 003, 012, 013, 018, 019) acrescentou nós e ramos nessa classe.
3. `infer_assistant.py` não tem teste algum: nenhum dos 21 mutantes do arquivo é coberto por teste unitário.
4. A mutação mostrou que o chat é bem testado (80,4% dos 153 mutantes de `chat_with_assistant.py` morrem), o que dá segurança para refatorar sem mudar comportamento.

## Objetivo

Tirar o LangGraph da camada de aplicação sem mudar nenhum comportamento observável, e dividir o caso de uso do chat em etapas pequenas e testáveis.

## Escopo

- Dentro: porta de orquestração no domínio; adaptador LangGraph na infraestrutura; nós do chat como serviços de `application/services`; testes da inferência.
- Fora: mudar a ordem, o conteúdo ou a quantidade dos nós; trocar o LangGraph; o fluxo do resumidor.

## Decisões

| # | Questão | Opções | Recomendação | Escolha |
|---|---|---|---|---|
| D1 | Forma da porta | (a) `WorkflowEngine` genérico (nós, arestas, arestas condicionais, `invoke`), espelhando o uso atual; (b) uma porta por fluxo (`ChatFlow`, `InferenceFlow`) | **(a)**: o uso atual é só `add_node`, `add_edge`, `add_conditional_edges`, `set_entry_point`, `compile` e `invoke`; um contrato pequeno cobre os três grafos do chat e o da inferência | (a) `WorkflowEngine` genérico (2026-12-15) |
| D2 | Onde fica a implementação de teste | dublê em `tests/unit/chat_doubles.py` que executa o grafo em sequência; usar o LangGraph real nos unitários | **Dublê sequencial nos unitários** e o adaptador real nos testes de integração | Dublê sequencial nos unitários; adaptador real na integração (2026-12-15) |
| D3 | Meta da decomposição | WMC ≤ 50 e MI ≥ 20 em `chat_with_assistant.py`; só tirar o LangGraph | **WMC ≤ 50 e MI ≥ 20**, movendo cada nó para um serviço | WMC ≤ 50 e MI ≥ 20 (2026-12-15) |
| D4 | ADR | ADR 0017 nova; emenda na ADR 0002 | **Emenda na ADR 0002** (a regra de camadas não muda; ganha a porta) | Emenda na ADR 0002 (2026-12-15) |
| D5 | Inferência com resposta JSON que não é objeto (`["a1"]`, `7`): antes estourava `AttributeError` e a rota respondia 500 (achado do CT-168 e do `architecture-guard`) | manter a correção (200 com `assistant_id` nulo); reverter e tratar em outra SPEC | **Manter**: uma linha, já testada, e a resposta mal formatada do LLM deixa de virar erro 500 | Manter a correção (2026-12-15) |

**Custo × benefício das recomendações**: D1 (a) é uma porta pequena, que cobre os quatro grafos com o menor código novo; (b) dá contratos mais explícitos, ao custo de uma porta e um adaptador por fluxo. D2: o dublê sequencial mantém os testes unitários rápidos e sem dependência; o adaptador real fica coberto pelo CT-167. D3: a meta de WMC e MI soma cerca de 2 a 3 h à SPEC, mas é o que tira o chat da lista de hotspots. D4: a emenda evita um documento novo para uma regra que não muda.

## Requisitos

- RNF-43: `src/application` não importa `langgraph`; o orquestrador do chat e da inferência é usado só pela porta da D1, e a troca do orquestrador muda apenas `infrastructure` e `composition.py` (fecha a ressalva do RNF-11).
- RNF-44: depois da SPEC, `chat_with_assistant.py` tem WMC ≤ 50 e MI ≥ 20, e nenhuma função do arquivo passa de complexidade ciclomática 10 ou cognitiva 15.
- O comportamento do chat e da inferência não muda, salvo a correção da D5: mesmas respostas, mesmos eventos de streaming (`delta`, `replace`, `done`), mesmos spans por nó (RF-56), mesmo fallback.

## Critérios de aceite

```gherkin
Cenário: aplicação sem LangGraph
  Dado o código do backend
  Quando scripts/metrics/py_static.py roda
  Então a lista de violações está vazia

Cenário: comportamento preservado
  Dado o conjunto de avaliação nexus-docs e a linha de base atual
  Quando a avaliação roda depois da refatoração
  Então recall, fidelidade, fallback e citações não caem além da tolerância de 0,02

Cenário: streaming preservado
  Dado uma pergunta com resposta e outra sem evidência
  Quando o chat responde em streaming
  Então a sequência de eventos é a mesma de antes, inclusive o replace da validação de citações
```

## Design

- Domínio: `domain/workflow.py` com o `Protocol` `WorkflowEngine` e `END` como constante do domínio.
- Infraestrutura: `infrastructure/langgraph/workflow_engine.py` implementa a porta com o `StateGraph` real; `composition.py` injeta.
- Aplicação: cada nó (`load_conversation_history`, `persist_user_message`, `rewrite_question`, `retrieve_context`, `structural_context`, `rerank_context`, `evaluate_context`, `build_context`, `generate_answer`, `validate_citations`, `fallback_answer`, `persist_assistant_message`) vira função ou classe pequena em `application/services/chat_*.py`; o caso de uso só monta o grafo pela porta e cuida da entrada e da saída.
- `infer_assistant.py` monta o grafo pela mesma porta.

## Impacto arquitetural

Emenda na ADR 0002 (D4). A skill `developing-nexus-code` e o `architecture-guard` deixam de listar a exceção do `langgraph`.

## Checklist transversal

Observabilidade: os spans `chat.<nó>` continuam iguais (CT-171). Auditoria, papéis, mensagens e variáveis de ambiente não mudam.

- Segurança: filtros por `user_groups`, `active` e `PersonalScope`, a `AccessPolicy` e a detecção de prompt injection (`domain/prompt_injection.py`) continuam nos mesmos pontos do fluxo (CT-169 e CT-170).

## Estratégia de testes

| CT | Descrição | Tipo |
|---|---|---|
| CT-166 | contrato da porta: nós em sequência, aresta condicional e `END` | unitário |
| CT-167 | adaptador LangGraph cumpre o mesmo contrato do CT-166 | integração |
| CT-168 | inferência: assistente escolhido, id inválido e resposta fora do formato | unitário |
| CT-169 | chat completo, sem streaming, com as mesmas respostas dos testes atuais | unitário |
| CT-170 | streaming com `delta`, `replace` e `done` na mesma ordem | unitário |
| CT-171 | um span por nó com o mesmo nome | unitário |
| CT-172 | nenhuma violação de camada no `py_static.py` | métrica |
| CT-173 | WMC e MI de `chat_with_assistant.py` dentro do RNF-44 | métrica |
| CT-174 | avaliação sem regressão (tolerância 0,02) | avaliação |
| CT-175 | Chat ponta a ponta na pilha real: resposta com citações em streaming, fallback sem evidência e resumidor; a suíte Playwright como regressão | E2E manual |

## Riscos

- Refatoração grande do arquivo mais sensível: mitigada pelos 80% de mutação do chat, pelo CT-174 e pela entrega em passos (porta primeiro, nós depois).
- A SPEC-024 deve vir antes, para reforçar os testes que protegem esta.

## Estimativa

10 CTs → 0,36 × 10 × 1,75 ≈ 6,3 h; porte **M** pela regra (7 a 10 CTs, sem migração). A meta da D3, se escolhida, tende a levar ao teto da faixa (cerca de 7 h), porque move os 12 nós para serviços.
