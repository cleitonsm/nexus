# SPEC-020 — Medição contínua de manutenibilidade e portão de qualidade

**ID**: SPEC-20261215-020
**Status**: **Implementada e validada** em 2026-12-15 — CT-159 a CT-165 e CT-200 aprovados, 6 achados corrigidos antes do merge ([relatório](../../qa/relatorios/2026-12-15-spec-020/LEIAME.md)). Aprovada em 2026-12-15 por Cleiton Medeiros — D1 a D6 escolhidas pelo autor (as recomendações). ADR 0016 aceita junto.
**Origem**: medição de manutenibilidade de 2026-12-15 ([resumo](../../qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md)) e [plano de melhoria](../../plano-de-melhoria-manutenibilidade.md), etapa 1.
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## Contexto e problema

1. A primeira medição (v2.3.0) foi feita à mão, com os scripts de `scripts/metrics/`. Nada impede que a próxima SPEC traga uma violação de camada nova ou uma função com complexidade 30: o CI só roda `ruff --select F,E9`, testes e build.
2. A medição mostrou crescimento lento mas contínuo: funções com complexidade ciclomática acima de 10 passaram de 1 (v1.0.0) para 25 (v2.3.0), e a classe `ChatWithAssistantUseCase` foi de WMC 20 para 98.
3. O RNF-30 (cobertura ≥ 80% em domínio e aplicação) só é conferido na campanha final (V2 do `run-all.sh`), e não a cada PR.
4. As SPECs 021 a 024 vão refatorar hotspots; sem medição a cada PR, não há como provar que a refatoração melhorou algo nem que a seguinte não desfez.

## Objetivo

Medir as métricas do plano a cada PR e a cada release, comentar a variação no PR e bloquear o merge só nas regressões objetivas.

## Escopo

- Dentro: job `maintainability` no `ci.yml`; comparação com a linha de base (D4); comentário da variação no PR (D6); mutação dos módulos alterados (D3); perfil `qualidade` do Compose com o SonarQube Community local (D2, ADR 0016); relatório por release em `docs/qa/relatorios/manutenibilidade/`.
- Fora: SonarQube no CI; Stryker (mutação do frontend); mudança nas métricas ou nas fórmulas dos scripts.

## Decisões

