"""SPEC-019 (CT-157): PDF normativo ficticio para validar D2 e D3 com um PDF de verdade.

O PDF da Constituicao usado no CT-157 (texto atualizado da Camara) nao tem o ADCT nem
redacao antiga. Este gerador monta, so com conteudo inventado, uma "Carta Fundamental da
Republica Ficticia de Valteria" com:

- redacao antiga tachada seguida da nova, com "(Redacao dada pela Emenda ...)" (D2);
- tres versoes do caput do mesmo artigo, as duas ultimas com marca de alteracao (D2:
  com mais de uma marca, vale a ultima);
- inciso "(Revogado)" (fica no texto, RN-69);
- rotulos com sufixo e espaco antes do hifen: "§ 4º -A." e "Art. 29 -A." (achado da
  validacao de 2026-12-11);
- incisos de mesmo numero no caput e num paragrafo (nao sao repeticao);
- "ATO DAS DISPOSICOES CONSTITUCIONAIS TRANSITORIAS" reiniciando a numeracao (D3).

So usa ``pypdf`` (dependencia do backend), com Helvetica em WinAnsi. O tachado e uma linha
desenhada sobre o texto: a extracao de texto o perde, como no PDF compilado do Planalto.
Execute no container do backend ou com qualquer Python que tenha ``pypdf``:

    docker compose run --rm --no-deps -v ./scripts:/app/scripts:ro \\
        -v ./backend/tests/unit/fixtures:/out backend \\
        python /app/scripts/gerar_pdf_normativo_spec019.py /out

Nenhum documento real e usado (CLAUDE.md).
"""

from __future__ import annotations

import argparse
from pathlib import Path

NOME_ARQUIVO = "carta-ficticia-valteria.pdf"

# (texto, tachado). Linha vazia = espaco entre blocos. "<pagina>" = nova pagina.
CONTEUDO: list[tuple[str, bool]] = [
    ("CARTA FUNDAMENTAL DA REPÚBLICA FICTÍCIA DE VALTÉRIA", False),
    ("Texto inventado para testes do Nexus. Não é norma real.", False),
    ("", False),
    ("TÍTULO I", False),
    ("DOS PRINCÍPIOS FUNDAMENTAIS", False),
    ("", False),
    ("Art. 1º A República Fictícia de Valtéria é formada pela união das suas três províncias.", False),
    ("Art. 2º São Poderes da República o Conselho Maior, a Regência e o Tribunal das Marés.", False),
    ("Art. 3º A capital da República é a cidade de Porto Lume.", False),
    ("Art. 4º Compete ao Conselho Maior:", False),
    ("I - aprovar o calendário das festas das marés;", False),
    ("II - fixar o número de faróis de cada província;", True),
    ("II - fixar o número de faróis e de boias de cada província; (Redação dada pela Emenda", False),
    ("Fictícia nº 3, de 2020)", False),
    ("III - (Revogado).", False),
    ("IV - autorizar a pesca nas lagoas salgadas.", False),
    ("§ 1º Nas matérias de que trata este artigo, o Conselho Maior deverá:", False),
    ("I - ouvir as três províncias;", False),
    ("II - publicar a decisão no Diário das Marés.", False),
    ("§ 4º É vedada a criação de farol sem estudo de navegação.", False),
    ("§ 4º -A. Poderão ser criados faróis provisórios em caso de tempestade, por até noventa", False),
    ("dias. (Parágrafo acrescido pela Emenda Fictícia nº 5, de 2022)", False),
    ("Art. 5º Todo habitante tem direito à luz dos faróis e ao uso das praias públicas.", False),
    ("", False),
    ("TÍTULO II", False),
    ("DOS DIREITOS SOCIAIS", False),
    ("", False),
    ("Art. 6º São direitos sociais a pesca e o descanso.", True),
    ("Art. 6º São direitos sociais a pesca, o descanso e a navegação. (Redação dada pela Emenda", True),
    ("Fictícia nº 1, de 2010)", True),
    ("Art. 6º São direitos sociais a pesca, o descanso, a navegação e o acesso aos faróis.", False),
    ("(Redação dada pela Emenda Fictícia nº 7, de 2024)", False),
    ("Art. 7º A jornada dos faroleiros não excederá seis horas por noite.", False),
    ("", False),
    ("TÍTULO III", False),
    ("DAS PROVÍNCIAS", False),
    ("", False),
    ("Art. 29. Cada província elegerá um Regente Provincial para mandato de quatro anos:", False),
    ("I - eleição direta no primeiro dia de verão;", False),
    ("II - posse no primeiro dia do outono seguinte.", False),
    ("Art. 29 -A. A despesa da Câmara Provincial não passará de cinco por cento da receita da", False),
    ("província: (Artigo acrescido pela Emenda Fictícia nº 2, de 2015)", False),
    ("I - quatro por cento nas províncias com até cem mil habitantes;", False),
    ("II - três por cento nas demais.", False),
    ("Art. 30. As províncias poderão criar portos francos.", False),
    ("<pagina>", False),
    ("ATO DAS DISPOSIÇÕES CONSTITUCIONAIS TRANSITÓRIAS", False),
    ("", False),
    ("Art. 1º O Regente Provincial em exercício na data da promulgação completará seu mandato.", False),
    ("Art. 2º No primeiro verão após a promulgação, o povo escolherá, em plebiscito das marés,", False),
    ("a cor oficial dos faróis.", False),
    ("Art. 3º Os faróis provisórios existentes serão regularizados em até dois anos.", False),
]

