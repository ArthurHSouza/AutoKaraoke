"""Opções do usuário e conversões de cor."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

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

# ---------- Personalização visual ----------
# Todos os valores padrão reproduzem o vídeo da primeira versão (fundo liso, Noto Sans, sem efeitos).

BACKGROUND_TYPES = ("solid", "gradient", "image", "video")
GRADIENT_TYPES = ("linear", "radial", "circular", "spiral", "square")   # tipos do filtro gradients do FFmpeg
GRADIENT_COLORS_MIN, GRADIENT_COLORS_MAX = 2, 4
GRADIENT_SPEED_MAX = 10.0       # 0 = parado; 1 = devagar (padrão); 10 = rápido
BLUR_MAX = 40.0                 # desfoque do fundo (px em 1080p)
DIM_MAX = 0.8                   # escurecimento do fundo (0 a 80%)
VISUALIZERS = ("none", "waves", "bars")
VISUALIZER_POSITIONS = ("auto", "bottom", "top", "left", "right")   # auto: embaixo, ou no alto com a letra embaixo

FILL_MODES = ("sweep", "word", "jump")         # \kf (desliza), \k (palavra de uma vez), palavra que sobe
POSITIONS = ("center", "bottom", "top")
COUNTDOWNS = ("dots", "numbers", "bar", "ball", "none")
LETTER_SPACING_MIN, LETTER_SPACING_MAX = -5.0, 30.0
SHADOW_MAX = 15.0
GLOW_MAX = 20.0
BOX_OPACITY_MAX = 0.9

# Animação do título na abertura e na tela final, e o adorno em volta dele.
TITLE_STYLES = ("cinema", "karaoke", "maquina", "show")
TITLE_ADORNMENTS = ("none", "sublinhado", "notas", "moldura")
BRAND_CORNERS = ("bottom-right", "bottom-left", "top-right", "top-left")   # onde a marca d'água fica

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

    # Fundo
    background_type: str = "solid"     # solid | gradient | image | video
    gradient_colors: tuple[str, ...] = ("#1B2A6B", "#7A2C8F", "#0A7B83")
    gradient_type: str = "linear"
    gradient_speed: float = 1.0
    background_image: str | None = None   # caminho da imagem (tipo image)
    background_video: str | None = None   # caminho do vídeo repetido em loop (tipo video)
    background_blur: float = 0.0
    background_dim: float = 0.0
    background_motion: bool = False    # zoom lento na imagem
    grain: bool = False
    vignette: bool = False
    visualizer: str = "none"           # none | waves | bars (reage ao instrumental)
    visualizer_color: str = "#FFFFFF"
    visualizer_position: str = "auto"

    # Letra
    font: str = "noto-sans"            # id em fonts.FONTS
    fill_mode: str = "sweep"
    uppercase: bool = False
    letter_spacing: float = 0.0        # px em 1080p
    shadow: float = 0.0                # distância da sombra, px em 1080p
    shadow_color: str = "#000000"
    glow: float = 0.0                  # desfoque do contorno (brilho), px em 1080p
    word_pop: bool = False             # a palavra cantada cresce e volta
    position: str = "center"
    line_box: float = 0.0              # opacidade da faixa atrás da letra (0 = sem faixa)
    line_box_color: str = "#000000"
    fade_lines: bool = False           # linhas entram e saem suavemente
    dim_next: bool = False             # a linha que ainda vai ser cantada fica mais apagada

    # Abertura e final
    countdown: str = "dots"
    pause_counter: bool = False        # nas pausas de 10 s ou mais, mostra os segundos que faltam
    brand_color: str = "#FFFFFF"       # marca One More Song: microfone e nome
    brand_accent: str = "#FFD400"      # cor que pinta o nome (e o "Mais uma?")
    brand_corner: str = "bottom-right" # canto onde a marca vira marca d'água
    title_style: str = "cinema"        # como o título entra (depois da marca One More Song)
    title_adornment: str = "none"
    outro: bool = False                # tela final: título e artista (se houver), a marca e "Mais uma?"
    outro_style: str = "cinema"
    outro_adornment: str = "none"

    def __post_init__(self) -> None:
        for name in ("background_color", "text_color", "highlight_color", "outline_color",
                     "visualizer_color", "shadow_color", "line_box_color", "brand_color", "brand_accent"):
            object.__setattr__(self, name, normalize_color(getattr(self, name)))

        number = lambda name, label, low, high: self._number(name, label, low, high)
        number("outline_width", "Espessura do outline", OUTLINE_MIN, OUTLINE_MAX)
        number("font_size", "Tamanho da fonte", FONT_SIZE_MIN, FONT_SIZE_MAX)
        number("gradient_speed", "Velocidade do gradiente", 0.0, GRADIENT_SPEED_MAX)
        number("background_blur", "Desfoque do fundo", 0.0, BLUR_MAX)
        number("background_dim", "Escurecimento do fundo", 0.0, DIM_MAX)
        number("letter_spacing", "Espaçamento entre letras", LETTER_SPACING_MIN, LETTER_SPACING_MAX)
        number("shadow", "Sombra", 0.0, SHADOW_MAX)
        number("glow", "Brilho", 0.0, GLOW_MAX)
        number("line_box", "Opacidade da faixa", 0.0, BOX_OPACITY_MAX)

        for name, allowed, label in (
            ("background_type", BACKGROUND_TYPES, "Tipo de fundo"), ("gradient_type", GRADIENT_TYPES, "Tipo de gradiente"),
            ("visualizer", VISUALIZERS, "Visualizador"), ("fill_mode", FILL_MODES, "Preenchimento"),
            ("visualizer_position", VISUALIZER_POSITIONS, "Posição do visualizador"),
            ("brand_corner", BRAND_CORNERS, "Canto da marca"),
            ("position", POSITIONS, "Posição da letra"), ("countdown", COUNTDOWNS, "Contagem"),
            ("title_style", TITLE_STYLES, "Animação do título"), ("title_adornment", TITLE_ADORNMENTS, "Adorno do título"),
            ("outro_style", TITLE_STYLES, "Animação da tela final"), ("outro_adornment", TITLE_ADORNMENTS, "Adorno da tela final"),
        ):
            if getattr(self, name) not in allowed:
                raise ValueError(f"{label} inválido: {getattr(self, name)!r}. Opções: {', '.join(allowed)}")

        from .fonts import FONTS  # import local: fonts.py não depende deste módulo, mas evita ciclo em testes
        if self.font not in FONTS:
            raise ValueError(f"Fonte inválida: {self.font!r}. Opções: {', '.join(FONTS)}")

        colors = tuple(normalize_color(c) for c in (self.gradient_colors or ()))
        if not GRADIENT_COLORS_MIN <= len(colors) <= GRADIENT_COLORS_MAX:
            raise ValueError(f"O gradiente precisa de {GRADIENT_COLORS_MIN} a {GRADIENT_COLORS_MAX} cores.")
        object.__setattr__(self, "gradient_colors", colors)

        for name in ("background_motion", "grain", "vignette", "uppercase", "word_pop", "fade_lines", "dim_next", "outro",
                     "pause_counter"):
            object.__setattr__(self, name, bool(getattr(self, name)))

        for name, kind, message in (
            ("background_image", "image", "Escolha a imagem de fundo."),
            ("background_video", "video", "Escolha o vídeo de fundo."),
        ):
            path = getattr(self, name) or None
            object.__setattr__(self, name, str(path) if path else None)
            if self.background_type == kind:
                if not path:
                    raise ValueError(message)
                if not Path(path).is_file():
                    raise ValueError(f"Arquivo de fundo não encontrado: {Path(path).name}")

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

    def _number(self, name: str, label: str, low: float, high: float) -> None:
        raw = getattr(self, name)
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise ValueError(f"{label} inválido: {raw!r}") from None
        if not low <= value <= high:
            raise ValueError(f"{label} deve estar entre {low:g} e {high:g}, recebido {value:g}")
        object.__setattr__(self, name, value)

    @property
    def size(self) -> tuple[int, int]:
        return RESOLUTIONS[self.resolution]
