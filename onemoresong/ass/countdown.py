"""Contagem de 3 s antes de cada trecho cantado: pontos, números, barra ou a bolinha que quica."""

from __future__ import annotations

import pysubs2

from ..config import KaraokeOptions
from . import draw
from .draw import color_tag
from .karaoke import word_centers
from .layout import LineEvent
from .styles import COUNTDOWN_STYLE, LAYER_BOX, LAYER_POP, LAYER_TEXT, Look
from .timeline import COUNTDOWN_DOT, countdown_events


def countdowns(events: list[LineEvent], music_start: float) -> list[tuple[float, LineEvent]]:
    """(início da contagem, linha que vem depois) de cada contagem de 3 s."""
    out = []
    by_start = {round(e.line.start, 3): e for e in events}
    for start, _, dots in countdown_events(events, music_start=music_start):
        if start >= 0 and dots.count(COUNTDOWN_DOT) == 3:
            out.append((start, by_start[round(start + 3, 3)]))
    return out


def add_countdown(subs: pysubs2.SSAFile, events: list[LineEvent], opts: KaraokeOptions, look: Look, offset: float,
                  center_x: int, slot_y: tuple[int, int], gap: float, font_size: int, fits: dict[int, int]) -> None:
    """Contagem de 3 s antes de cada trecho cantado (o primeiro e os que vêm depois de uma pausa)."""
    if opts.countdown == "none":
        return
    y = round(slot_y[0] - gap)
    if y < font_size * 0.6:  # letra no alto da tela: a contagem vai para baixo das linhas
        y = round(slot_y[1] + gap)
    hl, ol = opts.highlight_color, opts.outline_color
    glow = f"\\blur{max(1.0, look.glow, font_size * 0.03):.1f}"
    for start, event in countdowns(events, offset):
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
                add(0, out, draw.draw(x, y, draw.circle(r, r, r), hl, extra=(
                    f"\\bord{max(1.0, look.outline * 0.5):.1f}\\3c{color_tag(ol)}{glow}\\fscx0\\fscy0"
                    f"\\t({d},{d + 180},\\fscx118\\fscy118)\\t({d + 180},{d + 300},\\fscx100\\fscy100)"
                    f"\\t({out - 260},{out - 150},\\fscx150\\fscy150)\\t({out - 150},{out},\\fscx0\\fscy0\\alpha&HFF&)")))
        elif opts.countdown == "numbers":
            # cada número "estoura" (entra grande e assenta) e sai encolhendo; uma onda se abre atrás
            r = font_size * 0.72
            ring = draw.circle(r, r, r) + " " + draw.round_rect(r * 0.12, r * 0.12, r * 1.76, r * 1.76, r * 0.88, reverse=True)
            for i, n in enumerate((3, 2, 1)):
                a = i * 1000
                add(a, a + 1000, f"{{\\an5\\pos({center_x},{y})\\fscx210\\fscy210\\alpha&HFF&"
                                 f"\\t(0,140,\\alpha&H00&)\\t(0,280,0.5,\\fscx125\\fscy125)"
                                 f"\\t(760,1000,\\fscx85\\fscy85\\alpha&HFF&)}}{n}")
                add(a, a + 650, draw.draw(center_x, y, ring, hl, extra=(
                    "\\alpha&H60&\\fscx55\\fscy55\\t(0,650,0.6,\\fscx170\\fscy170\\alpha&HFF&)")), layer=LAYER_BOX)
        elif opts.countdown == "bar":
            # pílula com brilho que se esvazia das pontas para o centro em 3 s
            w, h = font_size * 4.0, max(4.0, font_size * 0.16)
            pill = draw.round_rect(0, 0, w, h, h / 2)
            add(0, 3000, draw.draw(center_x, y, pill, hl, extra="\\alpha&HB4&\\fad(200,0)"), layer=LAYER_BOX)
            add(0, 3000, draw.draw(center_x, y, pill, hl, extra=f"\\blur{h * 0.9:.1f}\\alpha&H70&\\fad(200,0)\\t(200,3000,\\fscx0)"))
            add(0, 3000, draw.draw(center_x, y, pill, hl, extra="\\fad(200,0)\\t(200,3000,\\fscx0)"))
        elif opts.countdown == "ball":
            add_ball(subs, event, opts, look, t0, center_x, slot_y[event.slot], fits.get(id(event), 100))


def add_ball(subs: pysubs2.SSAFile, event: LineEvent, opts: KaraokeOptions, look: Look, t0: int,
             center_x: int, line_y: int, percent: int) -> None:
    """A bolinha clássica de karaokê: quica três vezes, uma por segundo, e cai na primeira palavra
    exatamente quando ela começa a ser cantada."""
    size = look.font_size
    r = size * 0.17
    word_x = word_centers(event, look, opts.uppercase, center_x, percent)[0][1]
    ground = line_y - size * 0.62 * percent / 100 - r      # a bolinha encosta no alto da palavra
    xs = [word_x - size * 2.4 + size * 0.8 * i for i in range(4)]
    heights = [size * 0.95, size * 0.8, size * 0.65]
    ball = draw.circle(r, r, r)
    look_tags = f"\\bord{max(1.0, look.outline * 0.5):.1f}\\3c{color_tag(opts.outline_color)}\\blur{max(1.0, size * 0.02):.1f}"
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
                f"{{\\an5\\move({round(xa)},{round(ya)},{round(xb)},{round(yb)})\\1c{color_tag(opts.highlight_color)}"
                f"{look_tags}{squash}{fade}\\p3}}{ball}{{\\p0}}")))
    # cai na palavra, amassa e some
    subs.append(pysubs2.SSAEvent(start=t0 + 3000, end=t0 + 3260, style=COUNTDOWN_STYLE, layer=LAYER_POP, text=(
        f"{{\\an5\\pos({round(xs[3])},{round(ground)})\\1c{color_tag(opts.highlight_color)}{look_tags}"
        f"\\fscx130\\fscy70\\t(0,120,\\fscx100\\fscy100)\\t(80,260,\\alpha&HFF&)\\p3}}{ball}{{\\p0}}")))
