# scripts/metrics — medição de manutenibilidade

Scripts do plano de medição de manutenibilidade (TCC). Usam só a biblioteca padrão do Python e o
TypeScript que já está em `frontend/node_modules`: nenhuma dependência nova no projeto.
Resultados em `docs/qa/relatorios/manutenibilidade/<data>-<commit>/`. O passo a passo de uso (quando medir, comparar com a linha de base, metas) está na skill `measuring-nexus-maintainability`.

| Script | O que mede | Onde roda |
|---|---|---|
| `collect.sh` | chama os quatro abaixo; etapa que falha é avisada e as outras seguem (saída 1) | qualquer shell com Python 3.10+ e Node 22 |
| `py_static.py` | CC (McCabe, regras do radon), cognitiva (SonarSource), MI (fórmula do radon), CK (WMC, DIT, NOC, CBO, LCOM4), Martin (Ca, Ce, I, A, D) e violações de camada | idem |
| `py_dup.py` | duplicação do backend (≥ 50 tokens e ≥ 5 linhas, padrão do jscpd), sem as migrações Alembic (SPEC-023, D4) | idem |
| `ts_static.cjs` | CC e cognitiva por função, Martin (I) por pasta, regras do frontend e duplicação | idem |
| `process.py` | PRs, camadas tocadas por SPEC, churn, hotspots e acoplamento temporal (git) | idem; ~2 min na pasta do Windows |
| `compare.py` | compara uma medição com a linha de base pelas regras da SPEC-020 (D1): saída 1 no bloqueio; `--markdown` gera o comentário do PR; `--estrito` para o uso local | Python 3.10+ |
| `covmap.py` | cobertura de linhas por módulo de teste (`sys.monitoring`); `--resumo` grava `cobertura.json` por camada | Python 3.12+ |
| `mutate.py` | mutation testing de uma camada ou de arquivos (`--alvo a,b`), com seleção de testes pela cobertura | Python 3.12+ |
| `sonar.sh` | dívida técnica (SQALE) e duplicação pelo SonarQube local do perfil `qualidade` (ADR 0016); grava `sonar.json` | bash + Docker, com `SONAR_TOKEN` exportado |
| `dinamico.ps1` | cobertura de ramos (coverage.py) e cobertura do frontend (Vitest) no Docker | PowerShell no computador do autor |
| `stub_langgraph/` | substituto mínimo do `langgraph.graph`, **só** para `covmap.py` e `mutate.py` num ambiente sem o pacote | nunca no `PYTHONPATH` da aplicação |

## Cobertura e mutação sem Docker

```bash
cd backend
COVMAP_EXTRA_PATH=../scripts/metrics/stub_langgraph python3 ../scripts/metrics/covmap.py /tmp/covmap.json
COVMAP_EXTRA_PATH=../scripts/metrics/stub_langgraph python3 ../scripts/metrics/mutate.py /tmp/covmap.json mutacao-dominio.json --sempre test_spec024_immutable_records
COVMAP_EXTRA_PATH=../scripts/metrics/stub_langgraph python3 ../scripts/metrics/mutate.py /tmp/covmap.json mutacao-aplicacao.json --alvo src/application --sempre test_spec024_immutable_records
```

`--sempre` acrescenta módulos de teste de regra aos testes de uma linha que só roda na
importação (decoradores, constantes de classe). O teste de registros imutáveis (SPEC-024)
verifica `frozen` e `slots` de todo dataclass sem executar nenhuma linha do arquivo, então a
cobertura nunca o selecionaria para os mutantes do decorador.

Sem `COVMAP_EXTRA_PATH`, com o `langgraph` de verdade instalado (imagem do backend), os mesmos
comandos dispensam o substituto. Um módulo de teste que falhe fica fora do mapa de cobertura,
então o substituto nunca faz um mutante parecer morto.

## Limites conhecidos

- O MI usa Halstead calculado sobre as expressões (como o radon), então fica perto, mas não igual,
  ao do radon. Use-o para comparar releases entre si, não com outro projeto.
- LCOM4 conta só métodos de instância; classes abstratas (portas) têm LCOM4 = nº de métodos por
  definição e devem ser lidas à parte.
- Os templates HTML do Angular não entram na complexidade do frontend.
