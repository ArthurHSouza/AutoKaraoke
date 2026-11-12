import re
import subprocess

import numpy as np
import pysubs2
import pytest

from onemoresong.ass import build_ass
from onemoresong.ass.karaoke import karaoke_text
from onemoresong.ass.layout import LEAD_IN_MAX, layout_events
from onemoresong.ass.measure import text_width
from onemoresong.ass.styles import COUNTDOWN_STYLE, STYLE
from onemoresong.config import KaraokeOptions
from onemoresong.fonts import FONT_DIR
from onemoresong.render import escape_filter_value
from onemoresong.timing import Line, Word

from helpers import needs_ffmpeg, render_frame

K_TAG = re.compile(r"\\kf?(\d+)")


def line(*words: tuple[str, float, float]) -> Line:
    return Line([Word(t, s, e) for t, s, e in words])


LINES = [
    line(("My", 9.14, 9.24), ("breath", 9.24, 10.36), ("betrays", 10.36, 12.74), ("my", 12.74, 13.12), ("body", 13.12, 14.98)),
    line(("Mutiny", 17.57, 17.76), ("within", 18.59, 19.02), ("my", 19.02, 20.74), ("chest", 20.74, 21.72)),
    line(("Got", 22.14, 22.72), ("chills", 22.72, 23.70), ("running", 23.70, 25.72), ("through", 25.72, 27.42), ("me", 27.42, 28.42)),
    line(("My", 30.18, 30.28), ("mind", 30.28, 31.44), ("doth", 33.18, 33.68), ("protest", 33.68, 35.00)),
]

OPTS = KaraokeOptions(
    background_color="#101010", text_color="#FFFFFF", highlight_color="#FF8000",
    outline_color="#0000FF", outline_width=4,
)


def load(tmp_path, lines=LINES, opts=OPTS) -> pysubs2.SSAFile:
    return pysubs2.load(str(build_ass(lines, opts, tmp_path / "out.ass")))


def test_style_uses_user_colors_and_outline(tmp_path):
    subs = load(tmp_path)
    style = subs.styles[STYLE]
    assert style.primarycolor == pysubs2.Color(255, 128, 0, 0)     # destaque (já cantado)
    assert style.secondarycolor == pysubs2.Color(255, 255, 255, 0)  # legenda (ainda não cantado)
    assert style.outlinecolor == pysubs2.Color(0, 0, 255, 0)
    assert style.outline == 4
    assert style.shadow == 0 and style.borderstyle == 1
    assert style.fontname == "Noto Sans" and style.bold
    assert subs.info["PlayResX"] == "1920" and subs.info["PlayResY"] == "1080"
    assert subs.info["ScaledBorderAndShadow"] == "yes"


def test_raw_file_has_ass_color_order(tmp_path):
    raw = build_ass(LINES, OPTS, tmp_path / "out.ass").read_text(encoding="utf-8")
    # #FF8000 -> &H000080FF (BGR invertido), #0000FF -> &H00FF0000
    style_line = next(l for l in raw.splitlines() if l.startswith(f"Style: {STYLE},"))
    assert "&H000080FF" in style_line and "&H00FF0000" in style_line


def test_outline_scales_with_resolution(tmp_path):
    subs = load(tmp_path, opts=KaraokeOptions(outline_width=3, font_size=81, resolution="1280x720"))
    assert subs.styles[STYLE].outline == pytest.approx(2.0)
    assert subs.info["PlayResY"] == "720"
    assert subs.styles[STYLE].fontsize == 54  # 81 em 1080p -> 54 em 720p


def test_kf_durations_add_up_to_line_end(tmp_path):
    subs = load(tmp_path)
    karaoke = [e for e in subs.events if e.style == STYLE]
    assert len(karaoke) == len(LINES)
    for event, src in zip(karaoke, LINES):
        total_cs = sum(int(v) for v in K_TAG.findall(event.text))
        assert total_cs == round(src.end * 100) - round(event.start / 10)


def test_kf_word_includes_gap_until_next_word():
    event = layout_events(LINES)[3]  # "My mind doth protest": pausa de 1,74 s antes de "doth"
    text = karaoke_text(event)
    values = [int(v) for v in K_TAG.findall(text)]
    delay, my, mind, doth, protest = values
    assert round(event.start * 100) + delay == 3018           # "My" começa em 30,18 s
    assert (my, mind, doth, protest) == (10, 290, 50, 132)    # "mind" segura até "doth" (33,18)
    assert text.startswith("{\\k") and "{\\kf290}mind " in text


def test_layout_alternates_slots_without_overlap():
    events = layout_events(LINES)
    assert [e.slot for e in events] == [0, 1, 0, 1]
    for i, event in enumerate(events):
        assert event.start <= event.line.start                 # aparece antes de ser cantada
        assert event.line.start - event.start <= LEAD_IN_MAX + 1e-9
        assert event.end >= event.line.end                     # não some antes do fim
        if i >= 2:
            assert event.start >= events[i - 2].end            # mesmo lugar: sem sobreposição


def test_layout_fast_lines_still_visible_before_singing():
    fast = [line((w, i * 0.4, i * 0.4 + 0.35)) for i, w in enumerate("a b c d e f".split())]
    events = layout_events(fast)
    cs = lambda s: round(s * 100)  # compara em centésimos, a unidade do ASS
    for i, event in enumerate(events):
        assert cs(event.start) <= cs(event.line.start) and cs(event.end) >= cs(event.line.end)
        if i >= 2:
            assert cs(event.start) >= cs(events[i - 2].end)


