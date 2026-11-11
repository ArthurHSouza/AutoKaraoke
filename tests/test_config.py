import pytest

from onemoresong.config import (
    KaraokeOptions,
    hex_to_ass,
    hex_to_ffmpeg,
    hex_to_rgb,
    normalize_color,
)


@pytest.mark.parametrize(
    "value, expected",
    [
        ("#ff8000", "#FF8000"),
        ("FF8000", "#FF8000"),
        ("#fff", "#FFFFFF"),
        ("  #00b4ff  ", "#00B4FF"),
        ("rgb(255, 128, 0)", "#FF8000"),
        ("rgba(255, 128, 0, 1)", "#FF8000"),
        ("rgba(0.4, 254.6, 10, 0.5)", "#00FF0A"),
    ],
)
def test_normalize_color(value, expected):
    assert normalize_color(value) == expected


@pytest.mark.parametrize("value", ["", "red", "#12345", "#GGGGGG", "rgb(300, 0, 0)", None, 123])
def test_normalize_color_invalid(value):
    with pytest.raises(ValueError):
        normalize_color(value)


def test_hex_to_ass_reverses_channel_order():
    assert hex_to_ass("#FF8000") == "&H000080FF"
    assert hex_to_ass("#112233") == "&H00332211"
    assert hex_to_ass("#000000") == "&H00000000"
    assert hex_to_ass("#FFFFFF") == "&H00FFFFFF"


def test_hex_to_ass_alpha():
    assert hex_to_ass("#FF8000", alpha=255) == "&HFF0080FF"
    with pytest.raises(ValueError):
        hex_to_ass("#FF8000", alpha=256)


def test_hex_to_ffmpeg_and_rgb():
    assert hex_to_ffmpeg("#ff8000") == "0xFF8000"
    assert hex_to_rgb("#FF8000") == (255, 128, 0)


def test_options_defaults():
    opts = KaraokeOptions()
    assert opts.background_color == "#585858"
    assert opts.outline_width == 6.0
    assert opts.language is None
    assert opts.lyrics is None
    assert opts.size == (1920, 1080)


def test_options_normalizes_inputs():
    opts = KaraokeOptions(
        background_color="rgb(0, 0, 255)",
        text_color="#abc",
        outline_width="4.5",
        language=" PT ",
        lyrics="   \n  ",
        resolution="1280x720",
    )
    assert opts.background_color == "#0000FF"
    assert opts.text_color == "#AABBCC"
    assert opts.outline_width == 4.5
    assert opts.language == "pt"
    assert opts.lyrics is None
    assert opts.size == (1280, 720)


def test_options_auto_language():
    assert KaraokeOptions(language="auto").language is None


@pytest.mark.parametrize("width", [-1, 10.5, "abc"])
def test_options_invalid_outline(width):
    with pytest.raises(ValueError):
        KaraokeOptions(outline_width=width)


def test_options_outline_limits_accepted():
    assert KaraokeOptions(outline_width=0).outline_width == 0.0
    assert KaraokeOptions(outline_width=10).outline_width == 10.0


def test_options_invalid_color_and_resolution():
    with pytest.raises(ValueError):
        KaraokeOptions(highlight_color="azul")
    with pytest.raises(ValueError):
        KaraokeOptions(resolution="800x600")


def test_font_size_default_and_limits():
    assert KaraokeOptions().font_size == 100.0
    assert KaraokeOptions(font_size="120").font_size == 120.0
    assert KaraokeOptions(font_size=40).font_size == 40.0
    assert KaraokeOptions(font_size=150).font_size == 150.0


@pytest.mark.parametrize("size", [39, 151, "grande", None])
def test_font_size_invalid(size):
    with pytest.raises(ValueError, match="Tamanho da fonte"):
        KaraokeOptions(font_size=size)


def test_title_and_artist_are_optional_single_lines():
    opts = KaraokeOptions(title="  Time   Stops \n", artist="Starbenders")
    assert (opts.title, opts.artist) == ("Time Stops", "Starbenders")
    assert KaraokeOptions(title="   ", artist="").title is None
    assert KaraokeOptions().artist is None
