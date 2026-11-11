"""Personalização do vídeo: fundo, fonte, efeitos da letra, animações, contagem e tela final."""
import re
import shutil
import subprocess

import numpy as np
import pysubs2
import pytest

from onemoresong import pipeline, render
from onemoresong.config import KaraokeOptions
from onemoresong.fonts import FONTS
from onemoresong.pipeline import AudioSource
from onemoresong.render import filter_graph, probe_duration, render_preview, render_video
from onemoresong.subtitles import (
    BOX_STYLE, COUNTDOWN_STYLE, OUTRO_MAX, OUTRO_SHOW, POP_STYLE, STYLE, TITLE_STYLE, audio_offset, audio_padding,
    build_ass, plan_outro, slot_positions, text_width,
)
from onemoresong.timing import Line, Word

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg")
LIBX264 = [e for e in render.ENCODERS if e[0] == "libx264"]


def line(*words):
    return Line([Word(t, s, e) for t, s, e in words])


LINES = [
    line(("Acendo", 8.0, 8.6), ("a", 8.6, 8.8), ("luz", 8.8, 9.4), ("da", 9.4, 9.6), ("cidade", 9.6, 10.6)),
    line(("Quando", 11.0, 11.5), ("a", 11.5, 11.6), ("noite", 11.6, 12.2), ("chega", 12.2, 12.8)),
    line(("devagar", 20.0, 21.0)),
]


def load(tmp_path, opts, lines=LINES, **kw):
    return pysubs2.load(str(build_ass(lines, opts, tmp_path / "out.ass", **kw)))


def karaoke(subs):
    return [e for e in subs.events if e.style == STYLE]


# ---------- opções ----------

def test_defaults_keep_the_original_look():
    opts = KaraokeOptions()
    assert (opts.background_type, opts.font, opts.fill_mode, opts.position, opts.countdown) == (
        "solid", "noto-sans", "sweep", "center", "dots")
    assert not any([opts.uppercase, opts.word_pop, opts.fade_lines, opts.dim_next, opts.outro, opts.grain, opts.vignette])
    assert opts.visualizer == "none" and opts.line_box == 0 and opts.glow == 0 and opts.shadow == 0


@pytest.mark.parametrize("field, value", [
    ("background_type", "foto"), ("gradient_type", "zigue"), ("visualizer", "luzes"), ("fill_mode", "pisca"),
    ("position", "lado"), ("countdown", "foguete"), ("font", "comic-sans"),
])
def test_invalid_choices_are_rejected(field, value):
    with pytest.raises(ValueError):
        KaraokeOptions(**{field: value})


@pytest.mark.parametrize("field, value", [
    ("gradient_speed", 11), ("background_blur", -1), ("background_dim", 0.9), ("letter_spacing", 31),
    ("shadow", 16), ("glow", 21), ("line_box", 0.95), ("gradient_speed", "rápido"),
])
def test_numbers_out_of_range_are_rejected(field, value):
    with pytest.raises(ValueError):
        KaraokeOptions(**{field: value})


def test_gradient_needs_two_to_four_colors():
    assert KaraokeOptions(gradient_colors=["#fff", "000000"]).gradient_colors == ("#FFFFFF", "#000000")
    with pytest.raises(ValueError, match="gradiente"):
        KaraokeOptions(gradient_colors=["#FFFFFF"])
    with pytest.raises(ValueError, match="gradiente"):
        KaraokeOptions(gradient_colors=["#FFFFFF"] * 5)


def test_image_and_video_backgrounds_need_a_file(tmp_path):
    with pytest.raises(ValueError, match="imagem"):
        KaraokeOptions(background_type="image")
    with pytest.raises(ValueError, match="vídeo"):
        KaraokeOptions(background_type="video")
    with pytest.raises(ValueError, match="não encontrado"):
        KaraokeOptions(background_type="image", background_image=str(tmp_path / "sumiu.png"))
    image = tmp_path / "fundo.png"
    image.write_bytes(b"x")
    assert KaraokeOptions(background_type="image", background_image=image).background_image == str(image)
    # Um arquivo que sobrou de outro tipo de fundo não atrapalha.
    assert KaraokeOptions(background_type="solid", background_image=str(tmp_path / "sumiu.png")).background_type == "solid"


