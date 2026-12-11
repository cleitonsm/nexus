# Validação do CT-122 da SPEC-015 (E2E da barra lateral) — 2026-12-11

Rodada executada com apoio de IA generativa, a pedido do autor, com a pilha do Compose no ar.
`scripts/validation/spec-015-ct122.ps1` reconstrói o frontend, garante o Chromium do Playwright,
roda o `navigation.spec.ts` (CT-122) e a suíte E2E inteira, com um log por etapa nesta pasta. A
segunda rodada, com a correção do teste, está em
[`../2026-12-11-spec-015-rodada2/`](../2026-12-11-spec-015-rodada2/resumo.md). Este `LEIAME.md` é a
análise.

| Rodada | CT-122 (`navigation.spec.ts`) | Suíte inteira |
|---|---|---|
| 1 (`main`, `25ce8b1`) | 6 de 7: CT-82 falhou no seletor | 25 aprovados, 2 falhas (CT-82 e CT-88), 1 pulado |
| 2 (correção do teste) | **7 de 7** | **26 aprovados**, 1 falha (CT-88, ver abaixo), 1 pulado |

## CT-122 — aprovado

O ajuste da SPEC-015 funciona: com a barra recolhida, o CT-82 abre a barra pelo botão "Abrir barra
lateral" e encontra a lista de assistentes. Na primeira rodada o teste parou logo depois, no
seletor `getByRole("button", { name: "Assistente E2E" })`: a lixeira de excluir assistente, que
entrou depois pela SPEC-014, tem o rótulo "Excluir o assistente Assistente E2E", e o Playwright,
que compara nomes por trecho, achou dois botões (*strict mode violation*). Defeito do teste, não
do produto: o seletor passou a usar `exact: true`. O CT-82 não tinha rodado desde a SPEC-014.

## CT-88 (SPEC-011) — falha de ambiente, fora da SPEC-015

"Troca para inglês mantendo o layout" esperou 60 s pelo seletor de idioma
(`#login-select-toggle`), que a tela de login não mostra mais. O Playwright abre um navegador
limpo, sem sessão: a página veio sem seletor nas duas rodadas. O `infra/keycloak/nexus-realm.json`
continua com `internationalizationEnabled: true` e os idiomas pt-BR e en, sem mudança desde
outubro, quando o CT-88 passou. Como o realm só é importado na primeira subida, o mais provável é
que os idiomas tenham sido desligados no realm gravado no banco do Keycloak (console de
administração → Realm settings → Localization). Não foi alterado nesta rodada.

## Efeito colateral

A suíte inteira regrava as capturas versionadas de `docs/qa/relatorios/e2e/` (evidências do E1, de
2026-10-14). Elas foram restauradas com `git checkout`; o script agora avisa disso no cabeçalho.
O teste pulado é o do resumidor na pilha real, que exige `E2E_SUMMARIZER_FILE`.
