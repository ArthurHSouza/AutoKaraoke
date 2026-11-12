"""Legenda ASS do karaokê: a letra com \\kf, efeitos, contagem, contadores de pausa e as cenas animadas.

Módulos, de baixo para cima:
  draw, measure, styles   desenho vetorial, medida de texto igual à do libass, estilos e camadas
  layout, timeline        onde/quando cada linha aparece; contagens, abertura e tela final
  karaoke, countdown, pauses, scenes   os eventos de cada parte do vídeo
  build                   junta tudo no arquivo .ass (build_ass)
"""

from .build import build_ass
from .timeline import audio_offset, audio_padding, plan_outro, plan_title

__all__ = ["audio_offset", "audio_padding", "build_ass", "plan_outro", "plan_title"]
