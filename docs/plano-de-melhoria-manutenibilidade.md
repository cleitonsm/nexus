# Plano de melhoria e adequação da manutenibilidade

**Status**: Proposto em 2026-12-15 — aguarda aprovação do autor e as decisões das SPECs 020 a 024.
**Origem**: medição de manutenibilidade de 2026-12-15 sobre a v2.3.0 (`7af9e11`), relatório em
[`docs/qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md`](qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md).
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## Diagnóstico

O código é simples por função (complexidade ciclomática média de 2,57) e bem testado: 96,0% de
cobertura de linhas em domínio e aplicação, e mutation score de 78,8% no domínio e 72,5% na
aplicação. As camadas se sustentam, com uma única violação, que já existia no MVP. Os problemas
estão em dois lugares:

1. **Processo, que gera retrabalho.** 5 das 12 entregas precisaram de correção de código de
   produção depois do merge (change failure rate de 42%). Todas foram pegas por validação manual
   ou campanha feita depois do merge; a exposição chegou a 46 dias (SPEC-012).
2. **Poucos arquivos concentram mudança e complexidade.** `domain/interfaces.py`,
   `database/repositories.py` (MI 3,5), `chat_with_assistant.py` (WMC 98) e a fatia `nexus.*` do
   NgRx, cujos 4 arquivos e o `nexus-api.service.ts` mudam juntos em 81% a 97% dos commits.

## Causas do retrabalho e prática adotada

| Entrega corrigida | Causa | Prática adotada (skills `conducting-nexus-specs` e `developing-nexus-code`, modelo de PR) |
|---|---|---|
| SPEC-001 a 009 | concorrência nos modelos locais só apareceu na campanha de desempenho | recurso compartilhado tem teste com threads concorrentes antes do merge |
| SPEC-012 | o extrator não conhecia "§ 4º-A" nem "Art. 29 -A." | catálogo de variantes de entrada na SPEC e um `subTest` por variante |
| SPEC-017 | resumo do evento de auditoria ausente | checklist transversal na SPEC, com um CT por item marcado |
| SPEC-018 | card de LLM visível em assistente de sistema | matriz papel × tipo de assistente nos testes de visibilidade |
| Nexus DevOps | workflow só rodou depois do merge | workflow novo roda na própria branch |
| **Todas** | **merge antes da validação completa** | **definição de pronto: todos os CTs, inclusive E2E e manuais, antes do merge** |

## O que já foi ajustado (PR deste plano)

As skills do projeto foram reorganizadas pelo guia de boas práticas de Agent Skills (nomes no gerúndio e consistentes, descrição em terceira pessoa com o que faz e quando usar, `SKILL.md` curto com referências a um nível, checklists copiáveis, ciclos verificar → corrigir → repetir, scripts utilitários e cenários de avaliação):

| Skill | Antes | Papel |
|---|---|---|
| `conducting-nexus-specs` | `spec-to-code` | dona do processo, do pedido à release (fases F0 a F10, com portões), com modelos de SPEC, plano e relatório, a definição de pronto e os scripts `proximos_ids.py` e `verificar_spec.py` |
| `developing-nexus-code` | `desenvolvedor-nexus` | regras de implementação e limites de qualidade; a arquitetura em `reference/arquitetura.md` |
| `measuring-nexus-maintainability` | nova | comandos de medição e mutação e `comparar_com_linha_de_base.py` (sai com 1 na regressão) |
| `creating-nexus-migrations` | `new-migration` | migrações Alembic |
| `generating-nexus-integration-tests` | `prompts-testes-integracao` | prompts de testes de integração |

Também: `.cursor/skills/` passa a espelhar `.claude/skills/` (o CI confere); `architecture-guard` com regras de métricas e de testes de fronteira; `.github/pull_request_template.md` novo; `CLAUDE.md` com o processo e a regra do merge; `scripts/metrics/` e o relatório de 2026-12-15 versionados como linha de base. O verificador de SPEC achou o status desatualizado da SPEC-019 (corrigido). O processo também foi conferido contra as 18 áreas do SWEBOK 4.0 (`conducting-nexus-specs/reference/swebok.md`): entraram o item Segurança no checklist transversal, o custo × benefício nas decisões, a checagem de qualidade dos requisitos, o modelo de ADR, a classificação da manutenção na entrada e o checklist de operação da release.