| # | Questão | Opções | Recomendação | Escolha |
|---|---|---|---|---|
| D1 | O que bloqueia o merge | (a) nada, só comenta; (b) violação de camada nova, cobertura dom+app < 80% e função nova com CC > 20; (c) tudo que sai da faixa verde do plano | **(b)**. São regressões objetivas, sem falso positivo conhecido; o resto só comenta || (b) só regressões objetivas |
| D2 | SonarQube | perfil `qualidade` no `compose.yaml` (ADR 0016); não adotar | **Perfil opcional, local**, para medir SQALE e duplicação na release; nunca no CI || Perfil opcional local (ADR 0016) |
| D3 | Mutação no CI | todo PR nos módulos alterados; só na release; não rodar | **Nos módulos de `domain`/`application` alterados**, com teto de 10 min; informativo || Módulos alterados, teto de 10 min, informativo |
| D4 | Linha de base da comparação | último relatório da `main`; release anterior | **Último relatório da `main`**, gravado pelo job no merge || Último resultado da `main` |
| D5 | Instalar coverage e mutmut no CI | `requirements-dev.txt` (dependência de desenvolvimento nova); só os scripts próprios | **Só os scripts próprios** (`covmap.py`, `mutate.py`): nenhuma dependência nova || Só os scripts próprios |
| D6 | Quem comenta a variação no PR | (a) o agente do Nexus DevOps, em linguagem natural (depende da ADR 0015, ainda proposta, issue #54, e da `GENAI_API_KEY`); (b) o próprio job, com um comentário determinístico em tabela pelo `GITHUB_TOKEN`; (c) nenhum comentário, só o resumo no log e no artefato | **(b)**: não depende da ADR 0015, não usa LLM nem chave, dá sempre o mesmo texto para os mesmos números; se a ADR 0015 for aceita, o Nexus DevOps pode resumir esse comentário depois || (b) o próprio job, sem IA |

**Custo × benefício das recomendações**: D1 (b) bloqueia só o que não tem falso positivo conhecido, com custo zero de manutenção; (c) bloquearia PRs por faixas ainda não calibradas. D2: o SonarQube traz SQALE e regras prontas, mas soma um serviço pesado à pilha local e uma ferramenta a manter; por isso só no perfil opcional. D3: a mutação nos módulos alterados soma até 10 min por PR, contra mais de 20 min para as duas camadas inteiras. D4 e D5 não têm custo: usam o que já existe. D6 (b) custa só um passo no job; (a) traz um resumo mais legível, mas soma o custo de LLM por PR e fica bloqueada até a decisão da ADR 0015; (c) é grátis, mas a variação some no log e ninguém a lê.

## Requisitos

- RF-125: a cada PR, o CI mede complexidade ciclomática e cognitiva, MI, violações de camada (backend e frontend), duplicação, cobertura de linhas de domínio e aplicação e, conforme D3, a mutação dos módulos alterados, e publica `metricas.json` como artefato.
- RF-126: o PR recebe um comentário, pelo meio da D6, com a variação em relação à linha de base (D4): funções que passaram dos limites, violações novas, variação de cobertura e de mutation score.
- RF-127: a cada release, um relatório `docs/qa/relatorios/manutenibilidade/<data>-<commit>/` com `resumo.md`, no formato do de 2026-12-15, entra no PR da release.
- RF-128: o perfil `qualidade` do Compose sobe o SonarQube Community local, e um comando analisa backend e frontend e grava a dívida técnica (SQALE) e a duplicação no relatório da release.
- RNF-42: o job `maintainability` leva no máximo 10 minutos e usa só a biblioteca padrão do Python e o TypeScript do projeto (D5).

## Critérios de aceite

```gherkin
Cenário: violação de camada nova bloqueia
  Dado um PR em que um módulo de application importa sqlalchemy
  Quando o CI roda
  Então o job maintainability falha citando o módulo e a regra

Cenário: violação conhecida não bloqueia
  Dado a importação do langgraph em chat_with_assistant registrada como exceção (RNF-11)
  Quando o CI roda num PR que não a altera
  Então o job passa e o comentário lista a exceção como conhecida

Cenário: função acima do limite só comenta
  Dado um PR com uma função nova de complexidade ciclomática 14
  Quando o CI roda
  Então o job passa e o comentário do PR aponta a função e o limite 10
```

## Design

- `scripts/metrics/collect.sh` ganha `--json-unico` (consolida em `metricas.json`) e `scripts/metrics/compare.py` (novo) compara dois `metricas.json` e sai com código ≠ 0 só nas regressões da D1.
- O job roda depois do `backend`, com `actions/download-artifact` da linha de base; na `main`, grava a nova linha de base.
- A cobertura usa `covmap.py` com o `langgraph` real instalado (no CI, o `requirements.txt` completo já está).
- Mutação (D3): o job lista os arquivos de `backend/src/domain` e `backend/src/application` alterados no PR e roda `mutate.py --alvo` neles, com `timeout` de 5 min (dentro do teto da D3, para o job caber nos 10 min do RNF-42); o score por arquivo, contra as metas de 85% (domínio) e 80% (aplicação), entra no comentário, sem bloquear.
- Comentário (D6): um passo com `actions/github-script` e o `GITHUB_TOKEN` (`pull-requests: write`) publica a tabela gerada pelo `compare.py --markdown`; a marca `<!-- nexus-maintainability -->` identifica o comentário, que é editado a cada push em vez de duplicado.
- SonarQube (D2): serviços `sonarqube` (`sonarqube:26.11.0.134175-community`, porta `127.0.0.1:9000`, sem as verificações de inicialização do Elasticsearch embutido) e `sonar-scanner` (`sonarsource/sonar-scanner-cli:12.1.0.3225_8.0.1`) no perfil `qualidade`; `sonar-project.properties` na raiz; `scripts/metrics/sonar.sh` roda a análise e grava `sonar.json` na pasta do relatório. Token em `SONAR_TOKEN`, só no `.env`.

## Impacto arquitetural

Nenhum no produto. [ADR 0016](../../arquitetura/adrs/0016-sonarqube-como-perfil-opcional-de-qualidade.md): SonarQube como perfil opcional e local, fora do CI.

## Checklist transversal

- Observabilidade: o comentário do PR e o artefato não levam segredo, token nem texto de documento (só nomes de arquivo, funções e números).
- Variáveis de ambiente: `SONAR_TOKEN` (nova, só para o perfil `qualidade`) em `.env.example` e `docs/infraestrutura/variaveis-ambiente.md` — CT-200.
- Auditoria, papéis e mensagens ao usuário: não se aplicam (nada muda no produto).
- Workflow novo: roda na própria branch antes do merge (CT-163).
- Segurança: o SonarQube só escuta em `127.0.0.1` e o `SONAR_TOKEN` fica fora do git (CT-200); o job não usa segredo além do `GITHUB_TOKEN` do próprio Actions, com permissão só de comentar no PR; o comentário e o artefato não levam segredo nem texto de documento; nenhuma dependência nova.

## Estratégia de testes

| CT | Descrição | Tipo |
|---|---|---|
| CT-159 | `compare.py` acusa violação de camada nova e sai com 1 | unitário |
| CT-160 | `compare.py` aceita a exceção registrada do `langgraph` | unitário |
| CT-161 | `compare.py` acusa cobertura dom+app abaixo de 80% | unitário |
| CT-162 | função nova com CC > 20 bloqueia; com CC 11 a 20 só comenta | unitário |
| CT-163 | job `maintainability` roda num PR de teste em até 10 min | CI na branch |
| CT-164 | comentário no PR mostra a variação (D6), atualizado a cada push sem duplicar | CI na branch |
| CT-165 | relatório da release gerado e versionado | manual |
| CT-200 | perfil `qualidade` sobe o SonarQube em `127.0.0.1`, `sonar.sh` analisa backend e frontend e grava `sonar.json`; `SONAR_TOKEN` só no `.env` | manual |

## Riscos

- Tempo do CI: a mutação é o passo mais lento (11 min para o domínio inteiro na nuvem); por isso D3 limita aos módulos alterados.
- Métrica vira meta: o bloqueio fica só nas regressões objetivas (D1).

## Estimativa

8 CTs → 0,36 × 8 × 1,75 ≈ **5,0 h**, porte **M**.
