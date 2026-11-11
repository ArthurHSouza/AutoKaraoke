"""Etapa 3: gera a legenda .ass de karaokê (cores, outline e preenchimento progressivo com \\kf).

Também desenha os enfeites opcionais escolhidos na interface: fonte, sombra, brilho, faixa atrás da
letra, entrada suave, próxima linha apagada, palavra que cresce ao ser cantada, contagem (pontos,
números ou barra) e telas de abertura e final. Com as opções padrão a legenda é a da primeira versão.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import pysubs2

from .config import KaraokeOptions, hex_to_rgb
from .fonts import FONT_DIR, FONTS, SYMBOL_FONT, FontChoice
from .timing import Line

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

# Tela final (opcional)
OUTRO_DELAY = 1.0           # aparece 1 s depois que a última linha some
OUTRO_SHOW = 4.0            # fica pelo menos 4 s (acrescenta silêncio no fim se a música acabar antes)
OUTRO_MAX = 10.0            # num final instrumental longo, aparece só nos últimos 10 s

# Enfeites
POSITION_CENTER = {"center": 0.5, "bottom": 0.76, "top": 0.26}   # centro do par de linhas (fração da altura)
SAFE_MARGIN = 0.04          # as linhas ficam a pelo menos 4% da borda
FILL_TAGS = {"sweep": "kf", "word": "k", "outline": "ko"}
LINE_FADE_MS = 200
DIM_ALPHA = 0x8C            # próxima linha: ~55% de opacidade até começar a ser cantada
DIM_RAMP_MS = 150
SHADOW_ALPHA = 0x50         # sombra ~70% opaca
POP_SCALE = 1.18            # a palavra cantada cresce 18%...
POP_UP_MS, POP_DOWN_MS = 110, 170   # ...e volta ao tamanho normal
BOX_PAD = 0.85              # a faixa vai 0,85 x a fonte além do centro das linhas
BOX_MERGE_GAP = 1.0         # pausas menores que isso não apagam a faixa
BOX_FADE_MS = 250
BAR_WIDTH, BAR_HEIGHT = 4.0, 0.14   # barra da contagem, em múltiplos da fonte

STYLE = "Karaoke"
COUNTDOWN_STYLE = "Countdown"
TITLE_STYLE = "Title"
ARTIST_STYLE = "Artist"
POP_STYLE = "Pop"
BOX_STYLE = "Box"

LAYER_BOX, LAYER_TEXT, LAYER_POP = 0, 1, 2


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


def _ass_color(hex_color: str) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return f"&H{b:02X}{g:02X}{r:02X}&"


def _num(value: float) -> str:
    """Número curto para tags do ASS (sem zeros sobrando)."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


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


def _word_text(text: str, upper: bool) -> str:
    return _escape(text.upper() if upper else text)


def karaoke_text(event: LineEvent, tag: str = "kf", upper: bool = False) -> str:
    """Texto com tags {\\kf}: cada palavra preenche do início dela até o início da próxima.

    Os tempos são arredondados de forma acumulada (em centésimos), então a soma das durações
    bate exatamente com o fim da última palavra, sem acumular erro. `tag` troca o jeito de
    preencher: kf (desliza), k (a palavra acende de uma vez) ou ko (o contorno aparece).
    """
    words = event.line.words
    cs = _word_marks_cs(event)
    parts = [f"{{\\k{cs[0]}}}"] if cs[0] > 0 else []  # espera sem preencher até a 1ª palavra
    for k, word in enumerate(words):
        space = " " if k < len(words) - 1 else ""
        parts.append(f"{{\\{tag}{cs[k + 1] - cs[k]}}}{_word_text(word.text, upper)}{space}")
    return "".join(parts)


def _word_marks_cs(event: LineEvent) -> list[int]:
    """Início de cada palavra e fim da última, em centésimos desde que a linha aparece."""
    words = event.line.words
    marks = [w.start for w in words] + [words[-1].end]
    cs = [max(_cs(m - event.start), 0) for m in marks]
    for k in range(1, len(cs)):  # garante tempos não decrescentes
        cs[k] = max(cs[k], cs[k - 1])
    return cs


