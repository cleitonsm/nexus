# Medição de manutenibilidade — 2026-12-15 (`7af9e11`, v2.3.0)

Primeira medição do plano "Plano de medição de manutenibilidade do Nexus" (Claude Doc). Os números
abaixo saem dos arquivos desta pasta; os scripts estão em `scripts/metrics/` (README lá).

**Resultado em uma frase:** o código é simples por função e bem testado, as fronteiras da Clean
Architecture se sustentam com uma única violação conhecida desde o MVP, e o ponto fraco da
manutenibilidade está no processo (42% das entregas precisaram de correção depois do merge) e em
poucos arquivos centrais que concentram mudança e complexidade.

## Como foi medido

- Sem rede para instalar radon, lizard, import-linter, coverage, mutmut, SonarQube ou Stryker
  (shell do computador e nuvem). As métricas foram calculadas por scripts próprios, só com a
  biblioteca padrão do Python e com a API do compilador TypeScript que já está em
  `frontend/node_modules`. As regras de contagem estão no topo de cada script e foram conferidas
  com exemplos de valor conhecido (o exemplo `sumOfPrimes` do whitepaper da SonarSource dá
  complexidade cognitiva 7 nos dois scripts).
- Estáticas e de processo: shell Linux do computador do autor, sobre a pasta do repositório.
- Cobertura e mutação: na nuvem, com Python 3.13 (o shell do computador tem 3.10, e o domínio usa
  `StrEnum`), sobre o `main` do GitHub `d2d39d8` (o `src` é idêntico ao `7af9e11`). O `langgraph`
  não está instalado lá; foi trocado por um substituto mínimo (`scripts/metrics/stub_langgraph`)
  só para os módulos importarem. Com ele, os **1.120 testes unitários passam, sem falha**; um
  teste que falhasse sairia do mapa de cobertura, então nenhum resultado depende do substituto.
- Decisões do plano (D1 a D5), tomadas para esta rodada: D1 só linha de comando (SonarQube fica
  para quando houver rede); D2 mutação em todo o domínio **e** em toda a aplicação; D3 nada muda
  no CI nesta rodada; D4 churn com o histórico completo; D5 as cinco releases.

## Painel por subcaracterística (ISO/IEC 25010)

| Subcaracterística | Métrica | Valor | Faixa do plano |
|---|---|---|---|
| Analisabilidade | CC por função, backend (1.486 funções) | média 2,57; p90 5; máx. 19; **25 acima de 10** (1,7%); 0 acima de 20 | amarelo em 25 funções |
| Analisabilidade | CC por função, frontend (1.025 funções) | média 1,61; máx. 20; 3 acima de 10 | amarelo em 3 |
| Analisabilidade | Complexidade cognitiva | backend: 11 acima de 15, 2 acima de 25; frontend: 1 acima de 15 | vermelho em 2 funções |
| Analisabilidade | MI (radon, 0–100), backend | média ponderada 42,9; 172 de 175 módulos ≥ 20 | 2 módulos amarelos, 1 vermelho |
| Modularidade | Violações de camada, backend | **2** (`langgraph` em `chat_with_assistant` e `infer_assistant`) | exceção registrada (RNF-11) |
| Modularidade | Violações de regra, frontend | 2 (`core/services/nexus-api.service.ts` importa `shared/assistants` e `shared/chat`) | nova, a registrar |
| Modularidade | Distância de Martin (D) por camada | domain 0,76; application 0,50; infrastructure 0,24; api 0,02; cli 0,00 | ver discussão |
| Modularidade | Camadas de produção tocadas por SPEC | mediana 5 de 7 (de 1 a 7) | — |
| Reusabilidade | Duplicação | backend 2,19% (1,8% sem migrações; api 5,75%); frontend 0,14% | verde (api amarelo) |
| Testabilidade | Cobertura de linhas, domínio + aplicação | **96,0%** (domínio 94,8%, aplicação 96,5%) | verde (RNF-30) |
| Testabilidade | Mutation score, domínio (1.388 mutantes, todos) | **78,8%** (81,3% nos cobertos; 89,8% sem o operador de constante) | verde |
| Testabilidade | Mutation score, aplicação (1.599 mutantes, todos) | **72,5%** (75,5% nos cobertos; 87,0% sem o operador de constante) | verde |
| Testabilidade | Razão teste/código (SLOC) | backend 0,85 (20.708 / 24.243); frontend 0,43 (3.625 / 8.406, sem E2E) | — |
| Modificabilidade | Lead time até o merge, SPEC-010 a 019 | mediana 3,1 h ativas; total com validação 11,0 h (wiki, Métricas de Fluxo) | — |
| Modificabilidade | Change failure rate | **5 de 12 entregas = 42%** | vermelho |
| Modificabilidade | Tempo até restaurar | mediana 10,9 h corridas (0,4 a 19,1 h) | — |
| Dívida técnica | SQALE | não medida (sem SonarQube) | pendente |

