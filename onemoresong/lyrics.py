"""Etapa 2: letra com o tempo de cada palavra.

- Sem letra: transcrição automática da voz separada (stable-ts + faster-whisper large-v3).
- Com letra: limpeza do texto colado + alinhamento CTC (alignment.py), opcionalmente com âncoras.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch  # noqa: F401  (antes do faster-whisper: carrega a libcublas que o ctranslate2 precisa)

from .cache import PROJECT_ROOT
from .timing import Line, Word, lines_from_json, lines_to_json

WHISPER_MODEL = "large-v3"
WHISPER_DIR = PROJECT_ROOT / "models" / "whisper"
CACHE_VERSION = 4          # mude quando o algoritmo mudar, para invalidar o cache antigo

# Limites de qualidade, calibrados com as músicas de teste (09/11/2026):
# Demob Happy = voz quase inaudível para os modelos; Starbenders = voz clara.
CTC_MIN_MEDIAN_SCORE = 0.15      # CTC por linha: mediana ~0,05 (Demob) vs ~0,29 (Starbenders)
WHISPER_MIN_MEDIAN_PROB = 0.5    # Whisper por palavra: ~0,9 numa música clara
LANGUAGE_MIN_PROB = 0.6          # certeza do idioma: 0,37–0,40 (Demob, "ucraniano") vs 0,95 (Starbenders)
MIN_COVERAGE = 0.4               # voz ativa coberta pela letra: 12% (Demob) vs 79% (Starbenders)
ACTIVITY_BELOW_PEAK_DB = 25      # "voz ativa" = até 25 dB abaixo do pico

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

# Letras cirílicas e gregas idênticas às latinas (o Genius as insere contra cópia automática).
_HOMOGLYPHS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j",
    "ѕ": "s", "ԁ": "d", "һ": "h", "ӏ": "l", "ԛ": "q", "ԝ": "w",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C",
    "Т": "T", "Х": "X", "У": "Y", "І": "I", "Ј": "J", "Ѕ": "S",
    "ο": "o", "α": "a", "ε": "e", "ι": "i", "ν": "v", "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z",
    "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T", "Χ": "X", "Υ": "Y",
})
_LATIN = re.compile(r"[A-Za-z]")
_CYRILLIC_GREEK = re.compile(r"[Ͱ-ϿЀ-ӿԀ-ԯ]")
_GENIUS_RECOMMENDATIONS = "you might also like"
_GENIUS_HEADER = re.compile(r"^\d+\s+contributors?\b", re.IGNORECASE)
_EMBED_SUFFIX = re.compile(r"\d*\s*Embed$")
_SECTION_TAG = re.compile(r"^\[.*\]$")


def _fix_homoglyphs(line: str) -> str:
    """Troca homóglifos só em palavras que misturam alfabetos, para não estragar letras em russo/grego."""
    def fix(match: re.Match) -> str:
        word = match.group(0)
        if _LATIN.search(word) and _CYRILLIC_GREEK.search(word):
            return word.translate(_HOMOGLYPHS)
        return word
    return re.sub(r"\S+", fix, line)


def clean_lyrics(text: str) -> list[str]:
    """Limpa a letra colada e devolve as linhas do karaokê (sem linhas vazias)."""
    raw = [line.strip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]

    # Cabeçalho do Genius: "123 Contributors" e, às vezes, "<Título> Lyrics" logo depois.
    while raw and (not raw[0] or _GENIUS_HEADER.match(raw[0])):
        header = bool(raw[0])
        raw.pop(0)
        if header and raw and raw[0].lower().endswith(" lyrics"):
            raw.pop(0)

    lines: list[str] = []
    i = 0
    while i < len(raw):
        line = raw[i]
        if line.lower().startswith(_GENIUS_RECOMMENDATIONS):
            rest = line[len(_GENIUS_RECOMMENDATIONS):].strip()
            # Bloco "You might also like" + 3 pares (título, artista), com o mesmo artista nos 3.
            following = raw[i + 1: i + 7]
            if not rest and len(following) == 6 and following[1] == following[3] == following[5]:
                i += 7
                continue
            i += 1
            if rest:  # formato colado: "You might also likePróxima linha"
                lines.append(rest)
            continue
        if line and not _SECTION_TAG.match(line):
            lines.append(line)
        i += 1

    if lines:
        lines[-1] = _EMBED_SUFFIX.sub("", lines[-1]).strip()

    return [cleaned for line in lines if (cleaned := " ".join(_fix_homoglyphs(line).split()))]


def _get_whisper():
    global _whisper
    if _whisper is None:
        import stable_whisper

        WHISPER_DIR.mkdir(parents=True, exist_ok=True)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _whisper = stable_whisper.load_faster_whisper(
            WHISPER_MODEL, device=device, compute_type="float16" if device == "cuda" else "int8",
            download_root=str(WHISPER_DIR),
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
    """Agrupa as palavras transcritas em linhas de karaokê (ver regras no PlanoTecnico.md)."""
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


@dataclass
class TimedLyrics:
    lines: list[Line]
    mode: str                        # "transcription" (Whisper) ou "alignment" (letra colada, CTC)
    language: str | None = None      # idioma usado/detectado na transcrição
    language_prob: float | None = None  # certeza da detecção automática (None se o usuário escolheu)
    coverage: float | None = None    # fração da voz ativa coberta pela letra transcrita
    warning: str | None = None       # aviso para a interface (None = parece bom)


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


def vocal_activity(vocals_path: str | Path, below_peak_db: float = ACTIVITY_BELOW_PEAK_DB) -> np.ndarray:
    """Máscara de voz ativa, 1 valor a cada 0,1 s: volume até `below_peak_db` abaixo do pico (p95)."""
    import soundfile as sf

    data, sr = sf.read(str(vocals_path), dtype="float32", always_2d=True)
    mono = data.mean(axis=1)
    hop = sr // 10
    frames = mono[: len(mono) // hop * hop].reshape(-1, hop)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-12)
    return db > np.percentile(db, 95) - below_peak_db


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
        from .alignment import align_lyrics
        lines = align_lyrics(vocals_path, lyrics_lines, anchors, ends)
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
