---
name: conducting-nexus-specs
description: Conduz uma mudança do Nexus pelo processo SDD completo, do pedido à release — cartão, SPEC, decisões do autor, plano, testes primeiro, implementação, verificação, validação antes do merge, PR, fechamento e medição — e cobra cada portão. Use ao planejar, especificar, implementar, validar ou entregar funcionalidade, correção ou refatoração no Nexus, quando o usuário citar SPEC, SDD, issue, plano, release ou definição de pronto, ou pedir para retomar uma SPEC em andamento.
argument-hint: "[SPEC-0NN | issue #NN | descrição do pedido]"
---

# Conduzindo SPECs no Nexus

Esta skill é a dona do processo. As outras skills executam partes dele: `developing-nexus-code` (código), `creating-nexus-migrations` (esquema), `generating-nexus-integration-tests` (testes de integração) e `measuring-nexus-maintainability` (métricas). Alvo: `$ARGUMENTS`.

## Postura

O processo existe porque pular etapa saiu caro: das 12 primeiras entregas, 5 voltaram para correção depois do merge, todas por validação feita tarde ([definição de pronto](reference/definicao-de-pronto.md)). Por isso:

- **Anuncie a fase.** Ao começar ou retomar, diga em uma linha em que fase a mudança está, o que fecha essa fase e qual é o próximo portão.
- **Não pule portão.** Se o pedido pular uma etapa ("já implementa", "faz o merge e valida depois"), diga em uma frase qual portão fica para trás e o custo, e ofereça o caminho mais curto que o cumpre. Se o autor insistir, registre a exceção como manda a definição de pronto. Nunca pule em silêncio.
- **Decisão humana é do autor.** Tamanho, limite, formato, fallback e comportamento visível vão para a tabela de decisões com uma recomendação. Pare e espere a escolha.
- **Prove com artefato.** Uma fase só termina quando o artefato dela existe: arquivo, status, relatório, PR ou issue. "Feito" sem artefato não conta.
- **Ensine pelo porquê.** Ao cobrar um portão, cite a linha da tabela de prevenção de retrabalho que ele evita.

## Em que fase está?

| Sinal encontrado | Fase |
|---|---|
| Só um pedido ou uma issue, sem arquivo de SPEC | F0 |
| SPEC com status Rascunho ou Em revisão | F1 ou F2 |
| SPEC Aprovada, sem branch nem plano | F3 |
| Branch `feat/spec-0NN-*` sem os testes dos CTs | F4 |
| Testes escritos e vermelhos, ou código incompleto | F5 |
| Código pronto, falta passar na verificação | F6 |
| Verificação verde, sem relatório em `docs/qa/relatorios/<data>-spec-0NN/` | F7 |
| Relatório completo, sem PR | F8 |
| PR aberto ou mesclado, SPEC ainda não "Implementada e validada" ou issue sem horas realizadas | F9 |
| Milestone completo, sem release ou sem relatório de manutenibilidade | F10 |

## Fases e portões

Copie e marque esta lista na conversa:

```
Andamento da SPEC-0NN:
- [ ] F0 Entrada: pedido classificado e cartão criado
- [ ] F1 Rascunho: SPEC pelo modelo, verificar_spec OK (rascunho)
- [ ] F2 Decisões: autor escolheu D1..Dn; SPEC Aprovada; verificar_spec OK (aprovada)
- [ ] F3 Planejamento: plano (M/G), estimativa e branch
- [ ] F4 Testes primeiro: CTs automatizáveis escritos e vermelhos pelo motivo certo
- [ ] F5 Implementação: código pela skill developing-nexus-code
- [ ] F6 Verificação: ciclo verificar → corrigir → repetir até verde
- [ ] F7 Validação: todos os CTs, inclusive E2E e manuais; relatório gravado
- [ ] F8 PR: modelo preenchido, Closes #NN, CI verde
- [ ] F9 Fechamento: SPEC Implementada e validada, documentos, issue com horas
- [ ] F10 Release e aprendizado: operação, release, métricas da release, lições na tabela
```

