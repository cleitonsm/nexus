# Validação da SPEC-024 — 2026-12-16

Rodada por Claude na nuvem, na branch `feat/spec-024-testes-de-fronteira` (commit `963285b`), com o CI do GitHub Actions no PR. A SPEC só acrescenta testes e uma opção no `mutate.py`: nenhum arquivo de `backend/src`, `frontend` ou da imagem Docker mudou, e nenhum CT é de integração, E2E ou manual. Por isso a pilha Docker não foi usada.

| Etapa | Casos | Resultado |
|---|---|---|
| Testes unitários (sem o `langgraph`) | CT-192 a CT-197 e os anteriores | **1211 testes**, OK (1 pulado, o de sempre); os 4 módulos novos somam 41 testes |
| Lint do CI | — | `ruff check --select F,E9 src tests`: sem erro |
| Mutação do domínio | CT-198 | **92,4%** (meta 85%): 1282 de 1388 mortos; antes 78,8% |
| Mutação da aplicação | CT-199 | **88,3%** (meta 80%): 1420 de 1609 mortos; antes 74,3% |
| Cobertura domínio + aplicação | RNF-30 | 97,3% (antes 96,6%) |
| Código de produção | RNF-47 | `git diff main -- backend/src` vazio |

Linha de base "antes": medição de 2026-12-16 sobre a `main` em `5d01105`, logo depois da SPEC-021 ([`antes-mutacao-dominio.json`](antes-mutacao-dominio.json), [`antes-mutacao-aplicacao.json`](antes-mutacao-aplicacao.json)). Os números do contexto da SPEC (72,5% na aplicação) são de 2026-12-15, antes da SPEC-021.

## De onde veio o ganho

| Camada | Mutantes mortos a mais | Pela regra de registros imutáveis | Por testes de fronteira e comportamento |
|---|---|---|---|
| Domínio | 188 | 124 | 64 |
| Aplicação | 225 | 192 | 33 |

A maior parte do ganho vem de **um** teste de regra, `test_spec024_immutable_records.py`: ele percorre `src.domain` e `src.application` e exige `frozen=True` e `slots` em todo dataclass (regra da skill `developing-nexus-code` e da ADR 0002; a única exceção é `ChatTurn`, o estado mutável da pergunta em curso). Antes dele, nenhum teste falhava se um decorador perdesse o `frozen`, e cada um desses mutantes sobrevivia. O teste verifica uma regra escrita, não foi criado para inflar o número, mas o autor deve saber: **sem ele, o domínio ficaria em 83,4% e a aplicação em 76,3%**, abaixo das metas.

Os testes de fronteira (CT-192 a CT-197) acrescentaram 97 mutantes mortos de comportamento real. Os arquivos citados no contexto da SPEC ficaram assim:

| Arquivo | Antes (2026-12-15) | Depois |
|---|---|---|
| `domain/value_objects.py` | 43,5% | 91,3% |
| `domain/audit.py` | 55,0% | 95,0% |
| `domain/usage.py` | 68,0% | 95,9% |
| `domain/document_summary.py` | 69,2% | 91,2% |
| `domain/interfaces.py` | 42,9% | 65,7% |
| `application/dto/conversation_dto.py` | 20,0% | 95,0% |
| `application/use_cases/audit_and_session.py` | 47,8% | 100,0% |
| `application/use_cases/manage_usage.py` | 55,0% | 95,0% |
| `application/use_cases/summarize_document.py` | 58,1% | 86,5% |

`interfaces.py` segue baixo: os sobreviventes são a validação dos parâmetros do BM25 e valores padrão de portas, listados em [`equivalentes.md`](equivalentes.md).

## Achados

1. **O `mutate.py` não rodava testes de regra nas linhas de importação.** Para uma linha executada só na importação (um decorador), o script escolhia os testes que passam por alguma linha do arquivo. O teste de registros imutáveis inspeciona as classes sem executar linha nenhuma delas, então nunca era escolhido, e a primeira medição deu 84,5% no domínio com os mutantes do decorador ainda vivos. Correção: opção `--sempre <módulo>` no `mutate.py` (commit `1ee3b99`), documentada em `scripts/metrics/README.md`. Sem mudança no cálculo para quem não usa a opção.
2. **Comportamento confirmado pelos testes, sem defeito:** no resumo em grupos (D23), o marcador `[1]` devolvido pelo LLM para o segundo grupo é descartado, porque o trecho 1 não está no contexto desse grupo. O teste do CT-197 registra esse comportamento.

Nenhum teste revelou defeito de produção; nenhuma issue `bug` foi aberta.

## Pendências

- Revisão do autor da lista de [equivalentes](equivalentes.md) (D2). O resultado não depende dela.
