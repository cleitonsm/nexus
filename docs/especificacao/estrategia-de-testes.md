# Estratégia de Testes — Evolução RAG Enterprise

Notação: `CT-XX` — Caso de Teste.
Este documento define como os requisitos RF-24 a RF-63 serão verificados. Os testes são escritos
**antes** da implementação de cada fase, a partir dos critérios de aceitação
(ver [`criterios-de-aceitacao.md`](criterios-de-aceitacao.md) e [`specs/`](specs/README.md)).

---

## Níveis de Teste

| Nível | Onde fica | O que cobre | Dependências |
|-------|-----------|-------------|--------------|
| Unitário (backend) | `backend/tests/unit` (`unittest`) | Domínio e casos de uso, com portas substituídas por dublês | Nenhuma: sem Docker, banco, Qdrant, Keycloak ou LLM real |
| Unitário (frontend) | `frontend/src/**/*.spec.ts` (Vitest) | Reducers, selectors, effects e guards | Nenhuma |
| Integração | `backend/tests/integration` | Adaptadores reais contra PostgreSQL, Qdrant e Keycloak em containers | Docker Compose |
| Avaliação de qualidade | `backend/tests/evaluation` | Recall@k, MRR, fidelidade e fallback contra o conjunto de referência | Docker Compose e LLM configurado |
| Ponta a ponta manual | `docs/qa/` | Roteiros de validação pela interface | Ambiente completo |

A proporção segue a pirâmide de testes: muitos unitários, integração nos pontos de contato com
infraestrutura e poucos roteiros ponta a ponta.

## Diretrizes

- Cada teste referencia o requisito ou a regra que verifica, no nome ou na docstring.
- Padrão Arrange–Act–Assert, um comportamento por teste.
- Casos normal, de limite e de erro para cada caso de uso, como já exigido no projeto.
- Dublês existentes são reaproveitados (`fake_llm`, `LocalHashEmbeddingGateway`); os novos
  adaptadores reais são exercitados apenas nos testes de integração.
- Cobertura mínima de 80% em `domain` e `application` (RNF-30).
- Nenhum teste é ignorado ou comentado sem justificativa registrada.

---

## Casos de Teste por Fase

### Fase 1 — Avaliação e linha de base

| ID    | Nível | Descrição | Verifica |
|-------|-------|-----------|----------|
| CT-01 | Unitário | Cálculo de recall@k e MRR com resultados conhecidos | RF-25 |
| CT-02 | Unitário | Item do conjunto de referência sem documento de origem é rejeitado | RF-24, RN-15 |
| CT-03 | Unitário | Comparação entre relatórios aponta regressão acima da tolerância | RF-26, RN-14 |
| CT-04 | Integração | Comando de avaliação gera relatório com commit, modelos e parâmetros | RF-25, RF-26 |
| CT-05 | Integração | Toda linha de log é JSON válido e contém o identificador da requisição | RF-27 |

### Fase 2 — Recuperação semântica

| ID    | Nível | Descrição | Verifica |
|-------|-------|-----------|----------|
| CT-06 | Unitário | Chunker não corta frases nem separa cabeçalho e linhas de uma tabela | RF-29 |
| CT-07 | Unitário | Nenhum chunk excede o limite de tokens configurado | RF-29 |
| CT-08 | Unitário | Cada chunk carrega seção, página e modelo de embedding; o documento registra modelo e versão do pipeline | RF-30, RF-32 |
| CT-09 | Unitário | Reindexação com falha mantém a collection vigente | RF-31 |
| CT-10 | Integração | Adaptador de embeddings real devolve vetores de 384 dimensões sem acesso à rede | RF-28, RNF-26 |
| CT-11 | Integração | Paráfrase recupera o trecho correto entre os cinco primeiros | RF-28, HU-17 |
| CT-12 | Integração | Troca de alias durante consultas concorrentes não gera erro | RF-31, RNF-18 |
| CT-13 | Avaliação | Recall@5 igual ou superior a 0,80 no assistente piloto | RNF-19 |

### Fase 3 — Busca híbrida, reranking e citações

| ID    | Nível | Descrição | Verifica |
|-------|-------|-----------|----------|
| CT-14 | Unitário | Nó de avaliação aciona fallback quando nenhum candidato atinge a nota mínima | RF-35, RN-17 |
| CT-15 | Unitário | Resposta sem citação válida é substituída pelo fallback | RF-37, RN-18 |
| CT-16 | Unitário | Histórico é truncado pelo orçamento preservando as mensagens recentes | RF-39, RN-19 |
| CT-17 | Unitário | Pergunta de continuação é reescrita com o tema do histórico (LLM fake) | RF-36 |
| CT-18 | Integração | Termo exato raro ("NR-35") é recuperado pela busca híbrida | RF-33, HU-19 |
| CT-19 | Integração | Reranker reordena candidatos e mantém os N melhores | RF-34 |
| CT-20 | Integração | Citações são persistidas com a mensagem e devolvidas pela API | RF-37 |
| CT-21 | Unitário (frontend) | Reducer armazena as fontes e o seletor as expõe por mensagem | RF-38 |
| CT-22 | Avaliação | Fidelidade igual ou superior a 0,90 e fallback correto igual ou superior a 90% | RNF-20, RNF-21 |

### Fase 4 — Autenticação e controle de acesso

