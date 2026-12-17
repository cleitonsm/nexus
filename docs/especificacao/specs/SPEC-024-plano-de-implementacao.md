# Plano de Implementação — SPEC-024 Testes de fronteira e reforço da mutação

**Spec**: [SPEC-20261215-024](SPEC-024-testes-de-fronteira-e-reforco-de-mutacao.md) (Aprovada em 2026-12-16)
**Status do plano**: Concluído (2026-12-16)
**Branch**: `feat/spec-024-testes-de-fronteira` · **Issue**: #78
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## 0. Andamento

| Pacote | Situação | Verificado por |
|---|---|---|
| P0 Decisões | Entregue: D1 (85% e 80%) e D2 (lista de equivalentes), como recomendado (2026-12-16) | `verificar_spec.py --fase aprovada` OK |
| P1 Linha de base nova | Entregue: domínio 78,8% e aplicação 74,3% em `5d01105` | `mutacao-dominio.json`, `mutacao-aplicacao.json` |
| P2 Fronteiras do domínio | Entregue: `test_spec024_domain_boundaries.py` e `test_spec024_immutable_records.py` | CT-192, CT-193, CT-194 |
| P3 Auditoria e DTOs | Entregue: `test_spec024_application_boundaries.py` | CT-195, CT-196 |
| P4 Resumo de documento | Entregue: `test_spec024_summary_job_boundaries.py` | CT-197 |
| P5 Equivalentes | Entregue: 5 equivalentes, aprovados pelo autor em 2026-12-17; metas alcançadas sem desconto | `equivalentes.md` revisado pelo autor |
| P6 Verificação | Entregue: 92,4% e 88,3% | CT-198, CT-199 |
| P7 Validação | Entregue: `docs/qa/relatorios/2026-12-16-spec-024/` | todos |
| P8 Documentação | Entregue | `verificar_spec.py --fase implementada` |
| P9 PR e merge | Entregue: PR #79 mesclado em 2026-12-17 | CI |

## 1. Ordem de execução

```mermaid
flowchart LR
    P0[P0 Decisões] --> P1[P1 Linha de base nova]
    P1 --> P2[P2 Fronteiras do domínio]
    P1 --> P3[P3 Auditoria e DTOs]
    P1 --> P4[P4 Resumo de documento]
    P2 --> P5[P5 Equivalentes]
    P3 --> P5
    P4 --> P5
    P5 --> P6[P6 Verificação]
    P6 --> P7[P7 Validação]
    P7 --> P8[P8 Documentação]
    P8 --> P9[P9 PR e merge]
```

A linha de base é medida de novo porque a SPEC-021 mudou a aplicação (o chat virou serviços e a inferência ganhou testes): os sobreviventes de 2026-12-15 não valem mais para ela.

## 2. Pacotes

| Pacote | Entrega | Arquivos | Testes | Pronto quando |
|---|---|---|---|---|
| P1 Linha de base | Mutação inteira dos dois alvos; lista de sobreviventes por arquivo e operador | — | — | sobreviventes classificados em "matar" e "equivalente provável" |
| P2 Fronteiras do domínio | Limites com o valor exato, um abaixo e um acima; cada teste cita a regra | testes de `value_objects`, `assistant_profile`, `usage`, `document_summary`, `entities` | CT-192, CT-193, CT-194 | mutantes reais desses arquivos mortos |
| P3 Auditoria e DTOs | Resumo legível de cada evento de auditoria; conversão dos DTOs com campos opcionais | testes de `audit`, `audit_and_session`, `conversation_dto` | CT-195, CT-196 | idem |
| P4 Resumo de documento | Falhas, limites diários e paralelismo do caso de uso | testes de `summarize_document`, `manage_usage` | CT-197 | idem |
| P5 Equivalentes | Cada sobrevivente que não muda comportamento, com o motivo | `docs/qa/relatorios/<data>-spec-024/equivalentes.md` | — | autor revisou |
| P6 Verificação | Mutação inteira de novo; lint; suíte | — | CT-198, CT-199 | domínio ≥ 85% e aplicação ≥ 80%, descontados os equivalentes |
| P7 Validação | Relatório; suíte unitária no container | `docs/qa/relatorios/<data>-spec-024/LEIAME.md` | todos | todos os CTs aprovados |

Nenhum pacote muda código de produção. Teste que revelar defeito abre uma issue `bug`, com o teste marcado como esperado-falhar até a correção em PR próprio.

## 3. Riscos de execução

- **Teste só para matar mutante.** Cada teste novo cita a RN, o RF ou o RNF que verifica; sem regra, o mutante vai para a lista de equivalentes com o motivo.
- **Tempo de mutação.** A rodada inteira leva cerca de 18 minutos; entre pacotes, mede-se só o arquivo alterado (`mutate.py --alvo <arquivo>`).
