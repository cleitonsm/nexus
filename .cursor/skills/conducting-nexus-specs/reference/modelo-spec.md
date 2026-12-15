# Modelo de SPEC

Use sempre este modelo para SPEC nova. `scripts/verificar_spec.py` confere as seções e os títulos exatos. Números: `scripts/proximos_ids.py`. Nome do arquivo: `docs/especificacao/specs/SPEC-0NN-<titulo-em-kebab-case>.md`.

````markdown
# SPEC-0NN — <Título>

**ID**: SPEC-AAAAMMDD-0NN
**Status**: **Rascunho** — aguarda as decisões D1 a Dn do autor.
**Origem**: <pedido do autor com a frase dele entre aspas, issue #NN, achado de validação ou de medição>
**Plano**: [SPEC-0NN-plano-de-implementacao.md](SPEC-0NN-plano-de-implementacao.md) <!-- só se a SPEC tiver plano -->
**Elaborado com apoio de IA generativa, pendente de revisão do autor**

## Contexto e problema

<Numerado. O que existe hoje no código (arquivo e símbolo), o que falta e o impacto. Números medidos, não adjetivos.>

## Objetivo

<Uma ou duas frases: o que muda para quem usa ou para quem mantém.>

## Escopo

- Dentro: <...>
- Fora: <...>

## Decisões

| # | Questão | Opções | Recomendação | Escolha |
|---|---|---|---|---|
| D1 | <tamanho, limite, formato, fallback, comportamento visível> | <(a) ...; (b) ...> | **<opção>**, porque <motivo com dado>; custo × benefício: <esforço, risco e custo de cada opção> | |

## Requisitos

- RF-NNN: <comportamento verificável>.
- RNF-NN: <qualidade mensurável, com número>.
- RN-NN: <regra de negócio>, se houver.

Cada requisito é claro (um só sentido), testável (tem CT), necessário (liga com o objetivo) e rastreável (número único). Evite "rápido", "fácil", "adequado" sem número.

## Critérios de aceite

```gherkin
Cenário: <caso normal>
  Dado <...>
  Quando <...>
  Então <...>

Cenário: <caso de limite>
  ...

Cenário: <caso de erro ou de acesso negado>
  ...
```

## Design

<Camadas e arquivos: domínio, caso de uso, infraestrutura, rota, fatia NgRx, componente. Uma responsabilidade por classe ou função; dependências entram pelas portas do domínio. Portas existentes reutilizadas. Migração nova, se houver (`creating-nexus-migrations`).>

## Impacto arquitetural

<ADR nova ou emenda ([modelo de ADR](modelo-adr.md)); documentos de arquitetura e C4 a atualizar; "Nenhum" quando for o caso.>

## Checklist transversal

Marque o que se aplica e cite o CT que cobre. Item que não se aplica fica escrito como "não se aplica".

- Segurança: autorização pela `AccessPolicy`, entrada não confiável (upload, texto do usuário, prompt injection), segredos, filtros do Qdrant e vulnerabilidades de dependências novas — CT-
- Auditoria: evento e resumo legível na tela de auditoria — CT-
- Papéis: matriz administrador / curador / usuário × assistente comum / de sistema — CT-
- Mensagens ao usuário e tradução (código de erro → texto) — CT-
- Observabilidade: spans e logs sem token, chave nem texto de documento — CT-
- Variáveis de ambiente novas em `.env.example` e `docs/infraestrutura/variaveis-ambiente.md` — CT-
- Recurso compartilhado entre requisições (modelo, cache, conexão): teste de concorrência — CT-
- Parser ou extrator: catálogo de variantes de entrada abaixo — CT-
- Workflow de CI novo ou alterado: roda na própria branch — CT-

### Catálogo de variantes de entrada (só para parser ou extrator)

| Variante | Exemplo fictício | Resultado esperado |
|---|---|---|

## Estratégia de testes

| CT | Descrição | Tipo |
|---|---|---|
| CT-NNN | <...> | unitário / integração / Vitest / E2E / manual / avaliação / métrica / mutação |

Todo limite ou constante de regra tem um CT com o valor exato, um abaixo e um acima.

## Riscos

- <risco> — <mitigação>. Risco que vale para o projeto inteiro entra também em `docs/gestao-riscos/01-identificacao-riscos.md` (R-NN).

## Estimativa

N CTs → 0,36 × N × 1,75 ≈ **X h**, porte **P/M/G** (P até 6 CTs; M 7 a 10; G 11 ou mais, ou com migração).
````
