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
from . import scenes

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
TITLE_SCALE = 1.6           # título = 1,6 x a fonte da letra
ARTIST_SCALE = 0.8          # artista = 0,8 x a fonte da letra

# Tela final (opcional)
OUTRO_DELAY = 1.0           # aparece 1 s depois que a última linha some
OUTRO_SHOW = 6.0            # fica pelo menos 6 s (acrescenta silêncio no fim se a música acabar antes)
OUTRO_MAX = 10.0            # num final instrumental longo, aparece só nos últimos 10 s

# Enfeites
POSITION_CENTER = {"center": 0.5, "bottom": 0.76, "top": 0.26}   # centro do par de linhas (fração da altura)
SAFE_MARGIN = 0.04          # as linhas ficam a pelo menos 4% da borda
FILL_TAGS = {"sweep": "kf", "word": "k", "jump": "k"}
JUMP_MS = 320               # palavra que sobe: duração do pulo (subida + descida)
JUMP_HEIGHT = 0.2           # altura do pulo, em múltiplos da fonte
PAUSE_MIN = 10.0            # pausa (s) entre o fim de uma linha e o começo da próxima que ganha contador
END_MIN = 3.0               # depois da última linha: tempo mínimo até a tela final (ou o fim) para avisar "fim da letra"
END_SHOW = 4.0              # sem saber a duração da música, o aviso de fim fica 4 s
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
    offset: float   # segundos acrescentados antes da música (0 = a abertura cabe na introdução)
    end: float      # a abertura (marca e, se houver, título) vai de 0 até `end` (tempo do vídeo)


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


def plan_title(lines: list[Line], opts: KaraokeOptions, brand: bool = True) -> TitlePlan | None:
    """Decide quanto dura a abertura e se é preciso acrescentar tempo antes da música.

    A abertura é a marca One More Song (scenes.BRAND_SECONDS, sempre que brand=True) seguida do
    título e do artista, se houver. Sem marca e sem título não há abertura (None).
    """
    has_title = bool(opts.title or opts.artist)
    lead = scenes.BRAND_SECONDS if brand else 0.0
    if not lines or not (has_title or lead):
        return None
    available = first_visual_start(lines) - TITLE_GAP
    minimum = lead + (TITLE_MIN if has_title else 0.0)
    if available >= minimum:
        return TitlePlan(0.0, min(available, lead + TITLE_MAX) if has_title else lead)
    # Introdução curta: acrescenta o necessário (em décimos de segundo). `available` pode ser negativo
    # (até -TITLE_GAP, quando a letra aparece no instante 0): o respiro também é acrescentado.
    target = lead + (TITLE_SHOW if has_title else 0.0)
    offset = math.ceil((target - available) * 10 - 1e-9) / 10
    return TitlePlan(offset, target)


def audio_offset(lines: list[Line], opts: KaraokeOptions, brand: bool = True) -> float:
    """Segundos de silêncio a acrescentar antes do instrumental no vídeo (0 se a abertura cabe)."""
    plan = plan_title(lines, opts, brand)
    return plan.offset if plan else 0.0


def plan_outro(lines: list[Line], opts: KaraokeOptions, music_duration: float | None,
               brand: bool = True) -> OutroPlan | None:
    """Tela final depois da última linha (precisa saber a duração da música)."""
    if not opts.outro or not lines or music_duration is None:
        return None
    offset = audio_offset(lines, opts, brand)
    media_end = music_duration + offset
    last_line_end = max(line.end for line in lines) + offset + LINGER
    start = max(last_line_end + OUTRO_DELAY, media_end - OUTRO_MAX)
    end = max(media_end, start + OUTRO_SHOW)
    padding = math.ceil(max(0.0, end - media_end) * 10 - 1e-9) / 10
    return OutroPlan(round(start, 2), round(media_end + padding, 2), padding)


