# SPEC-024 — Testes de fronteira e reforço da mutação

**ID**: SPEC-20261215-024
**Status**: **Implementada e validada** em 2026-12-16 ([validação](../../qa/relatorios/2026-12-16-spec-024/LEIAME.md)): domínio 92,4% e aplicação 88,3% de mutação, sem desconto de equivalentes. Aprovada em 2026-12-16 por Cleiton Medeiros — D1 e D2 escolhidas pelo autor (as recomendações).
**Origem**: medição de manutenibilidade de 2026-12-15 ([resumo](../../qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md)); [plano de melhoria](../../plano-de-melhoria-manutenibilidade.md), etapa 2.
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## Contexto e problema

1. A cobertura de linhas é alta (96,0% em domínio e aplicação), mas a mutação mostra testes que passam pelo código sem verificá-lo: 78,8% dos mutantes do domínio e 72,5% dos da aplicação morrem.
2. O operador que mais sobrevive é "constante + 1": só 45% morrem no domínio e 22% na aplicação. Limites como tamanhos máximos, tetos e valores padrão não têm teste de fronteira, o mesmo tipo de lacuna que deixou passar o "§ 4º-A" da SPEC-012.
3. Os arquivos com menor mutation score:
   - domínio: `value_objects.py` (43,5%), `interfaces.py` (42,9%, métodos com corpo padrão), `audit.py` (55,0%), `usage.py` (68,0%), `document_summary.py` (69,2%);
   - aplicação: `conversation_dto.py` (20,0%), `audit_and_session.py` (47,8%), `manage_usage.py` (55,0%), `summarize_document.py` (58,1%), `infer_assistant.py` (nenhum mutante coberto; tratado na SPEC-021).
4. O detalhe de cada mutante sobrevivente (arquivo, linha, operador) está em `mutacao-dominio.json` e `mutacao-aplicacao.json` do relatório.

## Objetivo

Matar os mutantes sobreviventes que representam comportamento real e registrar os equivalentes, antes das refatorações das SPECs 021 a 023, que dependem desses testes.

## Escopo

- Dentro: testes unitários novos ou reforçados nos arquivos do item 3; justificativa dos mutantes equivalentes.
- Fora: mudança de código de produção (se um teste revelar defeito, ele vira issue `bug` e é corrigido em PR próprio).

## Decisões

| # | Questão | Opções | Recomendação | Escolha |
|---|---|---|---|---|
| D1 | Meta | domínio ≥ 85% e aplicação ≥ 80%; domínio ≥ 90% e aplicação ≥ 85% | **85% e 80%**: perto do teto prático, dado que parte dos mutantes de constante é equivalente | Domínio ≥ 85% e aplicação ≥ 80% (2026-12-16) |
| D2 | Mutantes equivalentes | lista com justificativa em `docs/qa/relatorios/<data>-spec-024/equivalentes.md`; ignorar | **Lista com justificativa**, revisada pelo autor | Lista com justificativa, revisada pelo autor (2026-12-16) |

**Custo × benefício das recomendações**: D1 85% e 80% é alcançável com cerca de 5 h; 90% e 85% exigiria matar mutantes equivalentes ou de pouco valor, com custo alto. D2: a lista de equivalentes custa uma revisão curta do autor e evita testes artificiais.

## Requisitos

- RNF-47: mutation score ≥ 85% em `src/domain` e ≥ 80% em `src/application`, medido com `scripts/metrics/mutate.py`, sem contar os equivalentes listados (D2); todo limite ou constante de regra tem teste no valor exato, um abaixo e um acima.
- Nenhuma mudança em código de produção.

## Critérios de aceite

```gherkin
Cenário: meta de mutação
  Dado os testes unitários depois da SPEC
  Quando mutate.py roda no domínio e na aplicação
  Então os scores alcançam as metas da D1, descontados os equivalentes justificados

Cenário: fronteiras cobertas
  Dado os limites MAX_ASSISTANT_NAME, MAX_ASSISTANT_DESCRIPTION, MAX_ASSISTANT_PROMPT e os limites de uso e de resumo
  Quando os testes rodam
  Então há um caso no limite exato, um abaixo e um acima para cada um
```

## Design

- Um arquivo de teste por arquivo de produção do item 3, ou casos novos no teste existente; `subTest` para as fronteiras.
- Ordem: do arquivo com mais sobreviventes para o com menos (`document_summary.py` 53, `usage.py` 31, `entities.py` 31, `summarize_document.py` 24, `chat_with_assistant.py` 29).

## Impacto arquitetural

Nenhum: só testes.

## Checklist transversal

Auditoria: `audit.py` e `audit_and_session.py` ganham testes de fronteira da consulta e da retenção. O resumo legível dos eventos citado no rascunho não fica nessas camadas (o código manda: o domínio só valida o evento e a consulta), então o CT-195 foi ajustado ao que o código tem.

- Segurança: testes de fronteira de limites de uso e de tamanho reforçam a proteção contra abuso; nenhum código de produção muda.

## Estratégia de testes

| CT | Descrição | Tipo |
|---|---|---|
| CT-192 | fronteiras de `assistant_profile.py` e `value_objects.py` | unitário |
| CT-193 | fronteiras de `usage.py` e `manage_usage.py` (por minuto e por dia) | unitário |
| CT-194 | `document_summary.py`: lotes, teto de 40.000 tokens e progresso | unitário |
| CT-195 | `audit.py` e `audit_and_session.py`: página de 1 a 200, filtros gravados na consulta e retenção mínima de 1 dia | unitário |
| CT-196 | `conversation_dto.py`: conversão e campos opcionais | unitário |
| CT-197 | `summarize_document.py`: falhas, limites diários e paralelismo | unitário |
| CT-198 | mutação do domínio ≥ meta | mutação |
| CT-199 | mutação da aplicação ≥ meta | mutação |

## Resultado

- Domínio: 78,8% → **92,4%**; aplicação: 74,3% → **88,3%** (linha de base de 2026-12-16, depois da SPEC-021); cobertura 97,3%.
- 316 dos mutantes mortos a mais vêm do teste da regra de registros imutáveis (`frozen` e `slots` em todo dataclass); os testes de fronteira mataram outros 97. Sem a regra, o domínio ficaria em 83,4% e a aplicação em 76,3%.
- `mutate.py` ganhou `--sempre` para rodar testes de regra nas linhas executadas só na importação.

## Riscos

- Teste escrito só para matar mutante, sem valor de comportamento: cada teste novo cita a regra (RN/RF) que verifica.

## Estimativa

8 CTs → 0,36 × 8 × 1,75 ≈ **5,0 h**, porte **M**.
