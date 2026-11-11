"""Thumbnail do YouTube (1280x720, JPG) em quatro estilos, desenhada com o Pillow.

Os estilos seguem o protótipo aprovado (docs/superpowers/specs/2026-11-11-publicar-youtube-design.md):
  palco  holofote sobre fundo escuro, título pintado pela metade (como a letra sendo cantada)
  capa   capa do álbum inclinada sobre a própria capa borrada
  neon   letreiro neon rosa e azul num bar à noite
  faixa  faixa amarela fixa com o logo grande (cara de coleção)
Todos trazem a música, a banda, o selo KARAOKÊ e a marca One More Song, com o amarelo da marca.

Medidas: o protótipo usava "cqw" (1% da largura); aqui 1 cqw = 12,8 px.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from .cache import PROJECT_ROOT
from .fonts import FONT_DIR

THUMB_STYLES = ("palco", "capa", "neon", "faixa")
THUMB_SIZE = (1280, 720)
THUMB_MAX_BYTES = 2 * 1024 * 1024           # limite do YouTube
COVER_MAX = 1024                             # a capa guardada tem no máximo 1024x1024
W, H = THUMB_SIZE
U = W / 100                                  # 1 cqw do protótipo
YELLOW = "#FFD400"                           # amarelo da marca
ICON = PROJECT_ROOT / "assets" / "marca" / "1moresong-icone.png"

ANTON = "Anton-Regular.ttf"
ARCHIVO = "ArchivoBlack-Regular.ttf"
MONOTON = "Monoton-Regular.ttf"
PACIFICO = "Pacifico-Regular.ttf"
POPPINS = "Poppins-Bold.ttf"
FALLBACK = "NotoSans-Bold.ttf"               # tem acentos, grego e cirílico


@dataclass
class ThumbResult:
    path: Path
    warnings: list[str] = field(default_factory=list)


# ---------- fontes ----------

@lru_cache(maxsize=256)
def _font(file: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / file), max(1, int(size)))


def _missing(file: str, text: str) -> bool:
    """True se a fonte não tem alguma letra do texto (desenharia um quadradinho no lugar)."""
    font = _font(file, 64)
    blank = font.getmask("\U0010FFFD")          # caractere que nenhuma fonte tem
    blank_bytes = bytes(blank)
    for ch in set(text):
        if ch.isspace():
            continue
        mask = font.getmask(ch)
        if mask.size == blank.size and bytes(mask) == blank_bytes:
            return True
    return False


class _Fonts:
    """Escolhe a fonte de cada texto e junta os avisos de troca."""

    def __init__(self):
        self.warnings: list[str] = []

    def pick(self, file: str, text: str) -> str:
        if not _missing(file, text):
            return file
        if _missing(FALLBACK, text):
            msg = f"Algumas letras de “{text}” não existem nas fontes da thumbnail e podem não aparecer."
        else:
            msg = f"A fonte do estilo não tem algumas letras de “{text}”: usei outra fonte."
        if msg not in self.warnings:
            self.warnings.append(msg)
        return FALLBACK


# ---------- texto ----------

def _width(font: ImageFont.FreeTypeFont, text: str, spacing: float = 0.0) -> float:
    return font.getlength(text) + spacing * max(0, len(text) - 1)


def _split_two(text: str) -> list[str] | None:
    """Quebra no espaço mais perto do meio (None se não há espaço)."""
    spaces = [i for i, c in enumerate(text) if c == " "]
    if not spaces:
        return None
    mid = len(text) / 2
    i = min(spaces, key=lambda k: abs(k - mid))
    return [text[:i].strip(), text[i + 1:].strip()]


def _fit(text: str, file: str, size: float, max_w: float, max_h: float, line_gap: float = 1.0):
    """Maior tamanho (até `size`) em que o texto cabe em max_w x max_h, em 1 linha ou, se ficaria
    pequeno demais (abaixo de 60%), em 2. Devolve (fonte, linhas, altura de cada linha)."""
    options = [[text]]
    two = _split_two(text)
    if two:
        options.append(two)
    best = None
    for lines in options:
        s = size
        while s > 8:
            font = _font(file, round(s))
            line_h = s * line_gap
            if max(_width(font, ln) for ln in lines) <= max_w and line_h * len(lines) <= max_h:
                break
            s *= 0.95
        if best is None or s > best[0] * 1.05:
            best = (s, lines)
        if len(lines) == 1 and s >= size * 0.6:
            break                                  # uma linha num tamanho bom: não quebra
    s, lines = best
    return _font(file, round(s)), lines, s * line_gap


def _spaced(draw: ImageDraw.ImageDraw, x: float, y: float, text: str, font, fill, spacing: float,
            anchor_x: str = "l") -> None:
    """Texto com espaço entre as letras. anchor_x: l (começa em x), m (centrado em x), r (termina em x)."""
    total = _width(font, text, spacing)
    if anchor_x == "m":
        x -= total / 2
    elif anchor_x == "r":
        x -= total
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + spacing


def _text_mask(lines: list[str], font, line_h: float, cx: float | None, x: float | None, top: float) -> Image.Image:
    """Máscara (L) com as linhas; centradas em cx ou começando em x. `top` = topo do bloco."""
    mask = Image.new("L", THUMB_SIZE, 0)
    d = ImageDraw.Draw(mask)
    for i, ln in enumerate(lines):
        y = top + line_h * (i + 0.5)
        if cx is not None:
            d.text((cx, y), ln, font=font, fill=255, anchor="mm")
        else:
            d.text((x, y), ln, font=font, fill=255, anchor="lm")
    return mask


def _paint(img: Image.Image, mask: Image.Image, color) -> None:
    img.paste(Image.new("RGB", THUMB_SIZE, color), (0, 0), mask)


def _glow(img: Image.Image, mask: Image.Image, color, radii=(6, 18, 40), strength=(1.0, 0.9, 0.7)) -> None:
    for r, k in zip(radii, strength):
        blurred = mask.filter(ImageFilter.GaussianBlur(r)).point(lambda v, k=k: min(255, int(v * k * 1.6)))
        _paint(img, blurred, color)


# ---------- peças ----------

@lru_cache(maxsize=16)
def _logo(height: int, color: str) -> Image.Image:
    """Logo do microfone (RGBA) na cor pedida, com a altura pedida."""
    src = Image.open(ICON).convert("RGBA")
    alpha = src.getchannel("A")
    bbox = alpha.getbbox() or (0, 0, *src.size)
    alpha = alpha.crop(bbox)
    w = round(alpha.width * height / alpha.height)
    alpha = alpha.resize((w, height), Image.LANCZOS)
    out = Image.new("RGBA", alpha.size, color)
    out.putalpha(alpha)
    return out


def _brand(img: Image.Image, x: float, bottom: float, icon_color: str, text_color: str,
           right: bool = False, icon_h: float = 5.2 * U, text_size: float = 2.3 * U) -> None:
    """Logo + "ONE MORE SONG". Com right=True, `x` é a borda direita."""
    logo = _logo(round(icon_h), icon_color)
    font = _font(ARCHIVO, round(text_size))
    gap = 1.2 * U
    total = logo.width + gap + _width(font, "ONE MORE SONG", text_size * 0.04)
    left = x - total if right else x
    top = round(bottom - logo.height)
    img.paste(logo, (round(left), top), logo)
    d = ImageDraw.Draw(img)
    _spaced(d, left + logo.width + gap, top + logo.height / 2 + text_size * 0.36, "ONE MORE SONG", font,
            text_color, text_size * 0.04)


def _pill(img: Image.Image, x: float, y: float, text: str, size: float, bg: str, fg: str) -> None:
    font = _font(ARCHIVO, round(size))
    spacing = size * 0.08
    pad_x, pad_y = 0.65 * size, 0.27 * size
    w = _width(font, text, spacing) + 2 * pad_x
    h = size * 1.05 + 2 * pad_y
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x, y, x + w, y + h), radius=h / 2, fill=bg)
    _spaced(d, x + pad_x, y + pad_y + size * 0.86, text, font, fg, spacing)


def _radial(cx: float, cy: float, rx: float, ry: float, stops: list[tuple[float, str]]) -> Image.Image:
    """Degradê radial elíptico (como o radial-gradient do CSS)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    pos = np.array([p for p, _ in stops], dtype=np.float32)
    cols = np.array([Image.new("RGB", (1, 1), c).getpixel((0, 0)) for _, c in stops], dtype=np.float32)
    out = np.stack([np.interp(t, pos, cols[:, k]) for k in range(3)], axis=-1)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB")