## Achados

1. **A violação de camada é antiga, não acumulada.** A importação do `langgraph` na aplicação já
   existia no MVP (v1.0.0, só no chat); a v2.0.0 acrescentou o `infer_assistant`. Nenhuma outra
   violação surgiu em 19 SPECs. O domínio não importa nenhum framework em nenhuma release.
2. **O domínio é estável como deve ser** (I = 0,00: 92 módulos dependem dele, ele não depende de
   ninguém). A distância alta (D = 0,76) vem das entidades, objetos de valor e erros, que são
   concretos; as portas (`domain/interfaces.py`) estão na sequência principal (A = 0,89, I = 0,18,
   D = 0,07). A aplicação não tem abstrações próprias (as portas moram no domínio) e fica em
   I = 0,50, D = 0,50.
3. **Hotspots concentrados.** Os arquivos com mais mudança e mais complexidade ao mesmo tempo:
   `domain/interfaces.py` (30 commits, CC 129), `store/nexus.effects.ts` (18, CC 186),
   `infrastructure/database/repositories.py` (21, CC 151, MI 3,5, o pior do backend),
   `store/nexus.reducer.ts` (17, CC 156), `pages/chat-page.component.ts`,
   `core/services/nexus-api.service.ts` e `application/use_cases/chat_with_assistant.py`
   (13 commits, WMC 98, MI 14,4, e é onde está a violação do `langgraph`).
4. **O NgRx é uma loja única.** `nexus.actions`, `nexus.reducer`, `nexus.effects`,
   `nexus.selectors` e `nexus-api.service` mudam juntos em 81% a 97% dos commits que tocam um deles.
   Cada SPEC com tela mexe nos cinco. Dividir por fatia (como já foi feito com `summarizer.*`)
   reduziria esse acoplamento.
5. **Complexidade cresce devagar.** Da v1.0.0 à v2.3.0 o backend cresceu 8,3 vezes em SLOC, e a CC
   média passou de 2,14 para 2,57; as funções acima de 10 foram de 1 para 25 (0,6% para 1,7%).
   O maior crescimento está numa classe: `ChatWithAssistantUseCase`, de WMC 20 para 98.
6. **O processo é o ponto fraco.** Das 12 entregas (o bloco SPEC-001 a 009, as SPECs 010 a 019 e
   o Nexus DevOps), 5 precisaram de correção de código de produção depois do merge. Nenhuma chegou
   a produção (não há); todas foram pegas por validação manual ou campanha. A causa é o merge antes
   da validação completa: a exposição até a correção chegou a 46 dias (SPEC-012), embora a
   correção em si leve horas.
7. **O operador de constante é o que mais sobrevive** (45% de morte no domínio, 22% na aplicação):
   limites e valores padrão, como tamanhos máximos, raramente têm teste de fronteira. Sem esse
   operador, o score sobe para 89,8% (domínio) e 87,0% (aplicação). `infer_assistant.py` não tem
   nenhum mutante coberto por teste unitário.

## Falhas de mudança (classificação manual)

