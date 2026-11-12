"""Contador nos trechos sem letra (opção pause_counter) e o aviso de fim da letra."""

from __future__ import annotations

import math

import pysubs2

from ..config import KaraokeOptions
from ..fonts import SYMBOL_FONT
from . import draw
from .draw import color_tag
from .layout import LineEvent
from .measure import text_width
from .styles import COUNTDOWN_STYLE, LAYER_BOX, LAYER_TEXT, Look

PAUSE_MIN = 10.0            # pausa (s) entre o fim de uma linha e o começo da próxima que ganha contador
END_MIN = 3.0               # depois da última linha: tempo mínimo até a tela final (ou o fim) para avisar "fim da letra"
END_SHOW = 4.0              # sem saber a duração da música, o aviso de fim fica 4 s


def add_pause_counters(subs: pysubs2.SSAFile, events: list[LineEvent], opts: KaraokeOptions, look: Look,
                       center_x: int, slot_y: tuple[int, int], font_size: int,
                       intro_end: float = 0.0, tail_end: float | None = None) -> None:
    """Contador nos trechos sem letra.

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
    tx = color_tag(opts.text_color)
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_TEXT, text=(
        f"{{\\an5\\pos({center_x + round(note_h * 0.45)},{y})\\fs{label_size}\\fsp{label_size * 0.25:.1f}"
        f"\\bord0\\shad0\\1c{tx}\\alpha&H50&{fade}}}{text}")))
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_TEXT, text=draw.draw(
        center_x - label_w / 2 - note_h * 0.35, y, draw.note(note_h, False), opts.highlight_color,
        extra=f"\\alpha&H30&{fade}")))


def _emptying_bar(subs: pysubs2.SSAFile, opts: KaraokeOptions, center_x: int, y: int, font_size: int,
                  a: int, b: int, fade: str) -> None:
    """Linha que se esvazia de a até b (ms)."""
    w, h = font_size * 2.6, max(3.0, font_size * 0.06)
    bar = draw.round_rect(0, 0, w, h, h / 2)
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_BOX, text=draw.draw(
        center_x, y, bar, opts.text_color, extra=f"\\alpha&HB0&{fade}")))
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_TEXT, text=draw.draw(
        center_x, y, bar, opts.highlight_color, extra=f"{fade}\\t(0,{b - a},\\fscx0)")))


def _add_counter(subs: pysubs2.SSAFile, opts: KaraokeOptions, look: Look, center_x: int, y: int,
                 font_size: int, label: str, start: float, stop: float, sing: float) -> None:
    """Rótulo, os segundos que faltam para `sing` e a linha que se esvazia, de `start` a `stop`."""
    if stop - start < 2.0:
        return
    hl = color_tag(opts.highlight_color)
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


def _add_end_card(subs: pysubs2.SSAFile, opts: KaraokeOptions, look: Look, center_x: int, y: int,
                  font_size: int, start: float, stop: float) -> None:
    """Depois da última linha: "FIM DA LETRA" e um "Acabou!" que entra crescendo. Num final instrumental
    longo (PAUSE_MIN s ou mais), a linha que se esvazia mostra quanto falta para a música (ou a tela final)."""
    a, b = round(start * 1000), round(stop * 1000)
    fade = "\\fad(300,400)"
    _counter_label(subs, opts, center_x, round(y - font_size * 0.62), font_size, "FIM DA LETRA", a, b, fade)
    hl = color_tag(opts.highlight_color)
    size = round(font_size * 0.95)
    subs.append(pysubs2.SSAEvent(start=a, end=b, style=COUNTDOWN_STYLE, layer=LAYER_TEXT, text=(
        f"{{\\an5\\pos({center_x},{y + round(font_size * 0.05)})\\fn{look.font.family}\\b{int(look.font.bold)}"
        f"\\fs{size}\\1c{hl}{look.effects}\\fscx70\\fscy70\\t(0,260,\\fscx108\\fscy108)"
        f"\\t(260,420,\\fscx100\\fscy100){fade}}}Acabou!")))
    if stop - start >= PAUSE_MIN:
        _emptying_bar(subs, opts, center_x, y + round(font_size * 0.8), font_size, a, b, fade)