# ---------- estilos ----------

def _palco(song: str, artist: str, fonts: _Fonts, cover: Path | None) -> Image.Image:
    img = _radial(W / 2, -0.05 * H, 0.55 * W, 0.75 * H, [(0, "#3a3f8f"), (0.45, "#1a1c45"), (1, "#07081a")])
    # holofote: um facho que se abre para baixo
    beam = Image.new("L", THUMB_SIZE, 0)
    bx0, bw = 0.30 * W, 0.40 * W
    ImageDraw.Draw(beam).polygon([(bx0 + 0.4 * bw, -0.1 * H), (bx0 + 0.6 * bw, -0.1 * H),
                                  (bx0 + bw, 1.1 * H), (bx0, 1.1 * H)], fill=255)
    fade = Image.linear_gradient("L").resize(THUMB_SIZE).point(lambda v: int(max(0, 1 - v / 255 / 0.8) * 41))
    _paint(img, ImageChops.multiply(beam, fade), "#ffffff")
    _pill(img, 4 * U, 4 * U, "KARAOKÊ", 2.4 * U, YELLOW, "#111111")

    song = song.upper()
    file = fonts.pick(ANTON, song)
    font, lines, line_h = _fit(song, file, 17 * U, W - 2 * 5 * U, 22 * U)
    block_h = line_h * len(lines)
    top = 30.5 * U - block_h / 2
    mask = _text_mask(lines, font, line_h, W / 2, None, top)
    shadow = ImageChops.offset(mask, 0, round(0.5 * U)).point(lambda v: int(v * 0.45))
    _paint(img, shadow, "#000000")
    # pintado pela metade, linha a linha: 56% da largura de cada linha em amarelo, o resto em branco
    _paint(img, mask, "#ffffff")
    for i, ln in enumerate(lines):
        y0, y1 = round(top + line_h * i), round(top + line_h * (i + 1))
        half = font.getlength(ln)
        split = round(W / 2 - half / 2 + half * 0.56)
        part = Image.new("L", THUMB_SIZE, 0)
        part.paste(mask.crop((0, y0, split, y1)), (0, y0))
        _paint(img, part, YELLOW)

    # banda em maiúsculas, bem espaçada; diminui até caber numa linha
    text = artist.upper()
    afile = fonts.pick(POPPINS, text)
    size = 3.6 * U
    while size > 10 and _width(_font(afile, round(size)), text, size * 0.45) > W - 2 * 8 * U:
        size *= 0.95
    afont = _font(afile, round(size))
    _spaced(ImageDraw.Draw(img), W / 2, top + block_h + 3.2 * U + size * 0.7, text, afont, "#c9cdf5",
            size * 0.45, anchor_x="m")
    _brand(img, 4 * U, H - 3.6 * U, YELLOW, "#ffffff")
    for k, a in enumerate((1.0, 0.6, 0.3)):
        r = 0.7 * U
        cx = W - 4 * U - (2 - k) * 2.4 * U - r
        layer = Image.new("L", THUMB_SIZE, 0)
        ImageDraw.Draw(layer).ellipse((cx - r, H - 4.6 * U - 2 * r, cx + r, H - 4.6 * U), fill=int(255 * a))
        _paint(img, layer, YELLOW)
    return img