_MARGEM_X = 50
_TOPO = 800
_ENTRELINHA = 14
_LINHAS_POR_PAGINA = 52
_TAMANHO_FONTE = 10


def _paginas(conteudo: list[tuple[str, bool]]) -> list[list[tuple[str, bool]]]:
    paginas: list[list[tuple[str, bool]]] = [[]]
    for linha in conteudo:
        if linha[0] == "<pagina>" or len(paginas[-1]) >= _LINHAS_POR_PAGINA:
            paginas.append([])
            if linha[0] == "<pagina>":
                continue
        paginas[-1].append(linha)
    return paginas


def _comandos(linhas: list[tuple[str, bool]]) -> str:
    texto = ["BT", f"/F1 {_TAMANHO_FONTE} Tf", f"{_ENTRELINHA} TL", f"{_MARGEM_X} {_TOPO} Td"]
    tracos: list[str] = []
    for indice, (linha, tachado) in enumerate(linhas):
        seguro = linha.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        texto.append(f"({seguro}) Tj T*")
        if tachado and linha:
            # Traco no meio da altura da letra, do inicio ao fim aproximado da linha.
            y = _TOPO - indice * _ENTRELINHA + 3.5
            fim = _MARGEM_X + len(linha) * _TAMANHO_FONTE * 0.45
            tracos.append(f"{_MARGEM_X} {y:.1f} m {fim:.1f} {y:.1f} l S")
    texto.append("ET")
    return "\n".join(texto + ["0.6 w"] + tracos)


def salvar_pdf(caminho: Path) -> None:
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    escritor = PdfWriter()
    fonte = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
            NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
        }
    )
    for linhas in _paginas(CONTEUDO):
        pagina = escritor.add_blank_page(width=595, height=842)
        conteudo = DecodedStreamObject()
        conteudo.set_data(_comandos(linhas).encode("cp1252"))
        pagina[NameObject("/Contents")] = escritor._add_object(conteudo)
        pagina[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): fonte})}
        )
    escritor.add_metadata({"/Title": "Carta Fundamental ficticia (teste do Nexus)"})
    with caminho.open("wb") as arquivo:
        escritor.write(arquivo)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("destino", type=Path, help="pasta onde gravar o PDF")
    args = parser.parse_args()
    args.destino.mkdir(parents=True, exist_ok=True)
    caminho = args.destino / NOME_ARQUIVO
    salvar_pdf(caminho)
    print(caminho)


if __name__ == "__main__":
    main()
