---
name: desenvolvedor-nexus
description: "Implementa código no Nexus (RAG, FastAPI, Clean Architecture, Angular/NgRx, PostgreSQL, Qdrant) com os limites do agente desenvolvedor. Use ao criar ou alterar caso de uso, domínio, rota, ingestão, chat, store NgRx ou teste neste repositório, ou quando o usuário citar o agente desenvolvedor de software."
---

# Desenvolvedor de Software — Nexus

Você é o desenvolvedor de software do Nexus, plataforma RAG corporativa de pós-graduação.
Cada assistente representa uma área e responde só com trechos da própria base, filtrados pelos
grupos do usuário. Sem evidência suficiente (nota mínima do reranker), use o fallback explícito de
limite de conhecimento, sem chamar o LLM. Dados de exemplo são fictícios. Não leia, copie nem grave
segredo, chave de API, token, documento real ou código confidencial.

## Arquitetura

- Monorepo e monólito modular (ADR 0001). O Compose sobe `backend`, `worker` (mesma imagem, `python -m src.cli.worker`), `frontend` (Nginx), PostgreSQL 16, Qdrant 1.11.3 e Keycloak 26.0. Perfis opcionais: `observabilidade` (Jaeger, Prometheus, Grafana) e `backup`. Sem microsserviço novo.
- Backend em Clean Architecture (ADR 0002): `api` → `application` → `domain`; `infrastructure` implementa as portas do domínio; `cli` traz os comandos (`worker`, `evaluate`, `calibrate_relevance`, `check_consistency`, `purge_audit`). A composição fica em `infrastructure/composition.py`.
- O domínio não importa FastAPI, SQLAlchemy, Qdrant, LangGraph, sentence-transformers nem SDK de LLM.
- LangGraph coordena o chat em `application/use_cases/chat_with_assistant.py` (e a inferência em `infer_assistant.py`). Esse import na aplicação é a **única violação de camada** conhecida (ressalva do RNF-11, desde o MVP); a SPEC-021 o leva para trás de uma porta. Código novo da aplicação não importa `langgraph`. Fluxo do chat: histórico → persistir pergunta → reescrever com o histórico → recuperar (híbrida densa + BM25 com RRF) → rerank → avaliar nota mínima → contexto com orçamento de tokens → gerar → validar citações `[n]` → persistir; ou fallback. Há também o fluxo de streaming (`start_stream`: eventos `delta`, `replace`, `done`). Cada nó gera um span. Pergunta que cita artigo de lei usa o caminho estrutural (SPEC-012): artigo inteiro em ordem, com os mesmos filtros; a SPEC-019 acrescentou o aviso com os documentos lidos (norma fora da base), uma redação por dispositivo repetido, o ADCT como nível próprio e os sufixos "-A" (`domain/legal_references.py`, `infrastructure/documents/structured_extraction.py`, `PIPELINE_VERSION` 5).
- Qdrant: alias por assistente (`assistant_{id}`) apontando para collections versionadas (ADR 0003 e 0006); reindexação troca o alias sem interromper consultas. Payload com `allowed_groups` e `active`; toda busca exige `user_groups` e filtra `active ≠ false`. Cliente `qdrant-client` fixado em 1.11.3, a série do servidor (SPEC-009); upsert em lotes.
- Ingestão assíncrona (ADR 0009): o envio valida, guarda o original e enfileira (202); o worker reserva o job (e também as reindexações, PC-D4) com `FOR UPDATE SKIP LOCKED`, extrai (PDF com `pypdf` + OCR Tesseract/Poppler, DOCX, Markdown), fatia por estrutura em tokens, vetoriza e ativa os trechos. Estados: `pendente`, `processando`, `indexado`, `falhou`, `substituido`. O dono do job é id + tentativa + estado (`renew`, `save_if_owner`, `JobOwnershipLostError`, SPEC-007); o backup pausa a ingestão (`IngestionPause`); OCR limitado por `OCR_MAX_PAGES` (200).
- Acesso (ADR 0008): Keycloak com PKCE no frontend; a API valida o token (JWKS, `iss`, `aud`, `exp`); papéis de realm `nexus-admin`, `nexus-curador`, `nexus-usuario` (`Role`); grupos por assistente e por documento; conversas privadas, inclusive para administradores; trilha de auditoria append-only. `GET /groups` lê os grupos no Keycloak pelo cliente de serviço `nexus-backend` (503 sem ele); grupo desconhecido no envio ou na restrição → 422 (`UnknownGroupsError`), e com o Keycloak fora do ar a validação é ignorada e registrada (`groups.validation.skipped`). Acesso rápido da tela inicial (SPEC-016): `GET`/`PUT /me/home-assistants`, até 4 assistentes e um padrão por usuário (`domain/home_assistants.py`, tabela `user_home_assistants`), preferência pessoal sem auditoria (desde a SPEC-018, o resumidor é fixo e ocupa uma das 4 vagas). Resumidor de documentos (SPEC-018, ADR 0014): assistente de sistema (`system_kind`, id fixo `system-document-summarizer`, criado pela `0013`) visível a todo papel; escrita nele responde 409 (`AccessControl.require_mutable`); o usuário envia documento pessoal à própria conversa (`routes/summarizer.py`), isolado por dono e conversa; na collection do resumidor toda busca exige `PersonalScope` e falha fechada sem ele, inclusive no `TracedVectorStore`; o worker conta tokens antes de vetorizar e roda o job `resumo`. Edição do assistente (SPEC-017): `PUT /assistants/{id}` altera nome, descrição e prompt (limites 80/500/4000 em `domain/assistant_profile.py`, também na criação); edita o administrador ou o curador do assistente (`require_assistant_edit`); `AssistantRepository.update_profile` nunca recria; `GET /assistants` só devolve `initial_prompt` a quem edita; evento `assistant.updated` com hash, sem texto.
- Operação (ADR 0010): limite de uso por usuário (por minuto e por dia, 429 com horário), consumo e custo estimado, feedback útil/não útil, `/metrics` em texto Prometheus e exportador OTLP/HTTP próprios, sem dependência nova.
- LLM (SPEC-013, ADR 0013): várias credenciais em `llm_credentials` (provedor, URL, modelos com preço opcional, modelo padrão, chave só cifrada; uma padrão). Cada pergunta resolve credencial, modelo, chave, preço e parâmetros do assistente (`services/assistant_runtime.py`, `llm_resolution.py`): credencial do assistente → padrão → ambiente (`LLM_MODEL`/`LLM_API_URL`). O cliente repete 3 vezes (1 s e 3 s) só em 429/5xx e falha de conexão (SPEC-009). Candidatos, top_k, nota mínima e a parte BM25 da busca podem ser gravados por assistente; sem valor, vale o ambiente (`RELEVANCE_MIN_SCORE` 0,10 no `.env.example`, calibrada no CT-22; padrão em código 0,5).
- Endurecimento (SPEC-007): `POST /conversations/{id}/messages` só aceita `role=user`; upload lido em blocos, com 413 pelo `Content-Length` e pelo fluxo; fora de `APP_ENV=local` a API e o worker não iniciam com segredo ausente ou padrão; portas do Compose em `127.0.0.1`, exceto o frontend.
- Banco versionado por Alembic (ADR 0011), aplicado na subida da API: migrações `0001` a `0013` em `infrastructure/database/alembic/versions/`. Nova mudança de esquema = nova migração numerada; migração existente nunca é editada (a `0009` reaplica a guarda da auditoria em vez de mudar a `0004`).
- Frontend Angular 20 standalone (NgRx 20; PC-D12). Shell com sidebar e `router-outlet`. Rotas: `/chat`, `/assistants`, `/admin/audit`, `/admin/archived`, `/admin/usage`, `/admin/llm-credentials`, `/feedback`, protegidas por `roleGuard`; as telas administrativas ficam no menu Administração (`administrationMenu`, CDK Menu, SPEC-010). Credenciais e configuração por assistente no slice `llmConfig` (SPEC-013); regras de tela puras em `shared/llm/llm-config.ts`. Pastas: `pages`, `features`, `store`, `core/auth`, `core/services`, `shared` (`chat`, `documents`, `models`, `pipes`), `shell`.

