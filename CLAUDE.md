# Nexus — guia para o Claude Code

Plataforma RAG corporativa: cada assistente responde só com trechos da própria base, filtrados pelos grupos do usuário. Monólito modular (ADR 0001): backend FastAPI em Clean Architecture, worker de ingestão, frontend Angular 20 + NgRx, PostgreSQL 16, Qdrant e Keycloak via `compose.yaml`.

Toda mudança segue o processo da skill **`conducting-nexus-specs`**: do pedido à release, com um portão em cada fase. Na implementação, a skill **`developing-nexus-code`** traz as regras de camadas, acesso, segurança e qualidade, e a arquitetura em detalhe.

## Comandos

| O quê | Comando |
|---|---|
| Lint (igual ao CI) | `cd backend && ruff check --select F,E9 src tests` |
| Testes unitários backend | `cd backend && python -m unittest discover -s tests/unit` |
| Testes frontend | `cd frontend && npm test` |
| Build frontend | `cd frontend && npm run build` |
| Subir a stack | `docker compose up -d --build` |
| Avaliação do RAG | `scripts/eval.ps1` (PowerShell) ou `scripts/eval.sh` |
| Portão de qualidade local | `scripts/quality-gate.sh [--fidelidade] [conjunto]` |
| Métricas de manutenibilidade | `scripts/metrics/collect.sh [pasta]` e `scripts/metrics/compare.py <base> <nova>` (mutação e cobertura: `scripts/metrics/README.md`) |
| Dívida técnica (SonarQube local) | `SONAR_TOKEN=<token> scripts/metrics/sonar.sh <pasta>` (perfil `qualidade`, ADR 0016) |

## Regras que não se negociam

- SDD: mudança de comportamento entra na SPEC (`docs/especificacao/specs/`) antes do código.
- `src/domain` não importa framework, ORM, Qdrant, LangGraph nem SDK de LLM.
- Toda busca no Qdrant filtra `user_groups` e `active`; todo caso de uso de rota consulta a `AccessPolicy`. Na collection do resumidor, a busca também exige dono e conversa (`PersonalScope`, ADR 0014) e falha fechada sem eles.
- Mudança de esquema = nova migração numerada; migração existente nunca é editada.
- Nunca ler nem gravar `.env`, segredo, token ou documento real. Dados de exemplo são fictícios.
- Merge só com a definição de pronto cumprida: todos os CTs da SPEC, inclusive E2E e manuais, aprovados antes do merge (`.claude/skills/conducting-nexus-specs/reference/definicao-de-pronto.md` e `.github/pull_request_template.md`).

## Automações do projeto

- Hooks (`.claude/settings.json`): `guard.py` bloqueia `.env` e edição de migração existente; `ruff_check.py` roda o ruff do CI após editar `.py`.
- Skills (`.claude/skills/`, espelhadas em `.cursor/skills/`): `conducting-nexus-specs` (processo SDD de ponta a ponta), `developing-nexus-code` (implementação), `measuring-nexus-maintainability` (métricas e comparação com a linha de base), `creating-nexus-migrations <sufixo>` (migração Alembic) e `generating-nexus-integration-tests <cenarios|erros|dados> <alvo>` (prompts de GenAI para testes de integração).
- Subagentes: `architecture-guard` (fronteiras e ADRs) e `rag-quality-reviewer` (pipeline RAG).
- MCP (`.mcp.json`): `context7` (documentação atual), `playwright` (navegador), `postgres` (somente leitura no banco local; ver `.claude/mcp/README.md`).
- Nexus DevOps, GenAI no CI/CD (ADR 0015, proposta): `.github/workflows/nexus-devops.yml`, agente em `scripts/nexus_devops/` e guia em `docs/infraestrutura/nexus-devops.md`. A IA só comenta; nunca bloqueia o pipeline.