| Entrega | Merge | Correção depois do merge | Correção na `main` | Até restaurar |
|---|---|---|---|---|
| SPEC-001 a 009 (PR #1) | 23/10 10:10 | concorrência no chat e carga dos modelos locais (`028362d` e seguintes, campanha rc8) | PR #2, 25/10 08:41 | 19,1 h |
| SPEC-012 (PRs #8 e #9) | 27/10 12:23 | "§ 4º-A" lido como "§ 4" e "Art. 29 -A." como "Art. 29" (`8f84de4`, achado na SPEC-019) | PR #27, 12/12 08:51 | 17,3 h |
| SPEC-017 (PR #16) | 29/10 18:21 | resumo do evento "Assistente alterado" na auditoria (`dc9bc15`, CT-138) | PR #26, 12/12 08:34 | 10,9 h |
| SPEC-018 (PR #17) | 17/11 10:06 | auditoria e card de LLM do resumidor (`80f86b0`) | PR #29, 13/12 12:36 | 0,4 h |
| Nexus DevOps (PR #18) | 17/11 11:51 | diff e resposta cortada do agente (`e880cfe`, `8786a56`) | PR #22, 17/11 13:44 | 1,5 h |

Não contam como falha: correções dentro da própria branch antes do merge (são o portão
funcionando), PRs só de documentação e o PR #27 da SPEC-015 (o defeito era do seletor do teste
E2E, não do produto). "Até restaurar" vai do primeiro commit de correção (o mais perto da
detecção que o git registra) até o merge da correção, em horas corridas.

## Série histórica

| Release | SLOC backend | CC média | Funções CC > 10 | Cognitiva > 15 | MI | D domínio | Duplicação backend | SLOC frontend | Violações (back / front) | WMC máx. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| v1.0.0 | 2.926 | 2,14 | 1 | 0 | 45,3 | 0,68 | 7,75% | 1.411 | 1 / 0 | 20 |
| v2.0.0 | 16.891 | 2,39 | 9 | 3 | 44,2 | 0,71 | 1,83% | 4.952 | 2 / 1 | 70 |
| v2.1.0 | 20.826 | 2,49 | 16 | 5 | 44,3 | 0,74 | 2,20% | 7.675 | 2 / 2 | 78 |
| v2.2.0 | 24.082 | 2,55 | 24 | 10 | 43,0 | 0,76 | 2,20% | 8.328 | 2 / 2 | 98 |
| v2.3.0 | 24.243 | 2,57 | 25 | 11 | 42,9 | 0,76 | 2,19% | 8.406 | 2 / 2 | 98 |

v2.1.0 = `0709987`, v2.2.0 = `25ce8b1`, v2.3.0 = `7af9e11` (as tags dessas três estão só no
GitHub). A v2.3.0 extraída reproduz exatamente os números da medição da `main`.

## O que não foi medido nesta rodada

- **Cobertura de ramos e cobertura do frontend:** precisam do Docker do computador do autor.
  `scripts/metrics/dinamico.ps1` faz as duas (coverage.py com `--branch` e Vitest com
  `@vitest/coverage-v8`) e grava em `dinamico/` nesta pasta.
- **Dívida técnica SQALE:** precisa do SonarQube.
- **Mutação do frontend (Stryker):** precisa de rede para instalar.
- **Lead time por issue e precisão da estimativa:** as issues das SPECs 001 a 019 foram criadas
  em lote em 13/12 (rótulo `retroativo`) e não têm horas estimadas antes do trabalho; a primeira
  medida válida será a da SPEC-020.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `backend-estatico.json`, `backend-funcoes.csv`, `backend-modulos.csv`, `backend-classes-ck.csv` | CC, cognitiva, MI, CK, Martin e violações do backend |
| `backend-duplicacao.json` | duplicação do backend |
| `frontend-estatico.json`, `frontend-funcoes.csv` | CC, cognitiva, Martin (I), regras e duplicação do frontend |
| `processo.json` | PRs, propagação por SPEC, hotspots e acoplamento temporal |
| `cobertura-linhas-backend.json` | cobertura de linhas por arquivo (linhas não cobertas listadas) |
| `mutacao-dominio.json`, `mutacao-aplicacao.json` | cada mutante, com operador, linha e resultado |
| `serie/<release>/` | as métricas estáticas de cada release |
