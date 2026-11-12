"""Transcrição automática da voz separada (stable-ts + faster-whisper large-v3) e agrupamento em linhas."""

from __future__ import annotations

import re
from pathlib import Path

import torch  # noqa: F401  (antes do faster-whisper: carrega a libcublas que o ctranslate2 precisa)

from .. import paths
from ..timing import Line, Word

WHISPER_MODEL = "large-v3"
MODELS_SUBDIR = "whisper"   # dentro de paths.MODELS_DIR (cache do Hugging Face: não mova pastas models--X)

# Agrupamento das linhas na transcrição automática
LINE_MAX_CHARS = 42
SOFT_BREAK_GAP = 1.0       # pausa (s) que sugere nova linha
HARD_BREAK_GAP = 3.0       # pausa (s) que sempre quebra (trecho instrumental)
_SENTENCE_END = (".", "?", "!", "…")
_CLAUSE_END = (",", ";", ":")
_PRONOUN_I = re.compile(r"^I('(m|ve|ll|d|s))?$")
# Frases que o Whisper inventa em trechos sem fala (vêm de legendas de vídeos do treino).
_HALLUCINATIONS = {
    "thank you", "thanks for watching", "thank you for watching", "you", "bye",
    "subtitles by the amaraorg community", "дякую за перегляд", "продолжение следует",
    "well be right back", "please subscribe", "дякую", "звучить музика", "музыка",
}

# Opções do faster-whisper que reduziram as alucinações nos testes (e deixaram 4x mais rápido).
WHISPER_OPTIONS = dict(condition_on_previous_text=False, hallucination_silence_threshold=2.0)

_whisper = None


def _get_whisper():
    global _whisper
    if _whisper is None:
        import stable_whisper

        model_dir = paths.MODELS_DIR / MODELS_SUBDIR
        model_dir.mkdir(parents=True, exist_ok=True)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _whisper = stable_whisper.load_faster_whisper(
            WHISPER_MODEL, device=device, compute_type="float16" if device == "cuda" else "int8",
            download_root=str(model_dir),
        )
    return _whisper


def _starts_verse(text: str) -> bool:
    """Palavra com maiúscula (o Whisper capitaliza inícios de verso), exceto 'I', "I'm" etc."""
    word = text.lstrip("\"'(¿¡")
    return bool(word) and word[0].isupper() and not _PRONOUN_I.match(word.rstrip(".,!?;:"))


def _chars(words: list[Word]) -> int:
    return len(" ".join(w.text for w in words))


def _split_long(words: list[Word], max_chars: int) -> list[list[Word]]:
    """Divide uma linha longa no melhor ponto: antes de maiúscula > após vírgula > maior pausa."""
    if _chars(words) <= max_chars or len(words) < 2:
        return [words]
    def score(i: int) -> float:  # quebra antes de words[i]
        gap = words[i].start - words[i - 1].end
        balance = min(_chars(words[:i]), _chars(words[i:])) / _chars(words)  # prefere metades parecidas
        return gap + 1.0 * _starts_verse(words[i].text) + 0.5 * words[i - 1].text.endswith(_CLAUSE_END) + balance
    best = max(range(1, len(words)), key=score)
    return _split_long(words[:best], max_chars) + _split_long(words[best:], max_chars)


def group_words_into_lines(words: list[Word], max_chars: int = LINE_MAX_CHARS) -> list[Line]:
    """Agrupa as palavras transcritas em linhas de karaokê (ver regras em docs/decisoes.md)."""
    groups: list[tuple[list[Word], bool]] = []  # (palavras, começou com quebra forte?)
    for i, word in enumerate(words):
        if i == 0:
            groups.append(([word], True))
            continue
        prev = words[i - 1]
        gap = word.start - prev.end
        hard = gap >= HARD_BREAK_GAP or prev.text.endswith(_SENTENCE_END)
        soft = gap >= SOFT_BREAK_GAP or _starts_verse(word.text)
        if hard or soft:
            groups.append(([word], hard))
        else:
            groups[-1][0].append(word)

    merged: list[list[Word]] = []
    for group, hard in groups:
        first = group[0].text
        continues = not _starts_verse(first) and not _PRONOUN_I.match(first.rstrip(".,!?;:"))
        if merged and not hard and continues and _chars(merged[-1] + group) <= max_chars:
            merged[-1].extend(group)
        else:
            merged.append(list(group))

    return [Line(part) for group in merged for part in _split_long(group, max_chars)]


def _is_hallucination(words: list[Word]) -> bool:
    text = re.sub(r"[^\w\s]", "", " ".join(w.text for w in words).lower()).strip()
    return text in _HALLUCINATIONS


def transcribe_lyrics(vocals_path: str | Path, language: str | None = None,
                      ) -> tuple[list[Line], str | None, float | None]:
    """Transcreve a voz separada. Devolve (linhas, idioma, certeza da detecção automática)."""
    model = _get_whisper()
    language_prob = None
    if language is None:
        from faster_whisper import decode_audio

        # Detecta em vários trechos com voz: a detecção padrão (só os primeiros 30 s) erra mais.
        language, language_prob, _ = model.detect_language(
            decode_audio(str(vocals_path), sampling_rate=16000),
            vad_filter=True, language_detection_segments=4,
        )
    result = model.transcribe(str(vocals_path), language=language, vad=True, word_timestamps=True,
                              regroup=False, verbose=None, **WHISPER_OPTIONS)
    words: list[Word] = []
    for segment in result.segments:
        seg_words = [Word(w.word.strip(), w.start, w.end, w.probability) for w in segment.words if w.word.strip()]
        if seg_words and not _is_hallucination(seg_words):
            words.extend(seg_words)
    return group_words_into_lines(words), language, language_prob
