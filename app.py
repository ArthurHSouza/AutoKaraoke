"""Interface web local do One More Song (Gradio). Rode com: .venv/bin/python app.py"""

from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")  # nada é enviado para fora

import gradio as gr

from onemoresong import cache as storage
from onemoresong import pipeline, sync_ui
from onemoresong.config import (
    FONT_SIZE_MAX, FONT_SIZE_MIN, OUTLINE_MAX, OUTLINE_MIN, RESOLUTIONS, KaraokeOptions,
)
from onemoresong.lyrics import clean_lyrics
from onemoresong.render import render_preview

LANGUAGES = [
    ("Automático", "auto"), ("Inglês", "en"), ("Português", "pt"), ("Espanhol", "es"),
    ("Francês", "fr"), ("Italiano", "it"), ("Alemão", "de"), ("Japonês", "ja"), ("Coreano", "ko"),
]
LANGUAGE_NAMES = {code: name for name, code in LANGUAGES}
DEFAULTS = KaraokeOptions()
PREVIEW_DIR = Path(tempfile.mkdtemp(prefix="onemoresong-preview-"))


def make_options(bg, text, highlight, outline_color, outline_width, font_size, lyrics, language, resolution,
                 title=None, artist=None) -> KaraokeOptions:
    try:
        return KaraokeOptions(
            background_color=bg, text_color=text, highlight_color=highlight, outline_color=outline_color,
            outline_width=outline_width, font_size=font_size, lyrics=lyrics, language=language, resolution=resolution,
            title=title, artist=artist,
        )
    except ValueError as e:
        raise gr.Error(str(e)) from None


def preview(bg, text, highlight, outline_color, outline_width, font_size, resolution):
    opts = make_options(bg, text, highlight, outline_color, outline_width, font_size, None, "auto", resolution)
    for old in PREVIEW_DIR.glob("preview-*"):  # o Gradio copia a imagem para o cache dele
        old.unlink(missing_ok=True)
    # Nome novo a cada vez para o navegador não mostrar a prévia antiga do cache.
    return str(render_preview(opts, PREVIEW_DIR / f"preview-{time.monotonic_ns()}.png"))


def describe(result: pipeline.KaraokeResult, seconds: float, n_anchors: int = 0,
             provided_stems: bool = False, n_ends: int = 0) -> str:
    timed = result.lyrics
    if timed.mode == "alignment":
        source = "letra colada, sincronizada com a voz"
        if n_anchors:
            source += f" a partir de {n_anchors} marcações"
            if n_ends:
                source += f" ({n_ends} com fim)"
    else:
        lang = LANGUAGE_NAMES.get(timed.language or "", timed.language or "?")
        certainty = f", {timed.language_prob:.0%} de certeza" if timed.language_prob is not None else ""
        source = f"transcrição automática ({lang}{certainty})"
    stems = " · faixas separadas enviadas por você" if provided_stems else ""
    text = f"✅ **Pronto em {seconds:.0f} s** · {len(timed.lines)} linhas · {source}{stems}"
    if timed.warning:
        text += f"\n\n⚠️ {timed.warning}"
    return text


SOURCE_MODES = [
    ("Música completa (o programa separa a voz)", "mix"),
    ("Já tenho o vocal e o instrumental separados", "stems"),
]


def make_source(mode, audio, vocals, instrumental) -> pipeline.AudioSource:
    try:
        return pipeline.AudioSource.from_inputs(mode, audio, vocals, instrumental)
    except ValueError as e:
        raise gr.Error(str(e)) from None


def switch_source(mode):
    return gr.update(visible=mode != "stems"), gr.update(visible=mode == "stems")


def _run(source: pipeline.AudioSource, opts: KaraokeOptions, anchors: dict[int, float] | None, progress,
         ends: dict[int, float] | None = None):
    started = time.monotonic()
    try:
        result = pipeline.run(source, opts, anchors=anchors, ends=ends or None,
                              progress=lambda f, desc: progress(f, desc=desc))
    except (ValueError, RuntimeError) as e:
        raise gr.Error(str(e)) from None
    if result.lyrics.warning:
        gr.Warning(result.lyrics.warning)
    summary = describe(result, time.monotonic() - started, len(anchors or {}), source.provided_stems,
                       len(ends or {}))
    return summary, str(result.video), [str(result.video), str(result.subtitles)]