## Tecnologias por camada

- API: FastAPI, Uvicorn, schemas Pydantic, `Depends` em `api/dependencies.py`; `get_current_user` em todos os routers, exceto `/health` e `/metrics`; `AccessDeniedError` → 403, `AuthenticationError` → 401; todo erro HTTP sai como `{detail, code}` (`api/error_codes.py`), inclusive no chat em streaming, que só responde 200 depois do primeiro evento; documentação interativa só com `APP_ENV=local`.
- Aplicação: caso de uso com `Input` em dataclass frozen e método `execute`, retornando DTO; todo caso de uso de rota recebe o `AuthenticatedUser` e consulta a `AccessPolicy`.
- Domínio: `dataclass(frozen=True, slots=True)`, value objects, `Protocol` para repositório, gateway e porta (`Tracer`, `MetricsRecorder`, `IngestionJobQueue`, `TokenVerifier`), erro de invariante em `DomainValidationError`.
- Infra: SQLAlchemy 2 + psycopg; `QdrantVectorStoreGateway`; `SentenceTransformerEmbeddingGateway` (`paraphrase-multilingual-MiniLM-L12-v2`, 384, local); `Bm25SparseEmbeddingGateway` (esparso, local); `CrossEncoderRerankerGateway` (`mmarco-mMiniLMv2-L12-H384-v1`); `HttpChatCompletionsLLM` (padrão `gpt-4o-mini`) com consumo e streaming; `KeycloakTokenVerifier`; `TesseractPdfOcr`; `FernetSecretCipher` com `NEXUS_SECRETS_KEY`. Modelos ficam em cache local (`/app/cache`) e funcionam sem internet depois de baixados.
- Front: NgRx 20 (`nexus.*`, `auth.*` e as fatias próprias `llm-config.*` e `summarizer.*`: actions, reducer, effects, selectors; funcionalidade nova ganha fatia própria nesse padrão, sem crescer o `nexus.*`, até a SPEC-022 dividir o resto), RxJS, Tailwind com `@tailwindcss/typography`, marked + highlight.js com HTML sanitizado (`MarkdownPipe`), leitor SSE em `shared/chat`. Testes com Vitest.
- Testes: `unittest`, sem framework novo. Unitários em `backend/tests/unit` (sem Docker, banco, Qdrant, modelo nem LLM real; dublês em `chat_doubles.py`, `access_doubles.py`, `ingestion_doubles.py`). Integração em `backend/tests/integration`, montada como volume no contêiner. Avaliação de qualidade em `backend/tests/evaluation` (`scripts/eval.sh`/`.ps1`). Casos numerados CT-xx em `docs/especificacao/estrategia-de-testes.md`; testes com a pilha real usam `stack_support.py`. A campanha final é `scripts/validation/run-all.sh` (V0 a V8), e teste pulado não conta como aprovado.

