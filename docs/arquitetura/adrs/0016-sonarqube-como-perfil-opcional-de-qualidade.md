# ADR 0016: SonarQube como perfil opcional de qualidade

## Status

Aceita em 2026-12-15, com a aprovação da [SPEC-020](../../especificacao/specs/SPEC-020-medicao-continua-de-manutenibilidade.md) (D2). Complementa a [ADR 0010](0010-observabilidade-e-avaliacao-continua.md), que mede o produto em operação, com a medição do código.

## Contexto

A medição de manutenibilidade de 2026-12-15 ([relatório](../../qa/relatorios/manutenibilidade/2026-12-15-7af9e11/resumo.md)) usou scripts próprios em `scripts/metrics/`, porque os ambientes não instalam pacotes. Eles cobrem complexidade, MI, CK, Martin, duplicação, cobertura de linhas e mutação, mas não a dívida técnica pelo método SQALE, que o plano de medição prevê e que o TCC usa como referência de mercado.

O SonarQube Community calcula o SQALE e a duplicação para Python e TypeScript, mas é um servidor pesado (imagem de cerca de 1 GB, com Elasticsearch embutido) e, sem banco externo, usa um H2 embutido que a própria Sonar não recomenda para produção.

## Decisão

- O SonarQube entra como serviço do perfil `qualidade` do `compose.yaml`, como os perfis `observabilidade` e `backup`: nunca sobe com a pilha padrão.
- Imagem com versão fixa da edição Community, só em `127.0.0.1:9000`, com banco H2 embutido em volume próprio: o servidor guarda só análises, que podem ser refeitas.
- A análise roda por `scripts/metrics/sonar.sh`, com o scanner em contêiner, e grava `sonar.json` na pasta do relatório de manutenibilidade da release.
- O token de análise fica em `SONAR_TOKEN`, só no `.env`.
- O SonarQube não roda no CI: o portão de PR é o job `maintainability` da SPEC-020, só com os scripts próprios.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| SonarQube no CI | Serviço pesado a cada PR; o portão objetivo já vem dos scripts próprios |
| SonarCloud | Envia o código a um serviço externo e exige conta e token no GitHub |
| Não adotar | O SQALE do plano de medição ficaria sem medida |

## Consequências

- Positivas: dívida técnica e duplicação medidas por uma ferramenta de referência, comparáveis entre releases; nenhuma dependência nova no produto nem no CI.
- Negativas e custos: mais um serviço a manter e atualizar (a edição Community sai todo mês); o primeiro uso exige criar o token na interface do SonarQube.
- O que muda: `compose.yaml` (perfil `qualidade`), `sonar-project.properties`, `scripts/metrics/sonar.sh`, `.env.example`, `docs/infraestrutura/variaveis-ambiente.md` e o checklist de operação da release.
