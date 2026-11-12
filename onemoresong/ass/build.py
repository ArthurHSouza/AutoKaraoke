"""Etapa 3: monta a legenda .ass do karaokê (cores, outline e preenchimento progressivo com \\kf).

Junta as peças dos outros módulos de ass/: a posição das linhas (layout), o texto e os efeitos da
letra (karaoke), a contagem (countdown), os contadores de pausa (pauses) e as cenas de abertura e
final (scenes). Com as opções padrão a legenda é a da primeira versão.
"""

from __future__ import annotations

from pathlib import Path

import pysubs2

from ..config import KaraokeOptions
from ..fonts import FONTS, SYMBOL_FONT
from ..timing import Line
from . import scenes
from .countdown import add_countdown
from .karaoke import (
    FILL_TAGS, LINE_FADE_MS, add_box_events, add_jump_events, add_pop_events, dim_tags, karaoke_text, word_text,
)
from .layout import LINE_SPACING, MAX_WIDTH_RATIO, REFERENCE_HEIGHT, layout_events, slot_positions
from .measure import fit_percent, fit_tag
from .pauses import add_pause_counters
from .styles import (
    ARTIST_STYLE, BOX_STYLE, COUNTDOWN_STYLE, LAYER_TEXT, POP_STYLE, STYLE, TITLE_STYLE, Look, ssa_color,
)
from .timeline import BRAND_SECONDS, TITLE_GAP, plan_outro, plan_title, shift_lines

TITLE_SCALE = 1.6           # título = 1,6 x a fonte da letra
ARTIST_SCALE = 0.8          # artista = 0,8 x a fonte da letra
SHADOW_ALPHA = 0x50         # sombra ~70% opaca


