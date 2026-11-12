import subprocess

import numpy as np
import pytest
from PIL import Image

from onemoresong import pipeline, render
from onemoresong.config import KaraokeOptions
from onemoresong.lyrics import TimedLyrics
from onemoresong.audio.separation import Stems
from onemoresong.timing import Line, Word

from helpers import needs_ffmpeg, render_frame


@pytest.mark.parametrize("name, expected", [
    ("Starbenders - Time Stops.mp3", "Starbenders - Time Stops"),
    ('ACDC: "Back" in Black?.mp3', "ACDC_ _Back_ in Black_"),
    ("Coração.mp3", "Coração"),
    ("....mp3", "musica"),
])
def test_safe_stem(name, expected):
    assert pipeline.safe_stem(name) == expected


def test_safe_filename_replaces_every_forbidden_char():
    assert pipeline.safe_filename('AC\\DC: a/b*?"<>|.') == "AC_DC_ a_b______"
    assert pipeline.safe_filename(" . ") == "arquivo"


@needs_ffmpeg
def test_run_end_to_end_with_fake_models(tmp_path, monkeypatch):
    """Fluxo completo (legenda e vídeo de verdade) com a separação e a letra simuladas."""
    song = tmp_path / "Minha Música.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=2", str(song)], check=True)
    instrumental = tmp_path / "instrumental.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=2", str(instrumental)], check=True)

    calls = {}

    def fake_separate(audio, cache_dir):
        calls["separate"] = audio
        return Stems(vocals=tmp_path / "vocals.wav", instrumental=instrumental)

    def fake_lyrics(vocals, cache_dir, lyrics=None, language=None, anchors=None, ends=None):
        calls["lyrics"] = (lyrics, language, anchors)
        return TimedLyrics([Line([Word("Olá", 0.3, 0.8, 0.9), Word("mundo", 0.8, 1.5, 0.9)])], "alignment")

    monkeypatch.setattr(pipeline, "separate", fake_separate)
    monkeypatch.setattr(pipeline, "get_timed_lyrics", fake_lyrics)
    monkeypatch.setattr(pipeline, "cache_dir_for", lambda p: tmp_path / "cache")
    monkeypatch.setattr(render, "ENCODERS", [e for e in render.ENCODERS if e[0] == "libx264"])

    steps = []
    opts = KaraokeOptions(lyrics="Olá mundo", language="pt", resolution="1280x720")
    result = pipeline.run(song, opts, anchors={0: 0.3}, progress=lambda f, d: steps.append((f, d)),
                          output_dir=tmp_path / "out")

    assert result.video == tmp_path / "out" / "Minha Música - karaoke.mp4" and result.video.is_file()
    assert result.subtitles.suffix == ".ass" and "Olá" in result.subtitles.read_text(encoding="utf-8")
    assert calls["lyrics"] == ("Olá mundo", "pt", {0: 0.3})
    fractions = [f for f, _ in steps]
    assert fractions == sorted(fractions) and fractions[0] == 0.0 and fractions[-1] == 1.0
    assert [d for _, d in steps][:4] == [pipeline.STAGE_LABELS[s] for s in pipeline.STAGES]


def test_run_missing_file(tmp_path):
    with pytest.raises(ValueError, match="não encontrado"):
        pipeline.run(tmp_path / "nada.mp3", KaraokeOptions())


@needs_ffmpeg
def test_frame_uses_chosen_colors(tmp_path):
    opts = KaraokeOptions(background_color="#102030", text_color="#FFFFFF", highlight_color="#FF0000",
                          outline_color="#00FF00", outline_width=6, resolution="1280x720")
    image = np.asarray(Image.open(render_frame(opts, tmp_path / "p.png")).convert("RGB")).astype(int)
    assert image.shape == (720, 1280, 3)
    assert np.abs(image[5, 5] - [0x10, 0x20, 0x30]).max() <= 3                      # fundo
    near = lambda rgb: (np.abs(image - rgb).max(axis=2) < 40).sum()
    assert near([255, 0, 0]) > 500       # parte já cantada (destaque)
    assert near([255, 255, 255]) > 500   # parte ainda não cantada
    assert near([0, 255, 0]) > 500       # outline