# ---------- Medida do texto (igual ao libass) ----------

@lru_cache(maxsize=32)
def _font(size: int, font_file: str = str(FONT_FILE)):
    from PIL import ImageFont
    return ImageFont.truetype(font_file, size)


@lru_cache(maxsize=None)
def _em_per_ass_size(font_file: Path = FONT_FILE) -> float:
    """No ASS, Fontsize é a altura da linha, não o "em" da fonte.

    O libass escala a fonte para que usWinAscent + usWinDescent (tabela OS/2) = Fontsize; no
    Noto Sans Bold isso é 1,519 em. O Pillow mede pelo em, então convertemos. (Validado
    desenhando com o libass: a medida bateu com 0,3% de diferença.)
    """
    import struct

    data = Path(font_file).read_bytes()
    n_tables = struct.unpack(">H", data[4:6])[0]
    offsets = {data[12 + 16 * i: 16 + 16 * i]: struct.unpack(">I", data[20 + 16 * i: 24 + 16 * i])[0]
               for i in range(n_tables)}
    units_per_em = struct.unpack(">H", data[offsets[b"head"] + 18: offsets[b"head"] + 20])[0]
    win_ascent, win_descent = struct.unpack(">HH", data[offsets[b"OS/2"] + 74: offsets[b"OS/2"] + 78])
    return units_per_em / (win_ascent + win_descent)


def text_width(text: str, font_size: float, font_file: Path = FONT_FILE, spacing: float = 0.0) -> float:
    """Largura em pixels que o libass vai desenhar para `text` com Fontsize = font_size.

    spacing: o \\fsp do ASS (px acrescentados depois de cada caractere).
    """
    natural = _font(1000, str(font_file)).getlength(text) * font_size * _em_per_ass_size(Path(font_file)) / 1000
    return natural + spacing * len(text)


# ---------- Contagem, título e tela final ----------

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


@dataclass(frozen=True)
class OutroPlan:
    start: float    # tempo do vídeo
    end: float
    padding: float  # silêncio acrescentado depois da música para a tela final caber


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


def plan_outro(lines: list[Line], opts: KaraokeOptions, music_duration: float | None) -> OutroPlan | None:
    """Tela final com título e artista depois da última linha (precisa saber a duração da música)."""
    if not opts.outro or not (opts.title or opts.artist) or not lines or music_duration is None:
        return None
    offset = audio_offset(lines, opts)
    media_end = music_duration + offset
    last_line_end = max(line.end for line in lines) + offset + LINGER
    start = max(last_line_end + OUTRO_DELAY, media_end - OUTRO_MAX)
    end = max(media_end, start + OUTRO_SHOW)
    padding = math.ceil(max(0.0, end - media_end) * 10 - 1e-9) / 10
    return OutroPlan(round(start, 2), round(media_end + padding, 2), padding)


def audio_padding(lines: list[Line], opts: KaraokeOptions, music_duration: float | None) -> float:
    """Segundos de silêncio a acrescentar depois do instrumental (0 sem tela final ou quando ela cabe)."""
    plan = plan_outro(lines, opts, music_duration)
    return plan.padding if plan else 0.0


def _fit(text: str, font_size: float, outline: float, max_width: float,
         font_file: Path = FONT_FILE, spacing: float = 0.0) -> str:
    """Tag que reduz o texto só o necessário para caber na largura (vazia se já cabe)."""
    percent = _fit_percent(text, font_size, outline, max_width, font_file, spacing)
    return "" if percent == 100 else f"\\fscx{percent}\\fscy{percent}"


def _fit_percent(text: str, font_size: float, outline: float, max_width: float,
                 font_file: Path = FONT_FILE, spacing: float = 0.0) -> int:
    needed = text_width(text, font_size, font_file, spacing) + 2 * outline
    if needed <= max_width:
        return 100
    return int(100 * max_width / needed)


