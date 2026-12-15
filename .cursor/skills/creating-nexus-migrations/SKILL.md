---
name: creating-nexus-migrations
description: Cria a próxima migração Alembic numerada do Nexus (ADR 0011), com upgrade e downgrade simétricos, e sincroniza o model SQLAlchemy e os repositórios. Use quando uma SPEC aprovada muda o esquema do PostgreSQL (tabela, coluna, índice, restrição ou dado de sistema) ou o usuário pedir uma migração nova.
argument-hint: "<sufixo_em_snake_case> [o que muda no esquema]"
---

# Criando migrações no Nexus

Argumentos: `$ARGUMENTS`. O primeiro termo é o sufixo em snake_case (ex.: `feedback_tags`); o resto descreve a mudança. Migração existente nunca é editada: o hook `guard.py` bloqueia a edição.

Pré-condição: a SPEC que pede a mudança está aprovada e cita a migração no design (`conducting-nexus-specs`, fase F2).

Copie e marque:

```
- [ ] 1. Número e cabeça calculados
- [ ] 2. Arquivo da migração criado
- [ ] 3. models.py e repositórios sincronizados
- [ ] 4. Entidade ou DTO conferidos com a SPEC
- [ ] 5. Validação verde
```

1. **Número.** Liste `backend/src/infrastructure/database/alembic/versions/`. Próximo número = maior prefixo + 1, com 4 dígitos. `down_revision` = id completo da última revisão (ex.: `0013_document_summarizer`). Duas cabeças: pare e avise o autor.
2. **Arquivo** `NNNN_<sufixo>.py`, no padrão das anteriores:
   - docstring em português com o motivo, a SPEC de origem, `Revision ID: NNNN_<sufixo>` e `Revises: <anterior>`;
   - `from __future__ import annotations`, `import sqlalchemy as sa`, `from alembic import op`;
   - `revision = "NNNN_<sufixo>"`, `down_revision = "<id completo da anterior>"`, `branch_labels = None`, `depends_on = None`;
   - `upgrade()` e `downgrade()` completos e simétricos. Coluna nova `NOT NULL` em tabela com dados precisa de `server_default`.
3. **Sincronizar** `backend/src/infrastructure/database/models.py` e os repositórios ou mapeamentos afetados.
4. **Conferir** que a entidade ou o DTO existe e que a SPEC descreve a mudança.
5. **Validar:** `cd backend && ruff check --select F,E9 src && python -m unittest discover -s tests/unit`. Na validação da SPEC (F7), suba a pilha (`docker compose up -d --build backend worker`, que aplica as migrações) e rode o teste de migrações em `backend/tests/integration` (`test_migrations`). Falhou → corrija e repita.
