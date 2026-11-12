"""Onde e quando cada linha da letra aparece: duas posições que se alternam (cima e baixo)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..timing import Line

REFERENCE_HEIGHT = 1080     # tamanho da fonte e espessura do outline do usuário valem para 1080p
LINE_SPACING = 1.5          # distância entre as duas linhas, em múltiplos do tamanho da fonte
MAX_WIDTH_RATIO = 0.9       # a linha pode ocupar até 90% da largura; acima disso é reduzida

LEAD_IN_MAX = 3.0           # a linha aparece até 3 s antes de ser cantada
MIN_LEAD = 0.5              # ...e pelo menos 0,5 s antes, se a anterior no mesmo lugar deixar
LINGER = 0.5                # e fica até 0,5 s depois da última palavra

POSITION_CENTER = {"center": 0.5, "bottom": 0.76, "top": 0.26}   # centro do par de linhas (fração da altura)
SAFE_MARGIN = 0.04          # as linhas ficam a pelo menos 4% da borda


@dataclass(frozen=True)
class LineEvent:
    start: float      # quando a linha aparece (s, já arredondado para centésimos)
    end: float        # quando some (s)
    slot: int         # 0 = linha de cima, 1 = linha de baixo
    line: Line


def cs(seconds: float) -> int:
    """Segundos -> centésimos (a unidade do ASS)."""
    return round(seconds * 100)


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


def merge_intervals(intervals: list[tuple[float, float]], gap: float) -> list[tuple[float, float]]:
    merged: list[list[float]] = []
    for start, end in sorted(intervals):
        if merged and start - merged[-1][1] < gap:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(a, b) for a, b in merged]
