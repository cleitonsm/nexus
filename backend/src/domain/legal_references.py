"""Dispositivos normativos: estrutura de leis e referencias na pergunta (SPEC-012).

Regras puras, sem dependencia externa. A extracao usa ``structural_heading``,
``is_normative`` e ``starts_legal_item`` para montar o caminho de secoes de
leis e regulamentos (D3, D4); a recuperacao usa ``parse_legal_reference`` e
``mentions_part`` para localizar o dispositivo pedido (D6).

SPEC-019: disposicoes transitorias como nivel 1 (D3), rotulo e marca de
alteracao dos dispositivos repetidos (D2) e nome de documento seguro para o
aviso ao LLM (D1).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

# D3: abaixo disso o documento nao e tratado como norma.
NORMATIVE_MIN_ARTICLES = 5

ARTICLE_LEVEL = 5
# SPEC-019 (D3): disposicoes transitorias abrem a estrutura, como um TITULO.
TRANSITIONAL_LEVEL = 1
_STRUCTURE_LEVELS = {
    "titulo": 1,
    "capitulo": 2,
    "secao": 3,
    "subsecao": 4,
}
_HEADING_MAX_WORDS = 12

_LETTER = r"A-Za-zÀ-ÖØ-öø-ÿ"
# Incisos vao ate algumas dezenas (o Art. 5º da Constituicao chega a LXXVIII);
# o teto de CCCXCIX evita ler "DI" ou "MDC" como inciso.
_ROMAN = re.compile(r"^C{0,3}(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$")
# Numero do artigo, com separador de milhar ("Art. 1.228." do Codigo Civil).
_NUMBER = r"(\d{1,3}(?:\.\d{3})+|\d+)"

# "Art. 5º Todos...", "Art. 10. O prazo...", "Art. 5º-A.", "Artigo 7 - ...".
# So no inicio da linha e com "Art" maiusculo: "art. 7" no meio do texto e
# remissao, nao titulo.
_ARTICLE_LINE = re.compile(
    rf"^(?:Art|ART)(?:igo|IGO)?\.?\s*{_NUMBER}"
    # Ordinal: "5º", "5°", "5o" e, em PDFs de lei, "2 o  Esta" (espaco antes do
    # "o", seguido de maiuscula).
    rf"(?:([º°ª])|(o)(?![{_LETTER}])|\s(o)(?=\s[A-ZÀ-ÖØ-Þ]))?"
    # Sufixo "-A", tambem com espaco antes do hifen ("Art. 29 -A." no PDF da
    # Camara; SPEC-019, achado na validacao com a Constituicao).
    rf"(?:\s?-([A-Z])(?![{_LETTER}]))?"
    r"\s*[.:\-–—]?\s*(.*)$"
)
_STRUCTURE_LINE = re.compile(
    r"^((?i:t[íi]tulo|cap[íi]tulo|subse[çc][ãa]o|se[çc][ãa]o))\s+"
    r"([IVXLCDM]+|(?i:[úu]nic[oa]))\b(.*)$"
)
_SECTION_TITLE = re.compile(rf"^Art\. {_NUMBER}(?:º)?(?:-([A-Z]))?$")
_ITEM_LINE = re.compile(
    r"^(?:[IVXLCDM]+\s*[-–—]\s|§\s*\d+|(?i:par[áa]grafo\s+[úu]nico)|[a-z]\)\s)"
)

_QUESTION_ARTICLE = re.compile(
    rf"\bart(?:igo)?s?\.?\s*{_NUMBER}(?:\s*[º°ª]|o(?![{_LETTER}]))?"
    rf"(?:-([a-z])(?![{_LETTER}]))?",
    re.IGNORECASE,
)
_QUESTION_ITEM = re.compile(r"\binciso\s+([ivxlcdm]+)\b", re.IGNORECASE)
# "art. 5º, XI": em minusculas, so com pontuacao ou "do/da" depois, para que
# "art. 5, vi que..." nao vire o inciso VI (revisao M3).
_QUESTION_TRAILING_ITEM = re.compile(
    r"^\s*,\s*(?:([IVXLC]+)\b|([ivxlc]+)(?=\s*(?:$|[,.;:?!]|\s+d[aeo]s?\b)))"
)
_QUESTION_PARAGRAPH = re.compile(r"(?:§|\bpar[aá]grafo)\s*(\d+)", re.IGNORECASE)
_QUESTION_SOLE_PARAGRAPH = re.compile(r"\bpar[aá]grafo\s+[uú]nico", re.IGNORECASE)

# SPEC-019 (D3): "ATO DAS DISPOSICOES CONSTITUCIONAIS TRANSITORIAS" ou
# "DISPOSICOES TRANSITORIAS" (com ou sem "DAS"), a linha inteira, sem acento e
# em minusculas. O sufixo " - ..." cobre o subtitulo que a extracao acrescenta.
_TRANSITIONAL_TITLE = re.compile(
    r"^(?:ato\s+das\s+disposicoes\s+constitucionais\s+transitorias"
    r"|(?:das\s+)?disposicoes\s+transitorias)(?:\s+-\s+.*)?$"
)
_QUESTION_TRANSITIONAL = re.compile(r"\badct\b|\btransitori")
_SECTION_SEPARATOR = " > "

# SPEC-019 (D2): rotulo do dispositivo que abre a linha.
# Com sufixo: "IV-A -", "§ 4º-A.", "§ 4º -A." (o "-A" faz parte do rotulo).
_LABEL_ITEM = re.compile(r"^([IVXLCDM]+)(?:\s?-([A-Z])(?![A-Za-z]))?\s*[-–—]\s")
_LABEL_PARAGRAPH = re.compile(r"^§\s*(\d+)\s*[º°o]?(?:\s?-\s?([A-Z])(?![A-Za-z]))?")
_LABEL_SOLE_PARAGRAPH = re.compile(r"^par[áa]grafo\s+[úu]nico", re.IGNORECASE)
_LABEL_SUBITEM = re.compile(r"^([a-z])\)\s")
_AMENDMENT_MARK = re.compile(
    r"\((?:reda[çc][ãa]o\s+dada|inclu[íi]d[oa]|acrescid[oa]|renumerad[oa])",
    re.IGNORECASE,
)
SOURCE_NAME_MAX_CHARS = 120

_ITEM_LABEL = re.compile(
    r"(?<![A-Za-z])([IVXLCDM]+)\s*[-–—]\s|§\s*(\d+)|(?i:(par[áa]grafo\s+[úu]nico))"
)


@dataclass(frozen=True, slots=True)
class StructuralHeading:
    """Titulo da estrutura normativa; ``remainder`` e o texto apos o rotulo."""

    level: int
    title: str
    remainder: str = ""


@dataclass(frozen=True, slots=True)
class LegalReference:
    """Dispositivo citado na pergunta: artigo e, opcionalmente, inciso ou paragrafo.

    ``paragraph`` e o numero do paragrafo ou ``"unico"``.
    """

    article: str
    item: str | None = None
    paragraph: str | None = None

    @property
    def targets_part(self) -> bool:
        return self.item is not None or self.paragraph is not None


def structural_heading(line: str) -> StructuralHeading | None:
    """Reconhece TITULO, CAPITULO, Secao, Subsecao (niveis 1 a 4) e Art. (5)."""
    text = " ".join(line.split())
    if not text:
        return None
    article = _ARTICLE_LINE.match(text)
    if article is not None:
        return _article_heading(article)
    if _TRANSITIONAL_TITLE.match(_plain(text)) is not None:
        return StructuralHeading(TRANSITIONAL_LEVEL, text)
    return _structure_heading(text)


def _article_heading(article: re.Match[str]) -> StructuralHeading:
    number, ordinal, letter_o, spaced_o, suffix, remainder = article.groups()
    title = f"Art. {number}{'º' if ordinal or letter_o or spaced_o else ''}"
    if suffix:
        title = f"{title}-{suffix}"
    return StructuralHeading(ARTICLE_LEVEL, title, remainder.strip())


def _structure_heading(text: str) -> StructuralHeading | None:
    structure = _STRUCTURE_LINE.match(text)
    if structure is None:
        return None
    rest = structure.group(3).strip()
    if len(text.split()) > _HEADING_MAX_WORDS or (rest and rest[-1] in ".;,"):
        return None
    level = _STRUCTURE_LEVELS[_fold(structure.group(1))]
    return StructuralHeading(level, text)


def is_normative(lines: Iterable[str]) -> bool:
    """D3: pelo menos ``NORMATIVE_MIN_ARTICLES`` linhas comecam com ``Art. N``."""
    found = 0
    for line in lines:
        if _ARTICLE_LINE.match(line.strip()) is not None:
            found += 1
            if found >= NORMATIVE_MIN_ARTICLES:
                return True
    return False


def starts_legal_item(line: str) -> bool:
    """Inciso ("XI -"), paragrafo ("§ 1º", "Paragrafo unico") ou alinea ("a)")."""
    return _ITEM_LINE.match(line.strip()) is not None


def article_from_section_path(section_path: tuple[str, ...]) -> str | None:
    """Identificador do artigo mais interno do caminho ("5", "5-A")."""
    for title in reversed(section_path):
        match = _SECTION_TITLE.match(title)
        if match is not None:
            number, suffix = match.groups()
            number = number.replace(".", "")
            return f"{number}-{suffix}" if suffix else number
    return None


def parse_legal_reference(question: str) -> LegalReference | None:
    """Primeiro artigo citado na pergunta, com inciso ou paragrafo, se houver."""
    article = _QUESTION_ARTICLE.search(question)
    if article is None:
        return None
    number, suffix = article.groups()
    number = number.replace(".", "")
    identifier = f"{number}-{suffix.upper()}" if suffix else number
    return LegalReference(
        article=identifier,
        item=_item(question, article.end()),
        paragraph=_paragraph(question),
    )


def mentions_part(text: str, reference: LegalReference) -> bool:
    """O trecho contem o inciso ou o paragrafo pedido."""
    if reference.item is not None:
        pattern = rf"(?<![A-Za-z]){reference.item}\s*[-–—]\s"
        return re.search(pattern, text) is not None
    if reference.paragraph == "unico":
        return _QUESTION_SOLE_PARAGRAPH.search(text) is not None
    if reference.paragraph is not None:
        return re.search(rf"§\s*{reference.paragraph}(?!\d)", text) is not None
    return False


def describe_items(texts: Iterable[str]) -> str:
    """RN-36: "LXX a LXXVIII", o unico item, ou vazio sem marcador."""
    labels = [label for text in texts for label in _item_labels(text)]
    if not labels:
        return ""
    if len(labels) == 1:
        return labels[0]
    return f"{labels[0]} a {labels[-1]}"


def _item_labels(text: str) -> list[str]:
    labels: list[str] = []
    for match in _ITEM_LABEL.finditer(text):
        roman, paragraph, sole = match.groups()
        if roman is not None and _ROMAN.match(roman):
            labels.append(roman)
        elif paragraph is not None:
            labels.append(f"§ {paragraph}º" if int(paragraph) < 10 else f"§ {paragraph}")
        elif sole is not None:
            labels.append("Parágrafo único")
    return labels


def is_transitional_title(section_path: str | tuple[str, ...]) -> bool:
    """SPEC-019 (D3): o caminho esta sob as disposicoes transitorias."""
    parts = (
        section_path.split(_SECTION_SEPARATOR)
        if isinstance(section_path, str)
        else section_path
    )
    return any(_TRANSITIONAL_TITLE.match(_plain(part.strip())) for part in parts)


def mentions_transitional(question: str) -> bool:
    """SPEC-019 (D3): a pergunta cita o ADCT ou as disposicoes transitorias."""
    return _QUESTION_TRANSITIONAL.search(_plain(question)) is not None


def legal_item_label(line: str) -> tuple[str, str] | None:
    """SPEC-019 (D2): tipo e rotulo do dispositivo que abre a linha.

    ``("inciso", "XI")``, ``("paragrafo", "1")``, ``("paragrafo", "unico")``
    ou ``("alinea", "a")``; ``None`` quando a linha nao abre dispositivo.
    """
    text = line.strip()
    item = _LABEL_ITEM.match(text)
    if item is not None and _ROMAN.match(item.group(1)):
        return "inciso", _with_suffix(item.group(1), item.group(2))
    paragraph = _LABEL_PARAGRAPH.match(text)
    if paragraph is not None:
        return "paragrafo", _with_suffix(paragraph.group(1), paragraph.group(2))
    if _LABEL_SOLE_PARAGRAPH.match(text) is not None:
        return "paragrafo", "unico"
    subitem = _LABEL_SUBITEM.match(text)
    if subitem is not None:
        return "alinea", subitem.group(1)
    return None


def _with_suffix(label: str, suffix: str | None) -> str:
    return f"{label}-{suffix}" if suffix else label


def has_amendment_mark(text: str) -> bool:
    """SPEC-019 (D2): "(Redacao dada", "(Incluido", "(Acrescido", "(Renumerado"."""
    return _AMENDMENT_MARK.search(text) is not None


def sanitize_source_name(name: str) -> str:
    """SPEC-019 (D1): nome de documento que pode ir na instrucao de sistema.

    So letras, digitos, espaco e ``. _ -``, ate ``SOURCE_NAME_MAX_CHARS``: o
    nome do arquivo e texto livre e nao pode virar instrucao nem citacao.
    """
    kept = "".join(
        char if char.isalnum() or char in "._-" else " " for char in name
    )
    return " ".join(kept.split())[:SOURCE_NAME_MAX_CHARS].strip()


def _plain(text: str) -> str:
    """Sem acento, em minusculas e com espacos simples."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    folded = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(folded.split())


def _item(question: str, article_end: int) -> str | None:
    match = _QUESTION_ITEM.search(question)
    if match is not None:
        roman = match.group(1)
    else:
        trailing = _QUESTION_TRAILING_ITEM.match(question[article_end:])
        if trailing is None:
            return None
        roman = trailing.group(1) or trailing.group(2)
    roman = roman.upper()
    return roman if _ROMAN.match(roman) else None


def _paragraph(question: str) -> str | None:
    if _QUESTION_SOLE_PARAGRAPH.search(question) is not None:
        return "unico"
    match = _QUESTION_PARAGRAPH.search(question)
    return match.group(1) if match is not None else None


def _fold(text: str) -> str:
    table = str.maketrans("íÍçÇãÃ", "iIcCaA")
    return text.translate(table).lower()