def generate(mode, audio, vocals, instrumental, bg, text, highlight, outline_color, outline_width, font_size, lyrics,
             language, resolution, title, artist, progress=gr.Progress()):
    source = make_source(mode, audio, vocals, instrumental)
    opts = make_options(bg, text, highlight, outline_color, outline_width, font_size, lyrics, language, resolution,
                        title, artist)
    return _run(source, opts, None, progress)


# ---------- Sincronização assistida ----------

def load_sync(mode, audio, vocals, instrumental, lyrics):
    source = make_source(mode, audio, vocals, instrumental)
    lines = clean_lyrics(lyrics or "")
    if not lines:
        raise gr.Error("Cole a letra na aba Gerar: a sincronização assistida precisa dela.")
    try:
        listen = pipeline.player_audio(source)  # no modo de faixas: mistura vocal + instrumental
    except (ValueError, RuntimeError) as e:
        raise gr.Error(str(e)) from None
    loaded = {"source": source.key(), "lines": lines}
    return sync_ui.player_value(str(listen), lines), sync_ui.rows_from_marks(lines, {}), loaded


def on_marks(loaded, evt: gr.EventData):
    data = getattr(evt, "_data", None) or {}
    return sync_ui.rows_from_marks((loaded or {}).get("lines", []), data.get("marks", {}), data.get("ends", {}))


def generate_synced(mode, audio, vocals, instrumental, bg, text, highlight, outline_color, outline_width, font_size, lyrics,
                    language, resolution, title, artist, table, loaded, progress=gr.Progress()):
    if not loaded or not loaded.get("lines"):
        raise gr.Error("Clique em “Carregar letra e música” e marque as linhas primeiro.")
    source = make_source(mode, audio, vocals, instrumental)
    if source.key() != loaded["source"] or clean_lyrics(lyrics or "") != loaded["lines"]:
        raise gr.Error("A música ou a letra mudou depois de carregar. Clique em “Carregar letra e música” de novo.")
    try:
        anchors, ends = sync_ui.marks_from_rows(table or [])
    except ValueError as e:
        raise gr.Error(str(e)) from None
    if not anchors:
        raise gr.Error("Marque o início de pelo menos uma linha (de preferência de todas).")
    opts = make_options(bg, text, highlight, outline_color, outline_width, font_size, lyrics, language, resolution,
                        title, artist)
    return _run(source, opts, anchors, progress, ends)


# ---------- Armazenamento ----------

def storage_text() -> str:
    songs, videos = storage.cache_usage(), storage.output_usage()
    return (
        f"**Cache das músicas:** {songs.count} música(s), {storage.format_bytes(songs.bytes)}. "
        "Guarda a voz e o instrumental separados e a letra sincronizada, para gerar de novo em segundos. "
        "Depois de apagar, a próxima geração de cada música volta a levar cerca de 1 minuto a mais.\n\n"
        f"**Vídeos gerados** (pasta `output/`): {videos.count} arquivo(s), {storage.format_bytes(videos.bytes)}.\n\n"
        "Os modelos de IA (pasta `models/`) e as suas músicas originais nunca são apagados por aqui."
    )


CLEAR_ACTIONS = {
    "cache": ("o cache de {n} música(s)", storage.cache_usage, storage.clear_cache),
    "output": ("{n} vídeo(s) e legenda(s) gerados", storage.output_usage, storage.clear_output),
}


def ask_clear(kind: str):
    """1º clique: mostra o que vai ser apagado e pede confirmação."""
    label, usage, _ = CLEAR_ACTIONS[kind]
    current = usage()
    if current.count == 0:
        gr.Info("Não há nada para apagar.")
        return None, gr.update(visible=False), ""
    what = label.format(n=current.count)
    return kind, gr.update(visible=True), f"Apagar {what} ({storage.format_bytes(current.bytes)})? Não dá para desfazer."