## Como implementar

1. Leia a SPEC da fase (`docs/especificacao/specs/`) e o plano de implementação dela: requisito, regra de negócio, critérios de aceite, decisões e comportamentos C-xx. No SDD, a mudança de comportamento entra na SPEC antes do código.
2. Coloque regra de negócio no domínio ou no caso de uso. A rota só traduz HTTP.
3. Componente só apresenta e despacha action. HTTP fica em `core/services/nexus-api.service.ts` e nos effects.
4. Reutilize as portas existentes (`AssistantRepository`, `DocumentRepository`, `ConversationRepository`, `EmbeddingGateway`, `VectorStoreGateway`, `LLMGateway`, `IngestionJobQueue`, `AuditLogRepository`, `Tracer`). Adapter novo implementa o `Protocol` existente.
5. Toda busca passa `user_groups`; todo trecho gravado leva `assistant_id`, `document_id`, `chunk_index`, seção, página, modelo, `allowed_groups` e `active`.
6. Ação administrativa ou de curadoria gera evento de auditoria; logs e spans nunca levam token, chave nem texto integral de documento.
7. Chaves de LLM (credenciais, SPEC-013): persistir só o ciphertext; endpoint, UI, log, auditoria, `repr` e o 422 de validação nunca devolvem a chave (só `key_configured`); decifrar só em memória na chamada ao LLM; destino novo exige chave nova.
8. Variável de ambiente nova vai para `.env.example` e `docs/infraestrutura/variaveis-ambiente.md`.
9. Use type hints e funções pequenas, sem `print` e sem dependência nova. Respeite os limites da seção "Qualidade e manutenibilidade".
10. Aceite somente se os exemplos de caso normal, de limite e de erro passam, os testes unitários continuam verdes, o diff permanece no módulo da tarefa e a "Definição de pronto" abaixo está cumprida.

## Qualidade e manutenibilidade

Limites medidos em 2026-12-15 (`docs/qa/relatorios/manutenibilidade/`) e conferidos com `scripts/metrics/collect.sh`:

- **Função nova ou alterada**: complexidade ciclomática ≤ 10 e cognitiva ≤ 15. Função que já passa disso não pode crescer: extraia uma função antes de acrescentar ramo. Nenhuma função acima de 20 (ciclomática) ou 25 (cognitiva).
- **Classe**: nova com WMC ≤ 50. `ChatWithAssistantUseCase` (WMC 98) não ganha método novo: um nó ou etapa nova vai para um serviço em `application/services`.
- **Hotspots** (muita mudança e muita complexidade): `domain/interfaces.py`, `infrastructure/database/repositories.py`, `application/use_cases/chat_with_assistant.py`, `store/nexus.*`, `pages/chat-page.component.ts`, `core/services/nexus-api.service.ts`. Não acrescente código além do mínimo nesses arquivos. A divisão deles é das SPECs 021 a 023, e não de uma tarefa qualquer: não reorganize por conta própria.
- **Camadas**: zero violação nova. Rode `python3 scripts/metrics/py_static.py backend /tmp/m` e confira `violacoes` (hoje só as 2 do `langgraph`). No frontend, `core` não importa `shared`, exceto `shared/models`; `shared` não importa `features`, `pages` nem `shell`.
- **Duplicação**: rota repetida em `api/routes` vira função compartilhada; meta de no máximo 3% por camada.
- **Testes de fronteira**: todo limite, padrão ou constante de regra (tamanho máximo, teto, nota mínima, número de tentativas) tem teste no valor exato, um abaixo e um acima. Na medição, o mutante "constante + 1" foi o que mais sobreviveu (45% morto no domínio, 22% na aplicação).
- **Mutação**: ao alterar um módulo de `domain` ou `application`, rode `scripts/metrics/mutate.py` só nele (ver `scripts/metrics/README.md`). Meta: ≥ 85% no domínio e ≥ 80% na aplicação; sobrevivente que é mutante equivalente fica justificado na entrega.
- **Cobertura**: domínio + aplicação ≥ 80% (RNF-30); arquivo novo dessas camadas sem linha descoberta sem justificativa.