## Etapas

A ordem põe a rede de segurança antes das refatorações: primeiro medir a cada PR, depois reforçar
os testes, e só então mexer nos hotspots.

| Etapa | SPEC | O que resolve | CTs | Horas estimadas | Porte | Depende de |
|---|---|---|---:|---:|---|---|
| 0 | — (este PR) | definição de pronto e práticas contra o retrabalho | — | já feito | — | — |
| 1 | [SPEC-020](especificacao/specs/SPEC-020-medicao-continua-de-manutenibilidade.md) | medição a cada PR e bloqueio só de regressão objetiva | 7 | 4,4 | M | etapa 0 |
| 2 | [SPEC-024](especificacao/specs/SPEC-024-testes-de-fronteira-e-reforco-de-mutacao.md) | testes de fronteira e mutação (domínio ≥ 85%, aplicação ≥ 80%) | 8 | 5,0 | M | 1 |
| 3 | [SPEC-023](especificacao/specs/SPEC-023-hotspots-do-backend.md) | `repositories.py`, `interfaces.py`, funções acima dos limites e duplicação da `api` (✅ 2026-12-17) | 7 | 4,4 | M | 2 |
| 4 | [SPEC-021](especificacao/specs/SPEC-021-langgraph-atras-de-porta-e-decomposicao-do-chat.md) | LangGraph atrás de uma porta (fecha o RNF-11, issue #60) e chat com WMC ≤ 50 | 10 | 7 a 10 | G | 2 e 3 |
| 5 | [SPEC-022](especificacao/specs/SPEC-022-store-ngrx-por-fatia-e-fronteiras-do-frontend.md) | NgRx por fatia e zero violação no frontend (✅ 2026-12-18) | 9 | 5,7 | M | 1 |

**Total**: 41 CTs, cerca de 27 a 30 h de entrega completa (parâmetro 0,36 h por CT × 1,75, wiki
[Esforço e Planejamento](https://github.com/cleitonsm/nexus/wiki/Esfor%C3%A7o-e-Planejamento)).
A etapa 5 pode correr em paralelo às etapas 2 a 4, por ser só do frontend.

## Metas (medidas ao fim de cada etapa e na release seguinte)

| Métrica | Hoje (v2.3.0) | Meta | Etapa |
|---|---|---|---|
| Change failure rate | 42% (5 de 12) | ≤ 15% | 0, a partir das próximas entregas |
| Violações de camada (back / front) | 2 / 2 | 0 / 0 | 4 e 5 |
| Funções com CC > 10 (backend) | 25 | 0 | 3 |
| Funções com cognitiva > 25 | 2 | 0 | 3 |
| Pior MI de módulo | 3,5 | ≥ 10 | 3 |
| WMC de `ChatWithAssistantUseCase` | 98 | ≤ 50 | 4 |
| Mutation score domínio / aplicação | 78,8% / 72,5% | ≥ 85% / ≥ 80% | 2 |
| Duplicação na `api` | 5,75% | ≤ 3% | 3 |
| Acoplamento temporal da fatia `nexus.*` | 81% a 97% | < 50% | 5 |
| Cobertura de linhas domínio + aplicação | 96,0% | ≥ 80% (manter) | todas |

## Acompanhamento

- Cada SPEC tem o cartão de gestão pelo modelo de issue `spec` quando for aprovada, no milestone da
  release, com horas estimadas e realizadas.
- A cada release, um relatório novo em `docs/qa/relatorios/manutenibilidade/` (RF-127), comparado
  com o de 2026-12-15, que fica como linha de base histórica.
- O plano é revisado quando a SPEC-020 estiver no CI: as metas podem ser recalibradas com a
  primeira série medida automaticamente.