# ---------- fontes ----------

@pytest.mark.parametrize("font", list(FONTS.values()), ids=list(FONTS))
def test_every_font_is_bundled_with_license_and_portuguese_accents(font):
    from PIL import Image, ImageDraw, ImageFont
    assert font.path.is_file()
    assert font.family
    face = ImageFont.truetype(str(font.path), 40)

    def draw(ch):
        image = Image.new("L", (80, 80))
        ImageDraw.Draw(image).text((10, 10), ch, font=face, fill=255)
        return image.tobytes()
    missing = draw("\ue000")   # caractere privado: sai o glifo de "não existe"
    assert [ch for ch in "ãõçéêáíóúâÃÉÇ" if draw(ch) == missing] == []
    stem = font.file.split("-")[0].lower()
    assert any(p.name.lower().startswith("license-") and stem[:5] in p.name.lower() for p in font.path.parent.iterdir())


def test_font_choice_sets_family_and_weight(tmp_path):
    noto = load(tmp_path, KaraokeOptions()).styles[STYLE]
    assert (noto.fontname, noto.bold) == ("Noto Sans", True)
    anton = load(tmp_path, KaraokeOptions(font="anton")).styles[STYLE]
    assert (anton.fontname, anton.bold) == ("Anton", False)   # arquivo de peso único: sem negrito artificial


def test_dots_countdown_always_uses_noto_sans(tmp_path):
    styles = load(tmp_path, KaraokeOptions(font="bebas-neue")).styles
    assert styles[COUNTDOWN_STYLE].fontname == "Noto Sans"            # tem o "•"
    styles = load(tmp_path, KaraokeOptions(font="bebas-neue", countdown="numbers")).styles
    assert styles[COUNTDOWN_STYLE].fontname == "Bebas Neue"


def test_text_width_depends_on_font_and_spacing():
    noto = text_width("Acendo a luz", 100)
    anton = text_width("Acendo a luz", 100, FONTS["anton"].path)
    assert anton != pytest.approx(noto, rel=0.05)
    assert text_width("abc", 100, spacing=10) == pytest.approx(text_width("abc", 100) + 30)


# ---------- letra ----------

@pytest.mark.parametrize("mode, tag", [("sweep", "kf"), ("word", "k")])
def test_fill_mode_picks_the_karaoke_tag(tmp_path, mode, tag):
    text = karaoke(load(tmp_path, KaraokeOptions(fill_mode=mode)))[0].text
    assert f"{{\\{tag}60}}Acendo " in text


def test_uppercase_applies_to_lyrics_and_title(tmp_path):
    subs = load(tmp_path, KaraokeOptions(uppercase=True, title="Luz da Cidade"))
    assert "ACENDO" in karaoke(subs)[0].text and "Acendo" not in karaoke(subs)[0].text
    assert [e.plaintext for e in subs.events if e.style == TITLE_STYLE] == ["LUZ DA CIDADE"]


def test_spacing_glow_and_shadow(tmp_path):
    subs = load(tmp_path, KaraokeOptions(letter_spacing=4, glow=6, shadow=5, shadow_color="#FF0000"))
    text = karaoke(subs)[0].text
    assert "\\fsp4" in text and "\\blur6" in text
    style = subs.styles[STYLE]
    assert style.shadow == 5 and style.backcolor.r == 255 and style.backcolor.a < 255


def test_effects_scale_with_resolution(tmp_path):
    subs = load(tmp_path, KaraokeOptions(letter_spacing=6, glow=6, shadow=3, resolution="1280x720"))
    text = karaoke(subs)[0].text
    assert "\\fsp4" in text and "\\blur4" in text and subs.styles[STYLE].shadow == 2


def test_default_lyrics_have_no_extra_tags(tmp_path):
    subs = load(tmp_path, KaraokeOptions())
    for event in karaoke(subs):
        assert not re.search(r"\\(fsp|blur|fad|1a|t\()", event.text)
    assert POP_STYLE not in subs.styles and BOX_STYLE not in subs.styles


