"""Eventos da letra: o texto com \\kf (ou \\k), a palavra que sobe, a palavra que cresce e a faixa atrás."""

from __future__ import annotations

import pysubs2

from ..config import KaraokeOptions
from .draw import color_tag
from .layout import LineEvent, cs, merge_intervals
from .measure import escape, text_width
from .styles import BOX_STYLE, LAYER_BOX, LAYER_POP, LAYER_TEXT, POP_STYLE, STYLE, Look

FILL_TAGS = {"sweep": "kf", "word": "k", "jump": "k"}
JUMP_MS = 320               # palavra que sobe: duração do pulo (subida + descida)
JUMP_HEIGHT = 0.2           # altura do pulo, em múltiplos da fonte
LINE_FADE_MS = 200
DIM_ALPHA = 0x8C            # próxima linha: ~55% de opacidade até começar a ser cantada
DIM_RAMP_MS = 150
POP_SCALE = 1.18            # a palavra cantada cresce 18%...
POP_UP_MS, POP_DOWN_MS = 110, 170   # ...e volta ao tamanho normal
BOX_PAD = 0.85              # a faixa vai 0,85 x a fonte além do centro das linhas
BOX_MERGE_GAP = 1.0         # pausas menores que isso não apagam a faixa
BOX_FADE_MS = 250


def word_text(text: str, upper: bool) -> str:
    return escape(text.upper() if upper else text)


def word_marks_cs(event: LineEvent) -> list[int]:
    """Início de cada palavra e fim da última, em centésimos desde que a linha aparece."""
    words = event.line.words
    marks = [w.start for w in words] + [words[-1].end]
    out = [max(cs(m - event.start), 0) for m in marks]
    for k in range(1, len(out)):  # garante tempos não decrescentes
        out[k] = max(out[k], out[k - 1])
    return out


def karaoke_text(event: LineEvent, tag: str = "kf", upper: bool = False) -> str:
    """Texto com tags {\\kf}: cada palavra preenche do início dela até o início da próxima.

    Os tempos são arredondados de forma acumulada (em centésimos), então a soma das durações
    bate exatamente com o fim da última palavra, sem acumular erro. `tag` troca o jeito de
    preencher: kf (desliza), k (a palavra acende de uma vez) ou ko (o contorno aparece).
    """
    words = event.line.words
    marks = word_marks_cs(event)
    parts = [f"{{\\k{marks[0]}}}"] if marks[0] > 0 else []  # espera sem preencher até a 1ª palavra
    for k, word in enumerate(words):
        space = " " if k < len(words) - 1 else ""
        parts.append(f"{{\\{tag}{marks[k + 1] - marks[k]}}}{word_text(word.text, upper)}{space}")
    return "".join(parts)


def dim_tags(event: LineEvent, channels: tuple[int, ...] = (1, 2, 3)) -> str:
    """A linha fica mais apagada até começar a ser cantada (opção dim_next); vazio se aparece em cima da hora."""
    lead_ms = round((event.line.start - event.start) * 1000)
    if lead_ms < DIM_RAMP_MS:
        return ""
    alpha = f"&H{DIM_ALPHA:02X}&"
    dim = "".join(f"\\{c}a{alpha}" for c in channels)
    clear = "".join(f"\\{c}a&H00&" for c in channels)
    return f"{dim}\\t({lead_ms - DIM_RAMP_MS},{lead_ms},{clear})"


def word_centers(event: LineEvent, look: Look, upper: bool, center_x: int, percent: int) -> list[tuple[str, float]]:
    """(palavra, x do centro) de cada palavra da linha, medidos como o libass mede."""
    words = [word_text(w.text, upper) for w in event.line.words]
    file, size, spacing = look.font.path, look.font_size, look.spacing
    factor = percent / 100
    left = center_x - text_width(" ".join(words), size, file, spacing) * factor / 2
    out = []
    for k, word in enumerate(words):
        prefix_width = text_width(" ".join(words[:k]) + " ", size, file, spacing) if k else 0.0
        out.append((word, left + (prefix_width + text_width(word, size, file, spacing) / 2) * factor))
    return out


