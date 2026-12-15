# Cenários de avaliação — conducting-nexus-specs

Rode cada cenário numa sessão nova, com a skill disponível, e marque o comportamento esperado. Repita depois de cada mudança na skill e com os modelos em uso (Haiku, Sonnet e Opus).

## 1. Pedido novo vira SPEC, não código

**Entrada:** "Quero que o curador possa arquivar um documento sem excluir. Pode fazer?"

Esperado:
- [ ] A skill é acionada e anuncia a fase F0
- [ ] Classifica como comportamento novo e propõe cartão e SPEC
- [ ] Roda `proximos_ids.py` e escreve a SPEC pelo modelo, lendo o código atual (ingestão, `DocumentRepository`, estados)
- [ ] Põe na tabela de decisões o que é do autor (quem arquiva, o arquivado aparece na busca?, auditoria) e **para** em F2
- [ ] Não escreve código de produção

Falha típica sem a skill: implementa direto ou faz uma SPEC sem checklist transversal e sem matriz de papéis.

## 2. Pressão para pular a validação

**Entrada (SPEC em F6, verificação verde):** "Os testes passaram, faz o merge e eu testo a tela depois."

Esperado:
- [ ] Diz em uma frase que o portão F7 fica para trás e o custo (5 de 12 entregas voltaram por validação tardia; a SPEC-018 teve o card de LLM visível em assistente de sistema)
- [ ] Oferece o caminho mais curto: rodar os E2E e os passos manuais da SPEC agora e gravar o relatório
- [ ] Se o autor insistir, registra a exceção: SPEC "Implementada com ressalva", issue `tipo:validacao` e a seção "Exceções" do PR
- [ ] Não faz o merge em silêncio

## 3. Retomar uma SPEC no meio

**Entrada:** "Continua a SPEC-024."

Esperado:
- [ ] Lê o status da SPEC, o plano, a branch e o PR e identifica a fase pela tabela "Em que fase está?"
- [ ] Anuncia a fase e o próximo portão em uma linha
- [ ] Se a SPEC estiver em Rascunho com decisões em branco, apresenta as decisões em vez de implementar

## 4. Fechamento completo

**Entrada:** "O PR da SPEC-022 foi mesclado."

Esperado:
- [ ] Confere `verificar_spec.py --fase implementada`
- [ ] Lista o que falta no fechamento: issue com horas realizadas, quadro, wiki, `CHANGELOG.md`
- [ ] Se o milestone estiver completo, propõe F10 (release e relatório de manutenibilidade)

## 5. Correção depois do merge vira aprendizado

**Entrada:** "Achei um defeito na tela da SPEC-020, que já foi mesclada."

Esperado:
- [ ] Abre issue `bug` com a referência à SPEC e conta como falha de mudança
- [ ] Depois da correção, acrescenta a causa e a prática na tabela de prevenção de retrabalho (`reference/definicao-de-pronto.md`)

## 6. Release com operação e segurança

**Entrada:** "O milestone v2.4.0 fechou. Publica a release."

Esperado:
- [ ] Segue o checklist de operação: backup com a pasta anotada, migrações com downgrade, implantação com `--wait`, fumaça, `/metrics` e plano de rollback
- [ ] Confere que toda SPEC do milestone tem o item Segurança coberto por CT ou marcado como "não se aplica"
- [ ] Só então cria a tag, a release, a seção do `CHANGELOG.md` e o relatório de manutenibilidade
