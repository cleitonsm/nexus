---
name: gerando-testes-de-integracao-nexus
description: Gera casos e testes de integração do Nexus a partir de prompts prontos de três tipos — cenários de fluxo (API → PostgreSQL → Qdrant → LLM), erros de autenticação e autorização (401/403/404) e dados de isolamento entre assistentes — e os transforma em testes unittest em backend/tests/integration. Use na fase de testes de uma SPEC (F4) quando ela tiver CTs de integração, ou quando o usuário pedir testes de integração, casos negativos de acesso ou testes de isolamento.
argument-hint: "<cenarios|erros|dados> <endpoint ou fluxo alvo>"
---

# Gerando testes de integração no Nexus

Argumentos: `$ARGUMENTS`. O primeiro termo escolhe o tipo de prompt; o resto é o alvo (ex.: `erros POST /conversations/{id}/chat`).

| Tipo | Gera | Teste de referência |
|---|---|---|
| `cenarios` | fluxo feliz entre API → PostgreSQL → Qdrant → LLM | `test_chat_citations.py` |
| `erros` | casos negativos de autenticação e autorização (401/403/404) | `test_access_control_api.py` |
| `dados` | documentos fictícios disjuntos e pergunta discriminante | `test_assistant_isolation.py` (CT-51) |

Os três se completam: cenários ampliam a cobertura, erros ampliam a diversidade e dados dão repetibilidade. O texto de cada prompt, a saída esperada e o teste que ela originou estão em [reference/prompts.md](reference/prompts.md).

## Passos

1. Leia a SPEC do alvo e os CTs de integração dela. Sem SPEC aprovada, pare: o processo é o da skill `conduzindo-specs-nexus`.
2. Pegue o prompt do tipo pedido em `reference/prompts.md` e preencha os `{{campos}}` com os dados do alvo: endpoint, filtros (`user_groups`, `active`), papéis e códigos de erro.
3. Rode o prompt e gere a lista de casos no formato que ele exige (ID, pré-condição, passos, resultado esperado, justificativa).
4. Revise contra a SPEC: descarte o caso cujo status HTTP ou regra contradiga a especificação e marque o que já existe em `backend/tests/integration`.
5. Escolha o nível de cada caso:
   - API com dublês: `TestClient` com `dependency_overrides` (padrão de `test_chat_citations.py`);
   - pilha real: helpers de `stack_support.py` (`Api`, `token_for`, `FakeLLMServer`, `stack_available`), padrão de `test_assistant_isolation.py`.
6. Escreva com `unittest`: nomes `test_<comportamento>` em inglês, docstring citando CT/RF/RN, `subTest` para matrizes (rota × papel, papel × tipo de assistente) e `addCleanup` para remover o que foi criado. Na pilha real, só o LLM é simulado.
7. Valide: `cd backend && ruff check --select F,E9 src tests`. Na pilha real (fase F7): `docker compose up -d --build` e rode o arquivo. Teste pulado não conta como aprovado; falhou → corrija e repita.

## Regras

- Dados sempre fictícios; nunca documento, token ou `.env` reais.
- Toda busca testada prova o filtro por `user_groups` e `active` (e `PersonalScope` no resumidor).
- Teste de integração que simula tudo vira teste unitário: simule só a fronteira externa (o LLM).