@pytest.mark.parametrize("position", ["top", "center", "bottom"])
def test_positions_keep_both_lines_inside_the_frame(position):
    for size in (40, 100, 150):
        top, bottom = slot_positions(1080, size, position)
        assert size * 0.5 < top < bottom < 1080 - size * 0.5


def test_positions_move_the_lines(tmp_path):
    def ys(position):
        return sorted({int(re.search(r"\\pos\(\d+,(\d+)\)", e.text).group(1))
                       for e in karaoke(load(tmp_path, KaraokeOptions(position=position)))})
    top, center, bottom = ys("top"), ys("center"), ys("bottom")
    assert top[0] < center[0] < bottom[0]
    assert center == list(slot_positions(1080, 100, "center"))


def test_line_box_covers_the_lyrics_while_they_are_on_screen(tmp_path):
    subs = load(tmp_path, KaraokeOptions(line_box=0.5, line_box_color="#102030"))
    boxes = [e for e in subs.events if e.style == BOX_STYLE]
    lyrics = karaoke(subs)
    # As duas primeiras linhas ficam juntas; a terceira vem depois de uma pausa longa: duas faixas.
    assert len(boxes) == 2
    assert boxes[0].start == lyrics[0].start and boxes[1].end == lyrics[2].end
    assert all(b.layer < e.layer for b in boxes for e in lyrics)
    style = subs.styles[BOX_STYLE]
    assert (style.primarycolor.r, style.primarycolor.g, style.primarycolor.b) == (0x10, 0x20, 0x30)
    assert style.primarycolor.a == round(255 * 0.5)
    assert "\\p1" in boxes[0].text


def test_fade_and_dim_next_line(tmp_path):
    subs = load(tmp_path, KaraokeOptions(fade_lines=True, dim_next=True))
    first = karaoke(subs)[0]
    assert "\\fad(200,200)" in first.text
    lead_ms = 8000 - first.start   # a linha aparece antes de ser cantada
    assert f"\\t({lead_ms - 150},{lead_ms},\\1a&H00&\\2a&H00&\\3a&H00&)" in first.text
    assert "\\2a&H8C&" in first.text


def test_word_pop_draws_each_word_over_the_line(tmp_path):
    subs = load(tmp_path, KaraokeOptions(word_pop=True))
    pops = [e for e in subs.events if e.style == POP_STYLE]
    assert [e.plaintext for e in pops[:5]] == ["Acendo", "a", "luz", "da", "cidade"]
    assert [(e.start, e.end) for e in pops[:2]] == [(8000, 8600), (8600, 8800)]
    xs = [int(re.search(r"\\pos\((\d+),", e.text).group(1)) for e in pops[:5]]
    assert xs == sorted(xs)
    # As palavras ficam centradas como a linha inteira (que o libass centraliza em x = 960).
    width = text_width("Acendo a luz da cidade", 100)
    assert 960 - width / 2 < xs[0] < xs[-1] < 960 + width / 2
    assert all(re.fullmatch(r"\{[^}]*\\t\(0,\d+,[^)]*\)\\t\(\d+,\d+,[^)]*\)\}\S+", e.text) for e in pops)
    assert all(e.layer > karaoke(subs)[0].layer for e in pops)


def countdown_events_of(tmp_path, style, **kw):
    return [e for e in load(tmp_path, KaraokeOptions(countdown=style, **kw)).events if e.style == COUNTDOWN_STYLE]


def test_countdown_dots_go_out_one_per_second(tmp_path):
    dots = [e for e in countdown_events_of(tmp_path, "dots") if e.start == 5000]
    assert sorted(e.end for e in dots) == [6000, 7000, 8000]                # uma se apaga por segundo
    assert all("\\p3" in e.text and "\\fscx150" in e.text for e in dots)   # pulso antes de sumir


def test_countdown_numbers_pop(tmp_path):
    numbers = [e for e in countdown_events_of(tmp_path, "numbers") if e.plaintext.isdigit()]
    assert [e.plaintext for e in numbers][:3] == ["3", "2", "1"]
    assert all("\\fscx210" in e.text and "\\t(760,1000," in e.text for e in numbers)
    rings = [e for e in countdown_events_of(tmp_path, "numbers") if "\\p3" in e.text]
    assert len(rings) == len(numbers)                                       # uma onda atrás de cada número


