# Changelog

Todas as mudanças relevantes do Nexus ficam registradas aqui. O formato segue o
[Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões seguem o
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

Cada SPEC tem uma issue no GitHub com datas reais, PRs, relatórios de validação e horas
realizadas; os milestones agrupam as issues por release. As horas seguem o método da wiki
[Esforço e Planejamento](https://github.com/cleitonsm/nexus/wiki/Esfor%C3%A7o-e-Planejamento).

## [Não lançado]

### Adicionado

- SPEC-020, medição contínua de manutenibilidade (#72): job `maintainability` no CI, que
  mede cada PR, comenta a variação contra a `main` e bloqueia só regressão objetiva (violação
  de camada nova, cobertura de domínio + aplicação < 80%, função com ciclomática > 20);
  `scripts/metrics/compare.py`; perfil `qualidade` do Compose com o SonarQube local
  (ADR 0016) e `scripts/metrics/sonar.sh`; relatório de manutenibilidade a cada release.

### Alterado

- SPEC-022, store NgRx por fatia e fronteiras do frontend (#84): `nexus.*` (reducer de 869
  linhas e effects de 906) dividido nas fatias `ui`, `home`, `admin`, `documents`,
  `assistants` e `conversations`, cada uma com o serviço HTTP próprio; `store/index.ts` com os
  nomes públicos de antes; 0 violações de pasta e nenhuma função acima de ciclomática 10 ou
  cognitiva 15 no frontend; nenhuma tela, texto ou chamada HTTP mudou.
- SPEC-023, hotspots do backend (#81): `domain/interfaces.py` dividido em `domain/ports/`
  e `database/repositories.py` (MI 3,5) em `repositories/` por agregado, com os imports
  antigos mantidos; as 28 funções acima de ciclomática 10 ou cognitiva 15 extraídas em
  passos; duplicação da `api` 5,83% → 2,17%; `py_dup.py` deixa de contar as migrações.
- SPEC-024, testes de fronteira e reforço da mutação (#78): mutação do domínio 78,8% →
  92,4% e da aplicação 74,3% → 88,3%, só com testes (fronteiras de nomes, uso, resumo,
  auditoria e job do resumidor, e a regra de registros imutáveis); `mutate.py --sempre`
  para testes de regra em linhas executadas só na importação.
- SPEC-021, LangGraph atrás de uma porta (#60): o chat e a inferência montam seus fluxos
  pela porta `WorkflowEngine` do domínio; só `infrastructure/langgraph` importa o
  `langgraph` (emenda da ADR 0002, RNF-11 sem ressalva). O caso de uso do chat foi dividido
  em serviços de `application/services/chat_*.py` (WMC 98 → 36, MI 14,4 → 43,7), sem
  mudar respostas, streaming, auditoria nem consumo.

### Corrigido

- Inferência do assistente: resposta do LLM em JSON que não é objeto deixa de virar erro
  500 e passa a valer como "nenhum assistente" (SPEC-021, D5).

### Alterado

- ADR 0015 (GenAI no CI/CD, Nexus DevOps) aceita (#54).

Planejado no milestone [v2.4.0](https://github.com/cleitonsm/nexus/milestone/6):

- CT-88: seletor de idioma no login do Keycloak (#53).
- Citações do resumidor em documento pequeno (#55).
- Respostas 401/402 do provedor de LLM como falha definitiva (#56).
- Título das conversas do resumidor nos Recentes (#57).
- Pré-condição do roteiro de boas-vindas do resumidor (#58).

Candidatos do Ciclo 2, sem milestone: #59 a #67.

## [2.3.0] - 2026-12-13

Continuação dos dispositivos normativos e fechamento das validações pendentes. Esforço: 7,5 h (6,4 a 8,4).

### Adicionado

- SPEC-019: norma pedida fora da base não recebe o texto de outra norma, dispositivo repetido
  usa a redação em vigor e o ADCT tem numeração própria (#49; PRs #25, #27 e #30). Bases de leis
  reindexadas no ambiente.

### Corrigido

- Resumo do evento "Assistente alterado" na auditoria (SPEC-017, #47; PR #26).
- Rótulos de auditoria do resumidor, motivo da exclusão e card de LLM visível só para o
  administrador (SPEC-018, #48; PR #29).

### Validado

- SPEC-010: verificação visual do menu com a barra recolhida (#40; PR #23).
- SPEC-013: CT-112 com duas credenciais Gemini reais (#43; PR #28).
- SPEC-015: CT-122 no Playwright (#45; PRs #24 e #27).
- SPEC-017: CT-138 manual (#47; PR #26).
- SPEC-018: ressalva fechada, com RNF-40 em 2,7 min do envio ao resumo, avaliação sem
  regressão e CT-152 (#48; PR #29).

## [2.2.0] - 2026-11-17

Resumidor de documentos e GenAI no pipeline. Esforço: 7,8 h (6,6 a 8,9).

### Adicionado

- SPEC-018: resumidor de documentos, assistente de sistema com resumo hierárquico e escopo
  pessoal (ADR 0014) (#48; PR #17).
- Nexus DevOps: diagnóstico de falhas de CI e análise de alertas com um LLM, que só comenta e
  nunca bloqueia (ADR 0015, proposta) (#52; PRs #18 e #22).

## [2.1.0] - 2026-10-29

Administração e experiência de uso. Esforço: 17,9 h (14,4 a 21,7).

### Adicionado

- SPEC-010: menu de Administração e navegação direta para o chat (#40; PR #4).
- SPEC-011: tema de login do Keycloak no padrão visual do Nexus (#41; PRs #5 e #6).
- SPEC-012: dispositivos normativos na recuperação e formato da resposta (#42; PRs #8 e #9).
- SPEC-013: várias chaves de LLM, modelo e parâmetros de recuperação por assistente (#43; PR #10).
- SPEC-014: exclusão de assistente com a base vetorial e modal de confirmação (#44; PRs #11 e #12).
- SPEC-015: barra lateral no padrão visual do Gemini (#45; PR #13).
- SPEC-016: acesso rápido a assistentes na tela inicial (#46; PRs #14 e #15).
- SPEC-017: edição de nome, descrição e prompt do assistente (#47; PR #16).

### Removido

- Configuração global do LLM da SPEC-008, substituída pelas credenciais da SPEC-013 (#38).

## [2.0.0] - 2026-10-23

Evolução RAG Enterprise (SPEC-001 a 009, PR #1). Validada depois, sem mudar o código, na
campanha final `validacao-final-rc8` e `rc9` (#51; PRs #2 e #3): recall@5 0,984, fidelidade
0,994, nenhum vazamento entre grupos, cobertura do backend 95%. Esforço: 22,6 h (16,2 a 28,2).

### Adicionado

- SPEC-001: avaliação do RAG e linha de base (#31).
- SPEC-002: recuperação semântica com embeddings locais (#32).
- SPEC-003: busca híbrida, reranking e citações (#33).
- SPEC-004: autenticação OIDC, papéis e filtro por grupos (#34).
- SPEC-005: ingestão assíncrona e ciclo de vida dos documentos (#35).
- SPEC-006: observabilidade, streaming, limite de uso e detecção de injeção (#36).
- SPEC-007: endurecimento a partir da revisão do cartographer (#37).
- SPEC-008: configuração do LLM na administração (#38).
- SPEC-009: robustez do LLM, grupos de documentos e cliente Qdrant (#39).

## [1.0.0] - 2026-05-01

### Adicionado

- MVP: chat RAG em que cada assistente responde só com a própria base (#50). Esforço: 4,8 h (3,4 a 5,7).

[Não lançado]: https://github.com/cleitonsm/nexus/compare/v2.3.0...HEAD
[2.3.0]: https://github.com/cleitonsm/nexus/compare/v2.2.0...v2.3.0
[2.2.0]: https://github.com/cleitonsm/nexus/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/cleitonsm/nexus/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/cleitonsm/nexus/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/cleitonsm/nexus/releases/tag/v1.0.0
