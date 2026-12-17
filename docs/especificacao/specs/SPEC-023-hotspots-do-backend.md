# SPEC-023 — Hotspots do backend: repositórios, portas e funções complexas

**ID**: SPEC-20261215-023
**Status**: **Implementada e validada** em 2026-12-17 ([validação](../../qa/relatorios/2026-12-17-spec-023/LEIAME.md)): menor MI 11,1, nenhuma função acima dos limites, duplicação da `api` 2,17%. Aprovada em 2026-12-17 por Cleiton Medeiros — D1 a D4 escolhidas pelo autor (as recomendações). Contexto atualizado em 2026-12-17 sobre a `main` em `ad407b0`, depois das SPECs 021 e 024.
**Origem**: medição de manutenibilidade de 2026-12-15 ([resumo](../../qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md)); [plano de melhoria](../../plano-de-melhoria-manutenibilidade.md), etapa 3.
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## Contexto e problema

Números de 2026-12-17 (`py_static.py` e `py_dup.py` sobre a `main` em `ad407b0`); entre parênteses, os da medição de 2026-12-15 quando mudaram.

1. `infrastructure/database/repositories.py` tem 8 repositórios (assistente, conversa, documento, fila de ingestão, reindexação, permissões, auditoria e retenção) em 881 SLOC: **MI 3,5**, o único módulo do backend abaixo de 10, com 21 commits. O segundo pior é `structured_extraction.py`, com MI 11,6.
2. `domain/interfaces.py` reúne 31 portas (`Protocol`) em 841 linhas: é o arquivo com mais commits do backend (30) e muda junto com `domain/__init__.py` em 73% das vezes e com `repositories.py` em 60%.
3. **28 funções** passam dos limites da skill `developing-nexus-code`: 25 com ciclomática > 10 e 11 com cognitiva > 15 (as duas coisas se sobrepõem). Por camada: 10 no domínio, 10 na aplicação, 6 na infraestrutura e 2 na CLI. Duas passam de cognitiva 25: `SummarizeDocumentUseCase._summarize` (cognitiva 28, ciclomática 19, 118 linhas) e `structured_extraction._keep_current_wording` (26 e 19). A SPEC-021 tirou o chat da lista.
4. Duplicação do backend 2,2%, mas duas camadas passam de 3%: `api` com **5,83%** (221 linhas, 140 delas em `routes/conversations.py`) e `infrastructure` com **3,26%** (250 linhas). Na infraestrutura, 113 das linhas duplicadas estão em migrações Alembic (`0001`, `0010`, `0011`), que a regra do projeto proíbe editar; o resto está em `models.py` (64), `observability/instrumented.py` (32) e `llm/http_chat_llm.py` (21).

## Objetivo

Dividir os dois arquivos hotspot por assunto e trazer as funções acima dos limites para dentro deles, sem mudar comportamento.

## Escopo

- Dentro: divisão de `repositories.py` e `interfaces.py`; extração nas funções acima dos limites (alcance na D3); deduplicação de `routes/conversations.py` e da infraestrutura fora das migrações.
- Fora: mudança de esquema, de consulta SQL ou de contrato das portas; edição de migração existente; o chat (SPEC-021).

## Decisões

| # | Questão | Opções | Recomendação | Escolha |
|---|---|---|---|---|
| D1 | Divisão de `repositories.py` | um módulo por repositório em `infrastructure/database/repositories/`; por agregado (assistente e permissões, conversa, documento e fila, auditoria) | **Por agregado**, com o `__init__` reexportando os nomes atuais || Por agregado, com reexportação (2026-12-17) |
| D2 | Divisão de `interfaces.py` | `domain/ports/` com um módulo por assunto (persistência, busca, LLM, ingestão, operação), reexportados por `domain/interfaces.py`; manter | **`domain/ports/`** com reexportação, para nenhum import existente quebrar || `domain/ports/` com reexportação (2026-12-17) |
| D3 | Alcance da extração | as 28 funções acima de ciclomática 10 ou cognitiva 15; só as 2 com cognitiva > 25; só as do domínio e da aplicação (20) | **As 28**, uma por commit, com a mutação do módulo conferida antes e depois || As 28 funções (2026-12-17) |
| D4 | Duplicação na infraestrutura, que inclui migrações imutáveis | medir sem `alembic/versions` (a meta de 3% vale para o código que se pode mudar); manter a medição como está e tirar 20 linhas de `models.py`, `instrumented.py` e `http_chat_llm.py`; meta de 3% só para `api` | **Medir sem as migrações**: migração é histórico do esquema e não pode mudar, então contá-la só pune o passado; a regra entra em `py_dup.py` e vale para todo PR || Medir sem `alembic/versions` (2026-12-17) |

**Custo × benefício das recomendações**: D1 por agregado gera cinco módulos coesos, contra oito pequenos de um por repositório. D2: a reexportação por `domain/interfaces.py` não quebra nenhum import existente, o que deixa a mudança sem risco para as outras branches. D3: extrair as 28 soma cerca de 2 h em relação às duas mais graves, mas zera a meta de uma vez; só domínio e aplicação deixaria 8 funções de infraestrutura e CLI fora, que são as menos cobertas por teste. D4: sem as migrações a infraestrutura cai para 1,96% (medido) e a meta mede o que se pode corrigir; a segunda opção cumpre a meta como está escrita, mas qualquer migração nova parecida com outra volta a estourar o número.

## Requisitos

- RNF-46: nenhum módulo do backend com MI < 10; nenhuma função com complexidade ciclomática > 10 ou cognitiva > 15; duplicação de cada camada ≤ 3% (medida como a D4 decidir); nenhum import existente quebra.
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
- Parser e extração: `_keep_current_wording`, `_read_pdf_pages` e `resolve_document_type` só são divididas em passos; o catálogo de variantes de entrada continua o das SPECs 012 e 019 (`test_structured_extraction.py`), que tem de passar sem mudança (CT-185).
- Papéis e visibilidade: o repositório de permissões muda de arquivo, não de regra; a matriz papel × tipo de assistente não muda e segue coberta pelos testes de acesso existentes (CT-185, CT-186).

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

## Resultado

- `repositories.py` (MI 3,5) virou 5 módulos por agregado, e `interfaces.py` virou `domain/ports/` com 5 módulos; os imports antigos continuam valendo (CT-187) e o conteúdo movido é igual ao de antes, comparado pela árvore sintática.
- As 28 funções acima dos limites caíram para 0 (ciclomática máxima 10, cognitiva máxima 15); menor MI do backend 11,1.
- Duplicação: `api` 5,83% → 2,17%; infraestrutura 3,26% → 1,93% sem as migrações (D4).
- Mutação: domínio 92,5%, aplicação 88,5%, sem queda em `document_summary.py` e `summarize_document.py` (CT-191).
- 155 testes de integração no PostgreSQL 16 passaram (CT-186).

## Riscos

- Conflito com outras branches por mexer em arquivos centrais: fazer logo depois da SPEC-024 e antes de qualquer SPEC de funcionalidade nova.

## Estimativa

7 CTs → 0,36 × 7 × 1,75 ≈ **4,4 h**, porte **M**. A conta subestima esta SPEC: 28 extrações mais duas divisões de arquivo são muito mais trabalho por CT que nas SPECs 021 e 024. O CT-186 roda no PostgreSQL 16 real, na pilha Docker do autor.