**F0 Entrada.** Classifique o pedido pelo tipo de manutenção do SWEBOK e registre-o no cartão: perfectiva (comportamento novo ou alterado) → SPEC; corretiva (defeito) → issue `bug` e, se mudar regra, SPEC; adaptativa (ambiente, dependência, versão) → SPEC se mudar comportamento, senão PR `chore/`; preventiva (refatoração com metas mensuráveis) → SPEC; só documentação → PR `docs/` direto. Crie o cartão ([rastreio](reference/rastreio-github.md#1-cartão-da-spec)). Portão: cartão existe ou o autor dispensou.

**F1 Rascunho.** Rode `python3 .claude/skills/conducting-nexus-specs/scripts/proximos_ids.py` e escreva a SPEC pelo [modelo](reference/modelo-spec.md). Leia o código atual antes de escrever o contexto, com arquivos e números. Cada requisito tem de ser claro, testável (tem CT), necessário e rastreável. Preencha o checklist transversal, inclusive Segurança; para parser, o catálogo de variantes; para tela com regra de visibilidade, a matriz de papéis. Decisão que cruza SPECs ou traz dependência nova ganha uma ADR **Proposta** ([modelo de ADR](reference/modelo-adr.md)). Portão: `python3 .claude/skills/conducting-nexus-specs/scripts/verificar_spec.py <SPEC>` sem erro. Com erro, corrija e rode de novo.

**F2 Decisões.** Apresente ao autor cada decisão com as opções, a recomendação e o impacto, e **pare**. Cada recomendação traz o custo × benefício das opções. Registre a escolha na coluna "Escolha", com a data e o responsável no status ("Aprovada em AAAA-MM-DD por ..."); a ADR da SPEC, se houver, passa a **Aceita**. Inclua a linha no índice `docs/especificacao/specs/README.md`. Portão: `verificar_spec.py <SPEC> --fase aprovada` sem erro.

**F3 Planejamento.** Porte M ou G, ou com migração: escreva o plano pelo [modelo de plano](reference/modelo-plano.md). Atualize o cartão com as horas estimadas, o porte, o milestone e o quadro; crie a branch `feat/spec-0NN-<titulo>`. Marque os hotspots que a SPEC toca (`measuring-nexus-maintainability`, consulta da linha de base). Portão: plano (ou SPEC P) com pacotes e CTs; cartão com estimativa.

**F4 Testes primeiro.** Escreva os testes dos CTs automatizáveis: unitários em `backend/tests/unit`, Vitest no frontend, integração com `generating-nexus-integration-tests`. Todo limite tem teste no valor exato, um abaixo e um acima; cada variante do catálogo, um `subTest`. Rode e confirme que falham pelo motivo esperado. Portão: testes vermelhos pelo motivo certo.

**F5 Implementação.** Siga `developing-nexus-code`; mudança de esquema por `creating-nexus-migrations`. Um pacote do plano por vez, com commit `feat(spec-0NN): ...`. Comportamento que a SPEC não descreve → volte a F2 com a proposta de ajuste.

**F6 Verificação.** Ciclo: rode tudo → corrija → repita até verde.
1. `cd backend && ruff check --select F,E9 src tests && python -m unittest discover -s tests/unit`
2. `cd frontend && npm test && npm run build`
3. Métricas e mutação dos módulos alterados pela skill `measuring-nexus-maintainability`
4. Subagente `architecture-guard` (backend) e, se tocou o RAG, `rag-quality-reviewer` e `scripts/eval.sh`

Portão: tudo verde e nenhum item bloqueante.

**F7 Validação antes do merge.** Rode na pilha Docker todos os CTs, inclusive integração, E2E e manuais, e grave o relatório pelo [modelo](reference/modelo-relatorio-validacao.md). Achado → volte a F5 e acrescente o teste que o pega. Portão: relatório com todos os CTs aprovados, ou exceção registrada como manda a [definição de pronto](reference/definicao-de-pronto.md#exceção).

**F8 PR.** Abra com o modelo `.github/pull_request_template.md` preenchido e `Closes #NN`. Portão: CI verde e checklist completo.

**F9 Fechamento.** Atualize a SPEC, o índice, a estratégia de testes, os requisitos, a arquitetura, a skill e o `CHANGELOG.md` ([rastreio](reference/rastreio-github.md#3-fechamento)). Portão: `verificar_spec.py <SPEC> --fase implementada` sem erro, merge feito e issue com as horas realizadas.

**F10 Release e aprendizado.** Com o milestone completo, siga o [checklist de operação](reference/operacao-release.md): backup, migrações, implantação com healthchecks, fumaça, observabilidade e rollback anotado. Depois, release, relatório de manutenibilidade comparado com o anterior e wiki. Se alguma entrega precisou de correção depois do merge, acrescente a causa e a prática na tabela de [prevenção de retrabalho](reference/definicao-de-pronto.md#prevenção-de-retrabalho). Portão: operação registrada, release publicada e relatório versionado.

## Referências

- [reference/modelo-spec.md](reference/modelo-spec.md): modelo de SPEC com o checklist transversal
- [reference/modelo-plano.md](reference/modelo-plano.md): modelo de plano com a validação antes do merge
- [reference/modelo-relatorio-validacao.md](reference/modelo-relatorio-validacao.md): modelo do `LEIAME.md` de validação
- [reference/definicao-de-pronto.md](reference/definicao-de-pronto.md): definição de pronto, exceção e prevenção de retrabalho
- [reference/rastreio-github.md](reference/rastreio-github.md): issue, quadro, PR, CHANGELOG, wiki e release
- [reference/modelo-adr.md](reference/modelo-adr.md): quando e como escrever uma ADR
- [reference/operacao-release.md](reference/operacao-release.md): checklist de implantação, fumaça, observabilidade e rollback
- [reference/swebok.md](reference/swebok.md): áreas do SWEBOK 4.0 mapeadas para as fases e os artefatos
- `scripts/proximos_ids.py`: execute para obter os próximos números livres
- `scripts/verificar_spec.py`: execute para conferir a SPEC na fase (`--fase rascunho|aprovada|implementada`)
