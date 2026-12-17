# Validação da SPEC-023 — 2026-12-17

Branch `feat/spec-023-hotspots-do-backend`. A pilha Docker rodou no computador do autor, no commit `7f8bfa2a`. A nuvem e o CI rodaram até `189ed0a`, que só acrescenta um teste unitário. O roteiro está em `scripts/validation/spec-023.ps1`. A rodada 1 está nesta pasta e a rodada 2 em [`rodada2/`](rodada2/resumo.md).

| CT | O que verifica | Onde | Resultado |
|---|---|---|---|
| CT-185 | Suíte completa sem mudança de teste, além de imports | nuvem, CI e container | **1225 testes OK** na nuvem, até `189ed0a`, com 2 pulados. No container rodaram 1156 em `7f8bfa2a`, com as 2 falhas de ambiente conhecidas desde a SPEC-019 (`test_check_eval_reports` e `test_validate_items` procuram arquivos fora do volume montado). |
| CT-186 | Repositórios e rotas no PostgreSQL 16 real | container | **155 testes OK** nas duas rodadas: `*_storage` 63, `*_api` 66, `api_routes` 13, `migrations` 4, `consistency_check` 1, `chat_citations` 8 ([log](02-integracao-test__storage.log)) |
| CT-187 | Imports antigos de `src.domain`, `src.domain.interfaces` e `repositories` | nuvem e CI (com SQLAlchemy) | OK. As 35 portas e os 8 repositórios mantêm os nomes de antes; os helpers privados de citação saem do pacote. |
| CT-188 | MI ≥ 10; ciclomática ≤ 10; cognitiva ≤ 15 | `py_static.py` | Menor MI **11,1** (`structured_extraction.py`; antes 3,5, em `repositories.py`). Ciclomática máxima **10** e cognitiva máxima **15**: 0 funções acima dos limites (antes 28). |
| CT-189 | Duplicação de cada camada ≤ 3% (D4: sem as migrações) | `py_dup.py` | `api` **2,17%** (antes 5,83%), `infrastructure` **1,93%** (antes 3,26%), as outras camadas abaixo de 1% ([duplicacao.json](duplicacao.json)) |
| CT-190 | Evento de auditoria do resumidor igual ao de referência | nuvem | OK (`test_spec023_summary_audit.py`, mais a retomada com lote já salvo) |
| CT-191 | Mutação de `document_summary.py` e `summarize_document.py` sem queda | `mutate.py` | `document_summary` 91,2% → **91,3%**; `summarize_document` 86,5% → **87,0%** |

Mutação das camadas, comparada com a SPEC-024: domínio 92,4% → **92,5%** ([mutacao-dominio.json](mutacao-dominio.json)) e aplicação 88,3% → **88,5%** ([mutacao-aplicacao.json](mutacao-aplicacao.json)). Cobertura de domínio + aplicação: 97,4%.

## Regressão do RAG e do frontend

| Etapa | Rodada 1 | Rodada 2 |
|---|---|---|
| Avaliação `nexus-docs` | sem regressão (fidelidade 1,0) | — |
| Avaliação `nexus-docs-ampliado` | sem regressão (fidelidade 1,0) | — |
| Avaliação `normativo-ficticio` | fidelidade 0,917: regressão no item `nor-06` | **sem regressão**: fidelidade 1,0 |
| Playwright (28 casos) | 24 passam; falham CT-88, CT-137 e CT-151 | 26 passam; falha só o CT-88 |

**`nor-06` na rodada 1.** A recuperação foi a mesma da linha de base: o mesmo documento, em primeiro lugar e citado. Só o veredito do juiz LLM mudou. Esse conjunto já marcou 0,917 em outubro e 0,833 em 11/12, e o item voltou a fiel na rodada 2. O caso é o mesmo ruído do juiz registrado na SPEC-021.

**Playwright.**
- O CT-88 (seletor de idioma do Keycloak) é o defeito conhecido da issue #53.
- Na rodada 1, o CT-137 esperou 60 s pela página de login do Keycloak, e o CT-151 (tela com respostas simuladas) estourou um prazo de 500 ms.
- Os dois passaram na rodada 2. São testes do frontend, que esta SPEC não alterou.

## Revisões

- **`architecture-guard`:** nenhum bloqueante.
  - O item importante era o WMC: `ProcessNextIngestionJobUseCase` tinha ganhado métodos acima de 50. Ele voltou a 14 métodos, com WMC 54 (a linha de base era 56).
  - Também foram corrigidos os helpers privados reexportados, o fim de linha de 6 arquivos (CRLF restaurado) e o espaçamento.
- **`rag-quality-reviewer`:** nenhum bloqueante. Por sugestão dele entrou o teste da retomada do resumo. Fica para uma SPEC própria um ponto anterior a esta: o erro do provedor de LLM leva até 500 caracteres do corpo da resposta (`http_chat_llm.py`).

## Achados

1. **O `-Skip` do roteiro não funcionava com `-File`.** O PowerShell recebe `build,unit,integration` como um único texto, então a rodada 2 repetiu todas as etapas. O resultado não muda, só o tempo. Corrigido no roteiro (`-split ","`).
2. **A mutação de `process_ingestion.py` caiu** de 85,1% para 82,0%. A extração transformou `return None` em `return True`/`False` numa função nova, e os ramos de documento excluído e de lápide não tinham teste. O commit `189ed0a` acrescentou os testes e a mutação voltou a **85,9%**.

Nenhum teste revelou defeito de produção.
