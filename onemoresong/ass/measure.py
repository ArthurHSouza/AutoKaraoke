"""Texto no ASS: escape do que o usuário digitou e medida da largura igual à do libass."""

from __future__ import annotations

import struct
from functools import lru_cache
from pathlib import Path

from ..fonts import DEFAULT_FONT, FONTS

DEFAULT_FONT_FILE = FONTS[DEFAULT_FONT].path


def escape(text: str) -> str:
    """Neutraliza o que o ASS interpretaria como comando: {...} vira (...) e a barra invertida ganha um
    espaço invisível depois (U+200B), para "\\N" ou "\\h" digitados aparecerem como texto."""
    return text.replace("\\", "\\​").replace("{", "(").replace("}", ")")


@lru_cache(maxsize=32)
def _font(size: int, font_file: str):
    from PIL import ImageFont
    return ImageFont.truetype(font_file, size)


@lru_cache(maxsize=None)
def em_per_ass_size(font_file: Path = DEFAULT_FONT_FILE) -> float:
    """No ASS, Fontsize é a altura da linha, não o "em" da fonte.

    O libass escala a fonte para que usWinAscent + usWinDescent (tabela OS/2) = Fontsize; no
    Noto Sans Bold isso é 1,519 em. O Pillow mede pelo em, então convertemos. (Validado
    desenhando com o libass: a medida bateu com 0,3% de diferença.)
    """
    data = Path(font_file).read_bytes()
    n_tables = struct.unpack(">H", data[4:6])[0]
    offsets = {data[12 + 16 * i: 16 + 16 * i]: struct.unpack(">I", data[20 + 16 * i: 24 + 16 * i])[0]
               for i in range(n_tables)}
    units_per_em = struct.unpack(">H", data[offsets[b"head"] + 18: offsets[b"head"] + 20])[0]
    win_ascent, win_descent = struct.unpack(">HH", data[offsets[b"OS/2"] + 74: offsets[b"OS/2"] + 78])
    return units_per_em / (win_ascent + win_descent)


def text_width(text: str, font_size: float, font_file: Path = DEFAULT_FONT_FILE, spacing: float = 0.0) -> float:
    """Largura em pixels que o libass vai desenhar para `text` com Fontsize = font_size.

    spacing: o \\fsp do ASS (px acrescentados depois de cada caractere).
    """
    natural = _font(1000, str(font_file)).getlength(text) * font_size * em_per_ass_size(Path(font_file)) / 1000
    return natural + spacing * len(text)


def fit_percent(text: str, font_size: float, outline: float, max_width: float,
                font_file: Path = DEFAULT_FONT_FILE, spacing: float = 0.0) -> int:
    """Escala (%) que faz o texto caber na largura (100 se já cabe)."""
    needed = text_width(text, font_size, font_file, spacing) + 2 * outline
    if needed <= max_width:
        return 100
    return int(100 * max_width / needed)


def fit_tag(percent: int) -> str:
    """Tag que reduz o texto (vazia em 100%)."""
    return "" if percent == 100 else f"\\fscx{percent}\\fscy{percent}"