| ID    | Nível | Descrição | Verifica |
|-------|-------|-----------|----------|
| CT-23 | Unitário | Token com assinatura, emissor, audiência ou validade incorretos é rejeitado | RNF-22 |
| CT-24 | Unitário | Política de acesso nega assistente sem grupo a usuário comum | RN-22 |
| CT-25 | Unitário | Restrição de documento não amplia o acesso do assistente | RN-23 |
| CT-26 | Integração | Todas as rotas, exceto `/health`, respondem 401 sem token | RF-40 |
| CT-27 | Integração | Usuário de outro grupo recebe 403 ao conversar com o assistente | RF-42 |
| CT-28 | Integração | Trecho de documento restrito não é recuperado para usuário não autorizado | RF-43, RNF-23 |
| CT-29 | Integração | Conversa de outro usuário responde 404 | RF-44, RN-24 |
| CT-30 | Integração | Rotas de administração da chave do LLM respondem 403 a não administradores, com papéis lidos do token | RF-41, RF-47 |
| CT-31 | Integração | Eventos de auditoria são gravados e não podem ser alterados | RF-45, RN-25 |
| CT-32 | Unitário (frontend) | Guard redireciona para o login sem sessão e oculta itens por papel | RF-46 |

### Fase 5 — Ingestão e ciclo de vida

| ID    | Nível | Descrição | Verifica |
|-------|-------|-----------|----------|
| CT-33 | Unitário | Upload registra documento "pendente", armazena o arquivo original e enfileira o job | RF-48, RF-49, RF-54 |
| CT-34 | Unitário | Arquivo com `content_hash` existente não gera novo documento | RF-52, RN-26 |
| CT-35 | Unitário | Terceira falha leva o documento ao estado "falhou" com motivo | RF-55, RN-30 |
| CT-36 | Unitário | Substituição mantém a versão anterior se a nova falhar | RF-51, RN-28 |
| CT-37 | Integração | Job reprocessado após queda do worker não duplica chunks | RNF-27 |
| CT-38 | Integração | Exclusão remove vetores por `document_id` e o arquivo original | RF-50, RN-29 |
| CT-39 | Integração | PDF digitalizado é indexado via OCR local | RF-53 |
| CT-40 | Integração | Upload de 25 MB responde em até 2 segundos | RNF-17 |

### Fase 6 — Operação e governança

| ID    | Nível | Descrição | Verifica |
|-------|-------|-----------|----------|
| CT-41 | Unitário | Limite de uso bloqueia a pergunta seguinte e informa a próxima janela | RF-59, RN-32 |
| CT-42 | Unitário | Instrução embutida em trecho recuperado não altera o prompt de sistema | RF-60, RN-31 |
| CT-43 | Unitário | Feedback negativo fica disponível ao curador como candidato | RF-61, RN-33 |
| CT-44 | Integração | Rastreamento contém um span por nó do grafo e o identificador da requisição; métricas de latência, tokens e custo são expostas | RF-56, RF-57, RNF-29 |
| CT-45 | Integração | Endpoint de streaming entrega a resposta em partes e as fontes ao final | RF-58 |
| CT-46 | Integração | Logs e spans não contêm token, chave de API nem texto integral de documento | RNF-25 |
| CT-47 | Integração | Restauração de backup em ambiente limpo recupera dados e buscas | RF-63, RNF-28 |
| CT-48 | Integração contínua | Avaliação com regressão simulada faz o pipeline falhar | RF-62 |

### SPEC-007 — Endurecimento