def slot_positions(height: int, font_size: float, position: str = "center") -> tuple[int, int]:
    """Altura (y) do centro das duas linhas: no meio da tela, mais para baixo ou mais para cima."""
    gap = font_size * LINE_SPACING
    center = height * POSITION_CENTER[position]
    half = gap / 2 + font_size * 0.6
    margin = height * SAFE_MARGIN
    center = min(max(center, half + margin), height - half - margin)
    if position == "center":
        center = height / 2   # posição original, mesmo com fonte enorme
    return round(center - gap / 2), round(center + gap / 2)


def _merge_intervals(intervals: list[tuple[float, float]], gap: float) -> list[tuple[float, float]]:
    merged: list[list[float]] = []
    for start, end in sorted(intervals):
        if merged and start - merged[-1][1] < gap:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(a, b) for a, b in merged]


# ---------- Montagem ----------

@dataclass(frozen=True)
class _Look:
    """Medidas já convertidas para a resolução do vídeo."""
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
            tags += f"\\fsp{_num(self.spacing)}"
        if self.glow:
            tags += f"\\blur{_num(self.glow)}"
        return tags


def build_ass(lines: list[Line], opts: KaraokeOptions, out_path: str | Path,
              music_duration: float | None = None) -> Path:
    """Gera o arquivo .ass do karaokê e devolve o caminho.

    music_duration: duração do instrumental (s); só é usada pela tela final.
    """
    if not lines:
        raise ValueError("Não há letra para gerar a legenda.")
    width, height = opts.size
    scale = height / REFERENCE_HEIGHT
    font = FONTS[opts.font]
    look = _Look(
        font=font, font_size=round(opts.font_size * scale), outline=round(opts.outline_width * scale, 2),
        spacing=round(opts.letter_spacing * scale, 2), glow=round(opts.glow * scale, 2),
        shadow=round(opts.shadow * scale, 2),
    )
    font_size, outline = look.font_size, look.outline
    upper = opts.uppercase

    subs = pysubs2.SSAFile()
    subs.info.update({
        "PlayResX": str(width),
        "PlayResY": str(height),
        "WrapStyle": "2",                # nunca quebra linha sozinho; linhas longas são reduzidas
        "ScaledBorderAndShadow": "yes",
    })
    has_shadow = look.shadow > 0
    subs.styles[STYLE] = pysubs2.SSAStyle(
        fontname=font.family, fontsize=font_size, bold=font.bold,
        primarycolor=_color(opts.highlight_color),   # parte já cantada
        secondarycolor=_color(opts.text_color),      # parte ainda não cantada
        outlinecolor=_color(opts.outline_color),
        backcolor=_color(opts.shadow_color, alpha=SHADOW_ALPHA) if has_shadow else _color("#000000", alpha=255),
        borderstyle=1, outline=outline, shadow=look.shadow,
        alignment=pysubs2.Alignment.MIDDLE_CENTER, marginl=0, marginr=0, marginv=0,
    )
    countdown = subs.styles[STYLE].copy()
    countdown.primarycolor = _color(opts.highlight_color)
    if opts.countdown != "numbers":  # pontos (e a barra) ficam no Noto Sans, que tem o "•"
        countdown.fontname, countdown.bold = SYMBOL_FONT.family, SYMBOL_FONT.bold
    subs.styles[COUNTDOWN_STYLE] = countdown
    title_size, artist_size = round(font_size * TITLE_SCALE), round(font_size * ARTIST_SCALE)
    title_style = subs.styles[STYLE].copy()
    title_style.fontsize, title_style.primarycolor = title_size, _color(opts.highlight_color)
    subs.styles[TITLE_STYLE] = title_style
    artist_style = subs.styles[STYLE].copy()
    artist_style.fontsize, artist_style.primarycolor = artist_size, _color(opts.text_color)
    subs.styles[ARTIST_STYLE] = artist_style
    if opts.word_pop:
        subs.styles[POP_STYLE] = subs.styles[STYLE].copy()
    if opts.line_box:
        subs.styles[BOX_STYLE] = pysubs2.SSAStyle(
            fontname=SYMBOL_FONT.family, fontsize=20, outline=0, shadow=0, borderstyle=1,
            primarycolor=_color(opts.line_box_color, alpha=round(255 * (1 - opts.line_box))),
            alignment=pysubs2.Alignment.TOP_LEFT, marginl=0, marginr=0, marginv=0,
        )

    center_x = width // 2
    gap = font_size * LINE_SPACING
    slot_y = slot_positions(height, font_size, opts.position)
    max_width = width * MAX_WIDTH_RATIO

    plan = plan_title(lines, opts)
    offset = plan.offset if plan else 0.0
    # Com tela de título, tudo começa `offset` s depois, e a letra só aparece depois que o título some.
    events = layout_events(_shift(lines, offset), earliest=plan.end + TITLE_GAP if plan else 0.0)
    tag = FILL_TAGS[opts.fill_mode]
    for event in events:
        plain = " ".join(_word_text(w.text, upper) for w in event.line.words)
        percent = _fit_percent(plain, font_size, outline, max_width, font.path, look.spacing)
        fit = "" if percent == 100 else f"\\fscx{percent}\\fscy{percent}"
        extra = look.effects
        if opts.fade_lines:
            extra += f"\\fad({LINE_FADE_MS},{LINE_FADE_MS})"
        if opts.dim_next:
            lead_ms = round((event.line.start - event.start) * 1000)
            if lead_ms >= DIM_RAMP_MS:
                dim = f"&H{DIM_ALPHA:02X}&"
                extra += (f"\\1a{dim}\\2a{dim}\\3a{dim}"
                          f"\\t({lead_ms - DIM_RAMP_MS},{lead_ms},\\1a&H00&\\2a&H00&\\3a&H00&)")
        prefix = f"{{\\an5\\pos({center_x},{slot_y[event.slot]}){fit}{extra}}}"
        subs.append(pysubs2.SSAEvent(
            start=round(event.start * 1000), end=round(event.end * 1000),
            style=STYLE, text=prefix + karaoke_text(event, tag, upper), layer=LAYER_TEXT,
        ))
        if opts.word_pop:
            _add_pop_events(subs, event, look, upper, center_x, slot_y[event.slot], percent)

    if opts.line_box:
        _add_box_events(subs, events, width, slot_y, font_size)

    _add_countdown(subs, events, opts, offset, center_x, slot_y, gap, font_size)

    if plan:
        _add_title_screen(subs, opts, look, 0, plan.end, width, height, title_size, artist_size)
    outro = plan_outro(lines, opts, music_duration)
    if outro:
        _add_title_screen(subs, opts, look, outro.start, outro.end, width, height, title_size, artist_size)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subs.save(str(out_path), format_="ass")
    return out_path


