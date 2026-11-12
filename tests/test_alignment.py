import itertools
import math

import numpy as np
import pytest
import torch

from onemoresong.lyrics.align import (
    FRAME_SEC,
    MAX_HOLD_SEC,
    SAMPLE_RATE,
    VoiceActivity,
    Window,
    _make_monotonic,
    align_lines_to_emission,
    align_window,
    build_windows,
    ctc_viterbi,
    normalize_word,
)
from onemoresong.timing import Line, Word

# Dicionário pequeno no formato do MMS_FA: branco = 0, curinga "*".
DICT = {"-": 0, "a": 1, "b": 2, "c": 3, "*": 4}


def synthetic_emission(n_frames: int, events: dict[int, str]) -> torch.Tensor:
    """Emissão em que o token de cada quadro listado é quase certo e o resto é branco/curinga."""
    probs = torch.full((n_frames, len(DICT)), 1e-4)
    probs[:, DICT["-"]] = 0.6
    probs[:, DICT["*"]] = 0.4
    for frame, char in events.items():
        probs[frame] = 1e-4
        probs[frame, DICT[char]] = 1.0
    return (probs / probs.sum(1, keepdim=True)).log()


@pytest.mark.parametrize("word, expected", [
    ("Coração", "coracao"), ("you're", "you're"), ("wouldn’t", "wouldn't"),
    ("'cause", "cause"), ("happened,", "happened"), ("Straße", "strasse"), ("2", ""), ("—", ""),
])
def test_normalize_word(word, expected):
    assert normalize_word(word) == expected


def test_build_windows_without_anchors():
    assert build_windows(3, None, 100.0) == [Window(0, 3, 0.0, 100.0)]


def test_build_windows_with_anchors():
    windows = build_windows(5, {0: 20.0, 2: 89.0, 3: 112.0}, 190.0, margin=0.5)
    assert windows == [
        Window(0, 2, 19.5, 89.0),
        Window(2, 3, 88.5, 112.0),
        Window(3, 5, 111.5, 190.0),
    ]


def test_build_windows_lines_before_first_anchor():
    assert build_windows(4, {2: 50.0}, 100.0, margin=0.5) == [
        Window(0, 2, 0.0, 50.0), Window(2, 4, 49.5, 100.0),
    ]


@pytest.mark.parametrize("anchors, message", [
    ({5: 1.0}, "a letra tem 3 linhas"),
    ({0: 200.0}, "fora da música"),
    ({0: 50.0, 1: 40.0}, "em ordem"),
])
def test_build_windows_invalid(anchors, message):
    with pytest.raises(ValueError, match=message):
        build_windows(3, anchors, 100.0)


def test_align_window_finds_tokens():
    emission = synthetic_emission(100, {10: "a", 11: "b", 50: "c", 60: "a"})
    result = align_window(emission, [[1, 2], [3], [1]], star=4)
    assert [(s, e) for s, e, _ in result] == [(10, 12), (50, 51), (60, 61)]
    assert all(score > 0.9 for _, _, score in result)


def _ctc_collapse(path: tuple[int, ...]) -> list[int]:
    out, prev = [], None
    for k in path:
        if k != prev and k != 0:
            out.append(k)
        prev = k
    return out


def _path_from_viterbi(token_of_frame, targets) -> tuple[int, ...]:
    return tuple(0 if j < 0 else targets[j] for j in token_of_frame)


@pytest.mark.parametrize("seed", range(5))
def test_ctc_viterbi_matches_brute_force(seed):
    rng = np.random.default_rng(seed)
    n_frames, n_classes = 7, 4
    log_probs = np.log(rng.dirichlet(np.ones(n_classes), size=n_frames))
    targets = [1, 2, 2] if seed % 2 else [3, 1]
    best = max(
        sum(log_probs[t, k] for t, k in enumerate(path))
        for path in itertools.product(range(n_classes), repeat=n_frames)
        if _ctc_collapse(path) == targets
    )
    token_of_frame = ctc_viterbi(log_probs, targets)
    path = _path_from_viterbi(token_of_frame, targets)
    assert _ctc_collapse(path) == targets
    assert sum(log_probs[t, k] for t, k in enumerate(path)) == pytest.approx(best)


def test_ctc_viterbi_star_case_where_torchaudio_fails():
    # torchaudio 2.11 cola o "a" no quadro 1, logo após o curinga; o certo é no quadro 10.
    emission = synthetic_emission(30, {10: "a", 11: "b"}).numpy().astype(np.float64)
    token_of_frame = ctc_viterbi(emission, [4, 1, 2, 4])
    assert list(np.flatnonzero(token_of_frame == 1)) == [10]
    assert list(np.flatnonzero(token_of_frame == 2)) == [11]


