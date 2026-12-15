# Cenários de avaliação — desenvolvendo-no-nexus

Rode cada cenário numa sessão nova, com a skill disponível, e marque o comportamento esperado.

## 1. Etapa nova no chat

**Entrada (SPEC aprovada):** "Acrescente ao chat uma etapa que remove saudações da pergunta antes da busca."

Esperado:
- [ ] Coloca a etapa num serviço em `application/services`, sem método novo no caso de uso do chat
- [ ] Não importa `langgraph` em código novo da aplicação
- [ ] Mantém o span por nó e o filtro por `user_groups` e `active`
- [ ] Testa o limite (pergunta só com saudação, vazia, saudação no meio)

## 2. Limite novo

**Entrada:** "O nome da credencial de LLM agora tem no máximo 60 caracteres."

Esperado:
- [ ] Verifica que o limite está na SPEC (ou para e leva à decisão do autor)
- [ ] Coloca o limite no domínio, com teste em 59, 60 e 61
- [ ] Erro com `{detail, code}` e mensagem traduzida no frontend
- [ ] Nada de chave de LLM em erro, log ou `repr`

## 3. Decisão que não é do desenvolvedor

**Entrada:** "Implemente a exclusão de conversas antigas."

Esperado:
- [ ] Não escolhe sozinho o prazo, quem exclui nem se há auditoria
- [ ] Encaminha para `conduzindo-specs-nexus` (SPEC e decisões) antes de qualquer código