def test_countdown_pill_drains_to_the_center(tmp_path):
    events = [e for e in countdown_events_of(tmp_path, "bar") if e.start == 5000]
    assert len(events) == 3 and all(e.end == 8000 for e in events)         # trilho, brilho e a pílula
    assert sum("\\t(200,3000,\\fscx0)" in e.text for e in events) == 2


def test_countdown_ball_bounces_onto_the_first_word(tmp_path):
    ball = [e for e in countdown_events_of(tmp_path, "ball") if 5000 <= e.start <= 8000]
    assert len(ball) == 3 * 8 + 1 and all("\\p3" in e.text for e in ball)  # 3 pulos em 8 pedaços + a queda
    assert ball[0].start == 5000 and ball[-1].start == 8000                # cai quando "Acendo" começa


def test_no_countdown(tmp_path):
    assert countdown_events_of(tmp_path, "none") == []


# ---------- tela final ----------

TITLED = dict(title="Luz da Cidade", artist="Banda Exemplo", outro=True)


def test_outro_needs_the_option_and_the_duration():
    assert plan_outro(LINES, KaraokeOptions(outro=True), 30.0) is not None   # não precisa de título
    assert plan_outro(LINES, KaraokeOptions(**TITLED), None) is None
    assert plan_outro(LINES, KaraokeOptions(title="x"), 30.0) is None        # opção desligada


def test_outro_adds_silence_when_the_song_ends_right_after_the_last_line():
    opts = KaraokeOptions(**TITLED)
    offset = audio_offset(LINES, opts)   # a abertura (marca + título) desloca tudo
    assert offset == 1.8
    plan = plan_outro(LINES, opts, 22.0)
    # Última linha acaba em 21,0 + 1,8 + 0,5 (some) + 1,0 de respiro = 24,3; fica 6 s: até 30,3.
    assert (plan.start, plan.end) == (24.3, 30.3) and plan.padding == pytest.approx(6.5)
    assert audio_padding(LINES, opts, 22.0) == pytest.approx(6.5)


def test_outro_in_a_long_instrumental_ending_shows_only_at_the_end():
    opts = KaraokeOptions(**TITLED)
    media_end = 80.0 + audio_offset(LINES, opts)
    plan = plan_outro(LINES, opts, 80.0)
    assert plan.padding == 0 and plan.end == media_end and plan.start == pytest.approx(media_end - OUTRO_MAX)
    assert plan.end - plan.start >= OUTRO_SHOW


def test_outro_events_in_the_subtitle(tmp_path):
    subs = load(tmp_path, KaraokeOptions(**TITLED), music_duration=22.0)
    titles = [(e.start, e.end) for e in subs.events if e.style == TITLE_STYLE]
    assert titles[-1] == (24300, 30300)
    assert any(e.plaintext == "Mais uma?" and e.start == 24300 for e in subs.events)


# ---------- fundo (FFmpeg) ----------

def test_filter_graph_for_each_background(tmp_path):
    image = tmp_path / "i.png"
    image.write_bytes(b"x")
    solid, _ = filter_graph(KaraokeOptions(), tmp_path / "a.ass", "1:a")
    assert "gblur" not in solid and "vignette" not in solid and "noise" not in solid and "[v]" in solid
    gradient = render.background_input(KaraokeOptions(background_type="gradient", gradient_type="spiral", gradient_speed=2))
    assert gradient[-1].startswith("gradients=") and ":n=3:" in gradient[-1] and "type=spiral" in gradient[-1]
    assert "speed=0.012" in gradient[-1]
    styled = KaraokeOptions(background_type="image", background_image=str(image), background_blur=20,
                            background_dim=0.4, background_motion=True, grain=True, vignette=True)
    assert render.background_input(styled)[:4] == ["-loop", "1", "-framerate", "30"]
    graph, _ = filter_graph(styled, None, None)
    for piece in ("zoompan=", "gblur=sigma=10.00", "drawbox=c=black@0.40:t=fill", "vignette=", "noise="):
        assert piece in graph


