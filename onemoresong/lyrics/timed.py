"""Etapa 2: letra com o tempo de cada palavra, com cache.

- Sem letra: transcrição automática da voz separada (transcribe.py).
- Com letra: limpeza do texto colado (clean.py) + alinhamento CTC (align.py), opcionalmente com âncoras.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from ..timing import Line, lines_from_json, lines_to_json
from .clean import clean_lyrics
from .quality import assess_quality, lyric_coverage, vocal_activity
from .transcribe import transcribe_lyrics

CACHE_VERSION = 4          # mude quando o algoritmo mudar, para invalidar o cache antigo


@dataclass
class TimedLyrics:
    lines: list[Line]
    mode: str                        # "transcription" (Whisper) ou "alignment" (letra colada, CTC)
    language: str | None = None      # idioma usado/detectado na transcrição
    language_prob: float | None = None  # certeza da detecção automática (None se o usuário escolheu)
    coverage: float | None = None    # fração da voz ativa coberta pela letra transcrita
    warning: str | None = None       # aviso para a interface (None = parece bom)


def _audio_identity(path: str | Path) -> list:
    """Identifica o arquivo de voz sem ler o conteúdo (caminho, tamanho, data de modificação)."""
    p = Path(path)
    stat = p.stat() if p.exists() else None
    return [str(p.resolve()), stat.st_size if stat else None, stat.st_mtime_ns if stat else None]


def _cache_key(lyrics_lines: list[str] | None, language: str | None, anchors: dict[int, float] | None,
               audio: list | None = None, ends: dict[int, float] | None = None) -> str:
    payload = json.dumps({
        "v": CACHE_VERSION,
        "audio": audio,
        "lyrics": lyrics_lines,
        "language": language,
        "anchors": sorted((anchors or {}).items()),
        "ends": sorted((ends or {}).items()),
    }, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _save(result: TimedLyrics, path: Path) -> None:
    data = asdict(result)
    data["lines"] = lines_to_json(result.lines)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _load(path: Path) -> TimedLyrics:
    data = json.loads(path.read_text(encoding="utf-8"))
    data["lines"] = lines_from_json(data["lines"])
    return TimedLyrics(**data)


def get_timed_lyrics(vocals_path: str | Path, cache_dir: str | Path, lyrics: str | None = None,
                     language: str | None = None, anchors: dict[int, float] | None = None,
                     ends: dict[int, float] | None = None) -> TimedLyrics:
    """Ponto de entrada da etapa 2, com cache em cache_dir/timings_<chave>.json.

    anchors (inícios de linha em segundos) só valem com letra colada; os índices se referem
    às linhas devolvidas por clean_lyrics(lyrics). ends (fins de linha em segundos, opcionais)
    só valem em linhas com âncora.
    """
    lyrics_lines = clean_lyrics(lyrics) if lyrics and lyrics.strip() else None
    if anchors and not lyrics_lines:
        raise ValueError("As marcações de linha exigem a letra colada.")
    if lyrics and lyrics.strip() and not lyrics_lines:
        raise ValueError("A letra colada ficou vazia depois da limpeza.")

    key = _cache_key(lyrics_lines, language, anchors, _audio_identity(vocals_path), ends)
    cache_file = Path(cache_dir) / f"timings_{key}.json"
    if cache_file.is_file():
        return _load(cache_file)

    if lyrics_lines:
        from . import align   # carrega o modelo de alinhamento só quando há letra colada
        lines = align.align_lyrics(vocals_path, lyrics_lines, anchors, ends)
        result = TimedLyrics(lines, "alignment", language)
        # Com marcações, o usuário já conferiu o tempo das linhas: não sugere a sincronização assistida.
        result.warning = None if anchors else assess_quality(lines, used_lyrics=True)
    else:
        lines, detected, language_prob = transcribe_lyrics(vocals_path, language)
        if not lines:
            raise ValueError("Não foi possível reconhecer a letra. Cole a letra para sincronizá-la.")
        coverage = lyric_coverage(lines, vocal_activity(vocals_path))
        result = TimedLyrics(lines, "transcription", detected, language_prob, coverage)
        result.warning = assess_quality(lines, used_lyrics=False, language_prob=language_prob, coverage=coverage)

    _save(result, cache_file)
    return result
