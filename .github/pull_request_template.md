## O que muda

<!-- uma ou duas frases; SPEC e issue: "Closes #NN" -->

**SPEC**: <!-- SPEC-0NN -->

## Definição de pronto (antes do merge)

Fonte: `.claude/skills/conducting-nexus-specs/reference/definicao-de-pronto.md` (skill `conducting-nexus-specs`, fases F6 a F9).

- [ ] Todos os CTs da SPEC aprovados, inclusive os E2E e os manuais; relatório em `docs/qa/relatorios/<data>-spec-0NN/` neste PR
- [ ] CI verde; pipeline RAG alterado → avaliação sem regressão além de 0,02
- [ ] `scripts/metrics/collect.sh` + `comparar_com_linha_de_base.py` (skill `measuring-nexus-maintainability`): sem regressão
- [ ] Mutação dos módulos de `domain`/`application` alterados: ≥ 85% (domínio) e ≥ 80% (aplicação)
- [ ] Limites e constantes novos com teste no valor exato, um abaixo e um acima
- [ ] Workflow de CI novo ou alterado rodou nesta branch
- [ ] `architecture-guard` ou `rag-quality-reviewer` sem item bloqueante

## Checklist transversal (marque o que se aplica e cite o CT)

- [ ] Segurança: acesso, entrada não confiável, prompt injection, segredos e dependências
- [ ] Auditoria: evento e resumo legível
- [ ] Papéis: matriz administrador / curador / usuário × assistente comum / de sistema
- [ ] Mensagens ao usuário e tradução
- [ ] Observabilidade: logs e spans sem token, chave nem texto de documento
- [ ] Variável nova em `.env.example` e `docs/infraestrutura/variaveis-ambiente.md`
- [ ] Recurso compartilhado entre requisições com teste de concorrência
- [ ] Parser ou extrator com catálogo de variantes de entrada testado

## Exceções

<!-- CT que não pôde rodar antes do merge → SPEC "Implementada com ressalva" e issue aberta -->