def build_ass(lines: list[Line], opts: KaraokeOptions, out_path: str | Path,
              music_duration: float | None = None, brand: bool = True) -> Path:
    """Gera o arquivo .ass do karaokê e devolve o caminho.

    music_duration: duração do instrumental (s); diz até quando vai a marca d'água e onde entra a
    tela final. brand=False tira a marca One More Song (usado nos testes que desenham só a letra).
    """
    if not lines:
        raise ValueError("Não há letra para gerar a legenda.")
    width, height = opts.size
    scale = height / REFERENCE_HEIGHT
    font = FONTS[opts.font]
    look = Look(
        font=font, font_size=round(opts.font_size * scale), outline=round(opts.outline_width * scale, 2),
        spacing=round(opts.letter_spacing * scale, 2), glow=round(opts.glow * scale, 2),
        shadow=round(opts.shadow * scale, 2),
    )
    font_size, outline = look.font_size, look.outline
    upper = opts.uppercase

    subs = pysubs2.SSAFile()
    subs.info.update({
        "PlayResX": str(width),
        "PlayResY": str(height),
        "WrapStyle": "2",                # nunca quebra linha sozinho; linhas longas são reduzidas
        "ScaledBorderAndShadow": "yes",
    })
    has_shadow = look.shadow > 0
    subs.styles[STYLE] = pysubs2.SSAStyle(
        fontname=font.family, fontsize=font_size, bold=font.bold,
        primarycolor=ssa_color(opts.highlight_color),   # parte já cantada
        secondarycolor=ssa_color(opts.text_color),      # parte ainda não cantada
        outlinecolor=ssa_color(opts.outline_color),
        backcolor=ssa_color(opts.shadow_color, alpha=SHADOW_ALPHA) if has_shadow else ssa_color("#000000", alpha=255),
        borderstyle=1, outline=outline, shadow=look.shadow,
        alignment=pysubs2.Alignment.MIDDLE_CENTER, marginl=0, marginr=0, marginv=0,
    )
    countdown = subs.styles[STYLE].copy()
    countdown.primarycolor = ssa_color(opts.highlight_color)
    if opts.countdown != "numbers":  # pontos (e a barra) ficam no Noto Sans, que tem o "•"
        countdown.fontname, countdown.bold = SYMBOL_FONT.family, SYMBOL_FONT.bold
    subs.styles[COUNTDOWN_STYLE] = countdown
    title_size, artist_size = round(font_size * TITLE_SCALE), round(font_size * ARTIST_SCALE)
    title_style = subs.styles[STYLE].copy()
    title_style.fontsize, title_style.primarycolor = title_size, ssa_color(opts.highlight_color)
    subs.styles[TITLE_STYLE] = title_style
    artist_style = subs.styles[STYLE].copy()
    artist_style.fontsize, artist_style.primarycolor = artist_size, ssa_color(opts.text_color)
    subs.styles[ARTIST_STYLE] = artist_style
    if opts.word_pop:
        subs.styles[POP_STYLE] = subs.styles[STYLE].copy()
    if opts.line_box:
        subs.styles[BOX_STYLE] = pysubs2.SSAStyle(
            fontname=SYMBOL_FONT.family, fontsize=20, outline=0, shadow=0, borderstyle=1,
            primarycolor=ssa_color(opts.line_box_color, alpha=round(255 * (1 - opts.line_box))),
            alignment=pysubs2.Alignment.TOP_LEFT, marginl=0, marginr=0, marginv=0,
        )

    center_x = width // 2
    gap = font_size * LINE_SPACING
    slot_y = slot_positions(height, font_size, opts.position)
    max_width = width * MAX_WIDTH_RATIO

    scenes.add_styles(subs)
    plan = plan_title(lines, opts, brand)
    offset = plan.offset if plan else 0.0
    # Com tela de título, tudo começa `offset` s depois, e a letra só aparece depois que o título some.
    events = layout_events(shift_lines(lines, offset), earliest=plan.end + TITLE_GAP if plan else 0.0)
    tag = FILL_TAGS[opts.fill_mode]
    fits: dict[int, int] = {}   # redução de cada linha (%), usada pela bolinha da contagem
    for event in events:
        plain = " ".join(word_text(w.text, upper) for w in event.line.words)
        percent = fit_percent(plain, font_size, outline, max_width, font.path, look.spacing)
        extra = look.effects
        if opts.fade_lines:
            extra += f"\\fad({LINE_FADE_MS},{LINE_FADE_MS})"
        if opts.dim_next:
            extra += dim_tags(event)
        fits[id(event)] = percent
        if opts.fill_mode == "jump":
            add_jump_events(subs, event, opts, look, upper, center_x, slot_y[event.slot], percent)
            continue
        prefix = f"{{\\an5\\pos({center_x},{slot_y[event.slot]}){fit_tag(percent)}{extra}}}"
        subs.append(pysubs2.SSAEvent(
            start=round(event.start * 1000), end=round(event.end * 1000),
            style=STYLE, text=prefix + karaoke_text(event, tag, upper), layer=LAYER_TEXT,
        ))
        if opts.word_pop:
            add_pop_events(subs, event, look, upper, center_x, slot_y[event.slot], percent)

    if opts.line_box:
        add_box_events(subs, events, width, slot_y, font_size)

    add_countdown(subs, events, opts, look, offset, center_x, slot_y, gap, font_size, fits)
    outro = plan_outro(lines, opts, music_duration, brand)
    if opts.pause_counter:
        intro_end = plan.end if plan else 0.0
        if outro:
            tail_end = outro.start
        elif music_duration is not None:
            tail_end = music_duration + offset
        else:
            tail_end = None
        add_pause_counters(subs, events, opts, look, center_x, slot_y, font_size, intro_end, tail_end)

    frame = scenes.Frame(width, height)
    if brand:
        # Marca no centro e, depois, no canto até a tela final (ou até o fim do vídeo).
        scenes.add_brand_intro(subs, frame, opts)
        if outro:
            mark_end = outro.start
        elif music_duration is not None:
            mark_end = music_duration + offset
        else:
            mark_end = max(e.end for e in events) + 2.0
        scenes.add_watermark(subs, frame, opts, BRAND_SECONDS, mark_end)
    if plan and (opts.title or opts.artist):
        lead = BRAND_SECONDS if brand else 0.0
        scenes.add_title_card(subs, frame, opts, look, "title", lead, plan.end, height / 2, 0.0,
                              title_size, artist_size)
    if outro:
        scenes.add_outro(subs, frame, opts, look, outro.start, outro.end, title_size, artist_size)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subs.save(str(out_path), format_="ass")
    return out_path
