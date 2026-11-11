"""Estado da etapa Publicar salvo ao lado do vídeo (onemoresong/publish.py)."""
import shutil
import subprocess

import pytest
from PIL import Image

from onemoresong import cache
from onemoresong.publish import (
    PublishState, cover_path, create_state, extract_cover, load_state, save_state, state_path, texts, thumb_path,
)

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg")


def _video(tmp_path):
    video = tmp_path / "Blood - karaoke.mp4"
    video.write_bytes(b"x")
    return video


def test_paths_sit_next_to_the_video(tmp_path):
    video = _video(tmp_path)
    assert state_path(video).name == "Blood - karaoke.publicar.json"
    assert thumb_path(video).name == "Blood - karaoke.thumb.jpg"
    assert cover_path(video).name == "Blood - karaoke.capa.jpg"


def test_state_roundtrip_and_default_texts(tmp_path):
    video = _video(tmp_path)
    st = create_state(video, "Blood", "Starbenders", audio=None)
    assert st == PublishState(video="Blood - karaoke.mp4", song="Blood", artist="Starbenders")
    t = texts(load_state(video))
    assert t["title"] == "Blood - Starbenders (Karaoke)" and t["title_default"]
    assert t["description"].startswith("One More Song - Karaoke") and t["description_default"]
    assert t["tags"][0] == "blood karaoke" and t["tags_default"]


def test_edited_texts_win_over_defaults(tmp_path):
    video = _video(tmp_path)
    st = create_state(video, "Blood", "Starbenders", audio=None)
    st.title, st.tags = "Meu título", ["a", "b"]
    save_state(st, video)
    t = texts(load_state(video))
    assert t["title"] == "Meu título" and not t["title_default"]
    assert t["tags"] == ["a", "b"] and not t["tags_default"]
    assert t["description_default"]


def test_load_without_state_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_state(_video(tmp_path))


@needs_ffmpeg
def test_extract_cover_without_image_returns_none(tmp_path):
    wav = tmp_path / "som.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=d=1", str(wav)], check=True)
    assert extract_cover(wav, tmp_path / "capa.jpg") is None


@needs_ffmpeg
def test_create_state_keeps_the_embedded_cover(tmp_path):
    art, mp3 = tmp_path / "arte.png", tmp_path / "musica.mp3"
    Image.new("RGB", (300, 200), "blue").save(art)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=d=1", "-i", str(art), "-map", "0",
                    "-map", "1", "-c:a", "libmp3lame", "-c:v", "png", "-disposition:v", "attached_pic", str(mp3)],
                   check=True)
    video = _video(tmp_path)
    st = create_state(video, "Blood", "Starbenders", audio=mp3)
    assert st.cover == cover_path(video).name
    with Image.open(cover_path(video)) as im:
        assert im.size == (200, 200)             # cortada em quadrado


def test_clear_output_also_removes_publish_files(tmp_path):
    out = tmp_path / "output"
    out.mkdir()
    for name in ("x - karaoke.mp4", "x - karaoke.publicar.json", "x - karaoke.thumb.jpg", "x - karaoke.capa.jpg"):
        (out / name).write_bytes(b"1")
    (out / "outra.json").write_text("manter")
    cache.clear_output(out)
    assert sorted(p.name for p in out.iterdir()) == ["outra.json"]
