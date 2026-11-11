"""Fontes da legenda. Todas ficam em assets/fonts (licenças livres) e são entregues ao libass pelo
`fontsdir`, então o vídeo fica igual em qualquer computador, com ou sem a fonte instalada."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .cache import PROJECT_ROOT

FONT_DIR = PROJECT_ROOT / "assets" / "fonts"


@dataclass(frozen=True)
class FontChoice:
    id: str
    label: str        # nome mostrado na interface
    file: str         # arquivo em assets/fonts
    vibe: str         # descrição curta mostrada no menu

    @property
    def path(self) -> Path:
        return FONT_DIR / self.file

    @property
    def family(self) -> str:
        """Nome da família lido do próprio arquivo (é por ele que o libass procura a fonte)."""
        return _names(str(self.path))[0]

    @property
    def bold(self) -> bool:
        """O arquivo é o peso negrito de uma família (ex.: Noto Sans Bold)? Então o estilo pede negrito,
        senão o libass escolheria o peso normal ou faria um negrito artificial."""
        return _names(str(self.path))[1].lower().startswith("bold")


FONTS: dict[str, FontChoice] = {f.id: f for f in (
    FontChoice("noto-sans", "Noto Sans", "NotoSans-Bold.ttf", "Clássica e muito legível"),
    FontChoice("poppins", "Poppins", "Poppins-Bold.ttf", "Moderna e arredondada"),
    FontChoice("anton", "Anton", "Anton-Regular.ttf", "Alta e condensada, cara de pôster"),
    FontChoice("bebas-neue", "Bebas Neue", "BebasNeue-Regular.ttf", "Só maiúsculas, estilo show"),
    FontChoice("archivo-black", "Archivo Black", "ArchivoBlack-Regular.ttf", "Larga e pesada"),
    FontChoice("bungee", "Bungee", "Bungee-Regular.ttf", "Letreiro urbano"),
    FontChoice("pacifico", "Pacifico", "Pacifico-Regular.ttf", "Cursiva, anos 50"),
    FontChoice("permanent-marker", "Permanent Marker", "PermanentMarker-Regular.ttf", "Escrita à mão com marcador"),
)}
DEFAULT_FONT = "noto-sans"
# A contagem com pontos usa sempre o Noto Sans: nem toda fonte tem o caractere "•" (U+2022).
SYMBOL_FONT = FONTS[DEFAULT_FONT]


@lru_cache(maxsize=None)
def _names(path: str) -> tuple[str, str]:
    from PIL import ImageFont
    return ImageFont.truetype(path, 10).getname()


def get_font(font_id: str) -> FontChoice:
    try:
        return FONTS[font_id]
    except KeyError:
        raise ValueError(f"Fonte inválida: {font_id!r}") from None
