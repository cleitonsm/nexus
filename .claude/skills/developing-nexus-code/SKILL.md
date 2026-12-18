---
name: developing-nexus-code
description: Implementa e altera código do Nexus (FastAPI em Clean Architecture, worker de ingestão, RAG com Qdrant e LangGraph, PostgreSQL, Keycloak, Angular 20 com NgRx) dentro das regras de camadas, acesso, segurança e qualidade do projeto. Use ao criar ou alterar caso de uso, entidade de domínio, porta, repositório, gateway, rota, ingestão, chat, fatia NgRx, componente ou teste no repositório Nexus, inclusive na fase de implementação de uma SPEC.
---

# Desenvolvendo no Nexus

Implementação é a fase F5 do processo; a skill `conducting-nexus-specs` cuida das fases antes e depois dela. Sem SPEC aprovada para uma mudança de comportamento, pare e acione aquela skill.

## Regras que não se negociam

- **RAG fiel à base:** cada assistente representa uma área e responde só com trechos da própria base, filtrados pelos grupos do usuário. Sem evidência suficiente (nota mínima do reranker), a resposta é o fallback explícito de limite de conhecimento, **sem chamar o LLM**.
- **Camadas (ADR 0002):** `api` → `application` → `domain`; `infrastructure` implementa as portas do domínio e a composição fica em `infrastructure/composition.py`. `domain` não importa FastAPI, SQLAlchemy, Qdrant, LangGraph, sentence-transformers, httpx nem SDK de LLM. `application` não importa `infrastructure` nem `api`. Não há exceção: o chat e a inferência montam seus grafos pela porta `WorkflowEngine` do domínio, e só `infrastructure/langgraph` importa o `langgraph` (SPEC-021, emenda da ADR 0002). Fluxo novo usa a mesma porta.
- **Acesso (ADR 0008):** todo caso de uso chamado por rota recebe o `AuthenticatedUser` e consulta a `AccessPolicy`; conversas são privadas, inclusive para administradores; ação administrativa ou de curadoria gera evento de auditoria.
- **Qdrant (ADR 0003/0006):** toda busca passa `user_groups` e filtra `active ≠ false` pelo alias `assistant_{id}`; na collection do resumidor, também `PersonalScope` (ADR 0014), falhando fechado sem ele. Todo trecho gravado leva `assistant_id`, `document_id`, `chunk_index`, `source_name`, `content_hash`, seção, página, modelo, `allowed_groups` e `active`.
- **Segredos:** nunca leia nem grave `.env`, chave, token ou documento real; dados de exemplo são fictícios. Chave de LLM (SPEC-013) só como ciphertext, decifrada em memória na chamada; endpoint, UI, log, auditoria, `repr` e erro 422 nunca a devolvem (só `key_configured`); trocar o destino (URL) de uma credencial exige chave nova. Logs e spans sem texto integral de documento.
- **Esquema (ADR 0011):** mudança de esquema só por migração nova (`creating-nexus-migrations`); migração existente nunca é editada.
- **Sem dependência nova** sem decisão registrada numa SPEC ou ADR.

## Como implementar

1. Leia a SPEC, o plano e os CTs do pacote. Os testes do pacote já devem existir e falhar (fase F4).
2. Regra de negócio no domínio ou no caso de uso; a rota só traduz HTTP (schema Pydantic → caso de uso → DTO; erro como `{detail, code}` de `api/error_codes.py`).
3. Caso de uso: `Input` em dataclass frozen, método `execute`, retorno em DTO. Domínio: `dataclass(frozen=True, slots=True)`, `Protocol` para portas e `DomainValidationError` para invariantes.
4. Reutilize as portas existentes (`AssistantRepository`, `DocumentRepository`, `ConversationRepository`, `EmbeddingGateway`, `VectorStoreGateway`, `LLMGateway`, `IngestionJobQueue`, `AuditLogRepository`, `Tracer`) e os dublês (`chat_doubles.py`, `access_doubles.py`, `ingestion_doubles.py`, `operations_doubles.py`); adaptador novo implementa o `Protocol` existente.
5. Frontend: componente só apresenta e despacha action; HTTP fica no serviço da fatia (`core/services/<fatia>-api.service.ts`) e nos effects; funcionalidade nova ganha fatia própria em `store/<fatia>/`, com os nomes públicos reexportados por `store/index.ts` (SPEC-022); seletor que lê outra fatia usa `createFeatureSelector` local, sem importar `store/index.ts`.
6. Variável de ambiente nova vai para `.env.example` e `docs/infraestrutura/variaveis-ambiente.md`.
7. Type hints, funções pequenas, sem `print`. Testes com `unittest` (backend) e Vitest (frontend), sem framework novo.
8. Rode os testes do pacote até ficarem verdes e faça um commit `feat(spec-0NN): ...` por pacote.

## Limites de qualidade

- Função nova ou alterada: complexidade ciclomática ≤ 10 e cognitiva ≤ 15. Função que já passa disso não cresce: extraia antes de acrescentar ramo.
- Classe nova: WMC ≤ 50. Caso de uso acima disso, como o do chat, não ganha método novo; a etapa nova vai para um serviço em `application/services`.
- Hotspots (arquivos com muita mudança e muita complexidade): acrescente só o mínimo e não reorganize fora da SPEC. A lista atual sai da consulta da linha de base em `measuring-nexus-maintainability`.
- Frontend: `core` não importa `shared`, exceto `shared/models`; `shared` não importa `features`, `pages` nem `shell`.
- Todo limite ou constante de regra (tamanho máximo, teto, nota mínima, tentativas) tem teste no valor exato, um abaixo e um acima.
- Módulo de `domain` ou `application` alterado mantém a mutação na meta (≥ 85% e ≥ 80%) e a cobertura de domínio + aplicação ≥ 80% (RNF-30).

A conferência desses limites é a fase F6, com a skill `measuring-nexus-maintainability`.

## Decisão que não é sua

Tamanho, limite, formato, fallback e comportamento visível ao usuário são do autor. Pare, entregue o que já está fechado e leve a questão para a tabela de decisões da SPEC, com opções, recomendação e impacto. Em conflito entre README/ADR e o código, siga o código e registre o conflito na entrega, sem refatorar fora do escopo.

## Referências

- [reference/arquitetura.md](reference/arquitetura.md): componentes, fluxos (chat, ingestão, resumidor, acesso, LLM), tecnologias por camada e ADRs vigentes
- [Definição de pronto e prevenção de retrabalho](../conducting-nexus-specs/reference/definicao-de-pronto.md)