def _capa(song: str, artist: str, fonts: _Fonts, cover: Path | None) -> Image.Image:
    if cover is None or not Path(cover).is_file():
        raise ValueError("O estilo Capa precisa de uma capa: envie uma imagem.")
    art = Image.open(cover).convert("RGB")
    bg = ImageOps.fit(art, THUMB_SIZE, Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    img = Image.blend(bg, Image.new("RGB", THUMB_SIZE, "#000000"), 0.45)
    # escurece mais à direita, onde fica o texto
    ramp = Image.linear_gradient("L").rotate(90, expand=True).transpose(Image.FLIP_LEFT_RIGHT).resize(THUMB_SIZE)
    _paint(img, ramp.point(lambda v: int(v * 0.5)), "#000000")

    side = round(37 * U)
    sq = ImageOps.fit(art, (side, side), Image.LANCZOS).convert("RGBA")
    round_mask = Image.new("L", (side, side), 0)
    ImageDraw.Draw(round_mask).rounded_rectangle((0, 0, side - 1, side - 1), radius=1.2 * U, fill=255)
    sq.putalpha(round_mask)
    ring = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, side - 1, side - 1), radius=1.2 * U,
                                           outline=(255, 255, 255, 31), width=round(0.4 * U))
    sq = Image.alpha_composite(sq, ring)
    rotated = sq.rotate(4, resample=Image.BICUBIC, expand=True)
    cx, cy = 6 * U + side / 2, 9 * U + side / 2
    pos = (round(cx - rotated.width / 2), round(cy - rotated.height / 2))
    shadow = Image.new("L", THUMB_SIZE, 0)
    shadow.paste(rotated.getchannel("A"), (pos[0], pos[1] + round(2 * U)))
    _paint(img, shadow.filter(ImageFilter.GaussianBlur(2.5 * U)).point(lambda v: int(v * 0.6)), "#000000")
    img.paste(rotated, pos, rotated)

    x = 50 * U
    col_w = W - x - 4 * U
    _pill(img, x, 13 * U, "KARAOKÊ", 2.4 * U, YELLOW, "#111111")
    song = song.upper()
    file = fonts.pick(ANTON, song)
    font, lines, line_h = _fit(song, file, 13 * U, col_w, 26 * U)
    top = 19.5 * U
    _paint(img, _text_mask(lines, font, line_h, None, x, top), "#ffffff")
    afile = fonts.pick(POPPINS, artist)
    afont, alines, aline_h = _fit(artist.upper(), afile, 4 * U, col_w, 4 * U * 1.25)
    atop = top + line_h * len(lines) + 1.5 * U
    _paint(img, _text_mask(alines, afont, aline_h, None, x, atop), YELLOW)
    _brand(img, x, H - 7 * U, "#ffffff", "#ffffff")
    return img