| ID | Nível | Descrição | Verifica |
|----|-------|-----------|----------|
| CT-58 | Unitário e integração | `POST /messages` recusa os papéis `assistant` e `system` (422) | RF-64 |
| CT-59 | Unitário | Upload lido em blocos: 413 pelo `Content-Length` e pelo fluxo, sem carregar o arquivo inteiro | RF-65 |
| CT-60 | Unitário e integração | Dois workers: quem perdeu a reserva não renova, não grava nem altera o alias; reserva renovada impede a devolução à fila | RF-66 |
| CT-61 | Unitário | Segredo ausente ou padrão fora de `APP_ENV=local` impede a partida, sem citar o valor | RF-67 |
| CT-62 | Unitário | O comando de avaliação envia e processa os documentos do piloto; falha de indexação é reportada | CT-04 |
| CT-63 | Unitário | `LLMConnection` aceita presets e URL personalizada válida; recusa modelo vazio, com espaço ou longo, URL sem `https`, com usuário/senha, parâmetros ou fragmento | RF-69 |
| CT-64 | Unitário | Resolução: sem valor gravado vale o ambiente (provedor inferido pela URL); o gravado vence — **removido na SPEC-013 (D9); ver CT-103** | RF-68, RF-70 |
| CT-65 | Unitário | Consulta e alteração exigem administrador; a negativa é auditada — **removido na SPEC-013 (D9); ver CT-105** | RF-71 |
| CT-66 | Unitário | A alteração grava, audita anterior e novo sem a chave e vale na resolução seguinte — **removido na SPEC-013 (D9); ver CT-104** | RF-69, RF-71 |
| CT-67 | Unitário | Preset fixa a URL do provedor mesmo que o cliente envie outra; `http` só no ambiente local | RF-69 |
| CT-68 | Integração | `GET` e `PUT /admin/llm-settings`: 200, 422 e 403 — **removido na SPEC-013 (D9); ver CT-109** | RF-68, RF-69, RF-71 |
| CT-69 | Vitest | Reducer e seletor da conexão (carregada, salva, erro) — **removido na SPEC-013 (D9); ver CT-110** | RF-72 |
| CT-70 | Manual | Gemini real: "Testar LLM" responde `ok` com a chave de teste do autor | RF-70 |
| CT-71 | Unitário | O cliente do LLM repete em 503, 429 e falha de conexão e entrega na tentativa seguinte, esperando 1 s e 3 s | RF-73 |
| CT-72 | Unitário | Não repete em 400, 401, 403 e 404; esgotadas as três tentativas devolve o erro atual | RF-73 |
| CT-73 | Unitário | O streaming repete só a abertura da conexão; depois que o provedor respondeu não repete | RF-73 |
| CT-74 | Unitário | Grupo desconhecido recusado no envio e na restrição do documento, com os nomes recusados; nada é gravado | RF-74 |
| CT-75 | Unitário e integração | Grupo existente (com e sem barra inicial) aceito; lista vazia não consulta o Keycloak; Keycloak indisponível aceita e registra aviso | RF-74 |
| CT-76 | Integração | A rota de envio responde 422 para grupo desconhecido, sem gravar | RF-74 |
| CT-77 | Manual | Subida com `qdrant-client` 1.11.3 sem o aviso de versão; indexação e busca híbrida funcionam | SPEC-009 D1 |
| CT-78 | Unitário (Vitest) | Menu Administração: 6 itens ordenados para admin, 2 para curador, nenhum para usuário e sem sessão | RF-76 |
| CT-79 | Unitário (Vitest) | Selecionar assistente abre o chat em branco; recarregar as recentes não abre nem troca a conversa atual | RF-77 |
| CT-80 | Unitário (Vitest) | Selecionar assistente, conversa ou criar conversa leva a `/chat` fora do chat; já no chat, não navega | RF-77 |
| CT-81 | E2E (Playwright) | Barra lateral por papel: itens do menu Administração; usuário comum sem o botão; ninguém vê o link Conversas | RF-75, RF-76 |
| CT-82 | E2E (Playwright) | Na Auditoria, selecionar um assistente leva ao chat em branco com as recentes listadas | RF-77 |
| CT-83 | E2E (Playwright) | Menu pelo teclado (Enter, setas, Esc com foco de volta) e fechamento por clique fora | RF-78 |
| CT-84 | E2E (Playwright) | `/admin` leva ao chat | SPEC-010 D6 |
| CT-85 | Manual (Docker) | A imagem derivada do Keycloak constrói, o serviço fica saudável e o tema `nexus` aparece no realm | RF-79 |
| CT-86 | E2E (Playwright) | Login, logout e acesso negado da suíte existente passam com o tema | RNF-34 |
| CT-87 | E2E (Playwright) | O login carrega `nexus.css`, mostra marca e selo e o botão `#kc-login` em pílula indigo-600 | RF-79, RF-80 |
| CT-88 | E2E (Playwright) | Senha errada mostra o erro no cartão; trocar para `en` mostra "Sign in" | RF-79, RF-81 |
| CT-89 | Manual (visual) | Capturas a 360 px e 1280 px de login, erro, `logout-confirm` e `error`; contraste AA | RNF-35, RNF-36 |
| CT-90 | Manual (visual) | O shell mantém o fundo `#0f172a` depois da troca das classes `gemini-*` | SPEC-011 D8 |
| CT-91 | Unitário | Títulos normativos e seus níveis (D4), limiar de 5 artigos (D3), `Art. N` no prefixo de todo trecho do artigo e `legal_article` no trecho | RF-82, RF-83 |
| CT-92 | Unitário | Tokenização BM25 da D5: `5º`/`5o`/`5ª` → `5`, `artigo`/`art`, `§`/`parágrafo`; documento e pergunta geram os mesmos termos | RF-84 |
| CT-93 | Unitário | Referência na pergunta (artigo, `-A`, inciso em romano, parágrafo, parágrafo único); perguntas sem referência não disparam | RF-85 |
| CT-94 | Unitário | Contexto estrutural: artigo inteiro em ordem, grupos do usuário, escolha do documento (D7), orçamento e intervalo omitido (D8), chat com e sem streaming e avaliação | RF-85, RN-34 a RN-36 |
| CT-95 | Unitário | Instrução de sistema com a regra de formato depois do prompt inicial; aviso de omissão por último | RF-86 |
| CT-96 | Integração (Docker) | `fetch_article` no Qdrant real: filtro de grupos, `active`, ordem por `chunk_index`, limite e collection inexistente | RF-83, RN-34 |
| CT-97 | Avaliação | Conjunto `normativo-ficticio`: recall@k e MRR por dispositivo; sem regressão em `nexus-docs` e `nexus-docs-ampliado` | SPEC-012 |
| CT-98 | Manual | Constituição real no ambiente do autor: "Explique o artigo 5" lista os incisos e parágrafos com citações e resumo; "inciso XI do art. 5º" responde sucinto | SPEC-012 |
| CT-99 | Unitário | `LLMCredential`: nome, URL (regras da SPEC-008 D3, também na construção direta), modelos sem repetição, modelo padrão na lista, preço de entrada e saída juntos e não negativos | RF-87, RN-39, D8 |
| CT-100 | Unitário | `RetrievalProfile`: faixas da D6, tipos estritos, top_k ≤ candidatos; resolução por campo com origem; na pergunta nunca falha (top_k limitado) | RF-91, RN-41, T3 |
| CT-101 | Unitário | RN-37: primeira credencial nasce padrão; marcar outra desmarca a anterior; impacto da troca (D11) | RF-88, RN-37 |
| CT-102 | Unitário | RN-38: padrão e credencial escolhida não saem (409 com os assistentes); modelo em uso não sai da lista | RN-38 |
| CT-103 | Unitário | Resolução por pergunta: assistente → padrão → ambiente; recuo do modelo (D11); preço do modelo (D8); chave que não decifra vira "sem chave" | RN-40, RN-41 |
| CT-104 | Unitário + Integração | A chave nunca volta em DTO, log, auditoria, `repr` nem no 422; rotação mantém o id; destino novo exige chave nova (D12) | RN-39, D12 |
| CT-105 | Unitário | Permissões da D7 (credenciais e LLM do assistente só administrador; recuperação também curador do assistente; 403 antes de 404) e auditoria da RF-94, inclusive negativas | RF-94, D7 |
| CT-106 | Unitário | Chat com e sem streaming usa credencial, modelo e parâmetros do assistente; fallback pela nota do reranker com híbrida desligada sem chamar o LLM; consumo com o modelo e o preço do assistente, inclusive em falha; teto do `top_k` da requisição | RF-90, RF-91, D3, D8 |
| CT-107 | Integração (Docker) | Migrações `0010` (cópia da chave e do `llm_connection`) e `0011` (remoção), `downgrade`; índices e FK fecham as corridas; repositórios | D10, T9, RN-37, RN-38 |
| CT-108 | Integração (Docker) | Busca só densa no Qdrant real com filtro de grupos e `active` | D3, RN-42 |
| CT-109 | Integração | Rotas `/admin/llm-credentials`, `/llm-credentials/options`, `/assistants/{id}/llm` e `/retrieval-settings` (200, 403, 404, 409, 422) | RF-87 a RF-91 |
| CT-110 | Vitest | Regras de tela (modelos, destino, conflito, rascunho da recuperação), reducer, seletores e effects do `llmConfig` | RF-92, RF-93 |
| CT-111 | Avaliação | `nexus-docs`, `nexus-docs-ampliado` e `normativo-ficticio` sem configuração gravada: sem regressão; relatório registra `baseline_comparable` | Objetivo da SPEC-013 |
| CT-112 | Manual | Duas credenciais reais (OpenAI e Gemini; em 2026-12-13, duas Gemini por decisão do autor) em dois assistentes; troca da padrão com recuo; teste da credencial | SPEC-013 |
| CT-124 | Unitário | `HomeAssistantSelection` (1 a 4, sem repetição, padrão entre os marcados, `code` de cada regra) e `effective_home_assistants` (filtro por visibilidade, ordem da D7, padrão perdido, D4) | RN-47, RN-49, D4, D8 |
| CT-125 | Unitário | Casos de uso do acesso rápido: assistente sem acesso, inexistente ou id em branco → `assistant_not_available`; dono = usuário do token; sem auditoria; perda de grupo filtra sem apagar | RF-106, RN-48, RN-50 |
| CT-126 | Integração (Docker) | Migração `0012` (sobe e desce), troca atômica da seleção, um padrão por usuário garantido pelo índice, cascata ao excluir o assistente | RF-106, D8 |
| CT-127 | Integração | `GET`/`PUT /me/home-assistants`: D4, 422 com o `code` da regra, corpo malformado, isolamento entre usuários, perda de grupo, sem auditoria | RF-103, RF-106, RN-47, RN-48 |
| CT-128 | Vitest | Regras do modal (limite, padrão automático, contador), cartões efetivos, reducer, seletor e effects (`applyDefaultAssistant` sem navegar; conversa aberta nunca trocada) | RF-104, RF-105, RF-107 |
| CT-129 | E2E (Playwright) | Sem escolha: 4 cartões e o primeiro marcado; personalizar, salvar, recarregar e ver o padrão marcado; modal sem padrão não salva; "Nova conversa" volta ao padrão | RF-103 a RF-107 |
| CT-130 | Manual (visual) | Cartões de 240 px, selo "Padrão", modal e contador a 360 px e 1280 px | RF-104, RF-107 |
| CT-131 | Unitário | `build_assistant_profile` (limites 80/500/4000 com 0, máximo e máximo + 1; vazio → `None`; `code` de cada regra; mensagem sem o texto) e `assistant_profile_changes` | RN-51, D3, D4 |
| CT-132 | Unitário | `UpdateAssistantUseCase`: admin e curador do assistente editam; usuário comum e curador de outro → negado e auditado; sem grupo → só admin; inexistente → 403/404; excluído no meio não é recriado; sem alteração não grava nem audita; evento com hash e tamanho, sem texto; prompt oculto na listagem a quem não edita | RF-108, RF-111, RN-52 a RN-54, D5, D6 |
| CT-133 | Unitário | `build_answer_instruction` com prompt editado começa por ele e mantém formato e citação; prompt apagado → instrução padrão | RF-109, D4 |
| CT-134 | Integração | `PUT /assistants/{id}`: 200 (admin e curador), 403 auditado, 404, 422 por `code` sem ecoar o texto, corpo malformado, campos vazios → `null`; grupos e LLM intactos; `GET /assistants` com prompt só para quem edita | RF-108, RF-111, RN-51 a RN-54 |
| CT-135 | Integração (Docker) | `update_profile` no PostgreSQL 16: só as três colunas, perfil de recuperação preservado; inexistente → `None` sem linha nova | RN-54 |
| CT-136 | Vitest | Regras puras (limites, normalização, diferença, nome repetido, quem vê o card, erro por `code`), reducer e effect de `updateAssistant` | RF-110, D1, D8 |
| CT-137 | E2E (Playwright) | Editar nome e prompt, ver o nome novo na barra lateral sem recarregar, recarregar e conferir; usuário comum não vê o card | RF-108, RF-110 |
| CT-138 | Manual (visual) | Card "Dados do assistente" a 360 px e 1280 px: contadores, aviso do prompt vazio, aviso de nome repetido e foco por teclado | RF-110 |
| CT-153 | Unitário | Disposições transitórias como nível 1, caminho e pergunta com ADCT, rótulo do dispositivo, marca de alteração e nome de documento sanitizado | RF-121, RF-123, SPEC-019 D1 |
| CT-154 | Unitário | Escolha do artigo com e sem menção ao ADCT; a pista da busca híbrida não cruza a parte; filtro vazio volta à regra da SPEC-012 | RF-122 |
| CT-155 | Unitário | Extração: inciso e caput repetidos, marca de alteração, mesmo rótulo em níveis diferentes, "(Revogado)" mantido, linha continuada sai junto, nome de capítulo continua subtítulo | RF-123, RN-69 |
| CT-156 | Unitário | Aviso do caminho estrutural: documentos lidos sanitizados, redação em vigor, omissão por último; caminho híbrido sem o aviso | RF-124, RN-68 |
| CT-157 | Manual + Unitário | Constituição real, depois de reindexar: "art. 5 do CDC" não responde com a Constituição; "Explique o artigo 6" traz um caput só. ADCT e redação antiga com o PDF fictício `carta-ficticia-valteria.pdf` (no chat e em `FictitiousPdfTestCase`) | SPEC-019 |
| CT-158 | Avaliação | `nexus-docs`, `nexus-docs-ampliado` e `normativo-ficticio` sem regressão acima da tolerância | SPEC-019 |
| CT-159 | Unitário | `compare.py`: violação de camada fora da linha de base bloqueia e sai com 1 (`test_metrics_compare.py`) | SPEC-020 |
| CT-160 | Unitário | `compare.py`: exceção registrada do `langgraph` (presente na linha de base) não bloqueia; violação removida aparece como melhora | SPEC-020 |
| CT-161 | Unitário | `compare.py`: cobertura de domínio + aplicação 79,9% bloqueia; 80,0% e 80,1% não; sem `cobertura.json`, aviso | SPEC-020 |
| CT-162 | Unitário | `compare.py`: função nova ou alterada com ciclomática 21 bloqueia; 20 e 11 só comentam; 10 não aparece; cognitiva 16 comenta, 15 não | SPEC-020 |
| CT-163 | CI na branch | Job `maintainability` num PR real em até 10 min; mutação dos módulos alterados; processo medido no checkout do PR (`test_metrics_process.py`); bloqueio validado num PR descartável | SPEC-020 |
| CT-164 | CI na branch | Comentário no PR com a origem da linha de base, editado a cada push sem duplicar | SPEC-020 |
| CT-165 | Manual | Relatório da release pelo procedimento da skill `measuring-nexus-maintainability` (seção 4) | SPEC-020 |
| CT-200 | Manual | Perfil `qualidade`: SonarQube só em `127.0.0.1`, `sonar.sh` analisa backend e frontend e grava `sonar.json`; `SONAR_TOKEN` fora do git | SPEC-020 |
| CT-166 | Unitário | Contrato da porta `WorkflowEngine` com o dublê sequencial: nós em sequência, junção do estado, aresta condicional e `END` (`test_workflow_port.py`, `workflow_contract.py`) | SPEC-021 |
| CT-167 | Integração | O adaptador LangGraph cumpre o mesmo contrato (`tests/integration/test_langgraph_workflow_engine.py`) | SPEC-021 |
| CT-168 | Unitário | Inferência do assistente: escolhido, id inválido, resposta fora do formato, sem assistentes não chama o LLM (`test_infer_assistant.py`) | SPEC-021 |
| CT-169 | Unitário e integração | Chat sem streaming com as mesmas respostas; também com o LangGraph real (`test_chat_with_langgraph.py`) | SPEC-021 |
| CT-170 | Unitário e integração | Streaming com `delta`, `replace` e `done` na mesma ordem; também com o LangGraph real | SPEC-021 |
| CT-171 | Unitário | Um trecho `chat.<nó>` por nó nos caminhos dos três grafos (`test_chat_services_spec021.py`) | SPEC-021 |
| CT-172 | Métrica | Nenhuma violação de camada no backend (`test_layer_rules_spec021.py`, `py_static.py`) | SPEC-021 |
| CT-173 | Métrica | `chat_with_assistant.py` com WMC ≤ 50, MI ≥ 20 e nenhuma função acima de 10 de ciclomática ou 15 de cognitiva | SPEC-021 |
| CT-174 | Avaliação | `nexus-docs`, `nexus-docs-ampliado` e `normativo-ficticio` sem regressão acima da tolerância | SPEC-021 |
| CT-175 | E2E manual | Chat ponta a ponta na pilha real (resposta citada em streaming, fallback, resumidor); Playwright como regressão | SPEC-021 |
| CT-176 | Unitário | Reducers das fatias `ui`, `home`, `admin`, `documents`, `assistants` e `conversations` com os mesmos estados de antes da divisão | SPEC-022 |
| CT-177 | Unitário | Effects das fatias novas com as mesmas chamadas HTTP, cada uma pelo serviço da fatia | SPEC-022 |
| CT-178 | Unitário | Seletores públicos de `store/index.ts` com o mesmo nome e o mesmo resultado | SPEC-022 |
| CT-179 | Métrica | Zero violação de pasta no frontend (`ts_static.cjs`): `core` só importa `shared/models` | SPEC-022 |
| CT-180 | Métrica | Nenhum arquivo de fatia acima de 400 linhas; ciclomática ≤ 10 e cognitiva ≤ 15 em toda função do frontend | SPEC-022 |
| CT-181 | Unitário | Matriz de visibilidade por papel e tipo de assistente sem mudança | SPEC-022 |
| CT-182 | Build | Build de produção com `strictTemplates` | SPEC-022 |
| CT-183 | E2E | Suíte Playwright completa sem regressão | SPEC-022 |
| CT-184 | Manual | Conferência visual das telas principais (início, chat, resumidor, assistentes, documentos e administração) | SPEC-022 |
| CT-185 | Unitário | Suíte inteira sem mudança de teste além de imports, depois da divisão de portas e repositórios e das 28 extrações | SPEC-023 |
| CT-186 | Integração | Repositórios e rotas no PostgreSQL 16 real (`*_storage`, `*_api`, `api_routes`, `migrations`, `consistency_check`, `chat_citations`) | SPEC-023 |
| CT-187 | Unitário | Imports antigos de `src.domain`, `src.domain.interfaces` e `infrastructure.database.repositories` continuam válidos | SPEC-023 |
| CT-188 | Métrica | MI ≥ 10 em todo módulo do backend; ciclomática ≤ 10 e cognitiva ≤ 15 em toda função (`py_static.py`) | SPEC-023 |
| CT-189 | Métrica | Duplicação ≤ 3% por camada, sem as migrações (`py_dup.py`) | SPEC-023 |
| CT-190 | Unitário | Evento de auditoria do resumidor igual ao de referência, inclusive na retomada | SPEC-023 |
| CT-191 | Mutação | `document_summary.py` e `summarize_document.py` sem queda de mutation score | SPEC-023 |
| CT-192 | Unitário | Fronteiras de nomes e identificadores (`AssistantName` 79/80/81, `CollectionName` 62/63/64), `AuditQuery` e registros imutáveis (`frozen` e `slots` em todo dataclass de domínio e aplicação) | SPEC-024 |
| CT-193 | Unitário | Limites de uso -1/0/máximo/máximo+1, janela de 60 s contra 59 s com `retry_at`, `UsageQuery` e relatório de consumo de 1 a 500 linhas | SPEC-024 |
| CT-194 | Unitário | `document_summary.py`: palavras do resumo 300 a 1000, seção no máximo de 8 mil tokens, junção do último lote, grupos de consolidação e mensagens de progresso | SPEC-024 |
| CT-195 | Unitário | Auditoria: página de 199/200/201 eventos, filtros gravados na consulta e retenção mínima de 1 dia | SPEC-024 |
| CT-196 | Unitário | `CitationDTO`: documento disponível salvo quando excluído | SPEC-024 |
| CT-197 | Unitário | Job do resumidor: mini-resumo de 150 a 500 palavras, espera da nova tentativa, consumo com e sem falha, trechos com injeção na auditoria, um e dois grupos no limite de 8 mil tokens | SPEC-024 |
| CT-198 | Mutação | Domínio ≥ 85% com `mutate.py --sempre test_spec024_immutable_records` | SPEC-024 |
| CT-199 | Mutação | Aplicação ≥ 80% com `mutate.py --sempre test_spec024_immutable_records` | SPEC-024 |
| CT-139 a CT-152 | SPEC-018 | Resumidor de documentos: roteamento, lotes e tamanho do resumo, cartão fixo, acesso e RN-55, envio, worker (contagem, escopo, resumo hierárquico), finalidade, API, Qdrant com escopo pessoal, migração `0013`, Vitest, E2E e roteiro manual. A tabela completa está na [SPEC-018](specs/SPEC-018-resumidor-de-documentos.md#estratégia-de-testes) | RF-112 a RF-120 |

---

## Testes de Segurança Recorrentes

Executados a cada mudança nas fases 4 a 6, por serem os de maior impacto em caso de falha:

- isolamento entre assistentes (já existente no MVP) e entre grupos (CT-27, CT-28);
- privacidade de conversas (CT-29);
- ausência de segredos em logs e respostas (CT-46 e os testes do ADR 0005);
- validação de token (CT-23, CT-26).

## Critério de Conclusão de uma Fase

Uma fase só é considerada concluída quando:

1. a especificação SDD correspondente está com status `Aprovada` e depois `Implementada`;
2. todos os casos de teste da fase passam, sem testes ignorados;
3. a avaliação de qualidade não apresenta regressão (RN-14);
4. ADRs, diagramas e documentos de infraestrutura afetados foram atualizados;
5. o roteiro manual em [`docs/qa/validacao-manual-rag-enterprise.md`](../qa/validacao-manual-rag-enterprise.md) foi executado para a fase.

---

## Situação dos Casos de Teste

Atualizado em 2026-10-24. A campanha oficial `validacao-final-rc8` (V0 a V8) executou todos os casos automatizados: ver o [RESUMO](../qa/relatorios/2026-10-24-rc8/RESUMO-validacao-final.md). Antes dela, "Executado no Docker" remete ao [registro da rodada de integração](../qa/relatorios/2026-10-16-rodada-integracao/LEIAME.md)
(2026-10-15/16) ou aos logs de `docs/qa/relatorios/2026-10-19-*` e `2026-10-20-*`. Nada disso substitui a
campanha V0 a V8: na V3 o orquestrador roda **toda** a pasta `backend/tests/integration` e reprova se algum
teste for pulado.

### Executados com sucesso

| Casos | Onde rodou | Onde |
|-------|------------|------|
| SPEC-017: CT-134 (10 testes, inclusive a escolha automática com o prompt para o usuário comum) e CT-135 (2 testes no PostgreSQL 16, banco temporário com migrações `0001` a `0012`): 12 de integração, nenhum pulado | Container do backend na pilha local do autor, 2026-10-29 | `backend/tests/integration/test_assistant_update_api.py`, `test_assistant_profile_storage.py` |
| SPEC-018: CT-147 a CT-149 (20 testes: migração `0013` e repositórios no PostgreSQL 16, rotas do resumidor e escopo pessoal no Qdrant real) e, antes, os 82 testes de API das rotas afetadas, inclusive CT-127 ajustado | Container do backend na pilha local do autor, 2026-10-30 | `backend/tests/integration/test_document_summarizer_storage.py`, `test_summarizer_api.py`, `test_personal_scope_qdrant.py` |
| SPEC-018: CT-139 a CT-146 e CT-150 (unitários com o executor mínimo de `langgraph`, sem falha nova sobre a linha de base de 900; `ruff` limpo; Vitest 238/238 e `ngc` sem erro). Achado da validação manual do autor: o `TracedVectorStore` não repassava o escopo pessoal (500 na pergunta pontual), corrigido com teste | Fora do Docker e pilha do autor, 2026-10-30 | `backend/tests/unit/test_summar*`, `test_document_summary.py`, `test_traced_vector_store.py`, `frontend/src/app/**/summarizer*` |
| SPEC-017: CT-137 no Playwright (5/5: admin edita nome e prompt e vê o nome novo sem recarregar e após recarregar; aviso do prompt vazio e bloqueio acima de 4000; curadora vê o card no assistente que cura e não no sem grupo dela; usuário comum não chega à tela) | Pilha local do autor, 2026-10-29 | `frontend/e2e/assistant-edit.spec.ts` |
| SPEC-017: CT-131 a CT-133 (900 unitários na suíte, com o caso da escolha automática da revisão; 2 falhas só por arquivos fora da cópia: `scripts/validation` e dados de exemplo; `langgraph` substituído por executor mínimo porque a sandbox não tinha PyPI) e `ruff check --select F,E9` limpo; CT-136 com `npm test` (221 testes, 24 arquivos). CT-134 e CT-135 aprovados depois no container (linha acima) | Fora do Docker, 2026-10-29 | `backend/tests/unit/test_assistant_profile.py`, `test_update_assistant_use_case.py`, `frontend/src/app/shared/assistants/` |
| SPEC-016: CT-124 e CT-125 (21 unitários), CT-127 (8 de integração, com dublês e sem banco) e CT-128 (`npm test`); funcionamento no navegador confirmado pelo autor | Fora do Docker, 2026-10-28 sobre `eed76ed` | `backend/tests/unit/test_home_assistants*.py`, `backend/tests/integration/test_home_assistants_api.py`, `frontend/src/app/shared/home/` |
| SPEC-016: CT-126 (6 testes) e, como regressão, CT-49 `test_migrations`, CT-107 e CT-127: 24 de integração, nenhum pulado; migrações `0001` a `0012` aplicadas pelo Alembic real | PostgreSQL 16.15 local, fora do container, 2026-10-29 sobre `fbaf091` | `backend/tests/integration/test_home_assistants_storage.py` |
| SPEC-016: CT-129 no Playwright (4/4: sem escolha, personalizar e recarregar, modal sem padrão, "Nova conversa" volta ao padrão) | Pilha local do autor, 2026-10-29 | `frontend/e2e/home-assistants.spec.ts` |
| SPEC-016: CT-130 (passos 38 a 43 e 45 no Chrome: padrão marcado e selo, modal "n de 4", teclado com foco preso e Esc sem salvar, troca do padrão, recarregar, "Nova conversa", isolamento entre `usuario.rh` e `usuario.financeiro`; a 360 px, sem rolagem horizontal, cartões de 240 px e modal com 16 px de margem). Quatro cartões, limite de 4 e o passo 44 ficaram com o CT-129 e o CT-127, sem alterar permissões da pilha | Pilha local do autor, 2026-10-29 | `docs/qa/validacao-manual-rag-enterprise.md` |
| SPEC-013: CT-99 a CT-106 (901 unitários), CT-107 a CT-109 (159 de integração, nenhum pulado), CT-110 (`npm test`), CT-56, CT-81 a CT-84 e FE-04 no Playwright (17/17), CT-111 nos três conjuntos sem regressão de recuperação. CT-112 aprovado em 2026-12-13 com duas credenciais Gemini ([relatório](../qa/relatorios/2026-12-13-spec-013/LEIAME.md)) | Docker, 2026-10-28 sobre `79227cb` | [RESUMO](../qa/relatorios/2026-10-28-spec-013/LEIAME.md) |
| RNF-30 (cobertura de `domain` e `application`: 95%), CT-21, CT-32, CT-69 e FE-01 a FE-05 no Angular 20, FE-07 (E1 a E11, manual) | Campanha `validacao-final-rc9` (V2, V4 e V5), 2026-10-25 sobre `400ae33` | `docs/qa/relatorios/2026-10-24-rc9/` |
| Todos os CT automatizados (V2: 705 unitários; V3: 146 de integração, nenhum pulado; CT-53, CT-54, CT-56), CT-13 e CT-22 (V6, 3 execuções com o Gemini), CT-47 e CT-48 (V8), RNF-01, 02, 03, 16, 17 e 18 (V7) | Campanha `validacao-final-rc8`, 2026-10-24 sobre `1bfc1fe` | [RESUMO](../qa/relatorios/2026-10-24-rc8/RESUMO-validacao-final.md) |
| CT-01 a CT-03, CT-05 (parte unitária), CT-06 a CT-09, CT-14 a CT-17, CT-23 a CT-25, CT-33 a CT-36, CT-41 a CT-43, CT-58, CT-59, CT-61 a CT-67, CT-71 a CT-75 | Unitários (662 testes, 1 pulado; 2026-10-20 sobre `95c49ff`) | `backend/tests/unit/` |
| CT-46 | Sem Docker e no CI | `backend/tests/integration/test_sensitive_data_leak.py` |
| CT-48 (comparação) | Unitário | `backend/tests/unit/test_regression_gate.py` |
| CT-28, CT-31 e a purga de retenção (D6) | Docker, 2026-10-16 | `test_access_control_storage.py` |
| CT-75 e CT-76 (rota) e as rotas de documentos | Docker, 2026-10-16 (14 testes) | `test_api_routes.py` |
| CT-39 (OCR em português no container) | Docker, 2026-10-16 | `test_ocr_container.py` |
| CT-40 (upload de ~25,3 MB em até 2 s) | Docker, 2026-10-16 | `test_upload_latency.py` |
| CT-49 (parcial: `upgrade head`, `check`, downgrade e upgrade da `0008`, trilha de auditoria preservada) | Docker, 2026-10-16 | `alembic`; registro da rodada |
| CT-50, CT-51, CT-57 | Docker, 2026-10-16 | `test_full_stack_flow.py`, `test_assistant_isolation.py`, `test_consistency_check.py` |
| CT-53 (worker interrompido conclui ou retoma o job) | Docker, 2026-10-20, depois de `df8d445` e `95c49ff` (reprovado em 2026-10-19) | `scripts/validation/worker_resilience.sh`, `ct53_driver.py` |
| CT-54 (operação sem internet, avaliação sem LLM e OCR) | Docker, 2026-10-19 | `scripts/validation/offline_check.sh` |
| CT-21, CT-32, CT-69 e FE-01 a FE-05 | `npm test` no container `node:22`, 2026-10-16 (16 arquivos, 149 testes) | `frontend/src/**/*.spec.ts` |
| CT-22 (curva no `nexus-docs`, 27 itens) | Docker, 2026-10-16; decisão `RELEVANCE_MIN_SCORE=0,10` | `backend/tests/evaluation/reports/nexus-docs/calibracao.json` |
| Toda a pasta `backend/tests/integration` (145 testes, nenhum pulado): CT-04, CT-05 (com a API), CT-07 (tokenizador real), CT-10 a CT-12, CT-18 a CT-20, CT-26 a CT-31, CT-37, CT-38, CT-44, CT-45, CT-49 completo (`test_migrations`), CT-52, CT-55, CT-58 (rota), CT-60 no PostgreSQL, CT-68 e a pausa da ingestão (D10 da SPEC-006) | Docker, V3 de 2026-10-20 sobre `cc2e24a` | [registro](../qa/relatorios/2026-10-20/LEIAME.md) |
| CT-56 (zero vazamento, todos os controles recuperaram o permitido) | Docker, 2026-10-20 sobre `675abc7`, com `view-users` no realm (SPEC-009 D5) | `docs/qa/relatorios/2026-10-20/ct56/leakage_scan.json` |
| CT-70 (Gemini real: "Testar LLM" responde `OK` com a chave armazenada, modelo `gemini-4-argon`) | Manual, pelo autor, 2026-10-20 | `docs/qa/relatorios/2026-10-20/LEIAME.md` |
| CT-77 (`qdrant-client` 1.11.3 sem aviso de versão; indexação e busca híbrida funcionam) | Docker, 2026-10-20: logs da V3 e da subida do backend e do worker sem `incompatible`/`client version`; 14 testes de busca híbrida e alias ok | `docs/qa/relatorios/2026-10-20/LEIAME.md` |

### A executar

Nenhum caso: a campanha final terminou em 2026-10-25 e a SPEC-016 foi validada em 2026-10-29. FE-07 (E1 a E11) foi feito à mão pelo autor
na V5 da `rc9`, sem capturas (PC-D13), e cobre também o FE-06 (V-D3); o Playwright continua fora do
`package.json`.

Ferramentas de medição e orquestração: `scripts/perf/`, `scripts/validation/run-all.sh`, testadas sem Docker
em `test_perf_tools.py` e `test_validation_runner.py`.

Os testes de integração da Fase 4 não sobem o Keycloak: usam o verificador de token real com
tokens assinados por uma chave gerada no próprio teste.

A suíte unitária soma 705 testes e a de integração 146 (campanha `rc8`, 2026-10-24); a SPEC-012 elevou a unitária para 769 e acrescentou 3 de integração (CT-96), em 2026-10-26. Fora do Docker ela roda com o LangGraph substituído por um
dublê local; dentro do container, na V2 da campanha.

O projeto utiliza `unittest`, sem dependência adicional de framework de testes.
