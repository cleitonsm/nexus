# Definição de pronto e prevenção de retrabalho

Fonte única destas regras para as skills do Nexus, o modelo de PR (`.github/pull_request_template.md`) e o `CLAUDE.md`.

## Definição de pronto (antes do merge)

- [ ] SPEC aprovada pelo autor antes do código, com as decisões registradas
- [ ] Todos os CTs da SPEC aprovados, **inclusive E2E e manuais**, com o relatório em `docs/qa/relatorios/<data>-spec-0NN/` no mesmo PR
- [ ] CI verde; se tocou o pipeline RAG, avaliação sem regressão além de 0,02 (SPEC-001)
- [ ] Métricas sem regressão (`measuring-nexus-maintainability`): nenhuma violação de camada nova e nenhuma função nova ou alterada acima dos limites
- [ ] Mutação dos módulos de `domain` e `application` alterados na meta (≥ 85% e ≥ 80%)
- [ ] Item Segurança do checklist transversal coberto por CT ou marcado como "não se aplica"
- [ ] Revisão do subagente `architecture-guard` (backend) ou `rag-quality-reviewer` (pipeline RAG) sem item bloqueante
- [ ] SPEC com status "Implementada e validada", índice e documentos atualizados (`verificar_spec.py --fase implementada` OK)
- [ ] Checklist do modelo de PR preenchido; PR com `Closes #NN`

## Exceção

Um CT que não pode rodar antes do merge (dependência externa fora do ar, dado que só o autor tem) é exceção, não fluxo:

1. O autor aprova a exceção por escrito na conversa ou no PR.
2. A SPEC fica "Implementada com ressalva", citando o CT.
3. Uma issue `tipo:validacao` registra o CT pendente, no milestone da release.
4. O PR cita a issue na seção "Exceções".

## Prevenção de retrabalho

Cada linha veio de uma entrega corrigida depois do merge. A SPEC e o PR mostram o item quando ele se aplica.

| Causa encontrada | Entrega | O que fazer antes do merge |
|---|---|---|
| Concorrência nos modelos locais só apareceu na campanha de desempenho | SPEC-001 a 009 | Recurso compartilhado entre requisições tem teste unitário com threads concorrentes |
| O extrator não conhecia "§ 4º-A" nem "Art. 29 -A." | SPEC-012 | Catálogo de variantes de entrada na SPEC e um `subTest` por variante, com dado fictício no formato do real |
| Resumo do evento de auditoria ausente | SPEC-017 | Checklist transversal na SPEC, com um CT para cada item marcado |
| Card de LLM visível em assistente de sistema | SPEC-018 | Matriz papel × tipo de assistente nos testes de visibilidade |
| Workflow só rodou depois do merge | Nexus DevOps | Workflow novo ou alterado roda na própria branch (gatilho `pull_request` ou `workflow_dispatch`) |
| Merge antes da validação manual e E2E | todas as acima | Esta definição de pronto |

Quando uma entrega nova precisar de correção depois do merge, acrescente a linha correspondente aqui na fase F10 (aprendizado), com a causa e a prática.
