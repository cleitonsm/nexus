# Validação do CT-112 (SPEC-013) — 2026-12-13

Teste manual com credenciais reais da [SPEC-013](../../../especificacao/specs/SPEC-013-chaves-de-llm-e-parametros-por-assistente.md):
duas credenciais em dois assistentes, teste da credencial e troca da padrão com recuo (D11). Executado pela tela, no
Chrome, na pilha do Compose sobre a `main` em `6959276`, com apoio de IA generativa.

**Ajuste do autor**: sem chave da OpenAI disponível, o CT-112 rodou com **duas credenciais reais do mesmo provedor
(Gemini)**, cada uma com um modelo diferente. O autor cadastrou a segunda chave pela tela; a IA não digitou chaves.

| Credencial | Provedor | Modelo padrão | Papel no teste |
|---|---|---|---|
| Padrão | Gemini (Google) | `gemini-3.8-flash` | padrão do sistema; escolhida pelo Assistente jurídico |
| Gemini teste | Gemini (Google) | `gemini-4-neon` | criada em 2026-12-13 pelo autor |

Assistentes usados: "Teste SPEC-019 (Valtéria)" (só a carta fictícia) e "Nexus Docs (avaliacao)" (documentação do
próprio Nexus).

## Resultado

| Passo | O que confere | Resultado | Evidência |
|---|---|---|---|
| 1 | "Testar" nas duas credenciais | OK: as duas responderam "OK" (`gemini-3.8-flash` e `gemini-4-neon`) | `01-teste-das-chaves.jpg` |
| 2 | Assistente com credencial própria: "Teste SPEC-019" com "Gemini teste" | OK: resposta do art. 29 com `[1]`; log `llm_source=assistant`, `llm_model=gemini-4-neon` | log 14:27 |
| 3 | Assistente que segue a padrão: "Nexus Docs" | OK: resposta com citação; log `llm_source=default`, `llm_model=gemini-3.8-flash` | log 14:28 |
| 4 | Troca da padrão com recuo (D11): "Nexus Docs" com o modelo `gemini-3.8-flash` gravado; "Gemini teste" marcada como padrão | OK: antes de confirmar, a tela lista quem passa a usar a nova padrão e quem vai recuar ("Nexus Docs (avaliacao)" para `gemini-4-neon`); depois, o assistente mostra o aviso de recuo | `02-troca-da-padrao-com-recuo.jpg`, `03-aviso-de-recuo-no-assistente.jpg` |
| 5 | Pergunta seguinte no "Nexus Docs" depois da troca | OK: resposta com citações; log `llm_source=default`, `llm_model=gemini-4-neon`, `llm_model_fell_back=true` | log 14:30 |
| 6 | A chave nunca volta (RN-39) | OK: a tela mostra só "chave configurada"; no log do backend da última hora, 0 ocorrências de prefixo de chave (`AIza`, `sk-`) e o id da credencial sai como `[redacted]` | — |

Trecho do log do backend (só os campos de resolução do LLM; horários UTC):

```
14:27:15 chat.runtime.resolved llm_source=assistant llm_model=gemini-4-neon     llm_model_fell_back=false assistant=f248c26a (Teste SPEC-019)
14:28:48 chat.runtime.resolved llm_source=default   llm_model=gemini-3.8-flash llm_model_fell_back=false assistant=167472e3 (Nexus Docs)
14:30:40 chat.runtime.resolved llm_source=default   llm_model=gemini-4-neon     llm_model_fell_back=true  assistant=167472e3 (Nexus Docs)
```

## Fora do roteiro

- **Exclusão de credencial em uso (RN-38)**: a tela pediu confirmação ao clicar em "Excluir" na "Gemini teste", então
  em uso pelo assistente de teste. A exclusão foi cancelada para não arriscar a chave real do autor. A regra (409 com a
  lista de assistentes) segue coberta pelos testes de integração CT-107 a CT-109.
- A tela de consumo não mostra o modelo por pergunta, e o título do custo ainda cita `gpt-4o-mini` (modelo do
  ambiente); por isso a prova veio do log do backend.

## Estado no fim

"Padrão" voltou a ser a credencial padrão. "Nexus Docs (avaliacao)" e "Teste SPEC-019 (Valtéria)" voltaram a seguir a
padrão, sem chave nem modelo próprios. A credencial "Gemini teste" ficou cadastrada, sem uso; o autor decide se a
mantém.
