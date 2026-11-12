"""Thumbnail do YouTube (onemoresong/publish/thumbnail.py): 4 estilos, 1280x720, JPG abaixo de 2 MB."""
import pytest
from PIL import Image, ImageChops

from onemoresong.publish.thumbnail import THUMB_MAX_BYTES, THUMB_SIZE, THUMB_STYLES, render_thumbnail, square_cover

SIDE = 24   # px de cada lado que o texto nunca pode ocupar


def _cover(tmp_path, size=(800, 800), color="red"):
    src = tmp_path / "capa-src.png"
    Image.new("RGB", size, color).save(src)
    return square_cover(src, tmp_path / "capa.jpg")


def _sides_differ(a: Image.Image, b: Image.Image) -> bool:
    """True se as faixas laterais de a e b forem diferentes (algo do texto chegou na borda)."""
    w, h = a.size
    for box in ((0, 0, SIDE, h), (w - SIDE, 0, w, h)):
        diff = ImageChops.difference(a.crop(box).convert("L"), b.crop(box).convert("L"))
        if diff.getextrema()[1] > 40:   # tolera ruído do JPG
            return True
    return False


def test_styles_list():
    assert THUMB_STYLES == ("palco", "capa", "neon", "faixa") and THUMB_SIZE == (1280, 720)


@pytest.mark.parametrize("style", ["palco", "neon", "faixa"])
def test_render_each_style(tmp_path, style):
    r = render_thumbnail("Blood", "Starbenders", style, tmp_path / "t.jpg")
    with Image.open(r.path) as im:
        assert im.size == (1280, 720) and im.format == "JPEG"
    assert r.path.stat().st_size < THUMB_MAX_BYTES
    assert r.warnings == []


def test_capa_needs_a_cover(tmp_path):
    with pytest.raises(ValueError, match="capa"):
        render_thumbnail("Blood", "Starbenders", "capa", tmp_path / "t.jpg")


def test_capa_with_big_non_square_cover(tmp_path):
    cover = _cover(tmp_path, size=(6000, 4000))
    with Image.open(cover) as im:
        assert im.size[0] == im.size[1] <= 1024
    r = render_thumbnail("Blood", "Starbenders", "capa", tmp_path / "t.jpg", cover=cover)
    assert r.path.stat().st_size < THUMB_MAX_BYTES


def test_unknown_style_and_empty_names(tmp_path):
    with pytest.raises(ValueError):
        render_thumbnail("Blood", "Starbenders", "outro", tmp_path / "t.jpg")
    with pytest.raises(ValueError, match="música"):
        render_thumbnail("  ", "Starbenders", "palco", tmp_path / "t.jpg")
    with pytest.raises(ValueError, match="banda"):
        render_thumbnail("Blood", "", "palco", tmp_path / "t.jpg")


@pytest.mark.parametrize("style", THUMB_STYLES)
def test_long_title_stays_inside(tmp_path, style):
    cover = _cover(tmp_path) if style == "capa" else None
    short = render_thumbnail("Blood", "Queen", style, tmp_path / "a.jpg", cover=cover)
    long = render_thumbnail("Bohemian Rhapsody (Remastered 2011) - Live at Wembley", "Queen", style,
                            tmp_path / "b.jpg", cover=cover)
    assert long.warnings == []
    with Image.open(short.path) as a, Image.open(long.path) as b:
        assert not _sides_differ(a, b)


def test_missing_letters_use_another_font_with_warning(tmp_path):
    r = render_thumbnail("Кровь", "Starbenders", "neon", tmp_path / "t.jpg")
    assert any("fonte" in w for w in r.warnings)
    assert r.path.is_file()
