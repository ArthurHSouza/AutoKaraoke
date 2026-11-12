from pathlib import Path

import json

import numpy as np
import pytest

from onemoresong import paths
from onemoresong.lyrics import clean_lyrics, get_timed_lyrics, quality, timed, transcribe
from onemoresong.lyrics.timed import _cache_key
from onemoresong.timing import Line, Word, lines_from_json, lines_to_json

GENIUS_PASTE = """Look at what you'rе doing
In the name of

Vodou sciencе
You might also like
Underneath Your Tree
Demob Happy
Autoportrait
Demob Happy
Dream Soda
Demob Happy
Look at what you're doing, in the name of
"""


def test_clean_removes_recommendations_and_homoglyphs():
    assert clean_lyrics(GENIUS_PASTE) == [
        "Look at what you're doing",
        "In the name of",
        "Vodou science",
        "Look at what you're doing, in the name of",
    ]


def test_clean_test_song_file():
    lines = clean_lyrics(open(paths.PROJECT_ROOT / "samples" / "MusicTest.lyrics.txt", encoding="utf-8").read())
    assert len(lines) == 33
    assert all("е" not in line for line in lines)
    assert lines[0] == "Once upon a time I knew"
    assert lines[15] == "Vodou science"


def test_clean_keeps_real_cyrillic_and_greek():
    assert clean_lyrics("Привет мир\nΚαλημέρα") == ["Привет мир", "Καλημέρα"]


def test_clean_genius_header_tags_and_embed():
    text = "42 Contributors\nTime Stops Lyrics\n[Verse 1]\nMy breath betrays my body\n\n[Chorus]\nTime stops12Embed"
    assert clean_lyrics(text) == ["My breath betrays my body", "Time stops"]


def test_clean_glued_recommendation_prefix():
    assert clean_lyrics("Line one\nYou might also likeLine two") == ["Line one", "Line two"]


def test_clean_keeps_unrelated_block_after_you_might_also_like():
    # Sem o padrão (título, artista) x3, só a linha "You might also like" sai.
    text = "You might also like\nA\nB\nC\nD\nE\nF"
    assert clean_lyrics(text) == ["A", "B", "C", "D", "E", "F"]


def test_clean_normalizes_whitespace_and_crlf():
    assert clean_lyrics("  a   b \r\n\r\n c\td ") == ["a b", "c d"]


def _words(spec: str) -> list[Word]:
    """'texto início fim; ...' -> palavras com confiança 1."""
    out = []
    for item in spec.split(";"):
        text, start, end = item.split()
        out.append(Word(text, float(start), float(end), 1.0))
    return out


# Palavras reais da transcrição de Starbenders - Time Stops (tempos do Whisper).
STARBENDERS_WORDS = _words(
    "My 9.14 9.24; breath 9.24 10.36; betrays 10.36 12.74; my 12.74 13.12; body 13.12 14.98;"
    "Mutiny 17.57 17.76; within 18.59 19.02; my 19.02 20.74; chest 20.74 21.72;"
    "Got 22.14 22.72; chills 22.72 23.70; running 23.70 25.72; through 25.72 27.42; me 27.42 28.42;"
    "My 30.18 30.28; mind 30.28 31.44; doth 33.18 33.68; protest 33.68 35.00;"
    "Heart, 35.00 36.10; don't 36.34 37.74; fail 38.85 38.98; me 38.98 40.54; now 40.54 40.96;"
    "Time 51.23 51.46; stops 51.46 52.14; without 52.14 53.94; you 53.94 55.20; here 55.20 56.28;"
    "I'm 59.04 59.62; lost 59.62 60.08; until 61.47 61.78; you're 61.78 63.24; near 63.24 63.81"
)


def test_group_words_into_lines_follows_verses():
    lines = [line.text for line in transcribe.group_words_into_lines(STARBENDERS_WORDS)]
    assert lines == [
        "My breath betrays my body",
        "Mutiny within my chest",
        "Got chills running through me",
        "My mind doth protest",
        "Heart, don't fail me now",
        "Time stops without you here",
        "I'm lost until you're near",
    ]


def test_group_words_splits_long_line_at_best_point():
    words = _words(
        "one 0 0.5; two 0.5 1; three 1 1.5; four 1.5 2; five, 2 2.5; six 2.5 3; seven 3 3.5;"
        "eight 3.6 4; nine 4 4.5; ten 4.5 5; eleven 5 5.5; twelve 5.5 6"
    )
    # 63 caracteres sem pausas grandes nem maiúsculas: a vírgula vence o ponto mais equilibrado.
    lines = [line.text for line in transcribe.group_words_into_lines(words, max_chars=42)]
    assert lines == ["one two three four five,", "six seven eight nine ten eleven twelve"]
    assert all(len(line) <= 42 for line in lines)


def test_group_words_hard_break_and_sentence_end():
    words = _words("hello 0 0.5; there. 0.5 1; and 1.1 1.5; more 1.5 2; after 6 6.5; gap 6.5 7")
    lines = [line.text for line in transcribe.group_words_into_lines(words)]
    assert lines == ["hello there.", "and more", "after gap"]


def test_hallucination_segments_are_dropped():
    assert transcribe._is_hallucination(_words("Thank 1 2; you. 2 3"))
    assert transcribe._is_hallucination(_words("Дякую 1 2; за 2 3; перегляд! 3 4"))
    assert not transcribe._is_hallucination(_words("Thank 1 2; you 2 3; for 3 4; loving 4 5; me 5 6"))


