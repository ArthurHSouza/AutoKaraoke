"""Cenas animadas desenhadas na legenda (ASS): a marca One More Song, o título e a tela final.

Tudo é texto e desenho vetorial do ASS animados com \\t, \\move, \\fad e \\clip, então o libass
desenha junto com a letra, sem custo extra no render. As medidas seguem a prévia do navegador
(frontend/flow.css), que usa "cqw": 1 cqw = 1% da largura do quadro.

Ordem do vídeo: marca no centro (BRAND_SECONDS) -> ela encolhe e vira marca d'água no canto
inferior direito até a tela final -> título e artista (se houver) -> letra -> tela final (opcional).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pysubs2

from .config import KaraokeOptions, hex_to_ass
from .fonts import FONTS, FontChoice

BRAND_SVG = Path(__file__).resolve().parent.parent / "assets" / "marca" / "1moresong-icone.svg"
BRAND = "ONE MORE SONG"
BRAND_FONT = "bungee"
BRAND_SECONDS = 2.5          # a marca fica no centro e vai para o canto em 2,5 s
BRAND_YELLOW = "#FFD400"
MARK_SCALE = 0.30            # tamanho da marca d'água (fração do tamanho no centro)
MARK_ALPHA = 0x73            # ~55% de opacidade
LAYER_SCENE = 5              # acima da letra, da faixa e das palavras que crescem

BRAND_STYLE = "Brand"
SCENE_STYLE = "Scene"        # desenhos (logo, adornos); a cor vem nas tags

OUTRO_FADE_MS = 600          # a tela final escurece nos últimos 0,6 s
CARD_FADE_MS = 400           # o título some com fade


# ---------- Desenho vetorial ----------
# Os desenhos usam só coordenadas >= 0: o libass alinha o desenho a partir do ponto (0, 0), então
# partes negativas deslocam a figura em relação ao \pos.

_TOKEN = re.compile(r"[MLCZ]|-?\d+(?:\.\d+)?")


@lru_cache(maxsize=1)
def _logo_paths() -> tuple[list[list[tuple[str, list[float]]]], tuple[float, float, float, float]]:
    """Lê o SVG do microfone (só M, L, C e Z, como o potrace gera) e devolve os contornos e a caixa."""
    svg = BRAND_SVG.read_text(encoding="utf-8")
    d = re.search(r' d="([^"]+)"', svg).group(1)
    tokens = _TOKEN.findall(d)
    shapes, current, i = [], [], 0
    sizes = {"M": 2, "L": 2, "C": 6, "Z": 0}
    while i < len(tokens):
        cmd = tokens[i]; i += 1
        n = sizes[cmd]
        nums = [float(t) for t in tokens[i:i + n]]; i += n
        if cmd == "M" and current:
            shapes.append(current); current = []
        if cmd != "Z":
            current.append((cmd, nums))
    if current:
        shapes.append(current)
    xs = [v for s in shapes for _, nums in s for v in nums[0::2]]
    ys = [v for s in shapes for _, nums in s for v in nums[1::2]]
    return shapes, (min(xs), min(ys), max(xs), max(ys))


def logo_aspect() -> float:
    x0, y0, x1, y1 = _logo_paths()[1]
    return (x1 - x0) / (y1 - y0)


def logo_drawing(height: float) -> str:
    """Microfone como desenho do ASS (\\p3: coordenadas em quartos de pixel), com `height` px de altura."""
    shapes, (x0, y0, _, y1) = _logo_paths()
    k = height / (y1 - y0) * 4
    q = lambda v, o: str(round((v - o) * k))
    out = []
    for shape in shapes:
        for cmd, nums in shape:
            pts = " ".join(q(v, x0 if j % 2 == 0 else y0) for j, v in enumerate(nums))
            out.append({"M": "m", "L": "l", "C": "b"}[cmd] + " " + pts)
    return " ".join(out)


def _rect(x: float, y: float, w: float, h: float, scale: int = 4) -> str:
    k = scale
    a, b, c, d = round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)
    return f"m {a} {b} l {c} {b} {c} {d} {a} {d}"


def _round_rect(x: float, y: float, w: float, h: float, r: float, reverse: bool = False) -> str:
    """Retângulo de cantos arredondados (quartos de pixel). reverse=True inverte o sentido (vira furo)."""
    k, c = 4, 0.4477  # c: distância do ponto de controle de um quarto de círculo (1 - 0,5523)
    r = min(r, w / 2, h / 2)
    P = lambda px, py: f"{round(px * k)} {round(py * k)}"
    pts = [  # sentido horário, começando no topo esquerdo depois do canto
        ("m", P(x + r, y)), ("l", P(x + w - r, y)),
        ("b", f"{P(x + w - r * c, y)} {P(x + w, y + r * c)} {P(x + w, y + r)}"),
        ("l", P(x + w, y + h - r)),
        ("b", f"{P(x + w, y + h - r * c)} {P(x + w - r * c, y + h)} {P(x + w - r, y + h)}"),
        ("l", P(x + r, y + h)),
        ("b", f"{P(x + r * c, y + h)} {P(x, y + h - r * c)} {P(x, y + h - r)}"),
        ("l", P(x, y + r)),
        ("b", f"{P(x, y + r * c)} {P(x + r * c, y)} {P(x + r, y)}"),
    ]
    if not reverse:
        return " ".join(f"{cmd} {p}" for cmd, p in pts)
    # mesmo contorno no sentido anti-horário
    return (f"m {P(x + r, y)} b {P(x + r * c, y)} {P(x, y + r * c)} {P(x, y + r)} l {P(x, y + h - r)} "
            f"b {P(x, y + h - r * c)} {P(x + r * c, y + h)} {P(x + r, y + h)} l {P(x + w - r, y + h)} "
            f"b {P(x + w - r * c, y + h)} {P(x + w, y + h - r * c)} {P(x + w, y + h - r)} l {P(x + w, y + r)} "
            f"b {P(x + w, y + r * c)} {P(x + w - r * c, y)} {P(x + w - r, y)} l {P(x + r, y)}")


def _circle(cx: float, cy: float, r: float) -> str:
    return _round_rect(cx - r, cy - r, 2 * r, 2 * r, r)


def _note(size: float, beamed: bool) -> str:
    """Nota musical (colcheia ou duas colcheias ligadas) com `size` px de altura, em quartos de pixel."""
    s = size
    head = lambda cx: _round_rect(cx - 0.22 * s, 0.70 * s, 0.44 * s, 0.30 * s, 0.15 * s)
    stem = lambda x: _rect(x, 0.05 * s, 0.07 * s, 0.80 * s)
    if beamed:
        return " ".join([head(0.22 * s), head(0.92 * s), stem(0.37 * s), stem(1.07 * s), _rect(0.37 * s, 0.05 * s, 0.77 * s, 0.14 * s)])
    k = 4
    P = lambda px, py: f"{round(px * s * k)} {round(py * s * k)}"
    flag = f"m {P(0.44, 0.05)} b {P(0.62, 0.15)} {P(0.78, 0.28)} {P(0.70, 0.55)} b {P(0.68, 0.40)} {P(0.58, 0.30)} {P(0.44, 0.30)}"
    return " ".join([head(0.22 * s), stem(0.37 * s), flag])


def _c(hex_color: str) -> str:
    """Cor para tags (\\1c...): &HBBGGRR&."""
    return "&H" + hex_to_ass(hex_color)[4:] + "&"


def _ms(seconds: float) -> int:
    return round(seconds * 1000)


def _add(subs: pysubs2.SSAFile, start: float, end: float, text: str, style: str = SCENE_STYLE,
         layer: int = LAYER_SCENE) -> None:
    if end - start <= 0.01:
        return
    subs.append(pysubs2.SSAEvent(start=_ms(start), end=_ms(end), style=style, text=text, layer=layer))


def _draw(x: float, y: float, drawing: str, color: str, an: int = 5, extra: str = "") -> str:
    return f"{{\\an{an}\\pos({round(x)},{round(y)})\\bord0\\shad0\\1c{_c(color)}{extra}\\p3}}{drawing}{{\\p0}}"


# ---------- Medidas compartilhadas ----------

@dataclass(frozen=True)
class Frame:
    width: int
    height: int

    def cqw(self, value: float) -> float:
        return self.width * value / 100


def add_styles(subs: pysubs2.SSAFile) -> None:
    font = FONTS[BRAND_FONT]
    subs.styles[BRAND_STYLE] = pysubs2.SSAStyle(
        fontname=font.family, fontsize=40, bold=font.bold,
        primarycolor=pysubs2.Color(255, 212, 0), secondarycolor=pysubs2.Color(255, 255, 255),
        outlinecolor=pysubs2.Color(0, 0, 0), backcolor=pysubs2.Color(0, 0, 0, 255),
        borderstyle=1, outline=0, shadow=0, alignment=pysubs2.Alignment.MIDDLE_CENTER, marginl=0, marginr=0, marginv=0,
    )
    subs.styles[SCENE_STYLE] = pysubs2.SSAStyle(
        fontname=FONTS["noto-sans"].family, fontsize=20, outline=0, shadow=0, borderstyle=1,
        alignment=pysubs2.Alignment.MIDDLE_CENTER, marginl=0, marginr=0, marginv=0,
    )


def _brand_size(css_size: float) -> int:
    """Tamanho no ASS para o texto da marca ter `css_size` px de "em" (igual ao CSS da prévia)."""
    from .subtitles import _em_per_ass_size
    return max(1, round(css_size / _em_per_ass_size(FONTS[BRAND_FONT].path)))


def _brand_width(text: str, size: int, spacing: float = 0.0) -> float:
    from .subtitles import text_width
    return text_width(text, size, FONTS[BRAND_FONT].path, spacing)


# ---------- Marca: abertura e marca d'água ----------

@dataclass(frozen=True)
class _BrandLayout:
    mic_h: float
    mic_w: float
    name_size: int
    name_w: float
    gap: float
    mic: tuple[float, float]        # centro do microfone, no centro da tela
    name: tuple[float, float]       # centro do nome
    mark_mic: tuple[float, float]   # os mesmos centros na marca d'água
    mark_name: tuple[float, float]


def _brand_layout(frame: Frame, corner: str = "bottom-right") -> _BrandLayout:
    w, h = frame.width, frame.height
    mic_h = frame.cqw(9)
    mic_w = mic_h * logo_aspect()
    name_size = _brand_size(frame.cqw(4.6))
    name_w = _brand_width(BRAND, name_size)
    gap = frame.cqw(1.4)
    group_w, group_h = mic_w + gap + name_w, mic_h
    left, top = w / 2 - group_w / 2, h / 2 - group_h / 2
    mic = (left + mic_w / 2, h / 2)
    name = (left + mic_w + gap + name_w / 2, h / 2)
    # Marca d'água: o grupo encolhe pelo canto escolhido e encosta na margem.
    right, bottom = corner.endswith("right"), corner.startswith("bottom")
    anchor = (left + group_w if right else left, top + group_h if bottom else top)
    target = (w - frame.cqw(2.2) if right else frame.cqw(2.2), h - frame.cqw(1.8) if bottom else frame.cqw(1.8))
    to_corner = lambda p: (target[0] + (p[0] - anchor[0]) * MARK_SCALE, target[1] + (p[1] - anchor[1]) * MARK_SCALE)
    return _BrandLayout(mic_h, mic_w, name_size, name_w, gap, mic, name, to_corner(mic), to_corner(name))


def add_brand_intro(subs: pysubs2.SSAFile, frame: Frame, opts: KaraokeOptions, start: float = 0.0) -> None:
    """0–0,6 s: o microfone aparece; 0,3–1,5 s: o nome entra e se pinta de amarelo; 1,65–2,5 s: tudo vai
    para o canto, onde continua como marca d'água (add_watermark)."""
    L = _brand_layout(frame, opts.brand_corner)
    color, accent = _c(opts.brand_color), _c(opts.brand_accent)
    move_from, end = start + 1.65, start + BRAND_SECONDS
    mark = round(MARK_SCALE * 100)
    alpha = f"&H{MARK_ALPHA:02X}&"
    mic = logo_drawing(L.mic_h)
    # anel de luz atrás do microfone
    ring = _circle(frame.cqw(11), frame.cqw(11), frame.cqw(11))
    _add(subs, start, start + 1.75, _draw(*L.mic, ring, opts.brand_color, extra=(
        f"\\blur{round(frame.cqw(2.4))}\\alpha&HFF&\\fscx20\\fscy20"
        f"\\t(50,560,\\alpha&HA0&\\fscx60\\fscy60)\\t(560,1750,\\alpha&HFF&\\fscx125\\fscy125)")), layer=LAYER_SCENE)
    # microfone: "pop" e depois o caminho até o canto
    mx, my = L.mic
    _add(subs, start, end, (
        f"{{\\an5\\move({round(mx)},{round(my)},{round(L.mark_mic[0])},{round(L.mark_mic[1])},{_ms(move_from - start)},"
        f"{_ms(end - start)})\\bord0\\shad0\\1c{color}\\fscx0\\fscy0\\frz20"
        f"\\t(0,420,\\fscx112\\fscy112\\frz0)\\t(420,600,\\fscx100\\fscy100)"
        f"\\t({_ms(move_from - start)},{_ms(end - start)},0.6,\\fscx{mark}\\fscy{mark}\\alpha{alpha})\\p3}}{mic}{{\\p0}}"),
        layer=LAYER_SCENE + 1)
    # nome: entra deslizando e se pinta (karaokê) ...
    nx, ny = L.name
    slide = frame.cqw(2)
    _add(subs, start, move_from, (
        f"{{\\an5\\move({round(nx - slide)},{round(ny)},{round(nx)},{round(ny)},300,800)\\fs{L.name_size}"
        f"\\1c{accent}\\2c{color}\\alpha&HFF&\\t(300,800,\\alpha&H00&)\\k40\\kf100}}{BRAND}"), style=BRAND_STYLE,
        layer=LAYER_SCENE + 1)
    # ... e vai junto para o canto, voltando ao branco
    _add(subs, move_from, end, (
        f"{{\\an5\\move({round(nx)},{round(ny)},{round(L.mark_name[0])},{round(L.mark_name[1])})\\fs{L.name_size}"
        f"\\1c{accent}\\t(0,250,\\1c{color})\\t(0,{_ms(end - move_from)},0.6,\\fscx{mark}\\fscy{mark}\\alpha{alpha})}}{BRAND}"),
        style=BRAND_STYLE, layer=LAYER_SCENE + 1)


