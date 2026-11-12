"""Ajudantes dos testes: pular quando falta o FFmpeg e desenhar um quadro do vídeo para conferir pixels."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from onemoresong.ass import build_ass
from onemoresong.config import KaraokeOptions
from onemoresong.render import background_input, filter_graph
from onemoresong.timing import Line, Word

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg (com libass)")

SAMPLE_TEXT = ["Assim fica", "a sua", "legenda", "de karaokê"]
HALF_SUNG_AT = 1.1     # s: a linha de exemplo está cantada pela metade


def render_frame(opts: KaraokeOptions, out_png: str | Path, screen: str = "lyrics") -> Path:
    """Desenha um quadro (PNG) com o FFmpeg e o libass de verdade.

    screen="lyrics": linha cantada pela metade, sem marca nem título; screen="title": a tela de abertura.
    O visualizador reage a um ruído rosa, só para mostrar onde ele fica.
    """
    out_png = Path(out_png)
    if screen == "title" and (opts.title or opts.artist):
        # Letra começando bem depois: a abertura fica na tela no instante mostrado.
        words = [Word(text, 20 + i * 0.5, 20 + (i + 1) * 0.5) for i, text in enumerate(SAMPLE_TEXT)]
        at = 1.5
    else:
        words = [Word(text, i * 0.5, (i + 1) * 0.5) for i, text in enumerate(SAMPLE_TEXT)]
        at = HALF_SUNG_AT
    ass_opts = opts if screen == "title" else replace(opts, title=None, artist=None, outro=False)
    ass = build_ass([Line(words)], ass_opts, out_png.with_suffix(".ass"), brand=False)
    audio = ["-f", "lavfi", "-i", "anoisesrc=d=4:c=pink:a=0.35"] if opts.visualizer != "none" else []
    graph, _ = filter_graph(opts, ass, "1:a" if audio else None, audio_output=False)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", *background_input(opts), *audio,
        "-filter_complex", graph, "-map", "[v]", "-ss", str(at), "-frames:v", "1", str(out_png),
    ], check=True, capture_output=True)
    return out_png


def png_array(path: str | Path, mode: str = "RGB") -> np.ndarray:
    return np.asarray(Image.open(path).convert(mode)).astype(int)