def _neon(song: str, artist: str, fonts: _Fonts, cover: Path | None) -> Image.Image:
    img = _radial(W / 2, 0.45 * H, 0.75 * W, 0.75 * H, [(0, "#241338"), (0.7, "#0d0716"), (1, "#0d0716")])
    wall = Image.new("L", THUMB_SIZE, 0)
    d = ImageDraw.Draw(wall)
    row, col = 4.5 * U, 9 * U
    for i in range(int(H / row) + 1):
        y = i * row
        d.rectangle((0, y, W, y + 2), fill=255)
        off = col / 2 if i % 2 else 0
        for j in range(-1, int(W / col) + 1):
            xx = j * col + off
            d.rectangle((xx, y, xx + 2, y + row), fill=255)
    _paint(img, wall.point(lambda v: int(v * 0.35)), "#000000")

    d = ImageDraw.Draw(img)
    kfont = _font(ARCHIVO, round(2.6 * U))
    kmask = Image.new("L", THUMB_SIZE, 0)
    _spaced(ImageDraw.Draw(kmask), W / 2, 4.5 * U + kfont.size, "KARAOKÊ", kfont, 255, kfont.size * 0.5, "m")
    _glow(img, kmask, YELLOW, radii=(10,), strength=(0.8,))
    _paint(img, kmask, YELLOW)

    file = fonts.pick(MONOTON, song)
    font, lines, line_h = _fit(song.upper(), file, 14 * U, W - 2 * 6 * U, 20 * U, line_gap=1.05)
    top = 23 * U - line_h * len(lines) / 2 + 2 * U
    mask = _text_mask(lines, font, line_h, W / 2, None, top)
    _glow(img, mask, "#ff2fa0")
    _paint(img, mask, "#ffe9f5")

    afile = fonts.pick(PACIFICO, artist)
    afont, alines, aline_h = _fit(artist, afile, 5.5 * U, W - 2 * 10 * U, 5.5 * U * 1.6, line_gap=1.5)
    atop = top + line_h * len(lines) + 1.0 * U
    amask = _text_mask(alines, afont, aline_h, W / 2, None, atop)
    _glow(img, amask, "#22d3ee", radii=(5, 16, 32))
    _paint(img, amask, "#e6fbff")
    _brand(img, W - 4 * U, H - 3.6 * U, YELLOW, "#ffffff", right=True)
    return img


