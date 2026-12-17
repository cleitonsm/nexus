# SPEC-024: mutantes equivalentes (D2)

**Revisada e aprovada pelo autor em 2026-12-17 (Cleiton Medeiros): os 5 equivalentes abaixo valem.** A D2 pede a lista dos sobreviventes julgados equivalentes, com justificativa, para descontar do score. As metas da D1 foram alcançadas **sem desconto nenhum** (domínio 92,4%, aplicação 88,3%), então esta lista não muda o resultado: ela registra o que não vale um teste e separa do que é lacuna de verdade.

Medição: `mutate.py --sempre test_spec024_immutable_records`, commit `963285b`, arquivos [`mutacao-dominio.json`](mutacao-dominio.json) e [`mutacao-aplicacao.json`](mutacao-aplicacao.json).

## Equivalentes (não mudam comportamento observável)

| Arquivo:linha | Mutante | Por que é equivalente |
|---|---|---|
| `application/use_cases/summarize_document.py:415` (2) | `shutdown(wait=True, cancel_futures=True)`: `True→False` em cada argumento | O laço `as_completed` só sai depois que toda future terminou ou foi cancelada; quando o `shutdown` roda não há trabalho pendente para esperar nem cancelar. |
| `domain/interfaces.py:410`, `411`, `412` (3) | `<= _PARAMETER_TOLERANCE` → `<` | A tolerância é `1e-9` em floats; a diferença cair exatamente em `1e-9` não acontece com parâmetros reais, e o teste que a fabricasse verificaria arredondamento de float, não a regra. |

Total: 5 mutantes. Descontados, o score fica em 92,8% (domínio) e 88,4% (aplicação).

## Não equivalentes, sem teste nesta SPEC

Ficam contados como sobreviventes. Nenhum é limite de regra sem teste: os limites das CTs da SPEC têm teste no valor exato, um abaixo e um acima.

| Grupo | Exemplos | Quantos (aprox.) | Por que ficou |
|---|---|---|---|
| Relógio padrão (`datetime.now(UTC)`) | `feedback.py:17`, `usage.py:29`, `manage_usage.py:27`, `summarize_document.py:87` | 10 | Os testes sempre injetam o relógio; o padrão só roda na composição. |
| Medida de tempo (`duration_ms`, `perf_counter`) | `summarize_document.py:368`, `chat_retrieval_steps.py:29`, `chat_with_assistant.py:288` | 6 | Valor não determinístico; exigiria um relógio de desempenho injetável, mudança de produção fora do escopo. |
| Validação de configuração (`< 1`, `<= 0`) | `ingestion.py:53-57`, `retrieval.py:57-65`, `reindex_assistant.py:328-330`, `ingest_document.py:78` | 30 | Configuração lida no arranque; candidatas a uma SPEC de fronteiras da configuração. |
| Valor padrão de campo que todo chamador informa | `entities.py:124`, `usage.py:113-114`, `assistant_dto.py:19`, `usage.py:99-100` | 35 | Só muda algo se um chamador futuro omitir o campo. |
| Reindexação e ingestão (lease, nova tentativa, troca de alias) | `reindex_assistant.py:181-222`, `process_ingestion.py:387-617` | 35 | Fora dos arquivos da SPEC; parte depende de concorrência. |
| Demais (calibração, parsers jurídicos, rótulos) | `calibrate_relevance.py:11`, `legal_references.py:147-225`, `document_summary.py:533` | resto | Fora dos arquivos da SPEC. |

## Decisão

Aprovados os 5 equivalentes em 2026-12-17, sem retirada.
