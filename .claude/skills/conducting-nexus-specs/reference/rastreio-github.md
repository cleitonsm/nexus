# Rastreio no GitHub, CHANGELOG e wiki

Repositório `cleitonsm/nexus`; quadro "Nexus — Roadmap" (projeto 5 do usuário); milestone = release.

## Conteúdo

1. Cartão da SPEC (F0 e F3)
2. Branch e PR (F3 e F8)
3. Fechamento (F9)
4. Release (F10)
5. Como operar sem GraphQL

## 1. Cartão da SPEC

- Modelo de issue `spec` (`.github/ISSUE_TEMPLATE/spec.md`): título `SPEC-0NN — <título>`, rótulos `spec` e `tipo:*`, `area:*`.
- Antes de começar (F3): casos de teste, **horas estimadas** (0,36 × CTs × 1,75), **porte**, milestone da release, item no quadro com Horas estimadas, Porte, Tipo, Área e Status "Em andamento".
- Pedido que ainda não virou SPEC fica com Status "Ideias" ou "Backlog", sem milestone.

```bash
gh api repos/cleitonsm/nexus/issues -X POST -f title="SPEC-0NN — <título>" -F body=@cartao.md \
  -f "labels[]=spec" -f "labels[]=tipo:feature" -F milestone=<número>
```

## 2. Branch e PR

- Branch `feat/spec-0NN-<titulo-curto>` (ou `fix/`, `docs/`) a partir da `main` atualizada.
- Commits no padrão Conventional Commits citando a SPEC: `feat(spec-0NN): ...`, `test(spec-0NN): ...`.
- PR com o modelo `.github/pull_request_template.md` preenchido e `Closes #NN` no corpo.

## 3. Fechamento

Na mesma branch, antes do merge (F9):

- SPEC: status "Implementada e validada em AAAA-MM-DD", com o link do relatório.
- `docs/especificacao/specs/README.md`: status e faixa de requisitos na linha da SPEC.
- `docs/especificacao/estrategia-de-testes.md`: os CTs da SPEC.
- `requisitos-funcionais.md`, `requisitos-nao-funcionais.md`, `regras-de-negocio.md`: os números novos.
- Arquitetura e C4 quando a SPEC muda componentes; skill `developing-nexus-code` (`reference/arquitetura.md`) quando muda rota, porta, fatia ou fluxo.
- `CHANGELOG.md`, seção `[Não lançado]`: uma linha em "Adicionado", "Alterado" ou "Corrigido" com a SPEC e a issue.

Depois do merge:

- Issue: tabela de rastreio (Aprovada, Mesclada, Validada) e **Horas realizadas**; quadro com Status "Concluído", Horas realizadas e Data de entrega.
- Wiki: Status Atual, Validações (link do relatório) e Especificações.

## 4. Release

- Antes: o [checklist de operação](operacao-release.md) cumprido.
- Tag e release pela tela `releases/new?tag=<versão>&target=<sha>` (conferir o Target), com a seção do `CHANGELOG.md` e o esforço da release.
- Relatório de manutenibilidade da release com a skill `measuring-nexus-maintainability`.
- Wiki: Releases e Esforço e Planejamento (horas por release e recálculo do parâmetro por CT).

## 5. Como operar sem GraphQL

Em sessões na nuvem, a API REST (`gh api repos/...`) cobre issues, rótulos, milestones, comentários e PRs; GraphQL, a API de Projects, criação de release e push de tag são recusados. Nesses casos, faça pelo navegador e diga ao autor o que ficou pendente. Na máquina do autor, com o `gh` autenticado, tudo funciona pela linha de comando.
