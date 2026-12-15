# Modelo de relatório de validação

Pasta: `docs/qa/relatorios/AAAA-MM-DD-spec-0NN/` com `LEIAME.md` (a análise) e os logs de cada etapa. Para rodar etapas no Docker do computador do autor, siga o padrão dos scripts de `scripts/validation/` (um log por etapa, `ETAPA.txt` durante a execução e `FIM.txt` no fim). `*.log` está no `.gitignore`: versione com `git add -f`.

````markdown
# Validação da SPEC-0NN no Docker — AAAA-MM-DD

<Quem rodou, sobre qual commit, com qual pilha.>

| Etapa | Casos | Resultado |
|---|---|---|
| Testes unitários no container | CT-... e os anteriores | **N testes**; falhas conhecidas de ambiente: <listar ou "nenhuma"> |
| Integração (PostgreSQL 16, Qdrant, Keycloak reais) | CT-... | N de N, nenhum pulado |
| Vitest e build | CT-... | |
| E2E (Playwright) | CT-... | |
| Manuais | CT-... | <passos do roteiro e capturas> |
| Avaliação (se tocou o RAG) | CT-... | sem regressão além de 0,02 contra a linha de base |
| Métricas | — | `measuring-nexus-maintainability`: sem violação nova; funções acima dos limites: <nenhuma ou lista> |

## Achados

<Cada achado: o que aconteceu, a causa, a correção e o teste novo que o cobre. Achado corrigido antes do merge é o processo funcionando.>

## Pendências

<CT que não pôde rodar: por quê, issue aberta e status da SPEC "Implementada com ressalva". Vazio é o normal.>
````

Teste pulado não conta como aprovado.