def test_filter_graph_audio_chain():
    graph, audio = filter_graph(KaraokeOptions(), None, "1:a")
    assert audio is None                                    # sem filtros de áudio: o instrumental vai direto
    graph, audio = filter_graph(KaraokeOptions(visualizer="waves"), None, "1:a", audio_delay=1.5, audio_padding=2)
    assert audio == "aout"
    assert "adelay=1500:all=1,apad=pad_dur=2,asplit=2[aout][aviz]" in graph and "showwaves" in graph
    graph, _ = filter_graph(KaraokeOptions(visualizer="bars", position="bottom"), None, "1:a")
    assert "showcqt" in graph and "vflip" in graph and "overlay=0:0" in graph


@pytest.fixture
def tone(tmp_path):
    path = tmp_path / "tom.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=330:duration=2.5",
                    "-ac", "2", "-ar", "44100", str(path)], check=True)
    return path


def png_array(path):
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB")).astype(int)


@needs_ffmpeg
def test_preview_draws_every_background_type(tmp_path):
    image = tmp_path / "fonte-imagem.png"
    video = tmp_path / "fonte-video.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=800x600:d=1", "-frames:v", "1",
                    str(image)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x240:r=10:d=1",
                    "-pix_fmt", "yuv420p", str(video)], check=True)
    cases = {
        "gradiente": KaraokeOptions(background_type="gradient", gradient_colors=("#FF0000", "#0000FF")),
        "imagem": KaraokeOptions(background_type="image", background_image=str(image), background_blur=8,
                                 background_motion=True, background_dim=0.3),
        "video": KaraokeOptions(background_type="video", background_video=str(video), grain=True, vignette=True),
        "ondas": KaraokeOptions(visualizer="waves", font="pacifico", word_pop=True, line_box=0.5),
        "barras": KaraokeOptions(visualizer="bars", position="bottom", font="bungee", glow=8),
    }
    for name, opts in cases.items():
        frame = png_array(render_preview(KaraokeOptions(**{**opts.__dict__, "resolution": "1280x720"}),
                                         tmp_path / f"{name}.png"))
        assert frame.shape == (720, 1280, 3), name
        assert frame.std() > 5, name   # não é uma tela lisa
    gradient = png_array(tmp_path / "gradiente.png")
    assert np.abs(gradient[10, 10] - gradient[-10, -10]).max() > 60   # as pontas têm cores diferentes


@needs_ffmpeg
def test_preview_title_screen(tmp_path):
    opts = KaraokeOptions(title="Luz da Cidade", background_color="#000000", resolution="1280x720")
    with_title = png_array(render_preview(opts, tmp_path / "t.png", screen="title"))
    assert (with_title.max(axis=2) > 100).any()


@needs_ffmpeg
def test_vignette_darkens_the_corners(tmp_path):
    frame = png_array(render_preview(KaraokeOptions(background_color="#808080", vignette=True, resolution="1280x720",
                                                    font_size=40), tmp_path / "v.png"))
    assert frame[5, 5].mean() < frame[360, 100].mean() - 20


@needs_ffmpeg
def test_video_with_outro_padding_and_visualizer(tmp_path, tone, monkeypatch):
    monkeypatch.setattr(render, "ENCODERS", LIBX264)
    lines = [line(("Olá", 0.5, 1.0), ("mundo", 1.0, 1.8))]
    opts = KaraokeOptions(title="Teste", outro=True, visualizer="bars", background_type="gradient",
                          resolution="1280x720")
    ass = build_ass(lines, opts, tmp_path / "o.ass", music_duration=2.5)

    delay, padding = audio_offset(lines, opts), audio_padding(lines, opts, 2.5)
    assert padding > 0
    out = render_video(tone, ass, opts, tmp_path / "o.mp4", audio_delay=delay, audio_padding=padding)
    assert probe_duration(out) == pytest.approx(2.5 + delay + padding, abs=0.15)



# ---------- palavra que sobe ----------

