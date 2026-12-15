# ADR 0002: Clean Architecture com FastAPI

## Status

Aceita.

## Contexto

O backend precisa integrar API HTTP, banco relacional, vector store, embeddings, LLM e fluxo
conversacional. Sem separação de responsabilidades, testes e trocas de implementação ficam
caros rapidamente.

## Decisão

Usar FastAPI na camada de API e organizar o backend em `domain`, `application`,
`infrastructure` e `api`.

## Consequências

- Casos de uso devem depender de interfaces do domínio ou da aplicação.
- Adapters de PostgreSQL, Qdrant, LangGraph e LLM ficam na infraestrutura.
- Testes unitários podem cobrir regras sem subir serviços externos.
- A API deve traduzir HTTP para casos de uso, sem concentrar regra de negócio.

## Emenda (2026-12-15, SPEC-021)

**Orquestração de fluxos atrás de uma porta.** Desde o MVP, o chat e a inferência do assistente importavam o `langgraph` na camada de aplicação, exceção registrada no RNF-11. A partir da SPEC-021:

- O domínio define a porta `WorkflowEngine` (`domain/workflow.py`), com o contrato que os fluxos usam: nós, arestas, arestas condicionais, ponto de entrada, `compile` e `invoke`. O nó devolve as chaves que mudam e elas se juntam ao estado.
- O adaptador LangGraph (`infrastructure/langgraph/workflow_engine.py`) é o único módulo que importa o `langgraph`; `composition.py` o injeta nas rotas.
- Os testes unitários usam um dublê sequencial com o mesmo contrato; o adaptador real cumpre o mesmo contrato nos testes de integração.
- A regra de camadas não muda: ela agora vale sem exceção. Trocar o orquestrador muda só a infraestrutura e a composição (RNF-11, sem ressalva).
