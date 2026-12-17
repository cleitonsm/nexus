# Validacao da SPEC-023 - 2026-12-17

Commit: 7f8bfa2a (feat/spec-023-hotspots-do-backend). Falhas: 3.

| Etapa | Resultado | Duracao | Log |
|---|---|---|---|
| Reconstrucao de backend e worker | OK | 0.2 min | 00-build.log |
| CT-185 e CT-187 testes unitarios do backend no container | FALHA (1) | 0.4 min | 01-unitarios.log |
| CT-186 integracao test_*_storage.py no PostgreSQL 16 | OK | 1.8 min | 02-integracao-test__storage.log |
| CT-186 integracao test_*_api.py no PostgreSQL 16 | OK | 0.2 min | 02-integracao-test__api.log |
| CT-186 integracao test_api_routes.py no PostgreSQL 16 | OK | 0.1 min | 02-integracao-test_api_routes.log |
| CT-186 integracao test_migrations.py no PostgreSQL 16 | OK | 0.4 min | 02-integracao-test_migrations.log |
| CT-186 integracao test_consistency_check.py no PostgreSQL 16 | OK | 0.2 min | 02-integracao-test_consistency_check.log |
| CT-186 integracao test_chat_citations.py no PostgreSQL 16 | OK | 0.1 min | 02-integracao-test_chat_citations.log |
| Avaliacao nexus-docs | OK | 4.4 min | 03-avaliacao-nexus-docs.log |
| Avaliacao nexus-docs-ampliado | OK | 11.9 min | 03-avaliacao-nexus-docs-ampliado.log |
| Avaliacao normativo-ficticio | FALHA (1) | 2.8 min | 03-avaliacao-normativo-ficticio.log |
| Regressao Playwright (suite completa) | FALHA (1) | 2.9 min | 04-e2e.log |