def add_watermark(subs: pysubs2.SSAFile, frame: Frame, opts: KaraokeOptions, start: float, end: float) -> None:
    """Marca d'água parada no canto escolhido."""
    L = _brand_layout(frame, opts.brand_corner)
    mark = round(MARK_SCALE * 100)
    common = f"\\fscx{mark}\\fscy{mark}\\alpha&H{MARK_ALPHA:02X}&"
    _add(subs, start, end, _draw(*L.mark_mic, logo_drawing(L.mic_h), opts.brand_color, extra=common))
    _add(subs, start, end, f"{{\\an5\\pos({round(L.mark_name[0])},{round(L.mark_name[1])})\\fs{L.name_size}"
                           f"\\1c{_c(opts.brand_color)}{common}}}{BRAND}", style=BRAND_STYLE)


# ---------- Título e artista ----------

TYPE_MS = 55                 # máquina de escrever: uma letra a cada 55 ms


def _escape(text: str) -> str:
    return text.replace("\\", "\\​").replace("{", "(").replace("}", ")")


def add_title_card(subs: pysubs2.SSAFile, frame: Frame, opts: KaraokeOptions, look, kind: str,
                   start: float, end: float, center_y: float, delay: float, title_size: int, artist_size: int,
                   fade_out: bool = True) -> None:
    """Título (e artista) com a animação e o adorno escolhidos. kind = "title" ou "outro".

    look: o _Look de subtitles.py (fonte, contorno, espaçamento e brilho já na escala do vídeo).
    """
    from .subtitles import MAX_WIDTH_RATIO, _fit_percent, text_width
    title, artist = opts.title, opts.artist
    if not (title or artist):
        return
    style = getattr(opts, f"{kind}_style")
    adorn = getattr(opts, f"{kind}_adornment")
    upper = lambda t: t.upper() if t and opts.uppercase else t
    main, sub = upper(title or artist), upper(artist) if title and artist else None
    font: FontChoice = look.font
    max_w = frame.width * MAX_WIDTH_RATIO
    fit_main = _fit_percent(_escape(main), title_size, look.outline, max_w, font.path, look.spacing)
    fit_sub = _fit_percent(_escape(sub), artist_size, look.outline, max_w, font.path, look.spacing) if sub else 100
    main_w = text_width(main, title_size, font.path, look.spacing) * fit_main / 100
    sub_w = text_width(sub, artist_size, font.path, look.spacing) * fit_sub / 100 if sub else 0
    # título e artista centralizados juntos em center_y
    if sub:
        spacing = round(0.25 * title_size)
        top = center_y - (title_size + spacing + artist_size) / 2
        y_main, y_sub = top + title_size / 2, top + title_size + spacing + artist_size / 2
    else:
        y_main, y_sub = center_y, None
    cx = frame.width / 2
    D = _ms(delay)
    fade = f"\\fad(0,{CARD_FADE_MS})" if fade_out else ""
    hl, tx = _c(opts.highlight_color), _c(opts.text_color)
    base = f"\\an5\\pos({round(cx)},{{y}}){look.effects}{fade}"
    typed_ms = len(main) * TYPE_MS if style == "maquina" else 0

    # --- título ---
    p = fit_main
    head = base.format(y=round(y_main))
    safe = _escape(main)
    if style == "cinema":
        # as letras chegam espaçadas e desfocadas e se juntam devagar (tracking), como abertura de filme
        extra = min(title_size * 0.34, max(0.0, (frame.width * 0.96 - main_w) / max(1, len(main))))
        wide, near = look.spacing + extra * 100 / max(p, 1), look.spacing
        blur = round(frame.cqw(0.7))
        end_blur = f"\\blur{look.glow:g}" if look.glow else "\\blur0"
        text = (f"{{{head}\\fscx{round(p * 1.04)}\\fscy{round(p * 1.04)}\\fsp{wide:.1f}\\blur{blur}\\alpha&HFF&"
                f"\\t({D},{D + 600},\\alpha&H00&)\\t({D},{D + 1600},0.35,\\fsp{near:g}\\fscx{p}\\fscy{p}{end_blur})}}{safe}")
    elif style == "karaoke":
        text = (f"{{{head}\\fscx{p}\\fscy{p}\\1c{hl}\\2c{tx}\\alpha&HFF&\\t({D},{D + 300},\\alpha&H00&)"
                f"\\k{(D + 300) // 10}\\kf140}}{safe}")
    elif style == "maquina":
        chars = "".join(
            f"{{\\alpha&HFF&\\t({D + i * TYPE_MS},{D + i * TYPE_MS + 1},\\alpha&H00&)}}{_escape(ch)}"
            for i, ch in enumerate(main))
        text = f"{{{head}\\fscx{p}\\fscy{p}}}" + chars
    else:  # show
        small, over = round(p * 0.5), round(p * 1.08)
        text = (f"{{{head}\\fscx{small}\\fscy{small}\\alpha&HFF&\\t({D + 250},{D + 600},\\fscx{over}\\fscy{over}\\alpha&H00&)"
                f"\\t({D + 600},{D + 850},\\fscx{p}\\fscy{p})}}{safe}")
    from .subtitles import TITLE_STYLE, ARTIST_STYLE, LAYER_TEXT
    _add(subs, start, end, text, style=TITLE_STYLE, layer=LAYER_TEXT)

    # cursor da máquina de escrever, piscando no fim do texto
    if style == "maquina":
        cur_w, cur_h = max(2.0, title_size * 0.08), title_size * 0.62
        x = cx + main_w / 2 + title_size * 0.06 + cur_w / 2
        blink = "".join(f"\\t({t},{t + 1},\\alpha&HFF&)\\t({t + 400},{t + 401},\\alpha&H00&)"
                        for t in range(D + 400, _ms(end - start), 800))
        _add(subs, start, end, _draw(x, y_main, _rect(0, 0, cur_w, cur_h), opts.highlight_color, extra=fade + blink),
             layer=LAYER_TEXT)

    # --- artista ---
    if sub:
        sub_at = {"karaoke": D + 1500, "cinema": D + 900}.get(style, D + 450 + typed_ms)
        rise = round(frame.cqw(1.4))
        text = (f"{{\\an5\\move({round(cx)},{round(y_sub + rise)},{round(cx)},{round(y_sub)},{sub_at},{sub_at + 500})"
                f"{look.effects}{fade}\\fscx{fit_sub}\\fscy{fit_sub}\\alpha&HFF&\\t({sub_at},{sub_at + 500},\\alpha&H00&)}}"
                f"{_escape(sub)}")
        _add(subs, start, end, text, style=ARTIST_STYLE, layer=LAYER_TEXT)

    # --- caixa do bloco (para moldura, lâmpadas, linhas e notas) ---
    pad_x, pad_y = frame.cqw(3.2), frame.cqw(1.6)
    box_w = max(main_w, sub_w) + 2 * pad_x
    top_y = y_main - title_size / 2 - pad_y
    bottom_y = (y_sub + artist_size / 2 if sub else y_main + title_size / 2) + pad_y
    box_h = bottom_y - top_y
    box_x = cx - box_w / 2

    if style == "show":
        _add_bulbs(subs, frame, start, end, box_x, top_y, box_w, box_h, D, fade)
    if adorn == "sublinhado":
        # traço que se desenha do centro para fora, embaixo do título, com uma bolinha em cada ponta
        thick = max(2.0, frame.cqw(0.3))
        length = main_w * 0.9
        gap_under = (round(0.25 * title_size) * 0.45) if sub else title_size * 0.06
        y_line = y_main + title_size * 0.5 + gap_under
        t1, t2 = D + 350, D + 1100
        bar = _round_rect(0, 0, length, thick, thick / 2)
        _add(subs, start, end, _draw(cx, y_line, bar, opts.highlight_color,
                                     extra=f"\\fscx0\\t({t1},{t2},\\fscx100){fade}"))
        r = thick * 1.6
        dot = _circle(r, r, r)
        for side in (-1, 1):
            x_end = cx + side * length / 2
            # a bolinha acompanha a ponta do traço e dá um pulso quando chega
            _add(subs, start, end, (
                f"{{\\an5\\move({round(cx)},{round(y_line)},{round(x_end)},{round(y_line)},{t1},{t2})\\bord0\\shad0"
                f"\\1c{_c(opts.highlight_color)}\\alpha&HFF&\\t({t1},{t1 + 150},\\alpha&H00&)"
                f"\\t({t2},{t2 + 140},\\fscx170\\fscy170)\\t({t2 + 140},{t2 + 300},\\fscx100\\fscy100){fade}\\p3}}{dot}{{\\p0}}"))
    elif adorn == "moldura":
        inset, border, radius = frame.cqw(0.6), max(2.0, frame.cqw(0.3)), frame.cqw(1.2)
        x, y, w, h = box_x - inset, top_y - inset, box_w + 2 * inset, box_h + 2 * inset
        ring = _round_rect(0, 0, w, h, radius) + " " + _round_rect(border, border, w - 2 * border, h - 2 * border,
                                                                  max(0.0, radius - border), reverse=True)
        mid_x = round(cx)
        clip = (f"\\clip({mid_x},0,{mid_x + 1},{frame.height})"
                f"\\t({D + 200},{D + 1000},0.5,\\clip(0,0,{frame.width},{frame.height}))")
        _add(subs, start, end, _draw(x, y, ring, opts.highlight_color, an=7, extra=clip + fade))
    elif adorn == "notas":
        _add_notes(subs, frame, start, end, box_x, top_y, box_w, box_h, delay, opts.highlight_color, fade)