def audio_padding(lines: list[Line], opts: KaraokeOptions, music_duration: float | None,
                  brand: bool = True) -> float:
    """Segundos de silêncio a acrescentar depois do instrumental (0 sem tela final ou quando ela cabe)."""
    plan = plan_outro(lines, opts, music_duration, brand)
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
              music_duration: float | None = None, brand: bool = True) -> Path:
    """Gera o arquivo .ass do karaokê e devolve o caminho.

    music_duration: duração do instrumental (s); diz até quando vai a marca d'água e onde entra a
    tela final. brand=False tira a marca One More Song (usado só na amostra da interface antiga).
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

    scenes.add_styles(subs)
    plan = plan_title(lines, opts, brand)
    offset = plan.offset if plan else 0.0
    # Com tela de título, tudo começa `offset` s depois, e a letra só aparece depois que o título some.
    events = layout_events(_shift(lines, offset), earliest=plan.end + TITLE_GAP if plan else 0.0)
    tag = FILL_TAGS[opts.fill_mode]
    fits: dict[int, int] = {}   # redução de cada linha (%), usada pela bolinha da contagem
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
        fits[id(event)] = percent
        if opts.fill_mode == "jump":
            _add_jump_events(subs, event, opts, look, upper, center_x, slot_y[event.slot], percent)
            continue
        prefix = f"{{\\an5\\pos({center_x},{slot_y[event.slot]}){fit}{extra}}}"
        subs.append(pysubs2.SSAEvent(
            start=round(event.start * 1000), end=round(event.end * 1000),
            style=STYLE, text=prefix + karaoke_text(event, tag, upper), layer=LAYER_TEXT,
        ))
        if opts.word_pop:
            _add_pop_events(subs, event, look, upper, center_x, slot_y[event.slot], percent)

    if opts.line_box:
        _add_box_events(subs, events, width, slot_y, font_size)

    _add_countdown(subs, events, opts, look, offset, center_x, slot_y, gap, font_size, fits)
    outro = plan_outro(lines, opts, music_duration, brand)
    if opts.pause_counter:
        intro_end = plan.end if plan else 0.0
        if outro:
            tail_end = outro.start
        elif music_duration is not None:
            tail_end = music_duration + offset
        else:
            tail_end = None
        _add_pause_counters(subs, events, opts, look, center_x, slot_y, font_size, intro_end, tail_end)

    frame = scenes.Frame(width, height)
    if brand:
        # Marca no centro e, depois, no canto até a tela final (ou até o fim do vídeo).
        scenes.add_brand_intro(subs, frame, opts)
        if outro:
            mark_end = outro.start
        elif music_duration is not None:
            mark_end = music_duration + offset
        else:
            mark_end = max(e.end for e in events) + 2.0
        scenes.add_watermark(subs, frame, opts, scenes.BRAND_SECONDS, mark_end)
    if plan and (opts.title or opts.artist):
        lead = scenes.BRAND_SECONDS if brand else 0.0
        scenes.add_title_card(subs, frame, opts, look, "title", lead, plan.end, height / 2, 0.0,
                              title_size, artist_size)
    if outro:
        scenes.add_outro(subs, frame, opts, look, outro.start, outro.end, title_size, artist_size)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subs.save(str(out_path), format_="ass")
    return out_path


def _word_centers(event: LineEvent, look: _Look, upper: bool, center_x: int, percent: int) -> list[tuple[str, float]]:
    """(palavra, x do centro) de cada palavra da linha, medidos como o libass mede."""
    words = [_word_text(w.text, upper) for w in event.line.words]
    file, size, spacing = look.font.path, look.font_size, look.spacing
    factor = percent / 100
    left = center_x - text_width(" ".join(words), size, file, spacing) * factor / 2
    out = []
    for k, word in enumerate(words):
        prefix_width = text_width(" ".join(words[:k]) + " ", size, file, spacing) if k else 0.0
        out.append((word, left + (prefix_width + text_width(word, size, file, spacing) / 2) * factor))
    return out


def _add_jump_events(subs: pysubs2.SSAFile, event: LineEvent, opts: KaraokeOptions, look: _Look, upper: bool,
                     center_x: int, y: int, percent: int) -> None:
    """Palavra que sobe: cada palavra é desenhada sozinha. Antes de ser cantada fica na cor da legenda;
    ao ser cantada dá um pulo (sobe, desce e amassa um pouco ao cair) e fica na cor de destaque."""
    base = round(event.start * 1000)
    end = round(event.end * 1000)
    cs = _word_marks_cs(event)
    hl, tx = _ass_color(opts.highlight_color), _ass_color(opts.text_color)
    lift = round(look.font_size * JUMP_HEIGHT)
    p = percent
    fade_in = f"\\fad({LINE_FADE_MS},0)" if opts.fade_lines else ""
    fade_out = f"\\fad(0,{LINE_FADE_MS})" if opts.fade_lines else ""
    dim = ""
    if opts.dim_next:
        lead_ms = round((event.line.start - event.start) * 1000)
        if lead_ms >= DIM_RAMP_MS:
            a = f"&H{DIM_ALPHA:02X}&"
            dim = f"\\1a{a}\\3a{a}\\t({lead_ms - DIM_RAMP_MS},{lead_ms},\\1a&H00&\\3a&H00&)"
    size = f"\\fscx{p}\\fscy{p}"
    big = round(p * POP_SCALE) if opts.word_pop else p
    for k, (word, x) in enumerate(_word_centers(event, look, upper, center_x, percent)):
        x = round(x)
        sung = base + cs[k] * 10
        dur = max(0, (cs[k + 1] - cs[k]) * 10)
        jump = min(JUMP_MS, max(160, dur))
        up, down = round(jump * 0.42), jump - round(jump * 0.42)
        pos = f"\\an5\\pos({x},{y})"
        if sung > base:   # antes de ser cantada
            subs.append(pysubs2.SSAEvent(start=base, end=sung, style=STYLE, layer=LAYER_TEXT,
                                         text=f"{{{pos}{size}{look.effects}\\1c{tx}{fade_in}{dim}}}{word}"))
        # sobe (desacelerando) e já troca de cor
        subs.append(pysubs2.SSAEvent(start=sung, end=sung + up, style=STYLE, layer=LAYER_POP, text=(
            f"{{\\an5\\move({x},{y},{x},{y - lift},0,{up}){size}{look.effects}\\1c{tx}"
            f"\\t(0,{up},0.5,\\1c{hl}\\fscx{big}\\fscy{big})}}{word}")))
        # desce (acelerando)
        subs.append(pysubs2.SSAEvent(start=sung + up, end=sung + jump, style=STYLE, layer=LAYER_POP, text=(
            f"{{\\an5\\move({x},{y - lift},{x},{y},0,{down})\\fscx{big}\\fscy{big}{look.effects}\\1c{hl}"
            f"\\t(0,{down},2,\\fscx{p}\\fscy{p})}}{word}")))
        # cai, amassa um pouco e fica na cor de destaque até a linha sumir
        squash_x, squash_y = round(p * 1.07), round(p * 0.9)
        subs.append(pysubs2.SSAEvent(start=sung + jump, end=max(end, sung + jump + 1), style=STYLE, layer=LAYER_TEXT, text=(
            f"{{{pos}\\fscx{squash_x}\\fscy{squash_y}{look.effects}\\1c{hl}\\t(0,140,\\fscx{p}\\fscy{p}){fade_out}}}{word}")))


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


def _countdowns(events: list[LineEvent], music_start: float) -> list[tuple[float, LineEvent]]:
    """(início da contagem, linha que vem depois) de cada contagem de 3 s."""
    out = []
    by_start = {round(e.line.start, 3): e for e in events}
    for start, _, dots in countdown_events(events, music_start=music_start):
        if start >= 0 and dots.count(COUNTDOWN_DOT) == 3:
            out.append((start, by_start[round(start + 3, 3)]))
    return out


def _add_countdown(subs: pysubs2.SSAFile, events: list[LineEvent], opts: KaraokeOptions, look: _Look, offset: float,
                   center_x: int, slot_y: tuple[int, int], gap: float, font_size: int, fits: dict[int, int]) -> None:
    """Contagem de 3 s antes de cada trecho cantado (o primeiro e os que vêm depois de uma pausa)."""
    if opts.countdown == "none":
        return
    y = round(slot_y[0] - gap)
    if y < font_size * 0.6:  # letra no alto da tela: a contagem vai para baixo das linhas
        y = round(slot_y[1] + gap)
    hl, ol = opts.highlight_color, opts.outline_color
    glow = f"\\blur{max(1.0, look.glow, font_size * 0.03):.1f}"
    for start, event in _countdowns(events, offset):
        t0 = round(start * 1000)
        add = lambda a, b, text, layer=LAYER_TEXT: subs.append(pysubs2.SSAEvent(
            start=t0 + a, end=t0 + b, style=COUNTDOWN_STYLE, text=text, layer=layer))
        if opts.countdown == "dots":
            # três bolinhas acendem uma depois da outra e se apagam com um pulso, uma por segundo
            r, step = font_size * 0.14, font_size * 0.62
            for k in range(3):
                x = center_x + (k - 1) * step
                out = (3 - k) * 1000                  # a da direita se apaga primeiro
                d = k * 90
                add(0, out, scenes._draw(x, y, scenes._circle(r, r, r), hl, extra=(
                    f"\\bord{max(1.0, look.outline * 0.5):.1f}\\3c{_ass_color(ol)}{glow}\\fscx0\\fscy0"
                    f"\\t({d},{d + 180},\\fscx118\\fscy118)\\t({d + 180},{d + 300},\\fscx100\\fscy100)"
                    f"\\t({out - 260},{out - 150},\\fscx150\\fscy150)\\t({out - 150},{out},\\fscx0\\fscy0\\alpha&HFF&)")))
        elif opts.countdown == "numbers":
            # cada número "estoura" (entra grande e assenta) e sai encolhendo; uma onda se abre atrás
            r = font_size * 0.72
            ring = scenes._circle(r, r, r) + " " + scenes._round_rect(r * 0.12, r * 0.12, r * 1.76, r * 1.76, r * 0.88, reverse=True)
            for i, n in enumerate((3, 2, 1)):
                a = i * 1000
                add(a, a + 1000, f"{{\\an5\\pos({center_x},{y})\\fscx210\\fscy210\\alpha&HFF&"
                                 f"\\t(0,140,\\alpha&H00&)\\t(0,280,0.5,\\fscx125\\fscy125)"
                                 f"\\t(760,1000,\\fscx85\\fscy85\\alpha&HFF&)}}{n}")
                add(a, a + 650, scenes._draw(center_x, y, ring, hl, extra=(
                    f"\\alpha&H60&\\fscx55\\fscy55\\t(0,650,0.6,\\fscx170\\fscy170\\alpha&HFF&)")), layer=LAYER_BOX)
        elif opts.countdown == "bar":
            # pílula com brilho que se esvazia das pontas para o centro em 3 s
            w, h = font_size * 4.0, max(4.0, font_size * 0.16)
            pill = scenes._round_rect(0, 0, w, h, h / 2)
            add(0, 3000, scenes._draw(center_x, y, pill, hl, extra="\\alpha&HB4&\\fad(200,0)"), layer=LAYER_BOX)
            add(0, 3000, scenes._draw(center_x, y, pill, hl, extra=f"\\blur{h * 0.9:.1f}\\alpha&H70&\\fad(200,0)\\t(200,3000,\\fscx0)"))
            add(0, 3000, scenes._draw(center_x, y, pill, hl, extra="\\fad(200,0)\\t(200,3000,\\fscx0)"))
        elif opts.countdown == "ball":
            _add_ball(subs, event, opts, look, t0, center_x, slot_y[event.slot], fits.get(id(event), 100))


def _add_ball(subs: pysubs2.SSAFile, event: LineEvent, opts: KaraokeOptions, look: _Look, t0: int,
              center_x: int, line_y: int, percent: int) -> None:
    """A bolinha clássica de karaokê: quica três vezes, uma por segundo, e cai na primeira palavra
    exatamente quando ela começa a ser cantada."""
    size = look.font_size
    r = size * 0.17
    word_x = _word_centers(event, look, opts.uppercase, center_x, percent)[0][1]
    ground = line_y - size * 0.62 * percent / 100 - r      # a bolinha encosta no alto da palavra
    xs = [word_x - size * 2.4 + size * 0.8 * i for i in range(4)]
    heights = [size * 0.95, size * 0.8, size * 0.65]
    ball = scenes._circle(r, r, r)
    look_tags = f"\\bord{max(1.0, look.outline * 0.5):.1f}\\3c{_ass_color(opts.outline_color)}\\blur{max(1.0, size * 0.02):.1f}"
    slices = 8
    for hop in range(3):
        for j in range(slices):
            s0, s1 = j / slices, (j + 1) / slices
            pos = lambda s: (xs[hop] + (xs[hop + 1] - xs[hop]) * s, ground - 4 * heights[hop] * s * (1 - s))
            (xa, ya), (xb, yb) = pos(s0), pos(s1)
            a = hop * 1000 + round(s0 * 1000)
            b = hop * 1000 + round(s1 * 1000)
            squash = "\\fscx118\\fscy84\\t(0,90,\\fscx100\\fscy100)" if j == 0 else ""
            fade = "\\alpha&HFF&\\t(0,180,\\alpha&H00&)" if hop == 0 and j == 0 else ""
            subs.append(pysubs2.SSAEvent(start=t0 + a, end=t0 + b, style=COUNTDOWN_STYLE, layer=LAYER_POP, text=(
                f"{{\\an5\\move({round(xa)},{round(ya)},{round(xb)},{round(yb)})\\1c{_ass_color(opts.highlight_color)}"
                f"{look_tags}{squash}{fade}\\p3}}{ball}{{\\p0}}")))
    # cai na palavra, amassa e some
    subs.append(pysubs2.SSAEvent(start=t0 + 3000, end=t0 + 3260, style=COUNTDOWN_STYLE, layer=LAYER_POP, text=(
        f"{{\\an5\\pos({round(xs[3])},{round(ground)})\\1c{_ass_color(opts.highlight_color)}{look_tags}"
        f"\\fscx130\\fscy70\\t(0,120,\\fscx100\\fscy100)\\t(80,260,\\alpha&HFF&)\\p3}}{ball}{{\\p0}}")))


def _add_pause_counters(subs: pysubs2.SSAFile, events: list[LineEvent], opts: KaraokeOptions, look: _Look,
                        center_x: int, slot_y: tuple[int, int], font_size: int,
                        intro_end: float = 0.0, tail_end: float | None = None) -> None:
    """Contador nos trechos sem letra (opção pause_counter).

    - introdução longa (do fim do título até a primeira linha, PAUSE_MIN s ou mais): "INTRODUÇÃO";
    - pausas de PAUSE_MIN s ou mais entre duas linhas: "INSTRUMENTAL";
    os dois com os segundos que faltam para cantar e uma linha que se esvazia, até a contagem normal (3 s antes).
    - depois da última linha: "Fim da letra" até a tela final (tail_end) ou por END_SHOW s se não se sabe o fim.
    """
    ordered = sorted(events, key=lambda e: e.line.start)
    y = round((slot_y[0] + slot_y[1]) / 2)
    first = ordered[0]
    if first.line.start - intro_end >= PAUSE_MIN:
        _add_counter(subs, opts, look, center_x, y, font_size, "INTRODUÇÃO",
                     intro_end + 0.4, min(first.start, first.line.start - 3.0) - 0.15, first.line.start)
    for prev, nxt in zip(ordered, ordered[1:]):
        if nxt.line.start - prev.line.end < PAUSE_MIN:
            continue
        _add_counter(subs, opts, look, center_x, y, font_size, "INSTRUMENTAL",
                     prev.end + 0.4, min(nxt.start, nxt.line.start - 3.0) - 0.15, nxt.line.start)
    last_end = max(e.end for e in events)
    start = last_end + 0.4
    stop = (tail_end - 0.15) if tail_end is not None else start + END_SHOW
    if tail_end is None or tail_end - last_end >= END_MIN:
        _add_end_card(subs, opts, look, center_x, y, font_size, start, stop)


def _counter_label(subs: pysubs2.SSAFile, opts: KaraokeOptions, center_x: int, y: int, font_size: int,
                   text: str, a: int, b: int, fade: str) -> None:
    """Rótulo pequeno com uma nota na frente ("INSTRUMENTAL", "INTRODUÇÃO", "FIM DA LETRA")."""
    label_size = round(font_size * 0.38)
    note_h = label_size * 1.1
    label_w = text_width(text, label_size, SYMBOL_FONT.path, label_size * 0.25)
    tx = _ass_color(opts.text_color)
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_TEXT, text=(
        f"{{\\an5\\pos({center_x + round(note_h * 0.45)},{y})\\fs{label_size}\\fsp{label_size * 0.25:.1f}"
        f"\\bord0\\shad0\\1c{tx}\\alpha&H50&{fade}}}{text}")))
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_TEXT, text=scenes._draw(
        center_x - label_w / 2 - note_h * 0.35, y, scenes._note(note_h, False), opts.highlight_color,
        extra=f"\\alpha&H30&{fade}")))


def _emptying_bar(subs: pysubs2.SSAFile, opts: KaraokeOptions, center_x: int, y: int, font_size: int,
                  a: int, b: int, fade: str) -> None:
    """Linha que se esvazia de a até b (ms)."""
    w, h = font_size * 2.6, max(3.0, font_size * 0.06)
    bar = scenes._round_rect(0, 0, w, h, h / 2)
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_BOX, text=scenes._draw(
        center_x, y, bar, opts.text_color, extra=f"\\alpha&HB0&{fade}")))
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_TEXT, text=scenes._draw(
        center_x, y, bar, opts.highlight_color, extra=f"{fade}\\t(0,{b - a},\\fscx0)")))


def _add_counter(subs: pysubs2.SSAFile, opts: KaraokeOptions, look: _Look, center_x: int, y: int,
                 font_size: int, label: str, start: float, stop: float, sing: float) -> None:
    """Rótulo, os segundos que faltam para `sing` e a linha que se esvazia, de `start` a `stop`."""
    if stop - start < 2.0:
        return
    hl = _ass_color(opts.highlight_color)
    num_size = round(font_size * 1.1)
    a, b = round(start * 1000), round(stop * 1000)
    fade = "\\fad(300,250)"
    _counter_label(subs, opts, center_x, round(y - font_size * 0.62), font_size, label, a, b, fade)
    out_fade = "\\fad(0,250)"
    # trocas nos segundos inteiros antes do canto; cada trecho mostra quantos segundos faltam
    cuts = [start] + [sing - k for k in range(int(sing - start), 0, -1) if start + 0.05 < sing - k < stop - 0.05] + [stop]
    for t, nxt_t in zip(cuts, cuts[1:]):
        remaining = math.ceil(sing - t - 1e-6)
        s_ms, e_ms = round(t * 1000), round(nxt_t * 1000)
        last = e_ms == b
        # o número que sai some em 120 ms por cima do que entra (que já começa meio visível): sem piscar
        leave = "" if last else f"\\t({e_ms - s_ms},{e_ms - s_ms + 120},\\alpha&HFF&)"
        subs.append(pysubs2.SSAEvent(start=s_ms, end=e_ms if last else e_ms + 120, style=COUNTDOWN_STYLE,
                                     layer=LAYER_TEXT, text=(
            f"{{\\an5\\move({center_x},{y - round(font_size * 0.12)},{center_x},{y},0,180)"
            f"\\fs{num_size}\\1c{hl}{look.effects}\\alpha&H90&\\t(0,180,\\alpha&H00&){leave}"
            f"{out_fade if last else ''}}}{remaining}")))
    _emptying_bar(subs, opts, center_x, y + round(font_size * 0.8), font_size, a, b, fade)


def _add_end_card(subs: pysubs2.SSAFile, opts: KaraokeOptions, look: _Look, center_x: int, y: int,
                  font_size: int, start: float, stop: float) -> None:
    """Depois da última linha: "FIM DA LETRA" e um "Acabou!" que entra crescendo. Num final instrumental
    longo (PAUSE_MIN s ou mais), a linha que se esvazia mostra quanto falta para a música (ou a tela final)."""
    a, b = round(start * 1000), round(stop * 1000)
    fade = "\\fad(300,400)"
    _counter_label(subs, opts, center_x, round(y - font_size * 0.62), font_size, "FIM DA LETRA", a, b, fade)
    hl = _ass_color(opts.highlight_color)
    size = round(font_size * 0.95)
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_TEXT, text=(
        f"{{\\an5\\pos({center_x},{y + round(font_size * 0.05)})\\fn{look.font.family}\\b{int(look.font.bold)}"
        f"\\fs{size}\\1c{hl}{look.effects}\\fscx70\\fscy70\\t(0,260,\\fscx108\\fscy108)"
        f"\\t(260,420,\\fscx100\\fscy100){fade}}}Acabou!")))
    if stop - start >= PAUSE_MIN:
        _emptying_bar(subs, opts, center_x, y + round(font_size * 0.8), font_size, a, b, fade)
