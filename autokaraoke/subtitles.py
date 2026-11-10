"""Etapa 3: gera a legenda .ass de karaokê (cores, outline e preenchimento progressivo com \\kf)."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import pysubs2

from .cache import PROJECT_ROOT
from .config import KaraokeOptions, hex_to_rgb
from .timing import Line

FONT_DIR = PROJECT_ROOT / "assets" / "fonts"
FONT_FILE = FONT_DIR / "NotoSans-Bold.ttf"
FONT_NAME = "Noto Sans"

LINE_SPACING = 1.5          # distância entre as duas linhas, em múltiplos do tamanho da fonte
MAX_WIDTH_RATIO = 0.9       # a linha pode ocupar até 90% da largura; acima disso é reduzida
REFERENCE_HEIGHT = 1080     # tamanho da fonte e espessura do outline do usuário valem para 1080p

LEAD_IN_MAX = 3.0           # a linha aparece até 3 s antes de ser cantada
MIN_LEAD = 0.5              # ...e pelo menos 0,5 s antes, se a anterior no mesmo lugar deixar
LINGER = 0.5                # e fica até 0,5 s depois da última palavra
COUNTDOWN_MIN_GAP = 5.0     # pausa (s) que ganha contagem regressiva com pontos
COUNTDOWN_DOT = "•"         # U+2022, presente no Noto Sans (● U+25CF não está)

# Título no começo do vídeo (opcional)
TITLE_MIN = 3.0             # introdução mínima (s) para mostrar o título sem acrescentar tempo
TITLE_SHOW = 4.0            # duração do título quando é preciso acrescentar tempo antes da música
TITLE_MAX = 6.0             # duração máxima do título numa introdução longa
TITLE_GAP = 0.3             # o título some pelo menos 0,3 s antes da letra (ou da contagem) aparecer
TITLE_FADE_MS = 400
TITLE_SCALE = 1.6           # título = 1,6 x a fonte da letra
ARTIST_SCALE = 0.8          # artista = 0,8 x a fonte da letra

STYLE = "Karaoke"
COUNTDOWN_STYLE = "Countdown"
TITLE_STYLE = "Title"
ARTIST_STYLE = "Artist"


@dataclass(frozen=True)
class LineEvent:
    start: float      # quando a linha aparece (s, já arredondado para centésimos)
    end: float        # quando some (s)
    slot: int         # 0 = linha de cima, 1 = linha de baixo
    line: Line


def _cs(seconds: float) -> int:
    return round(seconds * 100)


def _escape(text: str) -> str:
    """Remove o que o ASS interpretaria como comando ({...} e barras invertidas)."""
    return text.replace("\\", "/").replace("{", "(").replace("}", ")")


def _color(hex_color: str, alpha: int = 0) -> pysubs2.Color:
    r, g, b = hex_to_rgb(hex_color)
    return pysubs2.Color(r, g, b, alpha)


def layout_events(lines: list[Line], earliest: float = 0.0) -> list[LineEvent]:
    """Decide quando cada linha aparece e some, alternando entre as posições de cima e de baixo.

    earliest: nenhuma linha aparece antes disso (com título, só depois que ele some).
    """
    events: list[LineEvent] = []
    for i, line in enumerate(lines):
        # A posição só fica livre quando a linha de dois atrás (mesmo lugar) some.
        slot_free_at = events[i - 2].end if i >= 2 else 0.0
        start = max(earliest, line.start - LEAD_IN_MAX, slot_free_at)
        start = min(start, line.start)
        # Não pode ficar tanto que atrase a linha de dois à frente (que vai usar este lugar).
        end = line.end + LINGER
        if i + 2 < len(lines):
            end = min(end, lines[i + 2].start - MIN_LEAD)
        end = max(end, line.end)
        # Arredonda para centésimos (unidade do ASS) para fora: nunca corta o início nem o fim da linha.
        start_cs = math.floor(start * 100 + 1e-6)
        end_cs = max(math.ceil(end * 100 - 1e-6), start_cs)
        events.append(LineEvent(start_cs / 100, end_cs / 100, i % 2, line))
    return events


def karaoke_text(event: LineEvent) -> str:
    """Texto com tags {\\kf}: cada palavra preenche do início dela até o início da próxima.

    Os tempos são arredondados de forma acumulada (em centésimos), então a soma das durações
    bate exatamente com o fim da última palavra, sem acumular erro.
    """
    words = event.line.words
    marks = [w.start for w in words] + [words[-1].end]
    cs = [max(_cs(m - event.start), 0) for m in marks]
    for k in range(1, len(cs)):  # garante tempos não decrescentes
        cs[k] = max(cs[k], cs[k - 1])
    parts = [f"{{\\k{cs[0]}}}"] if cs[0] > 0 else []  # espera sem preencher até a 1ª palavra
    for k, word in enumerate(words):
        space = " " if k < len(words) - 1 else ""
        parts.append(f"{{\\kf{cs[k + 1] - cs[k]}}}{_escape(word.text)}{space}")
    return "".join(parts)


@lru_cache(maxsize=8)
def _font(size: int):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONT_FILE), size)


@lru_cache(maxsize=1)
def _em_per_ass_size(font_file: Path = FONT_FILE) -> float:
    """No ASS, Fontsize é a altura da linha, não o "em" da fonte.

    O libass escala a fonte para que usWinAscent + usWinDescent (tabela OS/2) = Fontsize; no
    Noto Sans Bold isso é 1,519 em. O Pillow mede pelo em, então convertemos. (Validado
    desenhando com o libass: a medida bateu com 0,3% de diferença.)
    """
    import struct

    data = font_file.read_bytes()
    n_tables = struct.unpack(">H", data[4:6])[0]
    offsets = {data[12 + 16 * i: 16 + 16 * i]: struct.unpack(">I", data[20 + 16 * i: 24 + 16 * i])[0]
               for i in range(n_tables)}
    units_per_em = struct.unpack(">H", data[offsets[b"head"] + 18: offsets[b"head"] + 20])[0]
    win_ascent, win_descent = struct.unpack(">HH", data[offsets[b"OS/2"] + 74: offsets[b"OS/2"] + 78])
    return units_per_em / (win_ascent + win_descent)


def text_width(text: str, font_size: float) -> float:
    """Largura em pixels que o libass vai desenhar para `text` com Fontsize = font_size."""
    return _font(1000).getlength(text) * font_size * _em_per_ass_size() / 1000


def countdown_events(events: list[LineEvent], music_start: float = 0.0) -> list[tuple[float, float, str]]:
    """Pontos "• • •" nos 3 s antes da primeira linha e depois de pausas longas.

    music_start: onde a música começa no vídeo (> 0 quando há tela de título antes dela); a
    introdução é contada a partir daí, para o tempo acrescentado não gerar contagem.
    """
    result = []
    previous_end = music_start
    for event in events:
        first_word = event.line.start
        if first_word - previous_end >= COUNTDOWN_MIN_GAP:
            for k, dots in enumerate((3, 2, 1)):
                start = first_word - 3 + k
                result.append((start, start + 1, " ".join([COUNTDOWN_DOT] * dots)))
        previous_end = event.line.end
    return result


@dataclass(frozen=True)
class TitlePlan:
    offset: float   # segundos acrescentados antes da música (0 = o título cabe na introdução)
    end: float      # o título fica na tela de 0 até `end` (tempo do vídeo)


def _shift(lines: list[Line], offset: float) -> list[Line]:
    if not offset:
        return lines
    return [Line([replace(w, start=w.start + offset, end=w.end + offset) for w in line.words]) for line in lines]


def first_visual_start(lines: list[Line]) -> float:
    """Quando aparece a primeira coisa da letra: a primeira linha ou a contagem antes dela."""
    events = layout_events(lines)
    starts = [events[0].start] + [start for start, _, _ in countdown_events(events) if start >= 0]
    return min(starts)


def plan_title(lines: list[Line], opts: KaraokeOptions) -> TitlePlan | None:
    """Decide quanto tempo o título fica na tela e se é preciso acrescentar tempo antes da música."""
    if not (opts.title or opts.artist) or not lines:
        return None
    available = first_visual_start(lines) - TITLE_GAP
    if available >= TITLE_MIN:
        return TitlePlan(0.0, min(available, TITLE_MAX))
    # Introdução curta: acrescenta o necessário (em décimos de segundo) para TITLE_SHOW s de título.
    # `available` pode ser negativo (até -TITLE_GAP, quando a letra aparece no instante 0): o
    # respiro entre o título e a letra também precisa ser acrescentado.
    offset = math.ceil((TITLE_SHOW - available) * 10 - 1e-9) / 10
    return TitlePlan(offset, TITLE_SHOW)


def audio_offset(lines: list[Line], opts: KaraokeOptions) -> float:
    """Segundos de silêncio a acrescentar antes do instrumental no vídeo (0 sem tela de título)."""
    plan = plan_title(lines, opts)
    return plan.offset if plan else 0.0


def _fit(text: str, font_size: float, outline: float, max_width: float) -> str:
    """Tag que reduz o texto só o necessário para caber na largura (vazia se já cabe)."""
    needed = text_width(text, font_size) + 2 * outline
    if needed <= max_width:
        return ""
    percent = int(100 * max_width / needed)
    return f"\\fscx{percent}\\fscy{percent}"


def build_ass(lines: list[Line], opts: KaraokeOptions, out_path: str | Path) -> Path:
    """Gera o arquivo .ass do karaokê e devolve o caminho."""
    if not lines:
        raise ValueError("Não há letra para gerar a legenda.")
    width, height = opts.size
    font_size = round(opts.font_size * height / REFERENCE_HEIGHT)
    outline = round(opts.outline_width * height / REFERENCE_HEIGHT, 2)

    subs = pysubs2.SSAFile()
    subs.info.update({
        "PlayResX": str(width),
        "PlayResY": str(height),
        "WrapStyle": "2",                # nunca quebra linha sozinho; linhas longas são reduzidas
        "ScaledBorderAndShadow": "yes",
    })
    subs.styles[STYLE] = pysubs2.SSAStyle(
        fontname=FONT_NAME, fontsize=font_size, bold=True,
        primarycolor=_color(opts.highlight_color),   # parte já cantada
        secondarycolor=_color(opts.text_color),      # parte ainda não cantada
        outlinecolor=_color(opts.outline_color),
        backcolor=_color("#000000", alpha=255),
        borderstyle=1, outline=outline, shadow=0,
        alignment=pysubs2.Alignment.MIDDLE_CENTER, marginl=0, marginr=0, marginv=0,
    )
    countdown = subs.styles[STYLE].copy()
    countdown.primarycolor = _color(opts.highlight_color)
    subs.styles[COUNTDOWN_STYLE] = countdown
    title_size, artist_size = round(font_size * TITLE_SCALE), round(font_size * ARTIST_SCALE)
    title_style = subs.styles[STYLE].copy()
    title_style.fontsize, title_style.primarycolor = title_size, _color(opts.highlight_color)
    subs.styles[TITLE_STYLE] = title_style
    artist_style = subs.styles[STYLE].copy()
    artist_style.fontsize, artist_style.primarycolor = artist_size, _color(opts.text_color)
    subs.styles[ARTIST_STYLE] = artist_style

    center_x = width // 2
    gap = font_size * LINE_SPACING
    slot_y = (round(height / 2 - gap / 2), round(height / 2 + gap / 2))
    max_width = width * MAX_WIDTH_RATIO

    plan = plan_title(lines, opts)
    offset = plan.offset if plan else 0.0
    # Com tela de título, tudo começa `offset` s depois, e a letra só aparece depois que o título some.
    events = layout_events(_shift(lines, offset), earliest=plan.end + TITLE_GAP if plan else 0.0)
    for event in events:
        plain = " ".join(_escape(w.text) for w in event.line.words)
        scale = _fit(plain, font_size, outline, max_width)
        prefix = f"{{\\an5\\pos({center_x},{slot_y[event.slot]}){scale}}}"
        subs.append(pysubs2.SSAEvent(
            start=round(event.start * 1000), end=round(event.end * 1000),
            style=STYLE, text=prefix + karaoke_text(event),
        ))

    dots_y = round(slot_y[0] - gap)
    for start, end, text in countdown_events(events, music_start=offset):
        if start < 0:
            continue
        subs.append(pysubs2.SSAEvent(
            start=round(start * 1000), end=round(end * 1000), style=COUNTDOWN_STYLE,
            text=f"{{\\an5\\pos({center_x},{dots_y})}}{text}",
        ))

    if plan:
        blocks = [(TITLE_STYLE, title_size, opts.title or opts.artist)]
        if opts.title and opts.artist:
            blocks.append((ARTIST_STYLE, artist_size, opts.artist))
        if len(blocks) == 1:
            ys = [height // 2]
        else:  # título e artista centralizados juntos, com um respiro entre eles
            spacing = round(0.25 * title_size)
            top = height / 2 - (title_size + spacing + artist_size) / 2
            ys = [round(top + title_size / 2), round(top + title_size + spacing + artist_size / 2)]
        for (style, size, text), y in zip(blocks, ys):
            safe = _escape(text)
            subs.append(pysubs2.SSAEvent(
                start=0, end=round(plan.end * 1000), style=style,
                text=f"{{\\an5\\pos({center_x},{y})\\fad({TITLE_FADE_MS},{TITLE_FADE_MS}){_fit(safe, size, outline, max_width)}}}{safe}",
            ))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subs.save(str(out_path), format_="ass")
    return out_path
