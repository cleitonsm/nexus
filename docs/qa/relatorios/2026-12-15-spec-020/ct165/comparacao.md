<!-- nexus-maintainability -->
## Manutenibilidade (SPEC-020)

**Resultado**: ⚠️ sem bloqueio, com comentários. Linha de base: `relatório 2026-12-15-7af9e11`.

Cobertura de domínio + aplicação: **96.0%** (mínimo 80%).

### Comentários

- mutação abaixo da meta: `src/domain/` 78.8% (meta 85%); sobreviventes em `mutacao-dominio.json`
- mutação abaixo da meta: `src/application/` 72.5% (meta 80%); sobreviventes em `mutacao-aplicacao.json`

### Mutação

- `src/domain/`: 78.8% (antes 78.8%; meta 85%)
- `src/application/`: 72.5% (antes 72.5%; meta 80%)

### Exceções conhecidas (presentes na linha de base)

- `src.application.use_cases.chat_with_assistant` → `langgraph`
- `src.application.use_cases.infer_assistant` → `langgraph`
- `src/app/core/services/nexus-api.service.ts` → `src/app/shared/assistants/assistant-profile.ts`
- `src/app/core/services/nexus-api.service.ts` → `src/app/shared/chat/chat-stream.ts`

Regras: bloqueia violação nova, cobertura < 80% e função > 20 de ciclomática; comenta função > 10 (ciclomática) ou > 15 (cognitiva). Como corrigir: skill `measuring-nexus-maintainability`.
