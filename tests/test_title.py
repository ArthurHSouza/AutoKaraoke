"""Título no começo do vídeo: quando aparece, quanto tempo e quando é preciso acrescentar tempo."""
import re
import shutil
import subprocess

import numpy as np
import pysubs2
import pytest

from autokaraoke import pipeline, render
from autokaraoke.config import KaraokeOptions
from autokaraoke.lyrics import TimedLyrics
from autokaraoke.render import probe_duration, render_video
from autokaraoke.subtitles import (
    ARTIST_STYLE, COUNTDOWN_STYLE, STYLE, TITLE_MAX, TITLE_SHOW, TITLE_STYLE, TitlePlan, audio_offset, build_ass,
    plan_title,
)
from autokaraoke.timing import Line, Word

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg")
TITLED = KaraokeOptions(title="Time Stops", artist="Starbenders")


def song(first_word: float) -> list[Line]:
    return [Line([Word("um", first_word, first_word + 1)]), Line([Word("dois", first_word + 1.5, first_word + 2.5)])]


def events(tmp_path, lines, opts=TITLED):
    return pysubs2.load(str(build_ass(lines, opts, tmp_path / "t.ass"))).events


def test_no_title_changes_nothing(tmp_path):
    lines = song(1.0)
    assert plan_title(lines, KaraokeOptions()) is None and audio_offset(lines, KaraokeOptions()) == 0
    styles = {e.style for e in events(tmp_path, lines, KaraokeOptions())}
    assert styles == {STYLE}


def test_long_intro_shows_title_without_adding_time(tmp_path):
    # Primeira palavra em 20 s: contagem "• • •" de 17 a 20 s; título de 0 a 6 s (máximo), sem atraso.
    lines = song(20.0)
    assert plan_title(lines, TITLED) == TitlePlan(0.0, TITLE_MAX)
    evs = events(tmp_path, lines)
    title = [e for e in evs if e.style == TITLE_STYLE][0]
    assert (title.start, title.end) == (0, 6000) and "Time Stops" in title.text and "\\fad(" in title.text
    assert [e for e in evs if e.style == ARTIST_STYLE][0].plaintext == "Starbenders"
    assert min(e.start for e in evs if e.style == STYLE) == 17000          # letra no lugar de sempre


def test_medium_intro_title_ends_before_lyrics(tmp_path):
    # Primeira palavra em 4 s: a linha aparece em 1 s (3 s antes)... introdução de 1 s não basta.
    # Primeira palavra em 7 s: linha aparece em 4 s; contagem em 4 s -> título de 0 a 3,7 s, sem atraso.
    plan = plan_title(song(7.0), TITLED)
    assert plan.offset == 0.0 and plan.end == pytest.approx(3.7)


def test_short_intro_adds_time_before_the_music(tmp_path):
    # Canto em 1 s: a linha aparece em 0 s. Acrescenta 4,3 s -> título de 0 a 4 s, letra em 4,3 s.
    lines = song(1.0)
    plan = plan_title(lines, TITLED)
    assert plan == TitlePlan(4.3, TITLE_SHOW) and audio_offset(lines, TITLED) == 4.3
    evs = events(tmp_path, lines)
    karaoke = sorted((e for e in evs if e.style == STYLE), key=lambda e: e.start)
    assert karaoke[0].start == 4300                                          # tudo deslocado 4,3 s
    delay = int(re.search(r"\\k(\d+)", karaoke[0].text).group(1))
    assert karaoke[0].start + delay * 10 == 5300                            # "um": 1,0 s + 4,3 s
    assert not [e for e in evs if e.style == COUNTDOWN_STYLE]               # tempo acrescentado não gera contagem
    title = [e for e in evs if e.style == TITLE_STYLE][0]
    assert title.end <= karaoke[0].start


def test_only_artist_or_only_title(tmp_path):
    only_artist = [e for e in events(tmp_path, song(20.0), KaraokeOptions(artist="Starbenders"))
                   if e.style in (TITLE_STYLE, ARTIST_STYLE)]
    assert [(e.style, e.plaintext) for e in only_artist] == [(TITLE_STYLE, "Starbenders")]
    only_title = [e for e in events(tmp_path, song(20.0), KaraokeOptions(title="Blood"))
                  if e.style in (TITLE_STYLE, ARTIST_STYLE)]
    assert [(e.style, e.plaintext) for e in only_title] == [(TITLE_STYLE, "Blood")]
    assert "\\pos(960,540)" in only_title[0].text                          # sozinho: centro da tela