def test_long_line_is_scaled_to_fit(tmp_path):
    long_line = line(*[(f"palavralonga{i}", i * 0.5, i * 0.5 + 0.4) for i in range(12)])
    short = line(("curta", 10, 11))
    subs = load(tmp_path, lines=[long_line, short])
    long_event, short_event = [e for e in subs.events if e.style == STYLE]
    scale = int(re.search(r"\\fscx(\d+)", long_event.text).group(1))
    natural = text_width(" ".join(w.text for w in long_line.words), OPTS.font_size)
    assert scale < 100
    assert natural * scale / 100 <= 1920 * 0.9
    assert "\\fscx" not in short_event.text


@needs_ffmpeg
@pytest.mark.parametrize("font_size, text", [
    (54, "Promise their solution wouldn’t fail the lower classes"),
    (81, "My breath betrays my body"),
])
def test_text_width_matches_libass_rendering(tmp_path, font_size, text):
    subs = pysubs2.SSAFile()
    subs.info.update(PlayResX="1920", PlayResY="1080", WrapStyle="2", ScaledBorderAndShadow="yes")
    subs.styles["S"] = pysubs2.SSAStyle(fontname="Noto Sans", fontsize=font_size, bold=True, outline=0, shadow=0,
                                        primarycolor=pysubs2.Color(255, 255, 255))
    subs.append(pysubs2.SSAEvent(start=0, end=2000, style="S", text=f"{{\\an5\\pos(960,540)}}{text}"))
    subs.save(str(tmp_path / "m.ass"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=10:d=1",
                    "-vf", f"ass={escape_filter_value(str(tmp_path / 'm.ass'))}:fontsdir={escape_filter_value(str(FONT_DIR))}", "-frames:v", "1", str(tmp_path / "m.png")],
                   check=True)
    from PIL import Image
    columns = np.flatnonzero((np.asarray(Image.open(tmp_path / "m.png").convert("L")) > 40).any(axis=0))
    rendered = columns[-1] - columns[0] + 1
    assert text_width(text, font_size) == pytest.approx(rendered, rel=0.02)


def test_countdown_before_first_line_and_after_long_pause(tmp_path):
    lines = [line(("um", 8.0, 9.0)), line(("dois", 9.5, 10.0)), line(("tres", 20.0, 21.0))]
    countdown = [e for e in load(tmp_path, lines=lines).events if e.style == COUNTDOWN_STYLE]
    # pontos: três bolinhas por contagem, que se apagam em 1, 2 e 3 s
    assert sorted((e.start, e.end) for e in countdown) == [
        (5000, 6000), (5000, 7000), (5000, 8000), (17000, 18000), (17000, 19000), (17000, 20000),
    ]


def test_no_countdown_when_singing_starts_early(tmp_path):
    lines = [line(("um", 2.0, 3.0)), line(("dois", 3.5, 4.0))]
    assert not [e for e in load(tmp_path, lines=lines).events if e.style == COUNTDOWN_STYLE]


def test_text_is_escaped(tmp_path):
    # chaves viram parênteses; a barra invertida continua visível, seguida de um espaço invisível (U+200B)
    subs = load(tmp_path, lines=[line(("{\\b1}oi", 1, 2), ("a\\Nb", 2, 3))])
    text = subs.events[0].text
    assert "(\\​b1)oi" in text and "a\\​Nb" in text
    assert "\\b1" not in text and "\\N" not in text


def test_title_and_lyrics_escape_the_same_way(tmp_path):
    opts = KaraokeOptions(title="AC\\DC {ao vivo}")
    subs = pysubs2.load(str(build_ass([line(("AC\\DC", 9.0, 10.0))], opts, tmp_path / "t.ass")))
    texts = [e.text for e in subs.events]
    assert any("AC\\​DC (ao vivo)" in t for t in texts)              # título
    assert any("AC\\​DC" in t and "kf" in t for t in texts)           # letra


def test_empty_lines_rejected(tmp_path):
    with pytest.raises(ValueError):
        build_ass([], OPTS, tmp_path / "x.ass")


@pytest.mark.parametrize("font_size, resolution, expected", [
    (81, "1920x1080", 81), (120, "1920x1080", 120), (120, "1280x720", 80), (40, "1280x720", 27),
])
def test_font_size_option_scales_with_resolution(tmp_path, font_size, resolution, expected):
    subs = load(tmp_path, opts=KaraokeOptions(font_size=font_size, resolution=resolution))
    assert subs.styles[STYLE].fontsize == expected


def test_bigger_font_spreads_the_two_lines(tmp_path):
    def slot_ys(size):
        subs = load(tmp_path, opts=KaraokeOptions(font_size=size))
        return sorted({int(re.search(r"\\pos\(\d+,(\d+)\)", e.text).group(1)) for e in subs.events if e.style == STYLE})
    small, big = slot_ys(60), slot_ys(140)
    assert big[1] - big[0] > small[1] - small[0]          # linhas não se sobrepõem com fonte grande
    assert 0 < big[0] < big[1] < 1080


@needs_ffmpeg
def test_font_size_changes_rendered_text_height(tmp_path):
    from PIL import Image

    def text_height(size):
        opts = KaraokeOptions(font_size=size, background_color="#000000", text_color="#FFFFFF",
                              highlight_color="#FFFFFF", outline_width=0)
        image = np.asarray(Image.open(render_frame(opts, tmp_path / f"p{size}.png")).convert("L"))
        rows = np.flatnonzero((image > 60).any(axis=1))
        return rows[-1] - rows[0]
    assert text_height(120) / text_height(60) == pytest.approx(2.0, rel=0.1)
