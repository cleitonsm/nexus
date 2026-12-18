# Especificações SDD — Evolução RAG Enterprise

Esta pasta contém uma especificação por fase da evolução, no formato Spec-Driven Development:
nenhuma linha de código de uma fase é escrita antes de sua especificação estar aprovada, e os
testes são escritos antes da implementação.

## Ciclo

`SPEC → REVISÃO → TESTES → IMPLEMENTAÇÃO → VERIFICAÇÃO → REFATORAÇÃO → DOCUMENTAÇÃO`

Desde a SPEC-020, o ciclo segue as fases F0 a F10 da skill `conducting-nexus-specs` (entrada, rascunho, decisões, planejamento, testes primeiro, implementação, verificação, **validação antes do merge**, PR, fechamento, release e aprendizado). Modelo de SPEC: `.claude/skills/conducting-nexus-specs/reference/modelo-spec.md`; conferência: `python3 .claude/skills/conducting-nexus-specs/scripts/verificar_spec.py <SPEC> --fase rascunho|aprovada|implementada`.

## Especificações

| ID | Fase | Arquivo | Status | Requisitos |
|----|------|---------|--------|------------|
| SPEC-20261007-001 | 1 — Avaliação e linha de base | [`SPEC-001-avaliacao-e-linha-de-base.md`](SPEC-001-avaliacao-e-linha-de-base.md) | Implementada (2026-10-25; validação final `rc8`/`rc9`) | RF-24 a RF-27 |
| SPEC-20261007-002 | 2 — Recuperação semântica | [`SPEC-002-recuperacao-semantica.md`](SPEC-002-recuperacao-semantica.md) | Implementada (2026-10-25; validação final `rc8`/`rc9`) | RF-28 a RF-32 |
| SPEC-20261007-003 | 3 — Busca híbrida, reranking e citações | [`SPEC-003-busca-hibrida-reranking-citacoes.md`](SPEC-003-busca-hibrida-reranking-citacoes.md) | Implementada (2026-10-25; validação final `rc8`/`rc9`) | RF-33 a RF-39 |
| SPEC-20261007-004 | 4 — Autenticação e controle de acesso | [`SPEC-004-autenticacao-e-controle-de-acesso.md`](SPEC-004-autenticacao-e-controle-de-acesso.md) | Implementada (2026-10-25; validação final `rc8`/`rc9`) | RF-40 a RF-47 |
| SPEC-20261007-005 | 5 — Ingestão e ciclo de vida | [`SPEC-005-ingestao-e-ciclo-de-vida.md`](SPEC-005-ingestao-e-ciclo-de-vida.md) | Implementada (2026-10-25; validação final `rc8`/`rc9`) | RF-48 a RF-55 |
| SPEC-20261007-006 | 6 — Operação e governança | [`SPEC-006-operacao-e-governanca.md`](SPEC-006-operacao-e-governanca.md) | Implementada (2026-10-25; validação final `rc8`/`rc9`) | RF-56 a RF-63 |
| SPEC-20261014-007 | Endurecimento (fix-1 a fix-4 do cartographer) | [`SPEC-007-endurecimento.md`](SPEC-007-endurecimento.md) | Implementada (2026-10-25; validação final `rc8`/`rc9`) | RF-64 a RF-67 |
| SPEC-20261014-008 | Configuração do LLM na administração (provedor, modelo e URL) | [`SPEC-008-configuracao-do-llm.md`](SPEC-008-configuracao-do-llm.md) | Substituída pela SPEC-013 (2026-10-28); antes implementada (2026-10-25) | RF-68 a RF-72 |
| SPEC-20261014-009 | Robustez do LLM (novas tentativas), grupos de documentos validados no Keycloak e cliente Qdrant 1.11.3 | [`SPEC-009-robustez-llm-grupos-qdrant.md`](SPEC-009-robustez-llm-grupos-qdrant.md) | Implementada (2026-10-25; validação final `rc8`/`rc9`) | RF-73, RF-74 |
| SPEC-20261025-010 | Navegação da barra lateral e menu de Administração | [`SPEC-010-navegacao-e-menu-de-administracao.md`](SPEC-010-navegacao-e-menu-de-administracao.md) | Implementada (2026-10-28); CT-78 a CT-84 aprovados | RF-75 a RF-78 |
| SPEC-20261025-011 | Tema de login do Keycloak no padrão visual do Nexus | [`SPEC-011-tema-de-login-do-keycloak.md`](SPEC-011-tema-de-login-do-keycloak.md) | Implementada (2026-10-26) | RF-79 a RF-81 |
| SPEC-20261026-012 | Dispositivos normativos na recuperação e formato da resposta | [`SPEC-012-dispositivos-normativos-e-formato-de-resposta.md`](SPEC-012-dispositivos-normativos-e-formato-de-resposta.md) | Implementada (2026-10-27); D11 a D13 na SPEC-019 | RF-82 a RF-86 |
| SPEC-20261027-013 | Várias chaves de LLM, modelo e parâmetros de recuperação por assistente | [`SPEC-013-chaves-de-llm-e-parametros-por-assistente.md`](SPEC-013-chaves-de-llm-e-parametros-por-assistente.md) | Implementada e validada (2026-10-28; CT-112 em 2026-12-13) | RF-87 a RF-95 |
| SPEC-20261028-014 | Exclusão de assistente com a base vetorial e modal de confirmação padrão | [`SPEC-014-exclusao-de-assistente-e-modal-de-confirmacao.md`](SPEC-014-exclusao-de-assistente-e-modal-de-confirmacao.md) | Implementada (2026-10-28); CT-113 a CT-119 aprovados | RF-96 a RF-99 |
| SPEC-20261028-015 | Barra lateral no padrão visual do Gemini (ícones, 72 px, tooltips, logo) | [`SPEC-015-barra-lateral-no-padrao-gemini.md`](SPEC-015-barra-lateral-no-padrao-gemini.md) | Implementada e validada (CT-122 no Playwright em 2026-12-11) | RF-100 a RF-102 |
| SPEC-20261028-016 | Acesso rápido a assistentes na tela inicial (escolha do usuário e padrão marcado) | [`SPEC-016-acesso-rapido-a-assistentes-na-tela-inicial.md`](SPEC-016-acesso-rapido-a-assistentes-na-tela-inicial.md) | Implementada e validada (2026-10-29); CT-124 a CT-130 aprovados | RF-103 a RF-107 |
| SPEC-20261029-017 | Edição de nome, descrição e prompt do assistente | [`SPEC-017-edicao-de-nome-descricao-e-prompt-do-assistente.md`](SPEC-017-edicao-de-nome-descricao-e-prompt-do-assistente.md) | Implementada e validada (CT-138 em 2026-12-11) | RF-108 a RF-111 |
| SPEC-20261030-018 | Resumidor de documentos (assistente de sistema, documento pessoal e resumo hierárquico) | [`SPEC-018-resumidor-de-documentos.md`](SPEC-018-resumidor-de-documentos.md) | Implementada e validada (2026-11-04; ressalva fechada em 2026-12-13) | RF-112 a RF-120 |
| SPEC-20261211-019 | Continuação da SPEC-012: norma fora da base, redação substituída e ADCT | [`SPEC-019-continuacao-dispositivos-normativos.md`](SPEC-019-continuacao-dispositivos-normativos.md) | Implementada e validada (2026-12-11) | RF-121 a RF-124 |
| SPEC-20261215-020 | Medição contínua de manutenibilidade e portão de qualidade | [`SPEC-020-medicao-continua-de-manutenibilidade.md`](SPEC-020-medicao-continua-de-manutenibilidade.md) | Implementada e validada (2026-12-15) | RF-125 a RF-128, RNF-42 |
| SPEC-20261215-021 | LangGraph atrás de uma porta e decomposição do chat | [`SPEC-021-langgraph-atras-de-porta-e-decomposicao-do-chat.md`](SPEC-021-langgraph-atras-de-porta-e-decomposicao-do-chat.md) | Implementada e validada (2026-12-16) | RNF-43, RNF-44 |
| SPEC-20261215-022 | Store NgRx por fatia e fronteiras do frontend | [`SPEC-022-store-ngrx-por-fatia-e-fronteiras-do-frontend.md`](SPEC-022-store-ngrx-por-fatia-e-fronteiras-do-frontend.md) | Implementada e validada (2026-12-18) | RNF-45 |
| SPEC-20261215-023 | Hotspots do backend: repositórios, portas e funções complexas | [`SPEC-023-hotspots-do-backend.md`](SPEC-023-hotspots-do-backend.md) | Implementada e validada (2026-12-17) | RNF-46 |
| SPEC-20261215-024 | Testes de fronteira e reforço da mutação | [`SPEC-024-testes-de-fronteira-e-reforco-de-mutacao.md`](SPEC-024-testes-de-fronteira-e-reforco-de-mutacao.md) | Implementada e validada (2026-12-16) | RNF-47 |