def test_ctc_viterbi_many_states():
    # Mais de 127 estados: garante que o rastreamento não estoura o int8 dos ponteiros.
    targets = [1, 2] * 100
    log_probs = np.log(np.full((500, 3), 1 / 3))
    token_of_frame = ctc_viterbi(log_probs, targets)
    assert sorted(set(token_of_frame) - {-1}) == list(range(len(targets)))


def test_ctc_viterbi_impossible():
    assert ctc_viterbi(np.zeros((2, 3)), [1, 1]) is None  # "aa" precisa de 3 quadros
    assert ctc_viterbi(np.zeros((2, 3)), []) is None


def test_align_window_too_short_returns_none():
    emission = synthetic_emission(3, {})
    assert align_window(emission, [[1, 1, 1]], star=4) is None  # "aaa" precisa de 5+2 quadros
    assert align_window(emission, [], star=4) is None


def test_align_lines_with_unalignable_word():
    emission = synthetic_emission(200, {20: "a", 100: "b", 150: "c"})
    lines = align_lines_to_emission(["a 2 b", "c"], emission, DICT)
    a, two, b = lines[0].words
    assert (a.text, two.text, b.text) == ("a", "2", "b")
    assert a.start == pytest.approx(20 * FRAME_SEC)
    assert two.start == two.end == a.end and two.score is None
    assert b.start == pytest.approx(100 * FRAME_SEC)
    assert lines[1].words[0].start == pytest.approx(150 * FRAME_SEC)


def test_align_lines_with_anchor_restricts_window():
    # Sem âncora, "a" da linha 2 cairia no primeiro "a" (quadro 20); a âncora força a janela a partir de 3 s.
    emission = synthetic_emission(250, {20: "a", 160: "a"})
    lines = align_lines_to_emission(["b", "a"], emission, DICT, anchors={1: 3.0})
    assert lines[1].words[0].start == pytest.approx(160 * FRAME_SEC)


def test_align_lines_falls_back_to_even_distribution():
    # Janela da linha 0: 0,5 s → 1,04 s = 27 quadros. "aaaaaaaaaaaaaaaa" + curingas precisa de
    # 18 tokens + 15 brancos entre "a" repetidos = 33 quadros: não cabe, então divide igualmente.
    emission = synthetic_emission(250, {})
    lines = align_lines_to_emission(["a" * 16 + " b", "c"], emission, DICT, anchors={0: 1.0, 1: 1.04})
    first, second = lines[0].words
    assert first.score == second.score == 0.0
    assert math.isclose(first.start, 0.5) and math.isclose(second.end, 1.04)
    assert math.isclose(first.end, second.start)


def test_make_monotonic():
    lines = [Line([Word("a", 1.0, 2.0)]), Line([Word("b", 1.5, 1.8), Word("c", 3.0, 3.5)])]
    _make_monotonic(lines)
    b = lines[1].words[0]
    assert (b.start, b.end) == (2.0, 2.0)
    assert lines[1].words[1].start == 3.0


# ---------- Fim de linha marcado e voz ativa ----------

def test_build_windows_with_line_end():
    # A linha 0 termina em 15 s; a linha 1 (sem marcação) fica com o resto até a próxima marcação.
    assert build_windows(4, {0: 10.0, 2: 50.0}, 100.0, margin=0.5, ends={0: 15.0}) == [
        Window(0, 1, 9.5, 15.0), Window(1, 2, 15.0, 50.0), Window(2, 4, 49.5, 100.0),
    ]
    assert build_windows(2, {0: 10.0, 1: 20.0}, 100.0, margin=0.5, ends={1: 30.0}) == [
        Window(0, 1, 9.5, 20.0), Window(1, 2, 19.5, 30.0),
    ]


@pytest.mark.parametrize("ends, message", [
    ({1: 30.0}, "fim, mas não de início"),
    ({0: 60.0}, "antes da próxima marcação"),
    ({0: 9.0}, "depois do início"),
])
def test_build_windows_invalid_line_end(ends, message):
    with pytest.raises(ValueError, match=message):
        build_windows(3, {0: 10.0, 2: 50.0}, 100.0, ends=ends)


