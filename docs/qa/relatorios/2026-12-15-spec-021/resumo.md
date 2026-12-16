# Validacao da SPEC-021 - 2026-12-15

Commit: f3763c5 (feat/spec-021-langgraph-atras-de-porta). Falhas: 4.

| Etapa | Resultado | Duracao | Log |
|---|---|---|---|
| Reconstrucao de backend e worker | FALHA (1) | 1.5 min | 00-build.log |
| Testes unitarios do backend no container | FALHA (1) | 1.1 min | 01-unitarios.log |
| CT-167 e CT-169 a CT-171 com o LangGraph real | OK | 0.2 min | 02-langgraph-real.log |
| CT-174 avaliacao nexus-docs | FALHA (1) | 6.8 min | 03-avaliacao-nexus-docs.log |
| CT-174 avaliacao nexus-docs-ampliado | OK | 11.4 min | 03-avaliacao-nexus-docs-ampliado.log |
| CT-174 avaliacao normativo-ficticio | OK | 2.6 min | 03-avaliacao-normativo-ficticio.log |
| Regressao Playwright (suite completa) | FALHA (1) | 2.1 min | 04-e2e.log |