## Status possíveis

`Rascunho` → `Em revisão` → `Aprovada` → `Implementada`. A aprovação é registrada no próprio
arquivo, com data e responsável.

## Ordem e dependências

```mermaid
flowchart LR
    S1[SPEC-001 Avaliacao] --> S2[SPEC-002 Recuperacao semantica]
    S2 --> S3[SPEC-003 Hibrida, reranking, citacoes]
    S3 --> S4[SPEC-004 Autenticacao e acesso]
    S4 --> S5[SPEC-005 Ingestao e ciclo de vida]
    S5 --> S6[SPEC-006 Operacao e governanca]
    S1 -.-> S6
```

A SPEC-001 vem primeiro porque fornece a medida de todas as demais; a SPEC-006 reutiliza sua
avaliação na integração contínua.

## Situação

Em 2026-10-07 a SPEC-001 foi aprovada e implementada; falta executar os testes de integração e a
avaliação no ambiente Docker para marcá-la como `Implementada`. A SPEC-002 foi aprovada na mesma
data e está em implementação, conforme o
[plano de implementação](SPEC-002-plano-de-implementacao.md). A SPEC-003 foi aprovada também em
2026-10-07 e teve o código entregue sobre a Fase 2 ainda não validada no Docker, conforme o
[plano de implementação](SPEC-003-plano-de-implementacao.md). A SPEC-004 foi aprovada na mesma
data e teve o código entregue sobre as Fases 2 e 3 ainda não validadas no Docker, conforme o
[plano de implementação](SPEC-004-plano-de-implementacao.md). A SPEC-005 foi aprovada em
2026-10-08 e teve o código entregue sobre as Fases 2 a 4 ainda não validadas no Docker, conforme o
[plano de implementação](SPEC-005-plano-de-implementacao.md). A SPEC-006 foi aprovada em 2026-10-08, com as decisões D1 a D5, e teve o código entregue no mesmo
dia, com os valores D6 a D9 ([plano de implementação](SPEC-006-plano-de-implementacao.md)).

