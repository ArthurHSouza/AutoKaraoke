"""Marcações da sincronização assistida: tempos digitados ou marcados com o Enter, e a validação deles.

A interface (frontend/app.js, etapa Marcar linhas) manda as marcações como linhas de uma tabela
(número, início, fim, letra); `marks_from_rows` as transforma em (âncoras, fins) e é a validação
definitiva (o JavaScript repete as mesmas regras só para avisar antes).
"""

from __future__ import annotations

import re

from ..timing import format_time

_TIME = re.compile(r"^\s*(?:(\d+):)?(\d+(?:[.,]\d+)?)\s*$")


def parse_time(text) -> float | None:
    """'83.5', '83,5' ou '1:23.5' -> segundos; vazio -> None."""
    if text is None or (isinstance(text, float) and text != text):  # None ou NaN
        return None
    if isinstance(text, (int, float)):
        return float(text)
    text = str(text).strip()
    if not text:
        return None
    match = _TIME.match(text)
    if not match:
        raise ValueError(f"Tempo inválido: {text!r}. Use segundos (83.5) ou minutos:segundos (1:23.5).")
    minutes, seconds = match.groups()
    return int(minutes or 0) * 60 + float(seconds.replace(",", "."))


def _row_time(row: list, column: int, position: int) -> float | None:
    seconds = parse_time(row[column]) if len(row) > column + 1 else None  # a última coluna é a letra
    if seconds is not None and seconds < 0:
        raise ValueError(f"Tempo negativo na linha {position + 1}.")
    return seconds


def marks_from_rows(rows: list[list]) -> tuple[dict[int, float], dict[int, float]]:
    """(inícios, fins) {índice da linha: segundos} a partir da tabela; células vazias são ignoradas."""
    anchors: dict[int, float] = {}
    ends: dict[int, float] = {}
    for position, row in enumerate(rows):
        start, end = _row_time(row, 1, position), _row_time(row, 2, position)
        if end is not None and start is None:
            raise ValueError(f"A linha {position + 1} tem fim, mas não tem início.")
        if start is not None:
            anchors[position] = start
        if end is not None:
            if end <= start:
                raise ValueError(f"O fim da linha {position + 1} ({format_time(end)}) precisa ficar "
                                 f"depois do início ({format_time(start)}).")
            ends[position] = end
    ordered = sorted(anchors.items())
    for (i1, t1), (i2, t2) in zip(ordered, ordered[1:]):
        if t2 <= t1:
            raise ValueError(
                f"As marcações precisam estar em ordem: a linha {i2 + 1} ({format_time(t2)}) "
                f"não pode começar antes da linha {i1 + 1} ({format_time(t1)})."
            )
        if i1 in ends and ends[i1] > t2:
            raise ValueError(
                f"O fim da linha {i1 + 1} ({format_time(ends[i1])}) passa do início "
                f"da linha {i2 + 1} ({format_time(t2)})."
            )
    return anchors, ends