def _faixa(song: str, artist: str, fonts: _Fonts, cover: Path | None) -> Image.Image:
    img = Image.new("RGB", THUMB_SIZE, "#0f1020")
    d = ImageDraw.Draw(img)
    band_w = 40 * U
    d.polygon([(0, 0), (band_w, 0), (band_w * 0.78, H), (0, H)], fill=YELLOW)
    logo = _logo(round(26 * U), "#111111")
    img.paste(logo, (round(6 * U), round(9 * U)), logo)
    bfont = _font(ARCHIVO, round(4.2 * U))
    for i, word in enumerate(("ONE MORE", "SONG")):
        d.text((4.5 * U, H - 5 * U - (1 - i) * 4.6 * U), word, font=bfont, fill="#111111", anchor="ls")

    x = 42 * U
    col_w = W - x - 4 * U
    kfont = _font(POPPINS, round(2.3 * U))
    _spaced(d, x, 9 * U + kfont.size, "KARAOKÊ", kfont, YELLOW, kfont.size * 0.35)
    song = song.upper()
    file = fonts.pick(ANTON, song)
    font, lines, line_h = _fit(song, file, 18 * U, col_w, 21 * U)
    top = 12.5 * U
    _paint(img, _text_mask(lines, font, line_h, None, x, top), "#ffffff")
    afile = fonts.pick(POPPINS, artist)
    afont, alines, aline_h = _fit(artist, afile, 4.4 * U, col_w, 4.4 * U * 1.25)
    atop = top + line_h * len(lines) + 1.2 * U
    _paint(img, _text_mask(alines, afont, aline_h, None, x, atop), "#d9d9de")
    ly = atop + aline_h + 2.2 * U
    d.rounded_rectangle((x, ly, x + 30 * U, ly + 0.8 * U), radius=0.4 * U, fill="#3a3b4a")
    d.rounded_rectangle((x, ly, x + 18 * U, ly + 0.8 * U), radius=0.4 * U, fill=YELLOW)
    sfont = _font(POPPINS, round(2 * U))
    _spaced(d, x, H - 5.5 * U, "VERSÃO KARAOKÊ · COM LETRA", sfont, "#9a9aa6", sfont.size * 0.1)
    return img


_STYLES = {"palco": _palco, "capa": _capa, "neon": _neon, "faixa": _faixa}


# ---------- entrada ----------

def square_cover(src: Path, out: Path) -> Path:
    """Corta o quadrado central da imagem, reduz para no máximo 1024x1024 e grava em JPG."""
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        side = min(im.size)
        left, top = (im.width - side) // 2, (im.height - side) // 2
        sq = im.crop((left, top, left + side, top + side))
        if side > COVER_MAX:
            sq = sq.resize((COVER_MAX, COVER_MAX), Image.LANCZOS)
        out.parent.mkdir(parents=True, exist_ok=True)
        sq.save(out, "JPEG", quality=92)
    return out


def render_thumbnail(song: str, artist: str, style: str, out: Path, cover: Path | None = None) -> ThumbResult:
    """Desenha a thumbnail e grava em `out` (JPG 1280x720, abaixo de 2 MB)."""
    song, artist = (song or "").strip(), (artist or "").strip()
    if style not in _STYLES:
        raise ValueError(f"Estilo de thumbnail desconhecido: {style}.")
    if not song:
        raise ValueError("Preencha o nome da música.")
    if not artist:
        raise ValueError("Preencha o nome da banda.")
    fonts = _Fonts()
    img = _STYLES[style](song, artist, fonts, cover)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    for quality in (90, 82, 74, 66, 58):
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=quality, optimize=True)
        if buf.tell() < THUMB_MAX_BYTES:
            break
    out.write_bytes(buf.getvalue())
    return ThumbResult(out, fonts.warnings)