def _add_bulbs(subs, frame: Frame, start: float, end: float, x: float, y: float, w: float, h: float,
               D: int, fade: str) -> None:
    """Moldura de lâmpadas: duas metades acendem alternadas a cada 0,5 s."""
    r = max(2.0, frame.cqw(0.28))
    step = frame.cqw(1.7)
    points: list[tuple[float, float]] = []
    nx, ny = max(2, round(w / step)), max(2, round(h / step))
    points += [(x + w * i / nx, y) for i in range(nx)] + [(x + w, y + h * i / ny) for i in range(ny)]
    points += [(x + w - w * i / nx, y + h) for i in range(nx)] + [(x, y + h - h * i / ny) for i in range(ny)]
    total = _ms(end - start)
    for parity in (0, 1):
        # coordenadas a partir de (x - r, y - r), para nenhuma ficar negativa
        dots = " ".join(_circle(px - x + r, py - y + r, r) for k, (px, py) in enumerate(points) if k % 2 == parity)
        toggles = "".join(
            f"\\t({t},{t + 1},\\alpha&H{'00' if (n + parity) % 2 == 0 else '90'}&)"
            for n, t in enumerate(range(D, total, 500)))
        _add(subs, start, end, _draw(x - r, y - r, dots, "#FFE58A", an=7,
                                     extra=f"\\blur{round(frame.cqw(0.25))}\\alpha&HFF&{toggles}{fade}"))


