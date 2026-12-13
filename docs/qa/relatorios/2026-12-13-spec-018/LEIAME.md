# Pendências da SPEC-018 — 2026-12-13

Fechamento da ressalva de 2026-11-04 da [SPEC-018](../../../especificacao/specs/SPEC-018-resumidor-de-documentos.md):
nova medição do RNF-40 com a D44, avaliação de não regressão do assistente piloto e o CT-152 manual. Executado na
pilha do Compose sobre a `main` em `cb8d9b2`, com apoio de IA generativa. Só os documentos fictícios de
`scripts/gerar_documentos_resumidor.py`.

Script: [`scripts/validation/spec-018-pendencias.ps1`](../../../../scripts/validation/spec-018-pendencias.ps1)
([resumo](resumo.md), 0 falhas).

## 1. RNF-40 com a D44 (resumos em paralelo)

E2E na pilha real (`summarizer.spec.ts -g "real"`, `usuario.rh`, `extenso-ficticio.pdf`): **aprovado em 2,7 min**,
incluindo o "Resumir" abaixo de 1 s (RNF-37). Tempo do resumo pela auditoria `summary_document.summarized`
([log](02-auditoria-resumo.log)):

| Rodada | Lotes | Resumo (LLM) | Tokens in / out |
|---|---|---|---|
| 2026-10-30, antes da D44 | 7 | 335 s e 339 s | 52.552 / 15.246 e 53.598 / 15.984 |
| **2026-12-13, com a D44** | 7 | **134,9 s** | 51.135 / 13.568 |

O resumo ficou 2,5 vezes mais rápido, e o total, do envio ao "Resumir", ficou abaixo da meta de 300 s. Nenhum 429 do
provedor com 4 chamadas simultâneas.

## 2. Avaliação de não regressão

`scripts\eval.ps1 nexus-docs` ([relatório](../../../../backend/tests/evaluation/reports/nexus-docs/20261213-145419-cb8d9b2.md)):
recall@5 1,000 (+0,000), MRR 0,890 (+0,000), fidelidade 1,000 (+0,053), fallback 1,000 (+0,000), cobertura de
citação 0,864 (+0,000); `regressions: nenhuma`. O filtro com escopo pessoal não afetou a recuperação do piloto.

## 3. CT-152 (roteiro manual, passos 56 a 65)

| Passo | Resultado | Evidência |
|---|---|---|
| 56 `usuario.financeiro`: resumidor padrão e boas-vindas com formatos, 25 MB, 40.000 tokens, 10 por dia e 30 dias, sem o campo cobrir o texto | OK. A área rolável termina acima do campo; a 360 px, nada passa da largura. Ressalva: o usuário hoje também vê outros dois assistentes, então a pré-condição "sem outro assistente" mudou | `56-boas-vindas-1280.jpg`, `56-boas-vindas-360.png` |
| 57 `usuario.rh`: modal com o selo "Fixo", sem caixa, contador conta o resumidor | OK ("3 de 4") | `57-acesso-rapido-fixo.jpg` |
| 58 Contrato DOCX pelo clipe: "Enviando o documento…" na hora, depois as etapas | OK: Enviado → Preparando para perguntas → Resumindo parte 1 de 1 ("Lendo o documento" passou rápido demais para o registro no DOCX; apareceu no PDF) | `58-enviando.jpg` |
| 59 Pergunta pontual durante o resumo | OK: "não encontrei" para a vigência (o contrato fictício não tem) e resposta com citação para contratada, contratante e índice | — |
| 60 Resumo automático: estrutura e 5 afirmações | OK: visão geral, pontos por cláusula, números e prazos, conclusões; prazos e multas das cláusulas 1, 2, 3, 5 e 6 conferidos contra o documento | — |
| 61 "Resumir" e "resuma em 3 tópicos para um diretor" | OK: o resumo gravado voltou em **0,10 s**; os 3 tópicos vieram com citação, e os extremos citados (R$ 130 mil e R$ 855 mil) conferem | — |
| 62 Clipe desabilitado na conversa; `.xlsx` recusado; DOCX acima do teto | OK: "Esta conversa já tem um documento…"; "Formato não aceito…" sem nenhuma chamada à API; "O documento tem 45.555 tokens; o limite é 40.000." | — |
| 63 Relatório em PDF com página em imagem | OK: "Lendo o documento"; resumo em cerca de 35 s com o prazo, o valor e o setor do anexo digitalizado (página 5, lido por OCR) | `63-resumo-pdf-com-ocr.jpg` |
| — Ata em TXT (terceiro documento do CT-152) | OK: resumo em pt-BR com a estrutura completa, em cerca de 38 s | — |
| 64 `admin.nexus`: resumidor só com o aviso e o card de LLM, sem lixeira; troca do modelo | OK: troca para "Gemini teste · gemini-4-neon" gravada e desfeita. O 404 da conversa de outra pessoa pela API não dá para provocar pela tela sem o token; segue coberto por `test_someone_elses_conversation_is_404` (CT-147) | — |
| 65 Exclusão da conversa do contrato e evento na auditoria | **Falhou e foi corrigido**: o evento existia, mas a tela mostrava o código cru e não o motivo. Depois da correção: "Documento do resumidor excluído … motivo: conversa excluída · arquivo: contrato-ficticio.docx" | `65-excluir-conversa.jpg` |

## Correções no frontend (com a regra na SPEC-018)

1. **Auditoria do resumidor** (CT-152, passo 65): rótulos "Documento enviado ao resumidor", "Resumo gerado" e
   "Documento do resumidor excluído", também no filtro; o resumo do evento mostra o motivo da exclusão
   ("conversa excluída" ou "prazo de retenção"). `shared/audit/removal-reason.ts`, 2 testes Vitest.
2. **403 do resumidor para a curadora** (achado do CT-138 da SPEC-017): a página `/assistants` montava o card de LLM
   do resumidor para quem não é administrador, e o `GET /assistants/system-document-summarizer/llm` respondia 403 com
   um evento "Acesso negado". Agora o card do resumidor é só do administrador, como a D3 já dizia.
   `canSeeAssistantLlm` em `shared/assistants/assistant-profile.ts`, 1 teste Vitest. Conferido como `curadora.rh`:
   só o aviso, sem chamada à rota e sem alerta.

## Observações para o autor (sem alteração)

- **Citações em documento pequeno**: o resumo é feito por lotes de 4 a 8 mil tokens (RN-63), e cada `[n]` aponta
  para o lote, com a página inicial dele (RN-62). Documento que cabe num lote só sai com uma citação única: no
  relatório em PDF, até o anexo da página 5 aparece como "[1] p. 1". Está de acordo com a regra escrita, mas é mais
  grosseiro do que a D29 sugere ("cada ponto cita a seção de origem e, em PDF, a página").
- Conversas do resumidor que só têm o documento aparecem nos Recentes como "Conversa 1beaf16f" (id), sem o nome do
  arquivo.
