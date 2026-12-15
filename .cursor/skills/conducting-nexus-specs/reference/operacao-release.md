# Operação da release (F10)

Checklist para levar uma release à pilha em uso (o ambiente Docker do autor). Copie e marque; registre o resultado no relatório da release em `docs/qa/relatorios/`.

```
Release vX.Y.Z:
- [ ] 1. Backup antes de implantar
- [ ] 2. Migrações conferidas (upgrade e downgrade)
- [ ] 3. Implantação com healthchecks
- [ ] 4. Teste de fumaça
- [ ] 5. Observabilidade conferida
- [ ] 6. Plano de rollback anotado
- [ ] 7. Release e relatório publicados
```

1. **Backup**: `docker compose --profile backup run --rm backup backup.sh`. Anote a pasta gerada (o nome dentro de `BACKUP_PATH`); é o ponto de retorno. Detalhes: `docs/infraestrutura/backup-e-restauracao.md`.
2. **Migrações**: liste as migrações novas desde a release anterior. Cada uma passou no `test_migrations` (sobe e desce) na validação da SPEC dela; migração sem `downgrade` simétrico bloqueia a release.
3. **Implantação**: na tag da release, `docker compose up -d --build --wait`. A API aplica as migrações na subida; todo serviço tem de ficar `healthy`.
4. **Fumaça**: entrar com um usuário do realm, abrir um assistente, ver os documentos `indexado`, fazer uma pergunta com citação e uma fora da base (fallback). Para o RAG, a avaliação do assistente piloto sem regressão além de 0,02.
5. **Observabilidade**: `/metrics` responde e os contadores de chat e de ingestão sobem com o teste de fumaça; com o perfil `observabilidade`, o trace da pergunta aparece completo. Detalhes: `docs/infraestrutura/observabilidade.md`.
6. **Rollback**: falhou a fumaça ou a observabilidade → volte à tag anterior (`git checkout <tag anterior>` e `docker compose up -d --build --wait`). Se a release tinha migração, restaure o backup do passo 1 (`docker compose --profile backup run --rm backup restore.sh <pasta> --yes`, com o procedimento de restauração do mesmo documento). Abra issue `bug` com a causa: é uma falha de mudança e vai para a tabela de prevenção de retrabalho.
7. **Publicação**: tag e release ([rastreio](rastreio-github.md#4-release)), seção do `CHANGELOG.md`, relatório de manutenibilidade da release com mutação e SonarQube (`measuring-nexus-maintainability`, seção 4) e a wiki.