Até 2026-10-08 nenhuma fase foi validada no ambiente Docker. O caminho até o status `Implementada`
está no [plano de conclusão](../../plano-de-conclusao.md).

## Decisões já tomadas

- **Embeddings locais**, conforme a ADR 0004: nenhum conteúdo de documento sai do ambiente na
  vetorização, na busca esparsa, no reranking ou no OCR.
- **Keycloak** como único provedor de identidade, em todos os ambientes (ADR 0008).
- **SPEC-002**: chunk no limite do modelo com uma frase de sobreposição; PDF com `pypdf`;
  armazenamento mínimo dos originais antecipado (20 MB por arquivo); reindexação em segundo plano
  na API, com andamento no PostgreSQL.
- **SPEC-003**: citações por marcadores `[n]`; reranker
  `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`; pontos de partida de 30 candidatos, 5 trechos e
  nota mínima 0,5; orçamentos fixos de 2000 tokens de contexto e 1500 de histórico.
- **SPEC-004**: restrição por documento entregue na fase; conversas anteriores à autenticação
  arquivadas; conteúdo de conversas privado também para administradores; usuários locais no
  realm de exemplo.
- **SPEC-005**: OCR com Tesseract e Poppler na imagem; limite de 25 MB; estado na tela por
  consulta a cada 3 s; só a versão vigente de cada documento; originais em volume local; três
  tentativas (esperas de 30 s e 120 s, limite de 600 s por job); envio aceito durante a
  reindexação; duplicidade por hash no assistente; citações de documento excluído marcadas; tabelas de PDF adiadas (D11).
- **SPEC-006**: Jaeger, Prometheus e Grafana em perfil opcional do Compose; rastreamento e
  métricas sem dependência nova; limite de 20 perguntas por minuto e 500 por dia, ajustável pelo
  administrador; custo estimado em USD pela tabela do `gpt-4o-mini`; avaliação útil ou não útil
  com comentário; avaliação com LLM por script local, fora do GitHub; backup diário em volume
  local, com 7 dias de retenção.
- **SPEC-001**: assistente piloto com a documentação do próprio Nexus, tolerância de regressão de
  0,02 e fidelidade julgada pelo mesmo `LLM_MODEL`.

## Estrutura de cada especificação

Contexto e problema · Requisitos funcionais · Requisitos não funcionais · Critérios de aceite
(Gherkin) · Design da solução · Impacto arquitetural · Estratégia de testes · Riscos e
dependências · Decisões pendentes.
