# Verificação visual do menu Administração com a barra recolhida (SPEC-010) — 2026-12-11

Fecha a ressalva da SPEC-010 (seção "Riscos e dependências": painel com a barra recolhida em
alturas pequenas). Executada com apoio de IA generativa, na pilha local do autor
(`docker compose up -d --build`), no Chrome, com o usuário fictício `admin.nexus` (realm de
desenvolvimento).

## Método

- Barra lateral recolhida (72 px, SPEC-015) e largura de 1280 px (layout de desktop, `lg`).
- Para controlar a altura sem redimensionar a janela, o Nexus foi carregado num iframe da mesma
  origem (`/chat`), com 1280 px de largura e altura variando de 600 a 220 px.
- Em cada altura: abrir o menu pelo botão Administração, medir o painel
  (`data-testid="administration-menu"`) e os seis itens contra a área visível, fechar.

## Resultado

| Altura da área visível | Botão (topo–base) | Painel (topo–base) | Lado | Itens fora da tela |
|---|---|---|---|---|
| 600 px | 495–535 | 278–535 | direita do ícone | — |
| 500 px | 395–435 | 178–435 | direita do ícone | — |
| 450 px | 346–386 | 128–386 | direita do ícone | — |
| 400 px | 295–335 | 78–335 | direita do ícone | — |
| 360 px | 255–295 | 38–295 | direita do ícone | — |
| 340 px | 235–275 | 18–275 | direita do ícone | — |
| 320 px | 215–255 | 0–258 | direita do ícone | — |
| 300 px | 209–249 | 0–258 | direita do ícone | — |
| 280 px | 209–249 | 0–258 | direita do ícone | — |
| 260 px | 209–249 | 0–258 | direita do ícone | — |
| 240 px | 209–249 | 0–240 | direita do ícone | Chaves de LLM |
| 220 px | 209–249 | −8–212 | direita do ícone | Chaves de LLM |

- O painel tem 258 px de altura e abre à direita do ícone (x = 64 px), com a base alinhada à
  base do botão, como prevê a SPEC. Abaixo de 340 px o overlay do CDK encosta o painel no topo da
  tela, sem cortar.
- **Até 260 px de altura, os seis itens ficam inteiros na tela.** O corte só aparece em 240 px,
  quando a própria barra lateral já não cabe: o botão Administração fica fixo em 209–249 px e
  sai da área visível. Telas reais de notebook têm bem mais que isso (a menor medida aqui na janela
  maximizada foi 639 px).
- **Aprovado.** Captura em 340 px: `menu-barra-recolhida-340px.png`.

## Observações (fora do escopo da SPEC-010)

- Se o menu estiver aberto enquanto a janela cruza o ponto de quebra do layout (de celular para
  desktop), o painel mantém a posição calculada no layout anterior até ser fechado e reaberto.
  Caso raro, sem perda de função.
- Em 340 px de altura, a tela inicial do chat sobrepõe a caixa de pergunta aos cartões
  do acesso rápido (SPEC-016). Não afeta o menu.
