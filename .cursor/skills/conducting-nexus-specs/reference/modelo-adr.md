# Modelo de ADR

## Quando escrever

- A decisão vale para mais de uma SPEC ou muda uma regra de camada, de acesso ou de dados.
- Entra dependência nova, componente de infraestrutura novo ou provedor novo.
- Uma ADR vigente deixa de valer, no todo ou em parte (escreva a nova e marque a antiga).

Decisão só da SPEC (limite, tela, mensagem) fica na tabela de decisões da SPEC, sem ADR.

## Como

1. Número: `python3 .claude/skills/conducting-nexus-specs/scripts/proximos_ids.py` (campo ADR).
2. Arquivo: `docs/arquitetura/adrs/NNNN-<titulo-em-kebab-case>.md`, no formato abaixo, igual ao das ADRs 0014 e 0015.
3. A ADR nasce **Proposta** na F1, junto com a SPEC, e vira **Aceita** na F2, com a aprovação do autor.
4. Na F9: ADR substituída ou complementada recebe a nota no Status; a lista "ADRs vigentes" de `developing-nexus-code/reference/arquitetura.md` e a página de decisões da wiki são atualizadas.

```markdown
# ADR NNNN: <Título>

## Status

Proposta em AAAA-MM-DD, com a [SPEC-0NN](../../especificacao/specs/SPEC-0NN-<titulo>.md).
<Aceita em AAAA-MM-DD. Complementa/Substitui a [ADR XXXX](XXXX-<titulo>.md).>

## Contexto

<O problema, as forças em jogo e os números que importam.>

## Decisão

<O que fica decidido, em frases afirmativas. Regras que o código passa a seguir.>

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|

## Consequências

- Positivas: <...>
- Negativas e custos: <...>
- O que muda no código, nos testes e na operação: <...>
```
