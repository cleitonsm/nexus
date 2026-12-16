# Plano de Implementação — SPEC-021 LangGraph atrás de uma porta e decomposição do chat

**Spec**: [SPEC-20261215-021](SPEC-021-langgraph-atras-de-porta-e-decomposicao-do-chat.md) (Aprovada em 2026-12-15)
**Status do plano**: Concluído
**Branch**: `feat/spec-021-langgraph-atras-de-porta` · **Issue**: #60
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## 0. Andamento

| Pacote | Situação | Verificado por |
|---|---|---|
| P0 Decisões | Entregue: D1 a D4 como recomendado (2026-12-15) | `verificar_spec.py --fase aprovada` OK |
| P1 Porta e dublê | Entregue (`20e67ba`) | CT-166 |
| P2 Adaptador LangGraph | Entregue (`20e67ba`) | CT-167 |
| P3 Inferência pela porta | Entregue (`e4b6534`) | CT-168 |
| P4 Chat pela porta | Entregue (`f37f0bb`) | CT-169 a CT-172 |
| P5 Decomposição do chat | Entregue (`b5dfaaa`) | CT-169 a CT-171, CT-173 |
| P6 Verificação | Entregue (`38fe3fb`): revisores sem bloqueante, mutação 86,4% | todos |
| P7 Validação no Docker | Entregue em 2026-12-16 ([relatório](../../qa/relatorios/2026-12-15-spec-021/LEIAME.md)) | CT-167, CT-174, CT-175 |
| P8 Documentação | Entregue | `verificar_spec.py --fase implementada` |
| P9 PR e merge | PR #77 pronto para revisão; merge pelo autor | CI |

## 1. Ordem de execução

```mermaid
flowchart LR
    P0[P0 Decisões] --> P1[P1 Porta e dublê]
    P1 --> P2[P2 Adaptador LangGraph]
    P1 --> P3[P3 Inferência]
    P1 --> P4[P4 Chat pela porta]
    P2 --> P4
    P4 --> P5[P5 Decomposição]
    P3 --> P6[P6 Verificação]
    P5 --> P6
    P6 --> P7[P7 Validação no Docker]
    P7 --> P8[P8 Documentação]
    P8 --> P9[P9 PR e merge]
```

A porta vem antes dos nós (risco da SPEC): com o chat já rodando pela porta e os testes verdes, a decomposição só move código.

## 2. Pacotes

| Pacote | Entrega | Arquivos | Testes (escritos antes) | Pronto quando |
|---|---|---|---|---|
| P0 Decisões | D1 a D4; SPEC **Aprovada** | SPEC, índice | — | `verificar_spec.py --fase aprovada` OK |
| P1 Porta e dublê | `WorkflowEngine`, `WorkflowGraph`, `CompiledWorkflow` (`Protocol`) e `END` no domínio, sem import de framework; dublê sequencial com a mesma semântica do LangGraph (o nó devolve as chaves que mudam e elas se juntam ao estado) | `domain/workflow.py`, `domain/__init__.py`, `tests/unit/workflow_doubles.py` | CT-166 (`test_workflow_port.py`) | contrato verde com o dublê |
| P2 Adaptador LangGraph | `LangGraphWorkflowEngine` sobre o `StateGraph`; `END` do domínio traduzido para o do LangGraph | `infrastructure/langgraph/workflow_engine.py`, `infrastructure/composition.py` | CT-167 (`tests/integration/test_langgraph_workflow_engine.py`, o mesmo contrato do CT-166) | contrato verde no container |
| P3 Inferência | `InferAssistantUseCase` recebe o motor; testes que não existiam | `application/use_cases/infer_assistant.py`, rota de inferência | CT-168 (`test_infer_assistant.py`) | inferência sem `langgraph`; 21 mutantes cobertos |
| P4 Chat pela porta | `ChatWithAssistantUseCase` recebe o motor (`workflow_engine`); os três grafos montados pela porta; rotas e testes passam o motor | `chat_with_assistant.py`, `api/routes/conversations.py`, `api/routes/assistants.py`, testes que constroem o caso de uso | CT-169 a CT-171 (testes atuais, sem mudar asserções), CT-172 | `py_static.py` sem violação; suíte verde |
| P5 Decomposição | os 12 nós em serviços pequenos de `application/services/chat_*.py`; o caso de uso só monta o grafo e cuida da entrada e da saída | `application/services/chat_*.py`, `chat_with_assistant.py` | CT-169 a CT-171; CT-173 | WMC ≤ 50, MI ≥ 20, nenhuma função > 10 de ciclomática ou > 15 de cognitiva; mutação do chat ≥ 80,4% (a de hoje) |
| P6 Verificação | ciclo verificar → corrigir → repetir | — | todos | lint, testes, métricas, mutação dos módulos alterados, `architecture-guard` e `rag-quality-reviewer` sem bloqueante |
| P7 Validação no Docker | CT-167 no container, avaliação dos três conjuntos (CT-174) e E2E do chat (CT-175) | `docs/qa/relatorios/AAAA-MM-DD-spec-021/LEIAME.md` | CT-167, CT-174, CT-175 | relatório com todos os CTs aprovados |
| P8 Documentação | emenda na ADR 0002 (D4); RNF-11 sem ressalva; exceção do `langgraph` fora da skill `developing-nexus-code`, do `architecture-guard` e do `CLAUDE.md`; estratégia de testes, requisitos, `CHANGELOG.md` | `docs/...`, `.claude/...` | — | `verificar_spec.py --fase implementada` OK |
| P9 PR e merge | PR com `Closes #60` e o checklist do modelo | — | CI | CI verde; merge pelo autor; issue com horas realizadas |

## 3. Riscos de execução

- **Semântica do estado.** O LangGraph junta ao estado o dicionário que o nó devolve. O dublê tem de fazer igual, senão os unitários passam e o container falha. O CT-166 e o CT-167 rodam o mesmo contrato nos dois motores.
- **Streaming.** O chat em streaming usa dois grafos (preparação e finalização) com a geração no meio. O CT-170 compara a sequência de eventos inteira, não só o texto.
- **SPEC-024 depois desta.** O épico #69 punha a SPEC-024 (testes de fronteira) antes; o autor escolheu começar pela 021. A rede de segurança é a mutação atual do chat (80,4%), os testes novos da inferência (CT-168, escritos antes da mudança) e a avaliação (CT-174).
