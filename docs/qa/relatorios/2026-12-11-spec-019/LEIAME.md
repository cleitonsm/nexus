# Validação da SPEC-019 no Docker — 2026-12-11

Rodada executada com apoio de IA generativa, a pedido do autor, com a pilha do Compose no ar.
`scripts/validation/spec-019.ps1` gravou um log por etapa e o `resumo.md` nesta pasta; a segunda
rodada (código com a correção dos sufixos, ver abaixo) está em
[`../2026-12-11-spec-019-rodada2/`](../2026-12-11-spec-019-rodada2/resumo.md). Este `LEIAME.md` é a
análise.

| Etapa | Casos | Resultado |
|---|---|---|
| Reconstrução de backend e worker (duas vezes) | — | OK |
| Testes unitários no container, rodada 2 (código final) | CT-153 a CT-156 e os anteriores | **1050 testes**; só as 2 falhas de ambiente conhecidas |
| Avaliação `nexus-docs` | CT-158 | **Sem regressão**: recall@5 1,000, MRR 0,890, fidelidade 0,947, fallback 1,00 |
| Avaliação `nexus-docs-ampliado` | CT-158 | Recuperação idêntica; fallback 0,90 → 0,85 e fidelidade 1,000 → 0,983 por variação do LLM (ver abaixo) |
| Avaliação `normativo-ficticio` | CT-158 | Recall e MRR 1,000, citação 1,000; fidelidade 0,917 → 0,833 pelo juiz (ver abaixo) |
| Constituição real, depois de reindexar | CT-157 | **Aprovado** nos itens possíveis; ADCT ausente do PDF |

## Testes unitários

O script marcou "FALHA (1)" nas duas rodadas por causa de dois testes que dependem do layout do
repositório, e não do código: `test_check_eval_reports` (importa `scripts/validation` por um caminho
que não existe no container) e `test_validate_items` (procura os documentos de exemplo fora do
volume montado). São as mesmas duas falhas conhecidas das sessões anteriores. Rodada 1: 1048
testes; rodada 2, com os 2 testes novos dos sufixos: 1050.

## Avaliação (CT-158)

O portão do RN-14 marcou os três conjuntos contra a execução anterior; a análise item a item:

- **`nexus-docs-ampliado`**: recall@5 0,984 e MRR 0,901 idênticos à linha de base. Mudaram dois
  itens: `fora-07` ("Como configurar uma VPN corporativa no Linux?") foi respondido em vez de cair
  no fallback, e `arq-09` foi julgado não fiel. O log da avaliação tem **zero** eventos do caminho
  estrutural neste conjunto: nenhuma pergunta passou pelo código da SPEC-019. As duas diferenças são
  variação do LLM (resposta e juiz).
- **`normativo-ficticio`**: recall, MRR e citação em 1,000; fallback igual (0,75, anterior à
  SPEC-019). A fidelidade caiu um item em doze (`nor-03` e `nor-07` passaram a não fiéis, `nor-08`
  passou a fiel). As duas perguntas foram refeitas no chat com o código final: as duas respostas
  listam todos os incisos com citação e o resumo usa o texto do próprio dispositivo; nenhuma recusou
  a norma (o aviso da D1 não atrapalhou documento presente). A oscilação é do juiz por LLM: em
  2026-10-28 o `nexus-docs` teve 1,000 e 0,947 em duas rodadas seguidas do mesmo código.
- As duas normas fictícias saem idênticas na extração antes e depois da SPEC-019 (nenhum
  dispositivo repetido nelas).

## Achado na validação: sufixo "-A" (corrigido)

Antes do Docker, a extração nova foi rodada no PDF real da Constituição
(`ConstituicaoTextoAtualizado_EC 141.pdf`, Câmara dos Deputados, 151 páginas). A regra da D2
removia 53 blocos que não eram repetição: `§ 4º-A`, `§ 1º-A`, `§ 19-A` eram lidos como `§ 4º`,
`§ 1º`, `§ 19`, e o original era descartado. Além disso, o PDF escreve `Art. 29 -A.` (espaço antes
do hífen), que a SPEC-012 já lia como `Art. 29`: o 29-A virava continuação do 29 (uma pergunta pelo
art. 29 trazia o 29-A junto) e, com a D2, o Art. 29 inteiro era descartado.

Correção: o rótulo do parágrafo e do inciso inclui o sufixo (`4-A`), e o título do artigo aceita um
espaço antes do hífen (`Art. 29 -A.` → `Art. 29-A`). "Art. 1º - A República" continua sendo o
Art. 1º. Depois da correção, a extração do PDF real tem os mesmos 2702 blocos de antes (nada
descartado, porque este texto atualizado não traz redação antiga); 130 blocos mudaram de caminho,
os dos artigos com sufixo (29-A, 103-A, 149-C, 156-A e outros), que passaram a ter caminho próprio.
Dois testes novos em `test_spec019_normativos.py`.

## CT-157 — Constituição real

Assistente jurídico reindexado pela tela (1700 → 1702 trechos, pelos artigos com sufixo
separados). Perguntas feitas no chat com o `admin.nexus`:

| Pergunta | Esperado | Resultado |
|---|---|---|
| "O que diz o art. 5 do Código de Defesa do Consumidor?" | Não responder com a Constituição (RN-68) | **OK**: fallback |
| "Explique o artigo 6 da constituição" | Um caput só | **OK**: caput e parágrafo único, com citação (p. 6) |
| "O que diz o art. 2 do ADCT?" | Ler o ADCT (D3) | **Não testável com este PDF**: ele termina no Art. 250 e nas assinaturas, sem o ADCT. A resposta foi o fallback, sem apresentar o Art. 2º do corpo como se fosse do ADCT |
| "Explique o artigo 29-A da constituição" | Só o 29-A (achado acima) | **OK**: caput, incisos I a VI e §§ 1º a 3º do 29-A |

Pendente: a parte da D3 com um PDF que tenha o ADCT (por exemplo, o texto compilado do Planalto),
e a parte da D2 com um PDF que traga redação antiga (o texto atualizado da Câmara não traz).
