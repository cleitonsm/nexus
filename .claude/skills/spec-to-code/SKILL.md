---
name: spec-to-code
description: Implementa uma SPEC do Nexus no fluxo SDD — requisitos e critérios primeiro, testes CT-xx em seguida, depois o código, a verificação e a validação completa antes do merge.
disable-model-invocation: true
argument-hint: <SPEC-00N> [item ou comportamento C-xx específico]
---

# Da SPEC ao código (SDD)

Alvo: `$ARGUMENTS`. Siga também a skill `desenvolvedor-nexus`, em especial as seções "Qualidade e manutenibilidade", "Prevenção de retrabalho" e "Definição de pronto".

1. **Ler.** Abra `docs/especificacao/specs/<SPEC>-*.md` e o `<SPEC>-plano-de-implementacao.md`. Extraia requisitos (RF/RNF), regras de negócio, critérios de aceite, decisões (D-x) e comportamentos C-xx no escopo. Se o pedido muda comportamento que a SPEC não descreve, proponha primeiro o ajuste na SPEC e espere confirmação.
2. **Conferir a SPEC contra o retrabalho conhecido.** Antes de planejar, confira se a SPEC tem, quando se aplica: checklist transversal (auditoria, papéis, mensagens ao usuário, observabilidade, `.env.example`) com um CT por item marcado; catálogo de variantes de entrada para parser ou extrator; matriz papel × tipo de assistente para regra de visibilidade; teste de concorrência para recurso compartilhado. O que faltar vira proposta de ajuste na SPEC, e não decisão sua.
3. **Planejar.** Liste em poucas linhas as camadas afetadas (domínio, caso de uso, infra, rota, store NgRx, componente) e os casos CT-xx de `docs/especificacao/estrategia-de-testes.md` que cobrem o escopo; crie CT novos se faltarem. Marque se algum arquivo é hotspot (lista na skill `desenvolvedor-nexus`) e mantenha o acréscimo nele no mínimo.
4. **Testes primeiro.** Escreva os testes unitários em `backend/tests/unit` (`unittest`, dublês existentes, sem banco/Qdrant/modelo/LLM reais) e, no frontend, specs Vitest de reducer, selector e effect. Todo limite ou constante de regra ganha teste no valor exato, um abaixo e um acima; cada variante de entrada do catálogo, um `subTest`. Rode e confirme que falham pelo motivo esperado.
5. **Implementar.** Regra no domínio ou no caso de uso; rota só traduz HTTP; componente só apresenta e despacha action; HTTP no `nexus-api.service.ts` e nos effects. Mudança de esquema → `/new-migration`. Função com complexidade ciclomática ≤ 10 e cognitiva ≤ 15.
6. **Verificar.**
   - `cd backend && ruff check --select F,E9 src tests && python -m unittest discover -s tests/unit`
   - `cd frontend && npm test && npm run build`
   - `scripts/metrics/collect.sh /tmp/metricas` e compare com o último relatório em `docs/qa/relatorios/manutenibilidade/`: nenhuma violação de camada nova, nenhuma função nova acima dos limites.
   - `scripts/metrics/mutate.py` nos módulos de `domain` e `application` alterados (`--alvo`; ver `scripts/metrics/README.md`): ≥ 85% no domínio e ≥ 80% na aplicação, com os sobreviventes equivalentes justificados.
   - Se tocou no pipeline RAG, chame o subagente `rag-quality-reviewer` e rode a avaliação (`scripts/eval.sh`); para o resto do backend, `architecture-guard`.
7. **Validar antes do merge.** Rode todos os CTs da SPEC, inclusive os E2E (Playwright) e os manuais, na pilha Docker, e grave o relatório em `docs/qa/relatorios/<data>-spec-0NN/` na mesma branch. Workflow de CI novo ou alterado roda na própria branch. Só então abra o PR para merge, com o checklist do `.github/pull_request_template.md`.
8. **Fechar.** Marque na SPEC/plano o que foi concluído e resuma: critérios atendidos, CT-xx cobertos, métricas antes e depois dos arquivos tocados, pendências. CT que não pôde rodar antes do merge deixa a SPEC "Implementada com ressalva" e abre uma issue.
