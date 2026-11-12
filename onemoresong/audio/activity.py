"""Volume da faixa vocal por quadro e onde há "voz ativa".

Usado pela transcrição (cobertura da letra, quadros de 0,1 s) e pelo alinhamento (palavras
chutadas e notas longas, quadros de 20 ms). Os dois usam o mesmo critério.
"""

from __future__ import annotations

import numpy as np

ACTIVITY_BELOW_PEAK_DB = 25   # "voz ativa" = volume até 25 dB abaixo do pico (p95)


def frame_db(mono: np.ndarray, hop: int) -> np.ndarray:
    """Volume (dB RMS) de cada quadro de `hop` amostras; a sobra no fim é descartada."""
    frames = mono[: len(mono) // hop * hop].reshape(-1, hop)
    return 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-12)


def active_mask(db: np.ndarray, below_peak_db: float = ACTIVITY_BELOW_PEAK_DB) -> np.ndarray:
    """Quadros com volume até `below_peak_db` abaixo do pico (p95)."""
    return db > np.percentile(db, 95) - below_peak_db
