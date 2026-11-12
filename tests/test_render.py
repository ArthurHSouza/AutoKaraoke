import json
import os
import subprocess

import numpy as np
import pytest

from onemoresong import render
from onemoresong.config import KaraokeOptions
from onemoresong.ass import build_ass
from onemoresong.media import probe_duration
from onemoresong.render import escape_filter_value, render_video
from onemoresong.timing import Line, Word

from helpers import needs_ffmpeg

# Pasta com os caracteres que o FFmpeg exige escapar. O ":" não pode em nome de pasta no Windows, mas
# lá o caminho já tem um (C:\...), então o escape dele é testado do mesmo jeito.
WEIRD_DIR = "Don't Stop, Live [2020]; teste" if os.name == "nt" else "Don't Stop: Live, [2020]; teste"
LIBX264 = [e for e in render.ENCODERS if e[0] == "libx264"]


@pytest.mark.parametrize("value, expected", [
    ("/tmp/a.ass", "/tmp/a.ass"),
    ("/tmp/a:b.ass", "/tmp/a\\\\:b.ass"),
    ("/tmp/it's.ass", "/tmp/it\\\\\\'s.ass"),
    ("/tmp/[x],y;z", "/tmp/\\[x\\]\\,y\\;z"),
])
def test_escape_filter_value(value, expected):
    assert escape_filter_value(value) == expected


@pytest.fixture
def media(tmp_path):
    """Pasta com nome difícil contendo um instrumental de 2,5 s e uma legenda de 2 palavras."""
    folder = tmp_path / WEIRD_DIR
    folder.mkdir()
    audio = folder / "instrumental.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2.5",
                    "-ac", "2", "-ar", "44100", str(audio)], check=True)
    opts = KaraokeOptions(background_color="#204080", resolution="1280x720")
    ass = build_ass([Line([Word("Olá", 0.5, 1.0), Word("mundo", 1.0, 1.8)])], opts, folder / "legenda.ass")
    return folder, audio, ass, opts


def ffprobe(path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,codec_name,width,height,pix_fmt",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def frame_at(path, seconds, size=(1280, 720)) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(seconds), "-i", str(path), "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(size[1], size[0], 3)


@needs_ffmpeg
def test_render_with_special_characters_in_path(media, monkeypatch):
    folder, audio, ass, opts = media
    monkeypatch.setattr(render, "ENCODERS", LIBX264)  # resultado determinístico, sem depender da GPU
    out = render_video(audio, ass, opts, folder / "saída final.mp4")
    info = ffprobe(out)
    streams = {s["codec_type"]: s for s in info["streams"]}
    assert streams["video"]["codec_name"] == "h264"
    assert (streams["video"]["width"], streams["video"]["height"]) == (1280, 720)
    assert streams["video"]["pix_fmt"] == "yuv420p"
    assert streams["audio"]["codec_name"] == "aac"
    assert float(info["format"]["duration"]) == pytest.approx(2.5, abs=0.1)

    frame = frame_at(out, 1.2)
    assert np.abs(frame[10, 10].astype(int) - [0x20, 0x40, 0x80]).max() <= 6   # canto: cor de fundo
    text_rows = (np.abs(frame.astype(int) - [0x20, 0x40, 0x80]).max(axis=2) > 60).any(axis=1)
    assert text_rows.any()                                                     # a legenda foi desenhada


@needs_ffmpeg
def test_progress_reaches_one(media, monkeypatch):
    folder, audio, ass, opts = media
    monkeypatch.setattr(render, "ENCODERS", LIBX264)
    values = []
    render_video(audio, ass, opts, folder / "p.mp4", progress=values.append)
    assert values[-1] == 1.0
    assert values == sorted(values)


@needs_ffmpeg
def test_falls_back_to_next_encoder(media, monkeypatch):
    folder, audio, ass, opts = media
    monkeypatch.setattr(render, "ENCODERS", [("quebrado", ["-c:v", "codec_que_nao_existe"]), *LIBX264])
    out = render_video(audio, ass, opts, folder / "f.mp4")
    assert ffprobe(out)["streams"][0]["codec_name"] == "h264"


@needs_ffmpeg
def test_all_encoders_fail(media, monkeypatch):
    folder, audio, ass, opts = media
    monkeypatch.setattr(render, "ENCODERS", [("quebrado", ["-c:v", "codec_que_nao_existe"])])
    with pytest.raises(RuntimeError, match="quebrado"):
        render_video(audio, ass, opts, folder / "x.mp4")
    assert not (folder / "x.mp4").exists()


@needs_ffmpeg
def test_probe_duration(media):
    _, audio, _, _ = media
    assert probe_duration(audio) == pytest.approx(2.5, abs=0.01)
