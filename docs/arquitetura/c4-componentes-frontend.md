# C4 - Componentes do Frontend

## Objetivo

Descrever a organização do frontend Angular e o fluxo de estado via NgRx.

## Diagrama de Componentes do Frontend (C4 Nível 3)

```mermaid
flowchart LR
    Pages["Pages / Feature Containers"] --> Components["Shared + Feature Components"]
    Pages --> Store["NgRx Store"]

    Store --> Actions["Actions"]
    Actions --> Effects["Effects"]
    Effects --> ApiClient["HTTP API Client"]
    ApiClient --> Backend["Backend FastAPI"]

    Effects --> Reducers["Reducers"]
    Reducers --> Selectors["Selectors"]
    Selectors --> Pages

    Pages --> Facades["Feature Services/Facades"]
    Facades --> Store
```

## Responsabilidades

- **Pages / Feature Containers**: coordenam a tela e interações de usuário por feature.
- **Components**: apresentam UI reutilizável, com foco em composição e baixo acoplamento.
- **NgRx Store**: concentra estado previsível de assistente ativo, chat, documentos e erros.
- **Effects**: executam side effects assíncronos e integração HTTP com backend.
- **Reducers e Selectors**: transformam eventos em estado e oferecem leitura otimizada para UI.
- **API Client**: encapsula contratos HTTP para preservar consistência entre features.

## Evolução RAG Enterprise (Componentes Alvo)

Diagrama **planejado**; o diagrama acima continua representando o MVP.

```mermaid
flowchart LR
    Guards["Route Guards por Papel"] --> Pages["Pages / Feature Containers"]
    Pages --> Store["NgRx Store (+ auth, documentos, citacoes)"]
    Store --> Effects["Effects"]
    Effects --> AuthService["Servico OIDC"]
    AuthService --> KC["Keycloak"]
    Effects --> ApiClient["HTTP API Client"]
    ApiClient --> Interceptor["Interceptor de Token e Erros"]
    Interceptor --> Backend["Backend FastAPI"]
    Effects --> StreamClient["Cliente de Streaming (SSE)"]
    StreamClient --> Backend
```

### Novas Responsabilidades

- **Serviço OIDC**: login, logout e renovação silenciosa pelo Keycloak (PKCE).
- **Interceptor**: anexa o token e trata respostas 401, 403 e 429.
- **Route Guards**: bloqueiam rotas conforme o papel e redirecionam para o login.
- **Store**: novo estado de sessão; documentos com estado de ingestão; mensagens com citações e feedback.
- **Cliente de Streaming**: recebe a resposta em partes e as fontes ao final.
- **Novas telas**: permissões do assistente, gestão de documentos, índice de busca, auditoria,
  consumo, avaliações e conversas arquivadas.
- **Configuração de LLM (SPEC-013)**: a tela "Chaves de LLM" (`/admin/llm-credentials`) e as
  seções "Modelo de linguagem" e "Recuperação" da página de assistentes usam a fatia
  `llmConfig` do store (actions, reducer, effects e selectors próprios); as regras de tela
  (faixas, conflitos 409, preços) ficam em funções puras em `shared/llm`.
- **Acesso rápido da tela inicial (SPEC-016)**: a tela inicial mostra os assistentes escolhidos
  pelo usuário, padrão primeiro e com o selo "Padrão". O modal "Personalizar acesso rápido"
  (`features/home/home-assistants-dialog.component.ts`) só apresenta e emite a escolha; as regras
  (limite, padrão automático, contador, cartões efetivos) ficam em `shared/home`. A fatia
  `home` guarda `homeAssistants` e o estado do modal (SPEC-022); a action `applyDefaultAssistant` torna o
  padrão ativo ao carregar e em "Nova conversa", sem passar pela navegação para o chat.
- **Resumidor de documentos (SPEC-018)**: fatia própria `summarizer` (actions, reducer, effects e
  selectors) com a finalidade, o documento por conversa e o envio; o efeito cria a conversa antes
  do envio, consulta o andamento a cada 3 s até a etapa final e recarrega as mensagens quando o
  resumo fica pronto. As regras puras (etapas, recusa local de formato e tamanho, mensagens por
  `code`) ficam em `shared/summarizer`; as do cartão fixo no acesso rápido, em `shared/home`. A
  página de chat mostra boas-vindas, clipe, arrastar e soltar e o cartão de etapa; `/assistants`
  mostra no resumidor só o aviso e o card de LLM.
- **Edição do assistente (SPEC-017)**: o card "Dados do assistente"
  (`features/assistants/assistant-profile-settings.component.ts`) fica no topo da página de
  assistentes, para o administrador e o curador do assistente; ele só apresenta e despacha
  `updateAssistant`. As regras (limites 80/500/4000, campo vazio vira `null`, aviso de nome
  repetido, visibilidade do card, mensagens por `code`) ficam em `shared/assistants`. O
  `AssistantsApiService.updateAssistant` (SPEC-022) chama `PUT /assistants/{id}`; o modal de criação usa os mesmos
  limites e mensagens.
- **Store por fatia (SPEC-022)**: o antigo `nexus.*` foi dividido nas fatias `ui`, `home`,
  `admin`, `documents`, `assistants` e `conversations`, cada uma em `store/<fatia>/` e com o
  serviço HTTP próprio em `core/services/` (`HomeApiService`, `AdminApiService`,
  `DocumentsApiService`, `AssistantsApiService`, `ConversationsApiService`). O
  `NexusApiService` ficou com sessão, resumidor e LLM. As páginas importam ações e seletores
  de `store/index.ts`, com os nomes de antes da divisão.