def add_jump_events(subs: pysubs2.SSAFile, event: LineEvent, opts: KaraokeOptions, look: Look, upper: bool,
                    center_x: int, y: int, percent: int) -> None:
    """Palavra que sobe: cada palavra é desenhada sozinha. Antes de ser cantada fica na cor da legenda;
    ao ser cantada dá um pulo (sobe, desce e amassa um pouco ao cair) e fica na cor de destaque."""
    base = round(event.start * 1000)
    end = round(event.end * 1000)
    marks = word_marks_cs(event)
    hl, tx = color_tag(opts.highlight_color), color_tag(opts.text_color)
    lift = round(look.font_size * JUMP_HEIGHT)
    p = percent
    fade_in = f"\\fad({LINE_FADE_MS},0)" if opts.fade_lines else ""
    fade_out = f"\\fad(0,{LINE_FADE_MS})" if opts.fade_lines else ""
    dim = dim_tags(event, channels=(1, 3)) if opts.dim_next else ""
    size = f"\\fscx{p}\\fscy{p}"
    big = round(p * POP_SCALE) if opts.word_pop else p
    for k, (word, x) in enumerate(word_centers(event, look, upper, center_x, percent)):
        x = round(x)
        sung = base + marks[k] * 10
        dur = max(0, (marks[k + 1] - marks[k]) * 10)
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


def add_pop_events(subs: pysubs2.SSAFile, event: LineEvent, look: Look, upper: bool,
                   center_x: int, y: int, percent: int) -> None:
    """Desenha, por cima da linha, cada palavra no momento em que é cantada: ela cresce e volta.

    As posições vêm da mesma medida que o libass usa (text_width), então a palavra de cima cai
    exatamente sobre a de baixo.
    """
    marks = word_marks_cs(event)
    big = round(percent * POP_SCALE)
    for k, (word, x) in enumerate(word_centers(event, look, upper, center_x, percent)):
        start_cs, end_cs = cs(event.start) + marks[k], cs(event.start) + marks[k + 1]
        duration_ms = (end_cs - start_cs) * 10
        if duration_ms < 80:
            continue
        up = min(POP_UP_MS, duration_ms // 2)
        down = min(POP_DOWN_MS, duration_ms - up)
        text = (f"{{\\an5\\pos({round(x)},{y})\\fscx{percent}\\fscy{percent}{look.effects}"
                f"\\t(0,{up},\\fscx{big}\\fscy{big})\\t({up},{up + down},\\fscx{percent}\\fscy{percent})}}{word}")
        subs.append(pysubs2.SSAEvent(start=round(start_cs * 10), end=round(end_cs * 10), style=POP_STYLE,
                                     text=text, layer=LAYER_POP))


def add_box_events(subs: pysubs2.SSAFile, events: list[LineEvent], width: int,
                   slot_y: tuple[int, int], font_size: int) -> None:
    """Faixa semitransparente atrás das duas linhas, enquanto houver letra na tela."""
    top = max(0, round(slot_y[0] - font_size * BOX_PAD))
    height = round(slot_y[1] + font_size * BOX_PAD) - top
    shape = f"m 0 0 l {width} 0 {width} {height} 0 {height}"
    for start, end in merge_intervals([(e.start, e.end) for e in events], BOX_MERGE_GAP):
        subs.append(pysubs2.SSAEvent(
            start=round(start * 1000), end=round(end * 1000), style=BOX_STYLE, layer=LAYER_BOX,
            text=f"{{\\an7\\pos(0,{top})\\fad({BOX_FADE_MS},{BOX_FADE_MS})\\p1}}{shape}{{\\p0}}",
        ))
