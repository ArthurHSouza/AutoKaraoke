"""Opções do usuário e conversões de cor."""

from __future__ import annotations

import re
from dataclasses import dataclass

OUTLINE_MIN = 0.0
OUTLINE_MAX = 10.0

# Tamanho da fonte em px numa tela de 1080p (em 720p é proporcional). O padrão, 100,
# é ~9,3% da altura (a primeira versão usava 81 = 7,5%).
FONT_SIZE_MIN = 40
FONT_SIZE_MAX = 150
FONT_SIZE_DEFAULT = 100

RESOLUTIONS: dict[str, tuple[int, int]] = {
    "1280x720": (1280, 720),
    "1920x1080": (1920, 1080),
}

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
# O ColorPicker do Gradio pode devolver "rgb(r, g, b)" ou "rgba(r, g, b, a)".
_RGB_RE = re.compile(
    r"^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*[\d.]+\s*)?\)$",
    re.IGNORECASE,
)


def normalize_color(color: str) -> str:
    """Converte '#fff', 'FFFFFF', 'rgb(255,255,255)' etc. para '#RRGGBB'."""
    if not isinstance(color, str):
        raise ValueError(f"Cor inválida: {color!r}")
    value = color.strip()

    if m := _HEX_RE.match(value):
        digits = m.group(1)
        if len(digits) == 3:
            digits = "".join(c * 2 for c in digits)
        return "#" + digits.upper()

    if m := _RGB_RE.match(value):
        channels = [round(float(c)) for c in m.groups()]
        if any(not 0 <= c <= 255 for c in channels):
            raise ValueError(f"Cor inválida (canal fora de 0–255): {color!r}")
        return "#" + "".join(f"{c:02X}" for c in channels)

    raise ValueError(f"Cor inválida: {color!r}. Use o formato #RRGGBB.")


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    digits = normalize_color(color)[1:]
    return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16)


def hex_to_ass(color: str, alpha: int = 0) -> str:
    """'#RRGGBB' -> '&HAABBGGRR' (formato de cor do ASS; alpha 0 = opaco)."""
    if not 0 <= alpha <= 255:
        raise ValueError(f"Alpha deve estar entre 0 e 255, recebido {alpha}")
    r, g, b = hex_to_rgb(color)
    return f"&H{alpha:02X}{b:02X}{g:02X}{r:02X}"


def hex_to_ffmpeg(color: str) -> str:
    """'#RRGGBB' -> '0xRRGGBB' (formato aceito pelo filtro color do FFmpeg)."""
    return "0x" + normalize_color(color)[1:]


@dataclass(frozen=True)
class KaraokeOptions:
    background_color: str = "#585858"
    text_color: str = "#FFFFFF"        # texto ainda não cantado (SecondaryColour)
    highlight_color: str = "#00B4FF"   # texto já cantado (PrimaryColour)
    outline_color: str = "#000000"
    outline_width: float = 6.0
    font_size: float = FONT_SIZE_DEFAULT  # px em 1080p
    language: str | None = None        # None = detectar automaticamente
    lyrics: str | None = None          # letra colada pelo usuário (opcional)
    resolution: str = "1920x1080"
    title: str | None = None           # título mostrado no começo do vídeo (opcional)
    artist: str | None = None          # linha menor abaixo do título (opcional)

    def __post_init__(self) -> None:
        for name in ("background_color", "text_color", "highlight_color", "outline_color"):
            object.__setattr__(self, name, normalize_color(getattr(self, name)))

        try:
            width = float(self.outline_width)
        except (TypeError, ValueError):
            raise ValueError(f"Espessura do outline inválida: {self.outline_width!r}") from None
        if not OUTLINE_MIN <= width <= OUTLINE_MAX:
            raise ValueError(
                f"Espessura do outline deve estar entre {OUTLINE_MIN:g} e {OUTLINE_MAX:g}, recebido {width:g}"
            )
        object.__setattr__(self, "outline_width", width)

        try:
            font_size = float(self.font_size)
        except (TypeError, ValueError):
            raise ValueError(f"Tamanho da fonte inválido: {self.font_size!r}") from None
        if not FONT_SIZE_MIN <= font_size <= FONT_SIZE_MAX:
            raise ValueError(
                f"Tamanho da fonte deve estar entre {FONT_SIZE_MIN} e {FONT_SIZE_MAX}, recebido {font_size:g}"
            )
        object.__setattr__(self, "font_size", font_size)

        language = (self.language or "").strip().lower()
        object.__setattr__(self, "language", None if language in ("", "auto") else language)

        lyrics = (self.lyrics or "").strip()
        object.__setattr__(self, "lyrics", lyrics or None)

        for name in ("title", "artist"):  # uma linha só, sem espaços sobrando; vazio = sem título
            value = " ".join(str(getattr(self, name) or "").split())
            object.__setattr__(self, name, value or None)

        if self.resolution not in RESOLUTIONS:
            raise ValueError(
                f"Resolução inválida: {self.resolution!r}. Opções: {', '.join(RESOLUTIONS)}"
            )

    @property
    def size(self) -> tuple[int, int]:
        return RESOLUTIONS[self.resolution]
