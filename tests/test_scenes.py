"""Cenas da legenda: marca One More Song, marca d'água, estilos do título, adornos e tela final."""
import re
import shutil
import subprocess

import numpy as np
import pysubs2
import pytest

from onemoresong.config import KaraokeOptions
from onemoresong.fonts import FONT_DIR
from onemoresong.render import escape_filter_value
from onemoresong.scenes import BRAND, BRAND_SECONDS, BRAND_STYLE, logo_drawing
from onemoresong.subtitles import ARTIST_STYLE, TITLE_STYLE, build_ass, plan_outro, plan_title
from onemoresong.timing import Line, Word

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg")
LINES = [Line([Word("Acendo", 20.0, 20.6), Word("a", 20.6, 20.8), Word("luz", 20.8, 21.4)]),
         Line([Word("devagar", 23.0, 24.0)])]
MUSIC = 30.0


def load(tmp_path, opts, **kw):
    return pysubs2.load(str(build_ass(LINES, opts, tmp_path / "c.ass", **kw)))


def test_invalid_title_style_and_adornment():
    with pytest.raises(ValueError, match="Animação do título"):
        KaraokeOptions(title_style="girando")
    with pytest.raises(ValueError, match="Adorno da tela final"):
        KaraokeOptions(outro_adornment="fogos")


def test_logo_drawing_has_the_requested_height_and_no_negative_points():
    numbers = [int(n) for n in re.findall(r"-?\d+", logo_drawing(100))]
    assert min(numbers) == 0                       # o libass alinha a partir do (0, 0)
    assert max(numbers[1::2]) == 400               # \p3: quartos de pixel -> 100 px de altura
    assert logo_drawing(100).startswith("m ")


def test_every_video_opens_with_the_brand_and_keeps_a_watermark(tmp_path):
    subs = load(tmp_path, KaraokeOptions(), music_duration=MUSIC)
    brand = [e for e in subs.events if e.style == BRAND_STYLE and BRAND in e.plaintext]
    assert brand[0].start == 0 and "\\kf" in brand[0].text               # o nome se pinta como karaokê
    assert any(e.start == 1650 and "\\move(" in e.text for e in brand)   # vai para o canto
    watermark = [e for e in brand if e.start == round(BRAND_SECONDS * 1000)]
    assert watermark and watermark[0].end == MUSIC * 1000                # até o fim da música
    assert "\\fscx30" in watermark[0].text and "\\alpha&H73&" in watermark[0].text


def test_brand_can_be_left_out(tmp_path):
    subs = load(tmp_path, KaraokeOptions(), music_duration=MUSIC, brand=False)
    assert not [e for e in subs.events if BRAND in e.plaintext]


@pytest.mark.parametrize("style, marker", [
    ("cinema", "\\fsp"), ("karaoke", "\\kf140"), ("maquina", "\\t("), ("show", "\\fscx50"),
])
def test_title_styles(tmp_path, style, marker):
    subs = load(tmp_path, KaraokeOptions(title="Luz", artist="Banda", title_style=style), music_duration=MUSIC)
    title = [e for e in subs.events if e.style == TITLE_STYLE][0]
    assert title.start == round(BRAND_SECONDS * 1000)                    # depois da marca
    assert marker in title.text and title.plaintext == "Luz"
    if style == "maquina":
        assert title.text.count("\\alpha&HFF&\\t(") == 3                 # uma letra de cada vez
    artist = [e for e in subs.events if e.style == ARTIST_STYLE][0]
    assert "\\move(" in artist.text                                      # o artista sobe


def test_show_style_draws_two_sets_of_bulbs(tmp_path):
    subs = load(tmp_path, KaraokeOptions(title="Luz", title_style="show"), music_duration=MUSIC)
    bulbs = [e for e in subs.events if "\\1c&H8AE5FF&" in e.text]
    assert len(bulbs) == 2 and all("\\p3" in e.text for e in bulbs)


@pytest.mark.parametrize("adorn, check", [
    ("sublinhado", lambda evs: sum("\\fscx0\\t(" in e.text for e in evs) == 1 and sum("\\fscx170" in e.text for e in evs) == 0),
    ("moldura", lambda evs: any("\\clip(" in e.text and "\\p3" in e.text for e in evs)),
    ("notas", lambda evs: len([e for e in evs if "\\frz10" in e.text]) >= 6),
    ("none", lambda evs: not any("\\clip(" in e.text or "\\frz10" in e.text for e in evs)),
])
def test_title_adornments(tmp_path, adorn, check):
    subs = load(tmp_path, KaraokeOptions(title="Luz", title_adornment=adorn), music_duration=MUSIC)
    assert check(subs.events)


def test_outro_without_title_shows_the_brand_and_the_question(tmp_path):
    opts = KaraokeOptions(outro=True)
    plan = plan_outro(LINES, opts, MUSIC)
    subs = load(tmp_path, opts, music_duration=MUSIC)
    question = [e for e in subs.events if e.plaintext == "Mais uma?"]
    assert question and question[0].start == round(plan.start * 1000) and "\\kf100" in question[0].text
    assert not [e for e in subs.events if e.style == TITLE_STYLE]
    # a marca d'água some quando a tela final começa (ela já mostra a marca grande)
    watermark = [e for e in subs.events if e.style == BRAND_STYLE and e.start == round(BRAND_SECONDS * 1000)]
    assert watermark[0].end == round(plan.start * 1000)
    # escurece no fim
    assert any("\\1c&H000000&" in e.text and e.end == round(plan.end * 1000) for e in subs.events)


