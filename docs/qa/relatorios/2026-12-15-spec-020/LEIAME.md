# Validação da SPEC-020 — 2026-12-15

Rodada por Claude (sessão em nuvem e Linux do computador do autor) sobre a branch `feat/spec-020-medicao-continua`, a partir do commit `fef742c`, com o CI do GitHub Actions no PR #74 e num PR descartável (#75). A SPEC não muda a aplicação: não há etapa de integração, E2E nem avaliação do RAG.

| Etapa | Casos | Resultado |
|---|---|---|
| Testes unitários (Python 3.12, LangGraph substituído pelo dublê) | CT-159 a CT-162, CT-165 e os anteriores | **1139 testes**, OK (1 pulado, o mesmo de antes); falhas de ambiente: nenhuma |
| Job `maintainability` no PR #74 | CT-163, CT-164 | 1º run (`327e9c3`): verde, 2 min 20 s, comentário criado, mas com 3 achados (abaixo). 2º run (`fef742c`): verde, 2 min 33 s, o **mesmo** comentário editado; linha de base "relatório versionado 2026-12-15-7af9e11 (a `main` ainda não tem resultado deste job)"; cobertura 96,0% |
| Bloqueio num PR descartável (#75, fechado) | CT-163 | `import sqlalchemy` em `src/domain` + função com ciclomática 13: job **vermelho** pela violação; a função (13/28) e a mutação (29,7%, meta 80%) só comentadas; job `backend` verde |
| Relatório da release, ensaio | CT-165 | Procedimento da seção 4 da skill `measuring-nexus-maintainability` rodado inteiro (coleta no computador do autor, que tem o `node_modules`; cobertura e mutação inteira na nuvem). Achado 4 corrigido; resultado em [`ct165/comparacao.md`](ct165/comparacao.md) |
| Perfil `qualidade` (SonarQube) | CT-200 | **Pendente**: precisa do Docker do autor e de um token criado por ele. Roteiro: `scripts/validation/spec-020.ps1` |
| Métricas | — | Sem violação nova; nenhuma função de produção mudou; `scripts/metrics` fora da contagem de produção |

## CT-165: números do ensaio

Os mesmos da linha de base de hoje, como esperado (a SPEC não toca `src/`):

| Medida | Linha de base 7af9e11 | Ensaio fef742c |
|---|---|---|
| Cobertura de domínio + aplicação | 96,0% | 96,0% (1138 testes no `covmap`) |
| Mutação `src/domain` | 78,8% de 1388 | 78,8% de 1388 (614 s) |
| Mutação `src/application` | 72,5% de 1599 | 72,5% de 1599 (455 s) |
| Violações de camada | 2 backend (LangGraph) + 2 frontend | as mesmas, listadas como exceções conhecidas |
| Processo | 24 PRs | 26 PRs (+ #70 e #71), 20 SPECs, 264 commits na `main` |

As duas camadas seguem abaixo da meta de mutação (85% e 80%); o comparador comenta e não bloqueia (D3). A correção é a SPEC-021.

O ensaio **não** foi gravado em `docs/qa/relatorios/manutenibilidade/`: lá ele viraria a linha de base mais recente. O relatório da release sai no PR da release (F10).

## Achados

1. **`process.py` falhava no checkout do PR** (1º run do #74). O `actions/checkout` não cria a `main` local e o script fazia `git log main`. Correção: `main_ref()` usa `main`, depois `origin/main`, e falha com a dica `git fetch origin main`. Teste: `test_metrics_process.py` (3 casos).
2. **O comentário não avisava que o processo não foi medido.** Com o passo de processo falhando, o comentário dizia "sem regressão" sem ressalva. Correção: aviso para backend, frontend ou processo ausentes. Teste: `ReportTest`.
3. **A linha de base aparecia como "base".** Correção: `--rotulo-base`, preenchido pelo job com a origem (artefato da `main` ou relatório versionado). Teste: `ReportTest`.
4. **Na release a mutação não era comparada** (CT-165). O procedimento grava `mutacao-dominio.json` e `mutacao-aplicacao.json`, e o `compare.py` só lia o `mutacao.json` dos PRs: a seção de mutação sumia sem aviso. Correção: o comparador lê os dois arquivos da release, mostra o score de cada camada com o anterior e comenta quando fica abaixo da meta ou cai mais de 2 pontos. Nunca bloqueia (D3). Teste: `MutationTest.test_release_compares_mutation_by_layer` (5 subcasos, inclusive a queda de 2,0 tolerada e a de 2,1 comentada).

Os quatro foram corrigidos antes do merge: é o processo funcionando.

## Pendências

- **CT-200** (SonarQube no Docker do autor). O primeiro acesso ao SonarQube pede a troca da senha `admin`, e o token de análise é criado pelo autor: os dois são decisões e segredos dele. Depois de rodar `scripts/validation/spec-020.ps1`, o resultado entra em `ct200/` e esta tabela é atualizada. Até lá a SPEC não pode ir para "Implementada e validada" nem o PR #74 sair do rascunho.
