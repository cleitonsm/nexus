# SPEC-023 — Hotspots do backend: repositórios, portas e funções complexas

**ID**: SPEC-20261215-023
**Status**: **Rascunho** — aguarda as decisões D1 a D3 do autor.
**Origem**: medição de manutenibilidade de 2026-12-15 ([resumo](../../qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md)); [plano de melhoria](../../plano-de-melhoria-manutenibilidade.md), etapa 3.
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## Contexto e problema

1. `infrastructure/database/repositories.py` tem 8 repositórios (assistente, conversa, documento, fila de ingestão, reindexação, permissões, auditoria e retenção) em 881 SLOC: **MI 3,5**, o único módulo do backend na faixa baixa, com 21 commits.
2. `domain/interfaces.py` reúne as 35 portas do domínio: é o arquivo com mais commits do backend (30) e muda junto com `domain/__init__.py` em 73% das vezes e com `repositories.py` em 60%.
3. Duas funções passam de complexidade cognitiva 25: `SummarizeDocumentUseCase._summarize` (cognitiva 28, ciclomática 19, 118 linhas) e `structured_extraction._keep_current_wording` (26 e 19). Outras 23 funções passam de ciclomática 10, 9 delas no domínio (por exemplo `document_summary.plan_summary_batches`, 18).
4. `api/routes/conversations.py` concentra 136 das 547 linhas duplicadas do backend (a camada `api` tem 5,75% de duplicação).

## Objetivo

Dividir os dois arquivos hotspot por assunto e trazer as funções acima dos limites para dentro deles, sem mudar comportamento.

## Escopo

- Dentro: divisão de `repositories.py` e `interfaces.py`; extração nas 25 funções com ciclomática > 10; deduplicação de `routes/conversations.py`.
- Fora: mudança de esquema, de consulta SQL ou de contrato das portas; o chat (SPEC-021).

## Decisões

| # | Questão | Opções | Recomendação | Escolha |
|---|---|---|---|---|
| D1 | Divisão de `repositories.py` | um módulo por repositório em `infrastructure/database/repositories/`; por agregado (assistente e permissões, conversa, documento e fila, auditoria) | **Por agregado**, com o `__init__` reexportando os nomes atuais | |
| D2 | Divisão de `interfaces.py` | `domain/ports/` com um módulo por assunto (persistência, busca, LLM, ingestão, operação), reexportados por `domain/interfaces.py`; manter | **`domain/ports/`** com reexportação, para nenhum import existente quebrar | |
| D3 | Alcance da extração | as 25 funções com ciclomática > 10; só as 2 com cognitiva > 25 | **As 25**, uma por commit, cada uma com seus testes antes | |

**Custo × benefício das recomendações**: D1 por agregado gera cinco módulos coesos, contra oito pequenos de um por repositório. D2: a reexportação por `domain/interfaces.py` não quebra nenhum import existente, o que deixa a mudança sem risco para as outras branches. D3: extrair as 25 funções soma cerca de 2 h em relação às duas mais graves, mas zera a meta de uma vez.

## Requisitos

- RNF-46: nenhum módulo do backend com MI < 10; nenhuma função com complexidade ciclomática > 10 ou cognitiva > 15; duplicação de cada camada ≤ 3%; nenhum import existente quebra.
- Nenhuma mudança de comportamento, de esquema ou de consulta.

## Critérios de aceite

```gherkin
Cenário: métricas dentro do RNF-46
  Dado o código do backend depois da SPEC
  Quando scripts/metrics/collect.sh roda
  Então não há módulo com MI abaixo de 10 nem função acima dos limites
  E a duplicação de cada camada é no máximo 3%

Cenário: comportamento preservado
  Dado as suítes unitária e de integração (PostgreSQL 16 real)
  Quando elas rodam depois da divisão
  Então todos os testes passam, sem teste alterado além de imports
```

## Design

- `infrastructure/database/repositories/{assistants,conversations,documents,ingestion,audit}.py` e `repositories/__init__.py` com os nomes atuais.
- `domain/ports/{persistence,retrieval,llm,ingestion,operations}.py`; `domain/interfaces.py` passa a só reexportar.
- Funções complexas: extrair passos nomeados (por exemplo, em `_summarize`: planejar lotes, resumir lote, consolidar, registrar auditoria).

## Impacto arquitetural

Nenhuma regra de camada muda. Atualiza `docs/arquitetura/clean-architecture-backend.md` e o C4 do backend com os módulos novos de `domain/ports/` e `repositories/`; nenhuma ADR.

## Checklist transversal

Auditoria: os eventos do resumidor continuam iguais (CT-190). Observabilidade, papéis e mensagens não mudam.

- Segurança: as consultas SQL não mudam (continuam parametrizadas) e os filtros de acesso dos repositórios ficam nos mesmos métodos (CT-186).

## Estratégia de testes

| CT | Descrição | Tipo |
|---|---|---|
| CT-185 | suíte unitária inteira sem mudança além de imports | unitário |
| CT-186 | testes de integração dos repositórios no PostgreSQL 16 | integração |
| CT-187 | imports antigos de `src.domain` e de `repositories` continuam válidos | unitário |
| CT-188 | MI ≥ 10 em todos os módulos e funções dentro dos limites | métrica |
| CT-189 | duplicação ≤ 3% por camada | métrica |
| CT-190 | eventos de auditoria do resumidor iguais aos de antes | unitário |
| CT-191 | mutação de `document_summary.py` e `summarize_document.py` sem queda | mutação |

## Riscos

- Conflito com outras branches por mexer em arquivos centrais: fazer logo depois da SPEC-024 e antes de qualquer SPEC de funcionalidade nova.

## Estimativa

7 CTs → 0,36 × 7 × 1,75 ≈ **4,4 h**, porte **M**.
