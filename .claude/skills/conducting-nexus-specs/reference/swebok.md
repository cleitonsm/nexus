# SWEBOK 4.0 no processo do Nexus

Mapeia as áreas de conhecimento do SWEBOK Guide 4.0 (IEEE Computer Society) para as fases desta skill e para os artefatos que provam cada uma. Use para conferir se uma entrega cobriu as áreas que se aplicam a ela e como fundamentação do processo.

As três áreas de fundamentos (computação, matemática e engenharia) são base de formação, não etapa de processo, e ficam fora da tabela.

| Área do SWEBOK | Fase | O que se faz no Nexus | Artefato que prova |
|---|---|---|---|
| Requisitos | F1, F2 | Elicitação (Origem com a frase do autor), RF/RNF/RN, critérios em Gherkin, decisões do autor e checagem de qualidade de cada requisito (F1) | SPEC aprovada; `verificar_spec.py --fase aprovada` |
| Arquitetura | F1, F2, F9 | Seção "Impacto arquitetural"; ADR nova ou emenda quando a decisão cruza SPECs ([modelo de ADR](modelo-adr.md)); C4 atualizado | ADR em `docs/arquitetura/adrs/`; revisão do `architecture-guard` |
| Design | F1, F5 | Seção Design com portas, camadas e responsabilidades; princípios de responsabilidade única e inversão de dependência pelas portas do domínio | SPEC; métricas de acoplamento e coesão (Martin, CK) |
| Construção | F4, F5 | Testes primeiro, regras da skill `developing-nexus-code`, limites de complexidade, commits pequenos por pacote | Commits `feat(spec-0NN)`; comparação com a linha de base |
| Testes | F4, F6, F7 | Unitário, integração, Vitest, E2E, manual e avaliação do RAG; fronteiras; mutação | Tabela de CTs; relatório de validação |
| Operação de engenharia de software | F10 | Implantação, backup, rollback e observabilidade da release ([checklist de operação](operacao-release.md)) | Release publicada; registro da operação no relatório da release |
| Manutenção | F0, F10 | Classificação da mudança (corretiva, adaptativa, perfectiva, preventiva); medição de dívida e hotspots | Cartão com o tipo; relatório de manutenibilidade |
| Gestão de configuração | F3, F8, F10 | Branch por entrega, Conventional Commits, PR, CHANGELOG, tag e SemVer | Histórico do git; `CHANGELOG.md`; release |
| Gestão de engenharia | F0, F3, F9 | Estimativa por CT, quadro, horas realizadas, riscos da SPEC ligados a `docs/gestao-riscos/` | Cartão com horas; quadro do projeto |
| Processo | F0 a F10 | O próprio processo, com portões e a fase de aprendizado | Tabela de prevenção de retrabalho |
| Modelos e métodos | F1, F4 | SDD, Gherkin, testes primeiro, Clean Architecture | SPEC; testes escritos antes do código |
| Qualidade | F6, F7, F10 | Definição de pronto; modelo ISO/IEC 25010 de manutenibilidade; medição contínua | Relatórios em `docs/qa/relatorios/` |
| Segurança | F1, F5, F6 | Item Segurança do checklist transversal: acesso, entrada não confiável, prompt injection, segredos, dependências | CTs de segurança; CT-46 (vazamento) no CI |
| Prática profissional | todas | Decisões humanas ficam com o autor; uso de IA declarado ("Elaborado com apoio de IA generativa"); dados fictícios | Status e decisões registrados na SPEC |
| Economia | F2, F3, F10 | Custo × benefício de cada opção na tabela de decisões; estimativa em horas; custo de LLM medido no produto | Coluna Recomendação com o impacto; horas realizadas |
