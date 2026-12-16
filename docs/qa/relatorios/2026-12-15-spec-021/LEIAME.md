# Validação da SPEC-021 — 2026-12-15 e 2026-12-16

Rodada por Claude na pilha Docker do computador do autor (branch `feat/spec-021-langgraph-atras-de-porta`), com o CI do GitHub Actions no PR #77. Duas rodadas do roteiro `scripts/validation/spec-021.ps1`: a primeira em `f3763c5` (2026-12-15), a segunda em `4f5775a` (2026-12-16, pasta [`rodada2/`](rodada2/resumo.md)). O CT-175 foi feito à mão no Chrome do autor, em 2026-12-16.

| Etapa | Casos | Resultado |
|---|---|---|
| Testes unitários na nuvem, **sem** o `langgraph` instalado | CT-166, CT-168, CT-169 a CT-173 e os anteriores | **1170 testes**, OK (1 pulado, o de sempre) |
| Testes unitários no container | todos os unitários | 1104 testes; só as 2 falhas de ambiente conhecidas desde a SPEC-019 (`test_check_eval_reports` e `test_validate_items` procuram arquivos fora do volume montado) |
| Adaptador LangGraph real no container | CT-167; CT-169 a CT-171 com o motor real | **140 testes, OK** ([`02-langgraph-real.log`](02-langgraph-real.log)): o contrato do CT-166 e os testes do chat, do streaming, do runtime do assistente, do contexto estrutural e do resumidor, todos rodando com `LangGraphWorkflowEngine` |
| Camadas e metas do chat | CT-172, CT-173 | `py_static.py` sem violação de camada no backend (antes, 2); `ChatWithAssistantUseCase` com WMC 36 (antes 98) e o arquivo com MI 43,7 (antes 14,4); nenhuma função acima de 10 de ciclomática ou 15 de cognitiva |
| Avaliação | CT-174 | **Sem regressão** nos três conjuntos (detalhe abaixo) |
| Chat na tela | CT-175 | **Aprovado** (detalhe abaixo) |
| Regressão Playwright | — | 26 passaram; 1 pulado (o resumidor na pilha real, que pede arquivo); falhou só o CT-88 (seletor de idioma do Keycloak), defeito conhecido da issue #53, sem relação com esta SPEC |
| Mutação | — | módulos do chat 86,4% (antes 80,4%); `infer_assistant.py` 86,4% (antes 0%, sem teste) |
| Revisores | — | `architecture-guard` e `rag-quality-reviewer`: nenhum bloqueante; os não bloqueantes foram corrigidos no commit `38fe3fb` |

## CT-174: avaliação

| Conjunto | Recall@5 | MRR | Fidelidade | Fallback | Citação | Comparação |
|---|---|---|---|---|---|---|
| `nexus-docs`, rodada 1 | 1,000 | 0,890 | 0,947 | 1,00 | 0,864 | marcou fidelidade |
| `nexus-docs`, rodada 2 | 1,000 | 0,890 | **1,000** | 1,00 | 0,864 | sem regressão |
| `nexus-docs-ampliado` | 0,984 | 0,909 | 1,000 | 0,90 | 0,952 | sem regressão |
| `normativo-ficticio` | 1,000 | 1,000 | 1,000 | 0,75 | 1,000 | sem regressão |

A fidelidade da rodada 1 é variação do juiz, não regressão. A recuperação foi idêntica nas duas rodadas, e uma resposta em 19 (`arq-09`) foi julgada não fiel. O mesmo número (0,947) já tinha aparecido no código da `main`, sempre com outro item: `arq-08` em 2026-10-28 e `arq-04` em 2026-12-11. Na rodada 2, com o mesmo código, deu 1,000. Relatórios: `backend/tests/evaluation/reports/<conjunto>/2026121*-f3763c5.*` e `20261216-122158-4f5775a.*`.

## CT-175: chat na tela

O CT-175 pede o chat ponta a ponta. A suíte Playwright do chat usa respostas simuladas, então ela entrou só como regressão, e o caso foi feito à mão contra a pilha real.

Usuário `usuario.rh` do realm de desenvolvimento, no Chrome, em `http://localhost:4200`, com o backend da branch.

1. **Pergunta respondida pela base** ("Quais benefícios a empresa oferece aos colaboradores?", assistente Recursos Humanos). O texto chegou em partes: o tamanho da página subiu de 199 para 420, 827, 1327, 1665 e 1871 caracteres. O `POST /api/conversations/.../chat/stream` respondeu 200. A resposta terminou com 4 citações `[1]` a `[4]` e o bloco de fontes (`D10854.pdf`, p. 13 e 29). O primeiro trecho levou cerca de 27 s; a primeira tentativa, feita com a pilha ainda aquecendo, também foi respondida e gravada.
2. **Pergunta sem evidência** ("Qual é a capital da Mongólia?", mesma conversa). Em cerca de 4 s veio o fallback "Nao encontrei contexto suficiente nos documentos deste assistente para responder com seguranca.", sem citação e sem resposta inventada.
3. **Resumidor com documento resumido.** Um texto fictício (`ct175-politica-ficticia.txt`, política inventada de trabalho remoto da "Aurora Ltda.") foi enviado; o resumo saiu em 16 s, com visão geral, números e prazos citados. A pergunta "Quantos dias por semana posso trabalhar remotamente e qual dia é presencial?" teve a resposta "até três dias por semana [1] ... a quarta-feira [1]", com a fonte no documento.

## Achados

1. **Inferência com JSON que não é objeto** (CT-168, `architecture-guard`). Antes estourava `AttributeError` e a rota respondia 500. O autor decidiu manter a correção, registrada como D5 na SPEC: agora vale "nenhum assistente".
2. **Unitários dependiam do `langgraph`** (`rag-quality-reviewer`). O `composition.py` importava o adaptador no topo, e dois testes que só leem configuração quebravam sem a biblioteca. Corrigido: o adaptador é importado ao construir o motor.
3. **Dublê mais permissivo que o LangGraph** (`architecture-guard`). Corrigido: o dublê recusa nó com aresta simples e condicional e aresta para nó inexistente; os testes do chat também rodam com o motor real (`tests/integration/test_chat_with_langgraph.py`).
4. **Roteiro seguia com a porta 8000 ocupada** (rodada 1). O container novo do backend não subiu e a validação continuou. Corrigido em `4f5775a`: o roteiro confere a porta antes e para dizendo qual processo a ocupa. Na rodada 2 a porta estava livre.
5. **Quebras de linha** (`rag-quality-reviewer`). `domain/__init__.py` e `test_access_control.py` tinham perdido o CRLF original; restaurado.

Todos os achados foram corrigidos antes do merge.

## Pendências

Nenhuma desta SPEC. Seguem abertas, fora dela: o CT-88 (#53) e o nome "Conversa xxxx" das conversas do resumidor nos Recentes (#57), vistos de novo nesta rodada.