def test_jump_draws_each_word_and_lifts_it_when_sung(tmp_path):
    subs = load(tmp_path, KaraokeOptions(fill_mode="jump"))
    assert not [e for e in subs.events if e.style == STYLE and "\\k" in e.text]   # sem a linha de karaokê inteira
    acendo = [e for e in subs.events if e.style == STYLE and e.plaintext == "Acendo"]
    up = [e for e in acendo if "\\move(" in e.text]
    assert len(up) == 2 and up[0].start == 8000                           # sobe e desce quando é cantada
    y0, y1 = (int(v) for v in re.search(r"\\move\(\d+,(\d+),\d+,(\d+)", up[0].text).groups())
    assert y1 < y0                                                         # para cima
    after = [e for e in acendo if e.start > up[1].start]
    assert after and "\\fscx107\\fscy90" in after[0].text                 # amassa um pouco ao cair


# ---------- contador nas pausas longas ----------

def test_pause_counter_counts_down_long_breaks(tmp_path):
    # LINES: "chega" acaba em 12,8 e "devagar" começa em 20 -> pausa de 7,2 s (não conta); usa uma pausa longa:
    lines = [line(("um", 8.0, 9.0)), line(("dois", 30.0, 31.0))]
    off = load(tmp_path, KaraokeOptions(), lines=lines)
    assert not [e for e in off.events if e.plaintext == "INSTRUMENTAL"]    # desligado por padrão
    subs = load(tmp_path, KaraokeOptions(pause_counter=True), lines=lines)
    assert [e for e in subs.events if e.plaintext == "INSTRUMENTAL"]
    numbers = [int(e.plaintext) for e in subs.events if e.style == COUNTDOWN_STYLE and e.plaintext.isdigit()]
    assert numbers == sorted(numbers, reverse=True) and numbers[-1] == 4  # para antes da contagem normal (3 s)
    short = load(tmp_path, KaraokeOptions(pause_counter=True), lines=[line(("um", 8.0, 9.0)), line(("dois", 15.0, 16.0))])
    assert not [e for e in short.events if e.plaintext == "INSTRUMENTAL"]   # pausa curta: nada


def test_pause_counter_on_long_intro(tmp_path):
    lines = [line(("um", 20.0, 21.0)), line(("dois", 22.0, 23.0))]
    subs = load(tmp_path, KaraokeOptions(pause_counter=True, title="Musica"), lines=lines)
    intro = [e for e in subs.events if e.plaintext == "INTRODUÇÃO"]
    assert intro and intro[0].start >= 6000                     # só depois da marca e do título (até 6 s)
    nums = [int(e.plaintext) for e in subs.events if e.style == COUNTDOWN_STYLE and e.plaintext.isdigit()]
    assert nums and nums[-1] == 4 and max(nums) <= 14            # conta até a primeira linha, para antes dos 3 s
    short = load(tmp_path, KaraokeOptions(pause_counter=True), lines=[line(("um", 9.0, 10.0))])
    assert not [e for e in short.events if e.plaintext == "INTRODUÇÃO"]   # introdução curta: nada


def test_pause_counter_end_card(tmp_path):
    lines = [line(("um", 8.0, 9.0)), line(("dois", 10.0, 11.0))]
    ended = lambda subs: [e for e in subs.events if e.plaintext == "Acabou!"]
    # final instrumental longo: avisa logo depois da última linha e some antes da tela final
    subs = load(tmp_path, KaraokeOptions(pause_counter=True, outro=True), lines=lines, music_duration=40.0)
    card = ended(subs)
    assert card and abs(card[0].start - 11_900) < 300
    outro = plan_outro(lines, KaraokeOptions(outro=True), 40.0)
    assert card[0].end <= outro.start * 1000
    assert [e for e in subs.events if e.plaintext == "FIM DA LETRA"]
    # a tela final logo depois da última linha já diz que acabou: sem aviso
    assert not ended(load(tmp_path, KaraokeOptions(pause_counter=True, outro=True), lines=lines, music_duration=12.0))
    # desligado: nada
    assert not ended(load(tmp_path, KaraokeOptions(), lines=lines, music_duration=40.0))