def test_title_styles_follow_user_options(tmp_path):
    opts = KaraokeOptions(title="{\\b0}Long title " * 6, artist="Artista", font_size=100,
                          highlight_color="#FF0000", text_color="#00FF00")
    path = build_ass(song(20.0), opts, tmp_path / "t.ass")
    subs = pysubs2.load(str(path))
    assert subs.styles[TITLE_STYLE].fontsize == 160 and subs.styles[ARTIST_STYLE].fontsize == 80
    assert subs.styles[TITLE_STYLE].primarycolor == pysubs2.Color(255, 0, 0, 0)
    assert subs.styles[ARTIST_STYLE].primarycolor == pysubs2.Color(0, 255, 0, 0)
    title = [e for e in subs.events if e.style == TITLE_STYLE][0]
    assert "\\fscx" in title.text and "\\b0" not in title.text               # reduzido para caber, texto escapado


def decode_audio(path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(float) / 32768


@needs_ffmpeg
def test_render_audio_delay_adds_silence(tmp_path, monkeypatch):
    monkeypatch.setattr(render, "ENCODERS", [e for e in render.ENCODERS if e[0] == "libx264"])
    audio = tmp_path / "i.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    "-ac", "2", str(audio)], check=True)
    opts = KaraokeOptions(resolution="1280x720")
    ass = build_ass(song(0.5), opts, tmp_path / "t.ass")
    out = render_video(audio, ass, opts, tmp_path / "o.mp4", audio_delay=1.5)
    assert probe_duration(out) == pytest.approx(3.5, abs=0.15)
    samples = decode_audio(out)
    rms = lambda a, b: np.sqrt(np.mean(samples[int(a * 8000): int(b * 8000)] ** 2))
    assert rms(0.1, 1.3) < 0.001 and rms(1.8, 3.2) > 0.05                   # silêncio, depois o instrumental


@needs_ffmpeg
def test_pipeline_with_title_shifts_audio_and_lyrics(tmp_path, monkeypatch):
    from autokaraoke.separation import Stems

    instrumental = tmp_path / "instrumental.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=2", str(instrumental)],
                   check=True)
    song_file = tmp_path / "Musica.mp3"
    song_file.write_bytes(b"x")
    monkeypatch.setattr(pipeline, "separate", lambda a, d: Stems(tmp_path / "v.wav", instrumental))
    monkeypatch.setattr(pipeline, "cache_dir_for", lambda p: tmp_path / "cache")
    monkeypatch.setattr(pipeline, "get_timed_lyrics",
                        lambda *a, **k: TimedLyrics([Line([Word("Olá", 0.4, 1.2, 0.9)])], "alignment"))
    monkeypatch.setattr(render, "ENCODERS", [e for e in render.ENCODERS if e[0] == "libx264"])
    opts = KaraokeOptions(title="Música", artist="Banda", resolution="1280x720")
    result = pipeline.run(song_file, opts, output_dir=tmp_path / "out")
    offset = audio_offset(result.lyrics.lines, opts)
    assert offset > 0
    assert probe_duration(result.video) == pytest.approx(2 + offset, abs=0.15)


@pytest.mark.parametrize("first_word", [0.0, 0.3, 1.0, 2.0, 3.0, 3.4, 3.5, 4.0, 5.0, 6.0, 6.5, 7.0, 10.0, 30.0])
def test_title_never_overlaps_lyrics(tmp_path, first_word):
    lines = song(first_word)
    plan = plan_title(lines, TITLED)
    evs = events(tmp_path, lines)
    title = [e for e in evs if e.style == TITLE_STYLE][0]
    others = [e for e in evs if e.style in (STYLE, COUNTDOWN_STYLE)]
    assert title.end - title.start >= 3000                                  # sempre dá para ler
    assert min(e.start for e in others) >= title.end + 300 - 10             # respiro de 0,3 s (± arredondamento)
    karaoke = sorted((e for e in evs if e.style == STYLE), key=lambda e: e.start)
    delay = int(re.search(r"\\k(\d+)", karaoke[0].text).group(1)) if "\\k" in karaoke[0].text.split("\\kf")[0] else 0
    assert karaoke[0].start + delay * 10 == pytest.approx((first_word + plan.offset) * 1000, abs=10)