NOTE_SPOTS = [(-0.06, 0.10, False), (1.04, 0.00, True), (-0.10, 0.70, True),
              (1.08, 0.60, False), (0.20, -0.30, False), (0.78, 1.10, True)]   # mesmas posições da prévia
NOTE_CYCLE = 2.6


def _add_notes(subs, frame: Frame, start: float, end: float, x: float, y: float, w: float, h: float,
               delay: float, color: str, fade: str) -> None:
    """Notas musicais que sobem, giram um pouco e somem, em volta do título."""
    size = frame.cqw(3)
    rise, drop = frame.cqw(4), frame.cqw(1)
    cycle_ms = _ms(NOTE_CYCLE)
    for k, (fx, fy, beamed) in enumerate(NOTE_SPOTS):
        px, py = x + w * fx, y + h * fy
        drawing = _note(size, beamed)
        t = start + delay + 0.1 + 0.4 * k
        while t < end - 0.3:
            stop = min(end, t + NOTE_CYCLE)
            _add(subs, t, stop, (
                f"{{\\an5\\move({round(px)},{round(py + drop)},{round(px)},{round(py - rise)},0,{cycle_ms})"
                f"\\bord0\\shad0\\1c{_c(color)}\\frz10\\alpha&HFF&\\t(0,{cycle_ms // 5},\\alpha&H1A&)"
                f"\\t({cycle_ms // 5},{cycle_ms},\\alpha&HFF&\\frz-12){fade}\\p3}}{drawing}{{\\p0}}"))
            t += NOTE_CYCLE


