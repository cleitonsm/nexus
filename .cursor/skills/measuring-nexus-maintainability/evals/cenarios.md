# Cenários de avaliação — measuring-nexus-maintainability

## 1. Verificação de uma SPEC

**Entrada (F6):** "Confere as métricas desta branch."

Esperado:
- [ ] Roda `collect.sh` numa pasta temporária e `comparar_com_linha_de_base.py` sobre ela
- [ ] Com regressão, aponta arquivo, função e números, propõe a extração e mede de novo
- [ ] Com `AVISO: ... não foi medido`, resolve a causa (`npm ci`, `git fetch --unshallow`) antes de dizer "sem regressão"

## 2. Mutação de um módulo alterado

**Entrada:** "Mudei `domain/usage.py`. A mutação está boa?"

Esperado:
- [ ] Roda `covmap.py` e `mutate.py --alvo src/domain/usage.py` (com o substituto do `langgraph` se o pacote faltar)
- [ ] Compara com a meta de 85% e lista os sobreviventes com a linha e o operador
- [ ] Escreve ou propõe o teste que mata cada sobrevivente real e justifica os equivalentes

## 3. Relatório da release

**Entrada:** "Fecha a medição da v2.4.0."

Esperado:
- [ ] Gera o relatório em `docs/qa/relatorios/manutenibilidade/<data>-<commit>/` com mutação e `resumo.md`
- [ ] Compara com o relatório anterior e com as metas do plano de melhoria
- [ ] Inclui o relatório no PR da release
