# Modelo de plano de implementação

Use para SPEC de porte M ou G, ou com migração. Porte P pode ir direto da SPEC aprovada aos testes. Arquivo: `docs/especificacao/specs/SPEC-0NN-plano-de-implementacao.md`.

A diferença em relação aos planos antigos (SPECs 003 a 018): a **validação completa vem antes do merge** e o merge é o último pacote, não a documentação.

````markdown
# Plano de Implementação — SPEC-0NN <Título>

**Spec**: [SPEC-AAAAMMDD-0NN](SPEC-0NN-<titulo>.md) (Aprovada em AAAA-MM-DD)
**Status do plano**: Em andamento
**Branch**: `feat/spec-0NN-<titulo-curto>` · **Issue**: #NN
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## 0. Andamento

| Pacote | Situação | Verificado por |
|---|---|---|
| P0 Decisões | Entregue: D1 = ..., D2 = ... (AAAA-MM-DD) | Registro na SPEC |
| P1 ... | | |

## 1. Ordem de execução

```mermaid
flowchart LR
    P0[P0 Decisões] --> P1[P1 Domínio]
    P1 --> P2[P2 Persistência]
    P1 --> P3[P3 Aplicação]
    P2 --> P4[P4 API]
    P3 --> P4
    P4 --> P5[P5 Frontend]
    P5 --> P6[P6 Verificação]
    P6 --> P7[P7 Validação no Docker]
    P7 --> P8[P8 Documentação]
    P8 --> P9[P9 PR e merge]
```

## 2. Pacotes

| Pacote | Entrega | Arquivos | Testes (escritos antes) | Pronto quando |
|---|---|---|---|---|
| P0 Decisões | autor escolhe D1..Dn; SPEC **Aprovada** | SPEC, índice | — | `verificar_spec.py --fase aprovada` OK |
| P1 Domínio | | `domain/...` | CT-... | `unittest` verde; mutação do módulo na meta |
| P2 Persistência | | `infrastructure/database/...` | CT-... | integração no PostgreSQL 16 |
| P3 Aplicação | | `application/...` | CT-... | `unittest` verde; mutação na meta |
| P4 API | | `api/routes/...` | CT-... | rota com `{detail, code}` |
| P5 Frontend | fatia NgRx própria | `store/<fatia>/...` | CT-... | `npm test` e `npm run build` |
| P6 Verificação | ciclo verificar → corrigir → repetir | — | todos | lint, testes, métricas sem regressão, revisores sem bloqueante |
| P7 Validação no Docker | CTs de integração, E2E, manuais e avaliação | `docs/qa/relatorios/AAAA-MM-DD-spec-0NN/LEIAME.md` | todos | relatório com todos os CTs aprovados |
| P8 Documentação | SPEC Implementada e validada, índice, estratégia de testes, requisitos, arquitetura, skill | `docs/...`, `.claude/skills/...` | — | `verificar_spec.py --fase implementada` OK |
| P9 PR e merge | PR com `Closes #NN` e o checklist do modelo | — | CI | CI verde; merge; issue com horas realizadas |

## 3. Riscos de execução

- <...>
````