def confirm_clear(kind: str | None):
    if kind in CLEAR_ACTIONS:
        removed = CLEAR_ACTIONS[kind][2]()
        gr.Info(f"Apagado: {storage.format_bytes(removed.bytes)} liberados.")
    return None, gr.update(visible=False), storage_text()


def cancel_clear():
    return None, gr.update(visible=False)


# Arquivos temporários do Gradio (cópias de uploads e vídeos): verifica a cada hora e apaga os com mais de 1 dia.
with gr.Blocks(title="One More Song", analytics_enabled=False, delete_cache=(3600, 86400)) as demo:
    gr.Markdown("# 🎤 One More Song\nEnvie uma música, escolha as cores e gere o vídeo de karaokê sem a voz original.")
    loaded = gr.State({})
    with gr.Row():
        with gr.Column(scale=1):
            with gr.Tabs():
                with gr.Tab("Gerar"):
                    source_mode = gr.Radio(SOURCE_MODES, value="mix", label="Áudio")
                    audio = gr.Audio(label="Música (MP3)", type="filepath", sources=["upload"])
                    with gr.Group(visible=False) as stems_group:
                        gr.Markdown(
                            "Envie as faixas que você separou em outro programa (WAV, FLAC ou MP3). "
                            "As duas precisam ter a mesma duração e começar no mesmo ponto."
                        )
                        with gr.Row():
                            vocals_in = gr.Audio(label="Vocal (só a voz)", type="filepath", sources=["upload"])
                            instrumental_in = gr.Audio(label="Instrumental (vai no vídeo)", type="filepath",
                                                       sources=["upload"])
                    with gr.Row():
                        bg = gr.ColorPicker(DEFAULTS.background_color, label="Cor do fundo")
                        text = gr.ColorPicker(DEFAULTS.text_color, label="Cor da legenda")
                    with gr.Row():
                        highlight = gr.ColorPicker(DEFAULTS.highlight_color, label="Cor de destaque (já cantado)")
                        outline_color = gr.ColorPicker(DEFAULTS.outline_color, label="Cor do outline")
                    with gr.Row():
                        font_size = gr.Slider(FONT_SIZE_MIN, FONT_SIZE_MAX, value=DEFAULTS.font_size, step=1,
                                              label="Tamanho da fonte (px em 1080p)")
                        outline_width = gr.Slider(OUTLINE_MIN, OUTLINE_MAX, value=DEFAULTS.outline_width, step=0.5,
                                                  label="Espessura do outline (px em 1080p)")
                    with gr.Row():
                        title = gr.Textbox(label="Título no começo do vídeo (opcional)", max_lines=1,
                                           placeholder="ex.: Time Stops")
                        artist = gr.Textbox(label="Artista (opcional)", max_lines=1, placeholder="ex.: Starbenders")
                    lyrics = gr.Textbox(label="Letra (opcional)", lines=8,
                                        placeholder="Cole a letra aqui para sincronizá-la com a música.\n"
                                                    "Deixe vazio para transcrever automaticamente.")
                    with gr.Accordion("Avançado", open=False):
                        language = gr.Dropdown(LANGUAGES, value="auto", label="Idioma da letra")
                        resolution = gr.Radio(list(RESOLUTIONS), value=DEFAULTS.resolution, label="Resolução")
                    button = gr.Button("Gerar karaokê", variant="primary")

                with gr.Tab("Sincronização assistida"):
                    gr.Markdown(
                        "Para músicas em que a sincronização automática erra. Envie a música e cole a letra "
                        "na aba **Gerar**, carregue aqui e marque o início das linhas ouvindo a música "
                        "(segurando o Enter até o fim da linha, marca também onde ela termina). "
                        "O programa encaixa as palavras dentro de cada linha. Pode marcar só algumas linhas "
                        "(por exemplo, o início de cada estrofe), mas quanto mais, melhor."
                    )
                    load_button = gr.Button("Carregar letra e música")
                    tapper = gr.HTML(
                        value="{}", html_template=sync_ui.HTML_TEMPLATE, css_template=sync_ui.CSS_TEMPLATE,
                        js_on_load=sync_ui.JS_ON_LOAD, padding=False,
                    )
                    table = gr.Dataframe(
                        headers=sync_ui.HEADERS, datatype=["number", "str", "str", "str"], type="array",
                        interactive=True, static_columns=[0, 3], wrap=True, max_height=320,
                        label="Marcações (ajuste os tempos se precisar: 83.5 ou 1:23.5)",
                    )
                    sync_button = gr.Button("Gerar karaokê com as marcações", variant="primary")

                with gr.Tab("Armazenamento") as storage_tab:
                    storage_md = gr.Markdown()
                    with gr.Row():
                        clear_cache_button = gr.Button("Apagar cache das músicas")
                        clear_output_button = gr.Button("Apagar vídeos gerados")
                    with gr.Group(visible=False) as confirm_box:
                        confirm_md = gr.Markdown()
                        with gr.Row():
                            confirm_button = gr.Button("Sim, apagar", variant="stop")
                            cancel_button = gr.Button("Cancelar")

        with gr.Column(scale=1):
            sample = gr.Image(label="Prévia das cores", interactive=False, height=260)
            status = gr.Markdown()
            video = gr.Video(label="Karaokê")
            files = gr.File(label="Baixar (vídeo e legenda .ass)", file_count="multiple")

    style_inputs = [bg, text, highlight, outline_color, outline_width, font_size, resolution]
    for component in style_inputs:  # prévia a cada mudança (sem expor 7 endpoints iguais na API)
        component.change(preview, style_inputs, sample, show_progress="hidden", api_visibility="undocumented")
    demo.load(preview, style_inputs, sample, api_name="previa_cores")

    source_mode.change(switch_source, source_mode, [audio, stems_group], api_visibility="undocumented")
    source_inputs = [source_mode, audio, vocals_in, instrumental_in]
    common_inputs = [*source_inputs, bg, text, highlight, outline_color, outline_width, font_size, lyrics, language,
                     resolution, title, artist]
    outputs = [status, video, files]
    # As duas gerações dividem a mesma fila (concurrency_id): uma por vez na GPU.
    button.click(generate, common_inputs, outputs, concurrency_id="gpu")

    load_button.click(load_sync, [*source_inputs, lyrics], [tapper, table, loaded], api_visibility="undocumented")
    tapper.input(on_marks, [loaded], table, show_progress="hidden", api_visibility="undocumented")
    sync_button.click(generate_synced, [*common_inputs, table, loaded], outputs, api_name="generate_synced",
                      concurrency_id="gpu")

    pending_clear = gr.State(None)
    hidden = dict(api_visibility="undocumented")
    storage_tab.select(storage_text, None, storage_md, **hidden)
    clear_cache_button.click(lambda: ask_clear("cache"), None, [pending_clear, confirm_box, confirm_md], **hidden)
    clear_output_button.click(lambda: ask_clear("output"), None, [pending_clear, confirm_box, confirm_md], **hidden)
    cancel_button.click(cancel_clear, None, [pending_clear, confirm_box], **hidden)
    # Mesma fila das gerações: nunca apaga arquivos de uma geração em andamento.
    confirm_button.click(confirm_clear, pending_clear, [pending_clear, confirm_box, storage_md],
                         concurrency_id="gpu", **hidden)


if __name__ == "__main__":
    demo.queue(default_concurrency_limit=1).launch(  # uma geração por vez: a GPU é uma só
        server_name="127.0.0.1",                         # só neste computador
        inbrowser=True,
        # output/: vídeos; cache/: mistura das faixas tocada na sincronização assistida.
        allowed_paths=[str(pipeline.OUTPUT_DIR), str(storage.CACHE_ROOT)],
    )
