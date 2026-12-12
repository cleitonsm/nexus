# Validação do CT-138 (SPEC-017) — 2026-12-11

Roteiro manual da [SPEC-017](../../../especificacao/specs/SPEC-017-edicao-de-nome-descricao-e-prompt-do-assistente.md),
passos 46 a 55 de [validacao-manual-rag-enterprise.md](../../validacao-manual-rag-enterprise.md). Executado na pilha do
Compose (`main` + correção desta branch) pelo Chrome, com apoio de IA generativa.

**Assistente usado**: "Teste SPEC-019 (Valtéria)", cuja base é só a carta fictícia `carta-ficticia-valteria.pdf`. O
assistente "Recursos Humanos" não foi usado porque a base dele tem um documento real (CLAUDE.md). Para o passo 53, o
grupo `rh` foi ligado ao assistente de teste durante a rodada. **Estado restaurado no fim**: nome "Teste SPEC-019
(Valtéria)", descrição original, prompt vazio e nenhum grupo.

## Resultado

| Passo | O que confere | Resultado | Evidência |
|---|---|---|---|
| 46 | Card no topo, valores atuais, contadores 25/80, 72/500, 41/4000; "Salvar" e "Descartar" desabilitados | OK | `46-card-inicial.jpg` |
| 47 | Alterar o nome habilita os botões; "Descartar" volta o valor e desabilita de novo | OK | — |
| 48 | Nome de outro assistente ("Recursos Humanos"): aviso de nome repetido, sem bloquear | OK | `48-nome-repetido.jpg` |
| 49 | Prompt vazio: aviso da instrução padrão. 4100 caracteres: contador vermelho e "Salvar" desabilitado | OK | `49-prompt-vazio.jpg`, `49-prompt-acima-do-limite.jpg` |
| 50 | Gravar nome "Teste CT-138 (Valtéria)" e prompt "Responda em tópicos.": nome novo na barra lateral, nos títulos da página e no modal do acesso rápido, sem recarregar | OK | `50-gravado.jpg` |
| 51 | Conversa existente ("Explique o artigo 29"): respostas novas em tópicos, com `[1]`; resposta anterior inalterada | OK | `51-resposta-em-topicos.jpg` |
| 52 | Evento "Assistente alterado" com campos, nome antes e depois, tamanho e hash do prompt, sem texto | **Falhou e foi corrigido** (ver abaixo) | `52-auditoria-admin.jpg` |
| 53 | Curadora vê o card no assistente de teste e no jurídico (ambos com grupo `rh`); não vê no Resumidor; os assistentes sem grupo nem aparecem para ela. Alteração da descrição gravada; evento com a curadora como autora | OK | `53-auditoria-curadora.jpg` |
| 54 | `usuario.rh`: `/assistants` leva a `/chat`; sem menu Administração | OK, com ressalvas (ver abaixo) | — |
| 55 | Teclado: Nome → Descrição → Prompt → Salvar → Descartar, com anel de foco e "Descartar" pelo Enter. A 360 px (iframe da mesma origem), card de 329 px e nenhum elemento além da largura | OK | `55-teclado.jpg`, `55-360px.png` |

## Defeito do passo 52 e correção

O backend já gravava o que a D6 pede (`changed_fields`, `name_before`/`name_after` e tamanho e SHA-256 da descrição e
do prompt), mas a tela `/admin/audit` não montava o resumo do evento `assistant.updated`, e a coluna ficava vazia.

- SPEC-017, seção Frontend: regra do resumo do evento registrada antes do código.
- `frontend/src/app/shared/audit/assistant-update-summary.ts`: função pura que monta o resumo (campos alterados, nome
  antes e depois quando mudou, tamanho e os 12 primeiros caracteres do SHA-256 da descrição e do prompt alterados).
- `audit-page.component.ts`: usa a função para o evento `assistant.updated`.
- `assistant-update-summary.spec.ts`: 4 testes Vitest (nome e prompt, só descrição, prompt apagado, evento sem campos).

Depois do `docker compose up -d --build frontend`, a linha mostra, por exemplo:
`alterou: nome, prompt · nome: "Teste SPEC-019 (Valtéria)" → "Teste CT-138 (Valtéria)" · prompt: 41 caracteres
(sha256 9fbf7585f649) → 20 caracteres (sha256 3b9e9c3096af)`. Os prefixos conferem com o SHA-256 dos prompts gravados
("Responda de forma objetiva, em português." e "Responda em tópicos.").

## Ressalvas do passo 54

- **`initial_prompt` nulo em `GET /api/assistants`**: a extensão do Chrome lista as requisições, mas não o corpo, e
  a chamada exige o token da sessão, que a IA não lê. Fica coberto pelo CT-134 (integração), que confere o prompt
  oculto ao usuário comum. Conferência manual opcional: DevTools → Rede → `assistants` → Resposta.
- **Escolha automática**: o frontend só chama `POST /assistants/infer` quando não há assistente ativo. O
  `usuario.rh` tem "Recursos Humanos" como padrão, então a pergunta foi direto para ele. A inferência com o catálogo
  que inclui o prompt fica coberta pelo CT-132 e pelo CT-134 (correção da revisão de 2026-10-29).

## Observação fora do escopo

Como curadora, abrir "Documentos e permissões" com o **Resumidor de documentos** selecionado chama
`GET /assistants/system-document-summarizer/llm`, que responde 403 e gera um evento "Acesso negado" (tentativa
`assistant.llm_viewed`); a tela mostra "Você não tem permissão para esta operação.". O Resumidor é da SPEC-018. Não
foi alterado aqui; fica como achado para avaliar.
