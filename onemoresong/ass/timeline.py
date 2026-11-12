"""Linha do tempo do vídeo: contagens antes dos trechos cantados, abertura (marca e título) e tela final.

A abertura pode exigir silêncio antes da música (audio_offset) e a tela final, depois (audio_padding);
o render usa esses valores para atrasar e completar o instrumental.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from ..config import KaraokeOptions
from ..timing import Line
from .layout import LINGER, LineEvent, layout_events

BRAND_SECONDS = 2.5         # a marca One More Song fica no centro e vai para o canto em 2,5 s

COUNTDOWN_MIN_GAP = 5.0     # pausa (s) que ganha contagem regressiva
COUNTDOWN_DOT = "•"         # U+2022, presente no Noto Sans (● U+25CF não está)

# Título no começo do vídeo (opcional)
TITLE_MIN = 3.0             # introdução mínima (s) para mostrar o título sem acrescentar tempo
TITLE_SHOW = 4.0            # duração do título quando é preciso acrescentar tempo antes da música
TITLE_MAX = 6.0             # duração máxima do título numa introdução longa
TITLE_GAP = 0.3             # o título some pelo menos 0,3 s antes da letra (ou da contagem) aparecer

# Tela final (opcional)
OUTRO_DELAY = 1.0           # aparece 1 s depois que a última linha some
OUTRO_SHOW = 6.0            # fica pelo menos 6 s (acrescenta silêncio no fim se a música acabar antes)
OUTRO_MAX = 10.0            # num final instrumental longo, aparece só nos últimos 10 s


@dataclass(frozen=True)
class TitlePlan:
    offset: float   # segundos acrescentados antes da música (0 = a abertura cabe na introdução)
    end: float      # a abertura (marca e, se houver, título) vai de 0 até `end` (tempo do vídeo)


@dataclass(frozen=True)
class OutroPlan:
    start: float    # tempo do vídeo
    end: float
    padding: float  # silêncio acrescentado depois da música para a tela final caber


def shift_lines(lines: list[Line], offset: float) -> list[Line]:
    if not offset:
        return lines
    return [Line([replace(w, start=w.start + offset, end=w.end + offset) for w in line.words]) for line in lines]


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


def first_visual_start(lines: list[Line]) -> float:
    """Quando aparece a primeira coisa da letra: a primeira linha ou a contagem antes dela."""
    events = layout_events(lines)
    starts = [events[0].start] + [start for start, _, _ in countdown_events(events) if start >= 0]
    return min(starts)


def plan_title(lines: list[Line], opts: KaraokeOptions, brand: bool = True) -> TitlePlan | None:
    """Decide quanto dura a abertura e se é preciso acrescentar tempo antes da música.

    A abertura é a marca One More Song (BRAND_SECONDS, sempre que brand=True) seguida do título e do
    artista, se houver. Sem marca e sem título não há abertura (None).
    """
    has_title = bool(opts.title or opts.artist)
    lead = BRAND_SECONDS if brand else 0.0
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