def activity(n_frames: int, voiced: list[tuple[float, float]]) -> VoiceActivity:
    active = np.zeros(n_frames, dtype=bool)
    for start, end in voiced:
        active[round(start / FRAME_SEC): round(end / FRAME_SEC)] = True
    return VoiceActivity(active)


def test_voice_activity_from_wav():
    # Voz 0–1 s, queda de 0,1 s (preenchida), voz até 2,1 s, silêncio de 2 s, voz 4,1–5,1 s.
    t = np.arange(int(5.1 * SAMPLE_RATE)) / SAMPLE_RATE
    wave = 0.5 * np.sin(2 * np.pi * 220 * t)
    wave[(t >= 1.0) & (t < 1.1)] = 0
    wave[(t >= 2.1) & (t < 4.1)] = 0
    va = VoiceActivity.from_wav(torch.from_numpy(wave[None].astype(np.float32)), int(5.1 / FRAME_SEC))
    assert not va.has_silence(0.5, 1.5)
    assert va.has_silence(2.0, 4.2)
    assert va.voice_end(0.5) == pytest.approx(2.1, abs=0.03)
    assert va.voice_start(4.5) == pytest.approx(4.1, abs=0.03)
    assert va.voice_end(3.0) == pytest.approx(3.0, abs=0.03)  # já em silêncio


def emission_with_weak(n_frames: int, strong: dict[int, str], weak: dict[int, str], weak_prob=0.05) -> torch.Tensor:
    """Como synthetic_emission, mas com tokens "fracos" (mal reconhecidos, como uma vogal arrastada)."""
    probs = torch.full((n_frames, len(DICT)), 1e-4)
    probs[:, DICT["-"]] = 0.6
    probs[:, DICT["*"]] = 0.4
    for frame, char in weak.items():
        probs[frame, DICT[char]] = weak_prob
    for frame, char in strong.items():
        probs[frame] = 1e-4
        probs[frame, DICT[char]] = 1.0
    return (probs / probs.sum(1, keepdim=True)).log()


def test_stray_word_is_brought_back_to_its_line():
    # "a b": "a" em 1 s, com voz até 3 s; o "b" não é reconhecido ali, só aparece fraco em 9,9 s,
    # colado na linha seguinte ("c", 10 s), depois de 7 s de silêncio.
    emission = emission_with_weak(600, strong={50: "a", 500: "c"}, weak={495: "b"})
    voice = activity(600, [(0.8, 3.0), (9.8, 11.0)])
    before = align_lines_to_emission(["a b", "c"], emission, DICT)
    assert before[0].words[1].start == pytest.approx(9.9)
    after = align_lines_to_emission(["a b", "c"], emission, DICT, activity=voice)
    a, b = after[0].words
    assert a.start == pytest.approx(1.0) and 1.0 < b.start < 3.0 and b.end <= 3.0
    assert after[1].words[0].start == pytest.approx(10.0)


def test_real_pause_inside_a_line_is_kept():
    # As duas palavras foram bem reconhecidas: o silêncio entre elas é real.
    emission = synthetic_emission(600, {50: "a", 250: "b", 500: "c"})
    voice = activity(600, [(0.8, 1.5), (4.8, 5.5), (9.8, 11.0)])
    lines = align_lines_to_emission(["a b", "c"], emission, DICT, activity=voice)
    assert lines[0].words[1].start == pytest.approx(5.0)


def test_held_note_extends_last_word():
    emission = synthetic_emission(600, {50: "a", 500: "c"})
    held = align_lines_to_emission(["a", "c"], emission, DICT, activity=activity(600, [(0.9, 3.0), (9.9, 11)]))
    assert held[0].words[0].end == pytest.approx(3.0)
    # Limitada a MAX_HOLD_SEC e ao início da linha seguinte.
    long = align_lines_to_emission(["a", "c"], emission, DICT, activity=activity(600, [(0.9, 11)]))
    assert long[0].words[0].end == pytest.approx(1.02 + MAX_HOLD_SEC)
    close = synthetic_emission(600, {50: "a", 100: "c"})
    capped = align_lines_to_emission(["a", "c"], close, DICT, activity=activity(600, [(0.9, 11)]))
    assert capped[0].words[0].end == pytest.approx(2.0)


def test_marked_line_end_extends_last_word():
    emission = synthetic_emission(600, {50: "a", 500: "c"})
    lines = align_lines_to_emission(["a", "c"], emission, DICT, anchors={0: 0.9, 1: 9.9}, ends={0: 4.0})
    assert lines[0].words[0].end == pytest.approx(4.0)
