"""Letra: limpeza do texto colado, transcrição, alinhamento, avisos de qualidade e marcações.

O ponto de entrada é `get_timed_lyrics` (timed.py).
"""

from .clean import clean_lyrics
from .timed import TimedLyrics, get_timed_lyrics

__all__ = ["TimedLyrics", "clean_lyrics", "get_timed_lyrics"]