# ---------- Tela final ----------

OUTRO_TITLE_Y = 0.305   # o título fica no alto; a marca e o "Mais uma?" embaixo


def add_outro(subs: pysubs2.SSAFile, frame: Frame, opts: KaraokeOptions, look, start: float, end: float,
              title_size: int, artist_size: int) -> None:
    """Título e artista (se houver), a marca grande e "Mais uma?"; escurece no fim."""
    has_title = bool(opts.title or opts.artist)
    if has_title:
        add_title_card(subs, frame, opts, look, "outro", start, end, frame.height * OUTRO_TITLE_Y, 0.2,
                       title_size, artist_size, fade_out=False)
    t_mic, t_sweep = (1.4, 2.2) if has_title else (0.2, 1.0)
    mic_h = frame.cqw(10)
    q_size, b_size = _brand_size(frame.cqw(4.4)), _brand_size(frame.cqw(1.5))
    gap = frame.cqw(0.8)
    # coluna centralizada: microfone, "Mais uma?", nome pequeno
    q_h, b_h = frame.cqw(4.4), frame.cqw(1.5)
    total = mic_h + gap + q_h + gap + b_h
    center = frame.height * (0.66 if has_title else 0.5)
    top = center - total / 2
    cx = frame.width / 2
    y_mic, y_q, y_b = top + mic_h / 2, top + mic_h + gap + q_h / 2, top + mic_h + gap + q_h + gap + b_h / 2
    T1, T2 = _ms(t_mic), _ms(t_sweep)
    color, accent = _c(opts.brand_color), _c(opts.brand_accent)
    _add(subs, start, end, _draw(cx, y_mic, logo_drawing(mic_h), opts.brand_color, extra=(
        f"\\fscx0\\fscy0\\frz20\\t({T1},{T1 + 420},\\fscx112\\fscy112\\frz0)\\t({T1 + 420},{T1 + 600},\\fscx100\\fscy100)")))
    _add(subs, start, end, (f"{{\\an5\\pos({round(cx)},{round(y_q)})\\fs{q_size}\\1c{accent}\\2c{color}"
                            f"\\alpha&HFF&\\t({T1},{T1 + 500},\\alpha&H00&)"
                            f"\\k{T2 // 10}\\kf100}}Mais uma?"), style=BRAND_STYLE)
    _add(subs, start, end, (f"{{\\an5\\pos({round(cx)},{round(y_b)})\\fs{b_size}\\fsp{round(frame.cqw(0.3))}\\1c{color}"
                            f"\\alpha&HFF&\\t({T1},{T1 + 500},\\alpha&H4D&)}}{BRAND}"), style=BRAND_STYLE)
    # escurece no fim
    dur = _ms(end - start)
    _add(subs, start, end, _draw(0, 0, _rect(0, 0, frame.width, frame.height), "#000000", an=7, extra=(
        f"\\alpha&HFF&\\t({max(0, dur - OUTRO_FADE_MS)},{dur},\\alpha&H00&)")), layer=LAYER_SCENE + 3)