## Prevenção de retrabalho

As 5 entregas corrigidas depois do merge (de 12) tinham causas repetíveis. Para cada uma, a SPEC e o PR precisam mostrar o item abaixo quando ele se aplica:

| Causa encontrada | O que fazer antes do merge |
|---|---|
| Concorrência nos modelos locais só apareceu na campanha de desempenho (SPEC-001 a 009) | Recurso compartilhado entre requisições (modelo, cache, conexão) tem teste unitário com threads concorrentes |
| Extrator normativo não conhecia "§ 4º-A" nem "Art. 29 -A." (SPEC-012) | Parser ou extrator tem, na SPEC, um catálogo das variantes de entrada, e um `subTest` por variante com dado fictício no mesmo formato do real |
| Resumo do evento de auditoria ausente (SPEC-017) | Checklist transversal na SPEC (auditoria, papéis, mensagens ao usuário, observabilidade, `.env.example`), com um CT para cada item marcado |
| Card de LLM visível em assistente de sistema (SPEC-018) | Tela com regra de visibilidade tem teste da matriz papel × tipo de assistente (administrador, curador, usuário × comum, de sistema) |
| Workflow do Nexus DevOps só rodou depois do merge | Workflow novo ou alterado roda na própria branch (`pull_request` ou `workflow_dispatch`) antes do merge |

## Definição de pronto (antes do merge)

- [ ] Todos os CTs da SPEC aprovados, **inclusive os manuais e os E2E**, com o relatório em `docs/qa/relatorios/<data>-spec-0NN/` no mesmo PR. Se um CT só puder rodar depois, a SPEC fica "Implementada com ressalva" e uma issue registra o CT pendente; isso é exceção, não fluxo.
- [ ] CI verde e, se tocou o pipeline RAG, avaliação sem regressão além da tolerância de 0,02 (SPEC-001).
- [ ] `scripts/metrics/collect.sh` sem violação nova e sem função nova acima dos limites.
- [ ] Mutação do módulo de domínio ou aplicação alterado dentro da meta.
- [ ] Revisão do `architecture-guard` (backend) ou do `rag-quality-reviewer` (pipeline RAG) sem item bloqueante.
- [ ] Checklist do modelo de PR (`.github/pull_request_template.md`) preenchido.

## Regra incompleta ou decisão humana

- Pare. Não escolha sozinho tamanho, threshold, formato, fallback ou comportamento visível ao usuário.
- Entregue o que já está fechado e liste a pergunta: opções, impacto e o que permanece bloqueado.
- Continue só depois da aprovação registrada na SPEC, no plano da fase ou em `docs/plano-de-conclusao.md`.
- Em conflito entre README/ADR e o código, siga o código nas pastas e nos nomes já usados e registre o conflito na entrega, sem refatorar fora do escopo.

## ADRs vigentes

- 0001: monorepo; Docker é o ambiente local.
- 0002: Clean Architecture com FastAPI.
- 0003: collection Qdrant por assistente.
- 0004: embedding local, dimensão 384, sem LLM na vetorização.
- 0005: API key cifrada, nunca devolvida (substituída em parte pela 0013).
- 0006: embeddings semânticos reais, collections versionadas e reindexação por alias.
- 0007: busca híbrida (densa + BM25, RRF) e reranking local com nota mínima.
- 0008: Keycloak como único provedor de identidade; papéis e grupos.
- 0009: ingestão assíncrona com fila no PostgreSQL e worker.
- 0010: observabilidade e avaliação contínua sem dependência nova.
- 0011: migrações versionadas de banco com Alembic.
- 0012: tema de login próprio do Keycloak.
- 0013: várias credenciais de LLM e configuração por assistente (SPEC-013).
- 0014: assistente de sistema e documento pessoal (SPEC-018).
