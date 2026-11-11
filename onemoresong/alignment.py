"""Alinhamento forçado por CTC (modelo MMS_FA da Meta) da letra com a voz separada.

Fluxo: áudio 16 kHz -> emissões do modelo (1 quadro a cada 20 ms) -> forced_align da letra
inteira ou de janelas entre âncoras (inícios de linha marcados pelo usuário).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch  # importado antes de tudo: carrega libcublas/libcudnn

from .cache import PROJECT_ROOT
from .timing import Line, Word

SAMPLE_RATE = 16000
FRAME_SAMPLES = 320                       # wav2vec2 gera 1 quadro a cada 320 amostras
FRAME_SEC = FRAME_SAMPLES / SAMPLE_RATE   # 20 ms
CHUNK_SEC = 20                            # o modelo processa o áudio em blocos
CONTEXT_SEC = 2                           # contexto extra em cada lado do bloco
ANCHOR_MARGIN_SEC = 0.5                   # a marcação do usuário costuma vir um pouco atrasada
MODEL_DIR = PROJECT_ROOT / "models" / "mms_fa"

# Voz ativa (para corrigir palavras que o modelo chutou e acompanhar notas longas).
ACTIVITY_BELOW_PEAK_DB = 25   # "voz ativa" = até 25 dB abaixo do pico (mesmo critério de lyrics.vocal_activity)
ACTIVITY_FILL_SEC = 0.25      # buracos mais curtos que isto (respiração, consoante) contam como voz
MIN_SILENCE_SEC = 1.0         # silêncio que separa dois trechos cantados
LOW_SCORE = 0.1               # confiança abaixo disto: o modelo não reconheceu a palavra, a posição é um chute
MAX_HOLD_SEC = 3.0            # quanto a última palavra da linha pode se estender acompanhando a voz
HOLD_GAP_SEC = 0.5            # numa nota longa, quedas de volume mais curtas que isto não a encerram

_EXTRA_LATIN = str.maketrans({"ß": "ss", "æ": "ae", "œ": "oe", "ø": "o", "đ": "d", "ł": "l", "þ": "th", "ð": "d"})
_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "`": "'", "´": "'"})

_model = None
_dictionary: dict[str, int] | None = None


@dataclass(frozen=True)
class Window:
    first_line: int   # índice da primeira linha da janela
    end_line: int     # índice após a última linha (exclusivo)
    start: float      # segundos
    end: float        # segundos


def normalize_word(word: str) -> str:
    """Converte uma palavra para o alfabeto do MMS: a–z e apóstrofo. 'Coração' -> 'coracao'."""
    text = word.lower().translate(_APOSTROPHES).translate(_EXTRA_LATIN)
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return re.sub(r"[^a-z']", "", text).strip("'")


def build_windows(n_lines: int, anchors: dict[int, float] | None, duration: float,
                  margin: float = ANCHOR_MARGIN_SEC, ends: dict[int, float] | None = None) -> list[Window]:
    """Divide a música em janelas de alinhamento a partir das âncoras {linha: início em s}.

    ends = {linha: fim em s} (opcional, só em linhas com âncora): fecha a janela da linha ali,
    em vez de no início da próxima marcação. As linhas seguintes, sem marcação, ficam com o resto.
    """
    points = sorted((anchors or {}).items())
    ends = ends or {}
    for idx in sorted(ends):
        if idx not in (anchors or {}):
            raise ValueError(f"A linha {idx + 1} tem marcação de fim, mas não de início.")
    for idx, t in points:
        if not 0 <= idx < n_lines:
            raise ValueError(f"Marcação para a linha {idx + 1}, mas a letra tem {n_lines} linhas.")
        if not 0 <= t <= duration:
            raise ValueError(f"Marcação da linha {idx + 1} ({t:.2f}s) fora da música (0–{duration:.2f}s).")
    for (i1, t1), (i2, t2) in zip(points, points[1:]):
        if t2 <= t1:
            raise ValueError(
                f"As marcações precisam estar em ordem: a linha {i2 + 1} ({t2:.2f}s) "
                f"está antes da linha {i1 + 1} ({t1:.2f}s)."
            )

    windows: list[Window] = []
    first_anchor_line = points[0][0] if points else n_lines
    first_anchor_time = points[0][1] if points else duration
    if first_anchor_line > 0:
        windows.append(Window(0, first_anchor_line, 0.0, first_anchor_time))
    for k, (idx, t) in enumerate(points):
        next_idx, next_t = points[k + 1] if k + 1 < len(points) else (n_lines, duration)
        if idx not in ends:
            windows.append(Window(idx, next_idx, max(0.0, t - margin), next_t))
            continue
        end = ends[idx]
        if not t < end <= next_t:
            raise ValueError(
                f"O fim da linha {idx + 1} ({end:.2f}s) precisa ficar depois do início dela ({t:.2f}s) "
                f"e antes da próxima marcação ({next_t:.2f}s)."
            )
        # Sem margem no fim: a tecla é solta com atraso, depois do fim real da voz.
        windows.append(Window(idx, idx + 1, max(0.0, t - margin), end))
        if idx + 1 < next_idx:
            windows.append(Window(idx + 1, next_idx, end, next_t))
    return windows


# ---------- Voz ativa ----------

def _runs(mask: np.ndarray) -> list[tuple[int, int, bool]]:
    """Trechos contínuos de uma máscara: (início, fim exclusivo, valor)."""
    if not len(mask):
        return []
    edges = np.flatnonzero(np.diff(mask.astype(np.int8))) + 1
    starts = np.concatenate([[0], edges])
    stops = np.concatenate([edges, [len(mask)]])
    return [(int(s), int(e), bool(mask[s])) for s, e in zip(starts, stops)]


def _frames(seconds: float) -> int:
    return max(1, int(round(seconds / FRAME_SEC)))


@dataclass
class VoiceActivity:
    """Onde há voz na faixa vocal, 1 valor por quadro de emissão (20 ms)."""
    active: np.ndarray

    @classmethod
    def from_wav(cls, wav: torch.Tensor, n_frames: int,
                 below_peak_db: float = ACTIVITY_BELOW_PEAK_DB) -> VoiceActivity:
        mono = wav[0].numpy().astype(np.float64)
        usable = len(mono) // FRAME_SAMPLES * FRAME_SAMPLES
        db = 20 * np.log10(np.sqrt((mono[:usable].reshape(-1, FRAME_SAMPLES) ** 2).mean(axis=1)) + 1e-12)
        active = np.zeros(n_frames, dtype=bool)
        if len(db):
            m = min(n_frames, len(db))
            active[:m] = (db > np.percentile(db, 95) - below_peak_db)[:m]
        # Preenche buracos curtos entre trechos de voz.
        gap = _frames(ACTIVITY_FILL_SEC)
        for s, e, value in _runs(active):
            if not value and s > 0 and e < len(active) and e - s < gap:
                active[s:e] = True
        return cls(active)

    def _frame(self, t: float) -> int:
        return min(max(int(round(t / FRAME_SEC)), 0), len(self.active))

    def has_silence(self, t0: float, t1: float, min_sec: float = MIN_SILENCE_SEC) -> bool:
        """Existe um silêncio de pelo menos min_sec entre t0 e t1?"""
        need = _frames(min_sec)
        return any(not v and e - s >= need for s, e, v in _runs(self.active[self._frame(t0): self._frame(t1)]))

    def voice_end(self, t: float, min_sec: float = MIN_SILENCE_SEC) -> float:
        """Onde começa o primeiro silêncio de pelo menos min_sec a partir de t (t, se já está em silêncio)."""
        f, need = self._frame(t), _frames(min_sec)
        for s, e, v in _runs(self.active[f:]):
            if not v and e - s >= need:
                return (f + s) * FRAME_SEC
        return len(self.active) * FRAME_SEC

    def voice_start(self, t: float, min_sec: float = MIN_SILENCE_SEC) -> float:
        """Onde termina o último silêncio de pelo menos min_sec antes de t."""
        need = _frames(min_sec)
        for s, e, v in reversed(_runs(self.active[: self._frame(t)])):
            if not v and e - s >= need:
                return e * FRAME_SEC
        return 0.0


def load_audio_16k(path: str | Path) -> torch.Tensor:
    """Lê o áudio (com soundfile; o torchaudio.load exige torchcodec) em mono 16 kHz: shape (1, n)."""
    import soundfile as sf
    import torchaudio.functional as AF

    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    wav = torch.from_numpy(data.T).mean(0, keepdim=True)
    return AF.resample(wav, sr, SAMPLE_RATE) if sr != SAMPLE_RATE else wav


def _get_model():
    global _model, _dictionary
    if _model is None:
        from torchaudio.pipelines import MMS_FA

        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _model = MMS_FA.get_model(with_star=True, dl_kwargs={"model_dir": str(MODEL_DIR)}).to(device).eval()
        _dictionary = MMS_FA.get_dict(star="*")
    return _model, _dictionary


def compute_emission(model, wav: torch.Tensor) -> torch.Tensor:
    """Log-probabilidades (quadros, vocabulário) da música inteira, processada em blocos."""
    device = next(model.parameters()).device
    n = wav.shape[1]
    chunk, ctx = CHUNK_SEC * SAMPLE_RATE, CONTEXT_SEC * SAMPLE_RATE
    parts = []
    with torch.inference_mode():
        for s in range(0, n, chunk):
            e = min(n, s + chunk)
            a, b = max(0, s - ctx), min(n, e + ctx)
            if b - a < 400:  # curto demais para o extrator do wav2vec2
                break
            emission, _ = model(wav[:, a:b].to(device))
            first = (s - a) // FRAME_SAMPLES
            parts.append(emission[0, first: first + (e - s) // FRAME_SAMPLES].float().cpu())
    return torch.cat(parts) if parts else torch.empty(0, 0)


def _min_frames(targets: list[int]) -> int:
    """CTC precisa de 1 quadro por token, mais 1 branco entre tokens repetidos seguidos."""
    return len(targets) + sum(a == b for a, b in zip(targets, targets[1:]))


def ctc_viterbi(log_probs: np.ndarray, targets: list[int], blank: int = 0) -> np.ndarray | None:
    """Alinhamento forçado CTC (Viterbi): para cada quadro, o índice do token-alvo emitido (-1 = branco).

    Implementação própria porque o torchaudio.functional.forced_align 2.11 devolve caminhos
    subótimos quando os alvos contêm o curinga (cola a palavra seguinte logo após o curinga).
    """
    n_frames = log_probs.shape[0]
    if not targets or n_frames < _min_frames(targets):
        return None
    ext = np.full(2 * len(targets) + 1, blank, dtype=np.int64)   # branco, t1, branco, t2, ..., branco
    ext[1::2] = targets
    n_states = len(ext)
    can_skip = np.zeros(n_states, dtype=bool)                     # pular o branco entre tokens diferentes
    can_skip[2:] = (ext[2:] != blank) & (ext[2:] != ext[:-2])

    neg = -np.inf
    alpha = np.full(n_states, neg)
    alpha[:2] = log_probs[0, ext[:2]]
    back = np.zeros((n_frames, n_states), dtype=np.int8)          # 0 = ficou, 1 = veio de s-1, 2 = de s-2
    candidates = np.empty((3, n_states))
    for t in range(1, n_frames):
        candidates[0] = alpha
        candidates[1, 0] = neg
        candidates[1, 1:] = alpha[:-1]
        candidates[2, :2] = neg
        candidates[2, 2:] = np.where(can_skip[2:], alpha[:-2], neg)
        choice = candidates.argmax(0)
        alpha = candidates[choice, np.arange(n_states)] + log_probs[t, ext]
        back[t] = choice

    state = n_states - 1 if alpha[-1] >= alpha[-2] else n_states - 2
    if not np.isfinite(alpha[state]):
        return None
    states = np.empty(n_frames, dtype=np.int64)
    for t in range(n_frames - 1, -1, -1):
        states[t] = state
        state -= int(back[t, state])  # int(): no numpy 2, int - int8 vira int8 e estoura
    return np.where(states % 2 == 1, states // 2, -1)


def align_window(emission: torch.Tensor, word_tokens: list[list[int]], star: int,
                 ) -> list[tuple[int, int, float]] | None:
    """Alinha palavras (já tokenizadas) num trecho de emissões.

    Retorna (quadro inicial, quadro final, confiança) por palavra, ou None se o trecho
    for curto demais. Um token curinga (*) entre as palavras absorve trechos sem letra.
    """
    targets: list[int] = []
    positions: list[tuple[int, int]] = []
    for tokens in word_tokens:
        targets.append(star)
        positions.append((len(targets), len(targets) + len(tokens)))
        targets.extend(tokens)
    targets.append(star)
    if not word_tokens:
        return None

    log_probs = emission.numpy().astype(np.float64)
    token_of_frame = ctc_viterbi(log_probs, targets)
    if token_of_frame is None:
        return None

    frames = np.arange(len(token_of_frame))
    result = []
    for first, last in positions:
        token_scores, start, end = [], None, None
        for j in range(first, last):
            hit = frames[token_of_frame == j]
            start = hit[0] if start is None else start
            end = hit[-1] + 1
            token_scores.append(float(np.exp(log_probs[hit, targets[j]]).mean()))
        result.append((int(start), int(end), float(np.mean(token_scores))))
    return result


def _distribute(words: list[str], start: float, end: float) -> list[Word]:
    """Plano B quando o alinhamento é impossível: divide a janela igualmente, confiança 0."""
    step = (end - start) / max(len(words), 1)
    return [Word(w, start + i * step, start + (i + 1) * step, 0.0) for i, w in enumerate(words)]


def _align_span(words: list[str], emission: torch.Tensor, start: float, end: float,
                dictionary: dict[str, int]) -> list[Word]:
    """Alinha uma sequência de palavras dentro do trecho [start, end] (segundos)."""
    f0 = int(round(start / FRAME_SEC))
    f1 = max(f0, int(round(end / FRAME_SEC)))
    normalized = [normalize_word(w) for w in words]
    alignable = [i for i, n in enumerate(normalized) if n]
    aligned = align_window(
        emission[f0:f1],
        [[dictionary[c] for c in normalized[i]] for i in alignable],
        dictionary["*"],
    )
    if aligned is None:
        return _distribute(words, start, end)
    timed: dict[int, Word] = {
        i: Word(words[i], (f0 + s) * FRAME_SEC, (f0 + e) * FRAME_SEC, score)
        for i, (s, e, score) in zip(alignable, aligned)
    }
    result, cursor = [], start
    for i, text in enumerate(words):
        # Palavras sem letras alinháveis (ex.: "2", "—") ficam com duração zero no ponto atual.
        word = timed.get(i) or Word(text, cursor, cursor, None)
        result.append(word)
        cursor = word.end
    return result


def _mean_score(words: list[Word]) -> float:
    scores = [w.score for w in words if w.score is not None]
    return float(np.mean(scores)) if scores else 0.0


def _split_at_silences(words: list[Word], activity: VoiceActivity) -> list[list[Word]]:
    """Agrupa as palavras de uma linha em blocos separados por silêncios longos."""
    groups = [[words[0]]]
    for prev, word in zip(words, words[1:]):
        if activity.has_silence(prev.end, word.start):
            groups.append([])
        groups[-1].append(word)
    return groups


def _reattach_stray_words(result: list[Line], emission: torch.Tensor, dictionary: dict[str, int],
                          activity: VoiceActivity, anchors: dict[int, float], ends: dict[int, float],
                          duration: float) -> None:
    """Realinha linhas em que o modelo jogou palavras para o outro lado de um silêncio.

    Acontece com vogais arrastadas ("oh yeeeah"): o modelo não reconhece a palavra e a empurra
    para o fim da janela, colada na linha seguinte, ou a estica por cima de um silêncio. Se a
    linha está partida por um silêncio e os pedaços isolados têm confiança baixa, a linha inteira
    é alinhada de novo só dentro do trecho de voz do pedaço principal.
    """
    for n, line in enumerate(result):
        groups = _split_at_silences(line.words, activity)
        if len(groups) < 2:
            continue
        if n in anchors:
            main = 0  # a marcação confirma onde a linha começa
        else:
            # O pedaço com mais palavras (empate: o primeiro, como em "Oh | yeah"), a não ser que
            # outro tenha sido claramente reconhecido e ele não.
            main = max(range(len(groups)), key=lambda k: (len(groups[k]), -k))
            best = max(range(len(groups)), key=lambda k: _mean_score(groups[k]))
            if _mean_score(groups[main]) < LOW_SCORE and _mean_score(groups[best]) >= 2 * LOW_SCORE:
                main = best
        if any(_mean_score(g) >= LOW_SCORE for k, g in enumerate(groups) if k != main):
            continue  # o modelo reconheceu as duas partes: é uma pausa de verdade no meio da linha

        start = activity.voice_start(groups[main][0].start)
        end = activity.voice_end(groups[main][-1].end)
        start = max(start, result[n - 1].end if n else 0.0, anchors[n] - ANCHOR_MARGIN_SEC if n in anchors else 0.0)
        end = min(end, result[n + 1].start if n + 1 < len(result) else duration, ends.get(n, duration))
        if end - start < FRAME_SEC:
            continue
        line.words = _align_span([w.text for w in line.words], emission, start, end, dictionary)


def _follow_held_notes(result: list[Line], activity: VoiceActivity | None, ends: dict[int, float],
                       duration: float) -> None:
    """Estende a última palavra de cada linha enquanto a voz continua (nota longa), ou até o fim marcado.

    O modelo marca o fim da palavra quando para de reconhecer as letras, bem antes do fim de uma
    vogal sustentada; sem isto, o preenchimento do karaokê termina antes da voz.
    """
    for n, line in enumerate(result):
        last = line.words[-1]
        next_start = result[n + 1].start if n + 1 < len(result) else duration
        if n in ends:
            target = ends[n]
        elif activity is not None:
            target = min(activity.voice_end(last.end, min_sec=HOLD_GAP_SEC), last.end + MAX_HOLD_SEC)
        else:
            continue
        last.end = max(last.end, min(target, next_start))


def align_lines_to_emission(lines: list[str], emission: torch.Tensor, dictionary: dict[str, int],
                            anchors: dict[int, float] | None = None, ends: dict[int, float] | None = None,
                            activity: VoiceActivity | None = None) -> list[Line]:
    """Alinha as linhas. Com `activity`, corrige palavras chutadas e acompanha notas longas."""
    duration = emission.shape[0] * FRAME_SEC
    anchors, ends = anchors or {}, ends or {}
    result: list[Line] = []

    for window in build_windows(len(lines), anchors, duration, ends=ends):
        window_lines = [line.split() for line in lines[window.first_line: window.end_line]]
        words = _align_span([w for line in window_lines for w in line], emission,
                            window.start, window.end, dictionary)
        k = 0
        for line_words in window_lines:
            result.append(Line(words[k: k + len(line_words)]))
            k += len(line_words)

    _make_monotonic(result)
    if activity is not None:
        _reattach_stray_words(result, emission, dictionary, activity, anchors, ends, duration)
        _make_monotonic(result)
    _follow_held_notes(result, activity, ends, duration)
    return result


def _make_monotonic(lines: list[Line]) -> None:
    """Garante que nenhuma palavra comece antes do fim da anterior (janelas com margem se sobrepõem)."""
    previous_end = 0.0
    for line in lines:
        for word in line.words:
            word.start = max(word.start, previous_end)
            word.end = max(word.end, word.start)
            previous_end = word.end


def align_lyrics(vocals_path: str | Path, lines: list[str], anchors: dict[int, float] | None = None,
                 ends: dict[int, float] | None = None) -> list[Line]:
    """Alinha as linhas da letra com a voz separada.

    anchors = {índice da linha: início em s}; ends = {índice da linha: fim em s} (opcional).
    """
    if not lines:
        raise ValueError("A letra está vazia.")
    if any(not line.split() for line in lines):
        # Linhas vazias deslocariam os índices das âncoras; clean_lyrics() já as remove.
        raise ValueError("A letra não pode ter linhas vazias; use clean_lyrics() antes.")
    model, dictionary = _get_model()
    wav = load_audio_16k(vocals_path)
    emission = compute_emission(model, wav)
    activity = VoiceActivity.from_wav(wav, emission.shape[0])
    return align_lines_to_emission(lines, emission, dictionary, anchors, ends, activity)