def _add_pop_events(subs: pysubs2.SSAFile, event: LineEvent, look: _Look, upper: bool,
                    center_x: int, y: int, percent: int) -> None:
    """Desenha, por cima da linha, cada palavra no momento em que é cantada: ela cresce e volta.

    As posições vêm da mesma medida que o libass usa (text_width), então a palavra de cima cai
    exatamente sobre a de baixo.
    """
    words = [_word_text(w.text, upper) for w in event.line.words]
    file, size, spacing = look.font.path, look.font_size, look.spacing
    factor = percent / 100
    plain = " ".join(words)
    left = center_x - text_width(plain, size, file, spacing) * factor / 2
    cs = _word_marks_cs(event)
    for k, word in enumerate(words):
        start_cs, end_cs = _cs(event.start) + cs[k], _cs(event.start) + cs[k + 1]
        duration_ms = (end_cs - start_cs) * 10
        if duration_ms < 80:
            continue
        prefix_width = text_width(" ".join(words[:k]) + " ", size, file, spacing) if k else 0.0
        x = left + (prefix_width + text_width(word, size, file, spacing) / 2) * factor
        up = min(POP_UP_MS, duration_ms // 2)
        down = min(POP_DOWN_MS, duration_ms - up)
        big = round(percent * POP_SCALE)
        text = (f"{{\\an5\\pos({round(x)},{y})\\fscx{percent}\\fscy{percent}{look.effects}"
                f"\\t(0,{up},\\fscx{big}\\fscy{big})\\t({up},{up + down},\\fscx{percent}\\fscy{percent})}}{word}")
        subs.append(pysubs2.SSAEvent(start=round(start_cs * 10), end=round(end_cs * 10), style=POP_STYLE,
                                     text=text, layer=LAYER_POP))


def _add_box_events(subs: pysubs2.SSAFile, events: list[LineEvent], width: int,
                    slot_y: tuple[int, int], font_size: int) -> None:
    """Faixa semitransparente atrás das duas linhas, enquanto houver letra na tela."""
    top = max(0, round(slot_y[0] - font_size * BOX_PAD))
    height = round(slot_y[1] + font_size * BOX_PAD) - top
    shape = f"m 0 0 l {width} 0 {width} {height} 0 {height}"
    for start, end in _merge_intervals([(e.start, e.end) for e in events], BOX_MERGE_GAP):
        subs.append(pysubs2.SSAEvent(
            start=round(start * 1000), end=round(end * 1000), style=BOX_STYLE, layer=LAYER_BOX,
            text=f"{{\\an7\\pos(0,{top})\\fad({BOX_FADE_MS},{BOX_FADE_MS})\\p1}}{shape}{{\\p0}}",
        ))


def _add_countdown(subs: pysubs2.SSAFile, events: list[LineEvent], opts: KaraokeOptions, offset: float,
                   center_x: int, slot_y: tuple[int, int], gap: float, font_size: int) -> None:
    if opts.countdown == "none":
        return
    y = round(slot_y[0] - gap)
    if y < font_size * 0.6:  # letra no alto da tela: a contagem vai para baixo das linhas
        y = round(slot_y[1] + gap)
    bar_w, bar_h = round(font_size * BAR_WIDTH), max(4, round(font_size * BAR_HEIGHT))
    for start, end, dots in countdown_events(events, music_start=offset):
        if start < 0:
            continue
        n = dots.count(COUNTDOWN_DOT)
        if opts.countdown == "dots":
            text = f"{{\\an5\\pos({center_x},{y})}}{dots}"
        elif opts.countdown == "numbers":
            text = f"{{\\an5\\pos({center_x},{y})}}{n}"
        else:  # barra: um evento só, de 3 s, que encolhe até sumir
            if n != 3:
                continue
            end = start + 3
            text = (f"{{\\an5\\pos({center_x},{y})\\bord0\\shad0\\p1\\t(0,3000,\\fscx0)}}"
                    f"m 0 0 l {bar_w} 0 {bar_w} {bar_h} 0 {bar_h}{{\\p0}}")
        subs.append(pysubs2.SSAEvent(start=round(start * 1000), end=round(end * 1000),
                                     style=COUNTDOWN_STYLE, text=text, layer=LAYER_TEXT))


def _add_title_screen(subs: pysubs2.SSAFile, opts: KaraokeOptions, look: _Look, start: float, end: float,
                      width: int, height: int, title_size: int, artist_size: int) -> None:
    """Título (e artista) centralizados, com fade; usado na abertura e na tela final."""
    title = opts.title.upper() if opts.title and opts.uppercase else opts.title
    artist = opts.artist.upper() if opts.artist and opts.uppercase else opts.artist
    blocks = [(TITLE_STYLE, title_size, title or artist)]
    if title and artist:
        blocks.append((ARTIST_STYLE, artist_size, artist))
    if len(blocks) == 1:
        ys = [height // 2]
    else:  # título e artista centralizados juntos, com um respiro entre eles
        spacing = round(0.25 * title_size)
        top = height / 2 - (title_size + spacing + artist_size) / 2
        ys = [round(top + title_size / 2), round(top + title_size + spacing + artist_size / 2)]
    center_x = width // 2
    max_width = width * MAX_WIDTH_RATIO
    for (style, size, text), y in zip(blocks, ys):
        safe = _escape(text)
        fit = _fit(safe, size, look.outline, max_width, look.font.path, look.spacing)
        subs.append(pysubs2.SSAEvent(
            start=round(start * 1000), end=round(end * 1000), style=style, layer=LAYER_TEXT,
            text=f"{{\\an5\\pos({center_x},{y})\\fad({TITLE_FADE_MS},{TITLE_FADE_MS}){fit}{look.effects}}}{safe}",
        ))
