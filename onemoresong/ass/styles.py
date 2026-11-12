"""Nomes dos estilos e das camadas da legenda, e as medidas da letra já na escala do vídeo."""

from __future__ import annotations

from dataclasses import dataclass

import pysubs2

from ..config import hex_to_rgb
from ..fonts import FontChoice
from .draw import num

STYLE = "Karaoke"
COUNTDOWN_STYLE = "Countdown"
TITLE_STYLE = "Title"
ARTIST_STYLE = "Artist"
POP_STYLE = "Pop"
BOX_STYLE = "Box"
BRAND_STYLE = "Brand"
SCENE_STYLE = "Scene"        # desenhos (logo, adornos); a cor vem nas tags

# Camadas (maior = desenhado por cima)
LAYER_BOX, LAYER_TEXT, LAYER_POP = 0, 1, 2
LAYER_SCENE = 5              # cenas: acima da letra, da faixa e das palavras que crescem


def ssa_color(hex_color: str, alpha: int = 0) -> pysubs2.Color:
    r, g, b = hex_to_rgb(hex_color)
    return pysubs2.Color(r, g, b, alpha)


@dataclass(frozen=True)
class Look:
    """Medidas da letra já convertidas para a resolução do vídeo."""
    font: FontChoice
    font_size: int
    outline: float
    spacing: float
    glow: float
    shadow: float

    @property
    def effects(self) -> str:
        """Tags comuns a todo texto da letra (espaçamento entre letras e brilho)."""
        tags = ""
        if self.spacing:
            tags += f"\\fsp{num(self.spacing)}"
        if self.glow:
            tags += f"\\blur{num(self.glow)}"
        return tags