def test_outro_title_uses_its_own_style(tmp_path):
    opts = KaraokeOptions(title="Luz", outro=True, title_style="cinema", outro_style="karaoke")
    subs = load(tmp_path, opts, music_duration=MUSIC)
    titles = sorted((e for e in subs.events if e.style == TITLE_STYLE), key=lambda e: e.start)
    assert "\\kf140" not in titles[0].text and "\\kf140" in titles[-1].text
    assert "\\fad(" not in titles[-1].text                               # a tela final não some antes do fim


def frame_at(tmp_path, opts, t, name):
    ass = build_ass(LINES, opts, tmp_path / f"{name}.ass", music_duration=MUSIC)
    png = tmp_path / f"{name}.png"
    w, h = opts.size
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x404040:s={w}x{h}:r=30:d={t + 0.2}",
                    "-vf", f"ass={escape_filter_value(str(ass))}:fontsdir={escape_filter_value(str(FONT_DIR))}",
                    "-ss", str(t), "-frames:v", "1", str(png)], check=True)
    from PIL import Image
    return np.asarray(Image.open(png).convert("RGB")).astype(int)


@needs_ffmpeg
def test_brand_frames_drawn_by_libass(tmp_path):
    opts = KaraokeOptions(resolution="1280x720")
    middle = frame_at(tmp_path, opts, 1.2, "meio")
    yellow = (middle[..., 0] > 200) & (middle[..., 1] > 170) & (middle[..., 2] < 80)
    assert yellow[300:420].any()                                         # "ONE MORE SONG" pintado, no centro
    later = frame_at(tmp_path, opts, 10.0, "canto")
    bright = later.max(axis=2) > 150
    assert bright[620:, 1000:].any() and not bright[:500].any()          # só a marca d'água, no canto


@pytest.mark.parametrize("corner, left_side, top_side", [
    ("bottom-right", False, False), ("bottom-left", True, False), ("top-right", False, True), ("top-left", True, True),
])
def test_watermark_goes_to_the_chosen_corner(tmp_path, corner, left_side, top_side):
    opts = KaraokeOptions(brand_corner=corner, resolution="1280x720")
    subs = load(tmp_path, opts, music_duration=MUSIC)
    mark = [e for e in subs.events if e.style == BRAND_STYLE and e.start == round(BRAND_SECONDS * 1000)][0]
    x, y = map(int, re.search(r"\\pos\((\d+),(\d+)\)", mark.text).groups())
    assert (x < 640) == left_side and (y < 360) == top_side


def test_brand_colors(tmp_path):
    opts = KaraokeOptions(brand_color="#112233", brand_accent="#FF0000", outro=True)
    subs = load(tmp_path, opts, music_duration=MUSIC)
    intro = [e for e in subs.events if e.style == BRAND_STYLE and e.start == 0][0]
    assert "\\1c&H0000FF&" in intro.text and "\\2c&H332211&" in intro.text   # pinta de vermelho sobre a cor da marca
    question = [e for e in subs.events if e.plaintext == "Mais uma?"][0]
    assert "\\1c&H0000FF&" in question.text
    with pytest.raises(ValueError, match="Canto da marca"):
        KaraokeOptions(brand_corner="meio")


@pytest.mark.parametrize("side, box", [
    ("bottom", (0, 590, 1280, 130)), ("top", (0, 0, 1280, 130)), ("left", (0, 0, 154, 720)), ("right", (1126, 0, 154, 720)),
])
def test_visualizer_position(side, box):
    from onemoresong.render import visualizer_box, visualizer_filters
    opts = KaraokeOptions(visualizer="bars", visualizer_position=side, resolution="1280x720")
    assert visualizer_box(opts) == box
    chain = ";".join(visualizer_filters(opts, "a", "v"))
    assert ("transpose" in chain) == (side in ("left", "right"))
    with pytest.raises(ValueError, match="Posição do visualizador"):
        KaraokeOptions(visualizer_position="diagonal")


def test_visualizer_auto_avoids_the_lyrics():
    from onemoresong.render import visualizer_side
    assert visualizer_side(KaraokeOptions()) == "bottom"
    assert visualizer_side(KaraokeOptions(position="bottom")) == "top"


@needs_ffmpeg
@pytest.mark.parametrize("side", ["left", "right"])
def test_side_visualizer_renders(tmp_path, side, monkeypatch):
    from onemoresong import render
    monkeypatch.setattr(render, "ENCODERS", [e for e in render.ENCODERS if e[0] == "libx264"])
    tone = tmp_path / "t.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=2", "-ac", "2",
                    str(tone)], check=True)
    opts = KaraokeOptions(visualizer="waves", visualizer_position=side, resolution="1280x720", background_color="#000000")
    ass = build_ass([Line([Word("oi", 0.2, 1.0)])], opts, tmp_path / "v.ass", music_duration=2.0, brand=False)
    out = render.render_video(tone, ass, opts, tmp_path / "v.mp4")
    png = tmp_path / "v.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.0", "-i", str(out), "-frames:v", "1", str(png)], check=True)
    from PIL import Image
    frame = np.asarray(Image.open(png).convert("L")).astype(int)
    band = frame[:, :154] if side == "left" else frame[:, -154:]
    other = frame[:, -154:] if side == "left" else frame[:, :154]
    assert band.max() > 60 and other[:, :100].max() < 40          # as ondas ficam só do lado escolhido
