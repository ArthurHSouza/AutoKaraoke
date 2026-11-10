"""Confere a ligação entre os campos da interface e as opções (ordem dos parâmetros)."""
import gradio as gr
import pytest

import app
from autokaraoke.lyrics import clean_lyrics


@pytest.fixture
def song(tmp_path):
    path = tmp_path / "musica.mp3"
    path.write_bytes(b"x")
    return path


def field_values(song):
    """Um valor diferente para cada campo, para detectar parâmetros trocados de lugar."""
    return {
        app.source_mode: "mix", app.audio: str(song), app.vocals_in: None, app.instrumental_in: None,
        app.bg: "#111111", app.text: "#222222", app.highlight: "#333333", app.outline_color: "#444444",
        app.outline_width: 5, app.font_size: 100, app.lyrics: "la la la", app.language: "pt",
        app.resolution: "1280x720", app.title: "Meu Título", app.artist: "Minha Banda",
    }


def check_options(opts):
    assert (opts.background_color, opts.text_color, opts.highlight_color, opts.outline_color) == (
        "#111111", "#222222", "#333333", "#444444")
    assert (opts.outline_width, opts.font_size, opts.lyrics, opts.language, opts.resolution) == (
        5.0, 100.0, "la la la", "pt", "1280x720")
    assert (opts.title, opts.artist) == ("Meu Título", "Minha Banda")


@pytest.fixture
def captured(monkeypatch):
    seen = {}

    def fake_run(source, opts, anchors=None, progress=None, ends=None):
        seen.update(source=source, opts=opts, anchors=anchors, ends=ends)
        raise ValueError("parar aqui")  # vira gr.Error: não precisa gerar vídeo

    monkeypatch.setattr(app.pipeline, "run", fake_run)
    return seen


def test_generate_receives_every_field_in_order(song, captured):
    values = field_values(song)
    with pytest.raises(gr.Error, match="parar aqui"):
        app.generate(*[values[c] for c in app.common_inputs], progress=lambda *a, **k: None)
    check_options(captured["opts"])
    assert captured["source"].mix == song and captured["anchors"] is None


def test_generate_synced_receives_every_field_in_order(song, captured):
    values = field_values(song)
    source = app.pipeline.AudioSource.from_inputs("mix", song)
    loaded = {"source": source.key(), "lines": clean_lyrics("la la la")}
    table = [[1, "0:01.50", "0:03", "la la la"]]
    with pytest.raises(gr.Error, match="parar aqui"):
        app.generate_synced(*[values[c] for c in app.common_inputs], table, loaded, progress=lambda *a, **k: None)
    check_options(captured["opts"])
    assert captured["anchors"] == {0: 1.5} and captured["ends"] == {0: 3.0}


def test_preview_receives_style_fields_in_order(song, monkeypatch):
    seen = {}
    monkeypatch.setattr(app, "render_preview", lambda opts, path: seen.setdefault("opts", opts) and path)
    values = field_values(song)
    app.preview(*[values[c] for c in app.style_inputs])
    opts = seen["opts"]
    assert (opts.background_color, opts.outline_width, opts.font_size, opts.resolution) == (
        "#111111", 5.0, 100.0, "1280x720")


def test_input_lists_match_function_signatures():
    import inspect
    n_params = lambda fn: len([p for p in inspect.signature(fn).parameters if p != "progress"])
    assert n_params(app.generate) == len(app.common_inputs)
    assert n_params(app.generate_synced) == len(app.common_inputs) + 2   # + tabela e estado carregado
    assert n_params(app.preview) == len(app.style_inputs)