def test_assess_quality():
    good_ctc = [Line([Word("a", 0, 1, 0.3)])] * 3
    bad_ctc = [Line([Word("a", 0, 1, 0.05)])] * 3
    assert quality.assess_quality(good_ctc, used_lyrics=True) is None
    assert "sincronização assistida" in quality.assess_quality(bad_ctc, used_lyrics=True)
    good_auto = [Line([Word("a", 0, 1, 0.9)])]
    assert quality.assess_quality(good_auto, used_lyrics=False, language_prob=0.95, coverage=0.8) is None
    assert "confiança baixa" in quality.assess_quality([Line([Word("a", 0, 1, 0.2)])], used_lyrics=False)
    # Alucinação em ucraniano na música 1: confiança alta, mas idioma incerto e pouca cobertura.
    assert "idioma" in quality.assess_quality(good_auto, used_lyrics=False, language_prob=0.4, coverage=0.8)
    assert "sem letra" in quality.assess_quality(good_auto, used_lyrics=False, language_prob=0.95, coverage=0.12)


def test_vocal_activity_and_coverage(tmp_path):
    import soundfile as sf

    sr = 8000
    t = np.arange(sr * 4) / sr
    audio = np.zeros_like(t)
    audio[sr: 3 * sr] = 0.5 * np.sin(2 * np.pi * 440 * t[sr: 3 * sr])  # voz de 1 s a 3 s
    sf.write(tmp_path / "v.wav", audio, sr)
    active = quality.vocal_activity(tmp_path / "v.wav")
    assert active.shape == (40,)
    assert active[10:30].all() and not active[:10].any() and not active[30:].any()
    assert quality.lyric_coverage([Line([Word("x", 1.0, 2.0)])], active) == pytest.approx(11 / 20)
    assert quality.lyric_coverage([], np.zeros(5, bool)) == 1.0


def test_line_properties_and_json_roundtrip():
    line = Line([Word("Hello", 1.0, 1.5, 0.9), Word("world", 1.6, 2.0, 0.5)])
    assert line.text == "Hello world"
    assert (line.start, line.end) == (1.0, 2.0)
    assert line.score == pytest.approx(0.7)
    assert lines_from_json(json.loads(json.dumps(lines_to_json([line])))) == [line]


def test_cache_key_changes_with_inputs():
    base = _cache_key(["a"], None, None)
    assert base == _cache_key(["a"], None, None)
    assert base != _cache_key(["b"], None, None)
    assert base != _cache_key(["a"], "en", None)
    assert base != _cache_key(["a"], None, {0: 1.0})
    assert base != _cache_key(["a"], None, None, ["/x/vocals.wav", 10, 1])
    marked = _cache_key(["a"], None, {0: 1.0})
    assert marked != _cache_key(["a"], None, {0: 1.0}, ends={0: 3.0})


def test_get_timed_lyrics_cache_separates_audio_files(tmp_path, monkeypatch):
    # Mesma pasta de cache, mesmos parâmetros, vozes diferentes: não pode reaproveitar.
    a, b = tmp_path / "a.wav", tmp_path / "b.wav"
    a.write_bytes(b"a")
    b.write_bytes(b"bb")
    monkeypatch.setattr(timed, "transcribe_lyrics",
                        lambda v, lang: ([Line([Word(Path(v).stem, 0, 1, 0.9)])], "en", 0.95))
    monkeypatch.setattr(timed, "vocal_activity", lambda v: np.ones(10, bool))
    assert get_timed_lyrics(a, tmp_path).lines[0].text == "a"
    assert get_timed_lyrics(b, tmp_path).lines[0].text == "b"


def test_get_timed_lyrics_transcription_result(tmp_path, monkeypatch):
    monkeypatch.setattr(timed, "transcribe_lyrics",
                        lambda v, lang: ([Line([Word("Дякую.", 0, 1, 0.9)])], "uk", 0.4))
    monkeypatch.setattr(timed, "vocal_activity", lambda v: np.ones(100, bool))
    result = get_timed_lyrics("v.wav", tmp_path)
    assert (result.mode, result.language, result.language_prob) == ("transcription", "uk", 0.4)
    assert result.coverage == pytest.approx(0.11)
    assert "idioma" in result.warning
    assert get_timed_lyrics("v.wav", tmp_path) == result  # recarregado do cache, com os metadados


def test_get_timed_lyrics_uses_cache(tmp_path, monkeypatch):
    calls = []

    def fake_align(vocals, lines, anchors, ends=None):
        calls.append((lines, anchors))
        return [Line([Word(w, i, i + 0.5, 1.0) for i, w in enumerate(l.split())]) for l in lines]

    from onemoresong.lyrics import align
    monkeypatch.setattr(align, "align_lyrics", fake_align)
    first = get_timed_lyrics("v.wav", tmp_path, lyrics="Hello world\n\nBye", anchors={1: 3.0})
    second = get_timed_lyrics("v.wav", tmp_path, lyrics="Hello world\n\nBye", anchors={1: 3.0})
    assert first == second
    assert first.mode == "alignment" and first.warning is None
    assert calls == [(["Hello world", "Bye"], {1: 3.0})]


def test_get_timed_lyrics_validation(tmp_path):
    with pytest.raises(ValueError, match="exigem a letra"):
        get_timed_lyrics("v.wav", tmp_path, anchors={0: 1.0})
    with pytest.raises(ValueError, match="vazia"):
        get_timed_lyrics("v.wav", tmp_path, lyrics="[Chorus]\n\n")


def test_get_timed_lyrics_transcription_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(timed, "transcribe_lyrics", lambda v, lang: ([], "en", 0.9))
    with pytest.raises(ValueError, match="Cole a letra"):
        get_timed_lyrics("v.wav", tmp_path)
