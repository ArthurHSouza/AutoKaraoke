"""Limpeza da letra colada: cabeçalho e recomendações do Genius, [Refrão], homóglifos cirílicos/gregos."""

from __future__ import annotations

import re

# Letras cirílicas e gregas idênticas às latinas (o Genius as insere contra cópia automática).
_HOMOGLYPHS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j",
    "ѕ": "s", "ԁ": "d", "һ": "h", "ӏ": "l", "ԛ": "q", "ԝ": "w",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C",
    "Т": "T", "Х": "X", "У": "Y", "І": "I", "Ј": "J", "Ѕ": "S",
    "ο": "o", "α": "a", "ε": "e", "ι": "i", "ν": "v", "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z",
    "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T", "Χ": "X", "Υ": "Y",
})
_LATIN = re.compile(r"[A-Za-z]")
_CYRILLIC_GREEK = re.compile(r"[Ͱ-ϿЀ-ӿԀ-ԯ]")
_GENIUS_RECOMMENDATIONS = "you might also like"
_GENIUS_HEADER = re.compile(r"^\d+\s+contributors?\b", re.IGNORECASE)
_EMBED_SUFFIX = re.compile(r"\d*\s*Embed$")
_SECTION_TAG = re.compile(r"^\[.*\]$")


def _fix_homoglyphs(line: str) -> str:
    """Troca homóglifos só em palavras que misturam alfabetos, para não estragar letras em russo/grego."""
    def fix(match: re.Match) -> str:
        word = match.group(0)
        if _LATIN.search(word) and _CYRILLIC_GREEK.search(word):
            return word.translate(_HOMOGLYPHS)
        return word
    return re.sub(r"\S+", fix, line)


def clean_lyrics(text: str) -> list[str]:
    """Limpa a letra colada e devolve as linhas do karaokê (sem linhas vazias)."""
    raw = [line.strip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]

    # Cabeçalho do Genius: "123 Contributors" e, às vezes, "<Título> Lyrics" logo depois.
    while raw and (not raw[0] or _GENIUS_HEADER.match(raw[0])):
        header = bool(raw[0])
        raw.pop(0)
        if header and raw and raw[0].lower().endswith(" lyrics"):
            raw.pop(0)

    lines: list[str] = []
    i = 0
    while i < len(raw):
        line = raw[i]
        if line.lower().startswith(_GENIUS_RECOMMENDATIONS):
            rest = line[len(_GENIUS_RECOMMENDATIONS):].strip()
            # Bloco "You might also like" + 3 pares (título, artista), com o mesmo artista nos 3.
            following = raw[i + 1: i + 7]
            if not rest and len(following) == 6 and following[1] == following[3] == following[5]:
                i += 7
                continue
            i += 1
            if rest:  # formato colado: "You might also likePróxima linha"
                lines.append(rest)
            continue
        if line and not _SECTION_TAG.match(line):
            lines.append(line)
        i += 1

    if lines:
        lines[-1] = _EMBED_SUFFIX.sub("", lines[-1]).strip()

    return [cleaned for line in lines if (cleaned := " ".join(_fix_homoglyphs(line).split()))]
