"""Avisos de qualidade da sincronização (para a interface sugerir colar a letra ou a sincronização assistida)."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..audio.activity import ACTIVITY_BELOW_PEAK_DB, active_mask, frame_db
from ..timing import Line

# Limites de qualidade, calibrados com as músicas de teste (09/11/2026):
# Demob Happy = voz quase inaudível para os modelos; Starbenders = voz clara.
CTC_MIN_MEDIAN_SCORE = 0.15      # CTC por linha: mediana ~0,05 (Demob) vs ~0,29 (Starbenders)
WHISPER_MIN_MEDIAN_PROB = 0.5    # Whisper por palavra: ~0,9 numa música clara
LANGUAGE_MIN_PROB = 0.6          # certeza do idioma: 0,37–0,40 (Demob, "ucraniano") vs 0,95 (Starbenders)
MIN_COVERAGE = 0.4               # voz ativa coberta pela letra: 12% (Demob) vs 79% (Starbenders)


def vocal_activity(vocals_path: str | Path, below_peak_db: float = ACTIVITY_BELOW_PEAK_DB) -> np.ndarray:
    """Máscara de voz ativa, 1 valor a cada 0,1 s."""
    import soundfile as sf

    data, sr = sf.read(str(vocals_path), dtype="float32", always_2d=True)
    return active_mask(frame_db(data.mean(axis=1), sr // 10), below_peak_db)


def lyric_coverage(lines: list[Line], active: np.ndarray) -> float:
    """Fração da voz ativa que cai dentro de alguma linha da letra."""
    if not active.any():
        return 1.0
    covered = np.zeros_like(active)
    for line in lines:
        covered[int(line.start * 10): int(line.end * 10) + 1] = True
    return float((covered & active).sum() / active.sum())


def assess_quality(lines: list[Line], used_lyrics: bool, language_prob: float | None = None,
                   coverage: float | None = None) -> str | None:
    """Aviso (em português) para a interface quando a sincronização provavelmente ficou ruim."""
    retry_with_lyrics = ("A transcrição automática provavelmente está errada{reason}. "
                         "Cole a letra correta (ou escolha o idioma) para sincronizá-la.")
    if not used_lyrics:
        if language_prob is not None and language_prob < LANGUAGE_MIN_PROB:
            return retry_with_lyrics.format(reason=" (não foi possível identificar o idioma da voz)")
        if coverage is not None and coverage < MIN_COVERAGE:
            return retry_with_lyrics.format(reason=" (boa parte do canto ficou sem letra)")
    scores = sorted(s for line in lines if (s := line.score) is not None)
    if not scores:
        return None
    median = scores[len(scores) // 2]
    if used_lyrics and median < CTC_MIN_MEDIAN_SCORE:
        return ("A voz desta música é difícil de reconhecer e a sincronização pode estar errada. "
                "Use a sincronização assistida: marque o início das linhas ouvindo a música.")
    if not used_lyrics and median < WHISPER_MIN_MEDIAN_PROB:
        return retry_with_lyrics.format(reason=" (confiança baixa)")
    return None
