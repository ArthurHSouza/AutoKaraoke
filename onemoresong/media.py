"""Informações de arquivos de mídia pelo FFmpeg (ffprobe)."""

from __future__ import annotations

import subprocess
from pathlib import Path


def probe_duration(path: str | Path) -> float:
    """Duração do arquivo de mídia em segundos (ffprobe)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)
