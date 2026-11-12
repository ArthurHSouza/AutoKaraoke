"""API da interface web (onemoresong/web/). Nenhum modelo é carregado: pipeline.run é trocado."""
import io
import time

import pytest
from fastapi.testclient import TestClient

from onemoresong import paths, pipeline, web
from onemoresong.publish import youtube
from onemoresong.web import uploads as web_uploads
from onemoresong.lyrics import TimedLyrics
from onemoresong.timing import Line, Word


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Envio de áudio sem FFmpeg: duração e capa falsas.
    monkeypatch.setattr(web_uploads, "probe_duration", lambda path: 12.5)
    with TestClient(web.create_app(tmp_path / "uploads")) as c:
        yield c


def upload(client, kind="audio", name="Minha Música.mp3", data=b"ID3 falso"):
    res = client.post("/api/uploads", data={"kind": kind}, files={"file": (name, io.BytesIO(data))})
    assert res.status_code == 200, res.text
    return res.json()


def png_bytes(size=(32, 18)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def captured(client, tmp_path, monkeypatch):
    """Troca pipeline.run por uma versão que grava arquivos de mentira e guarda o que recebeu."""
    seen = {}

    def fake_run(source, opts, anchors=None, progress=None, ends=None, **_):
        seen.update(source=source, opts=opts, anchors=anchors, ends=ends)
        progress(0.5, "Sincronizando a letra")
        out = paths.OUTPUT_DIR
        out.mkdir(parents=True, exist_ok=True)
        (out / "x - karaoke.mp4").write_bytes(b"video")
        (out / "x - karaoke.ass").write_bytes(b"legenda")
        lyrics = TimedLyrics([Line([Word("la", 1, 2)])], mode="alignment", warning="cuidado")
        return pipeline.KaraokeResult(out / "x - karaoke.mp4", out / "x - karaoke.ass", lyrics)

    monkeypatch.setattr(pipeline, "run", fake_run)
    return seen


def wait_job(client, job_id):
    for _ in range(200):
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["state"] in ("done", "error"):
            return job
        time.sleep(0.02)
    raise AssertionError("a geração não terminou")


def test_config_lists_fonts_defaults_and_limits(client):
    cfg = client.get("/api/config").json()
    assert {f["id"] for f in cfg["fonts"]} >= {"noto-sans", "bebas-neue", "pacifico"}
    noto = next(f for f in cfg["fonts"] if f["id"] == "noto-sans")
    assert noto["family"] == "Noto Sans" and 0.5 < noto["em"] < 0.8
    assert client.get(noto["url"]).status_code == 200
    assert cfg["defaults"]["background_type"] == "solid" and cfg["defaults"]["font_size"] == 100
    assert "background_image" not in cfg["defaults"]
    assert cfg["limits"]["font_size"] == [40, 150]
    assert "gradient" in cfg["choices"]["background_type"]


def test_frontend_is_served(client):
    import re
    page = client.get("/")
    assert page.status_code == 200 and "One More Song" in page.text
    assert '<script type="module" src="js/main.js">' in page.text
    for css in re.findall(r'href="(css/[\w.]+)"', page.text):
        assert client.get("/" + css).status_code == 200, css
    # todo módulo importado pelo main.js (e pelos outros) existe
    seen, todo = set(), ["main.js"]
    while todo:
        name = todo.pop()
        res = client.get("/js/" + name)
        assert res.status_code == 200 and "javascript" in res.headers["content-type"], name
        seen.add(name)
        imports = re.findall(r"from '\./([\w-]+\.js)'|import '\./([\w-]+\.js)'", res.text)
        todo += [mod for pair in imports for mod in pair if mod and mod not in seen]
    assert {"events.js", "sync.js", "publish.js"} <= seen


def test_upload_validates_type(client):
    res = client.post("/api/uploads", data={"kind": "audio"}, files={"file": ("nota.txt", io.BytesIO(b"oi"))})
    assert res.status_code == 400 and "não parece ser um arquivo de áudio" in res.json()["detail"]
    res = client.post("/api/uploads", data={"kind": "image"}, files={"file": ("foto.png", io.BytesIO(b"oi"))})
    assert res.status_code == 400 and "imagem" in res.json()["detail"]
    image = upload(client, "image", "fundo.png", png_bytes((64, 36)))
    assert (image["width"], image["height"]) == (64, 36)
    assert client.get(image["url"]).content == png_bytes((64, 36))


def test_upload_keeps_a_safe_name(client):
    song = upload(client, name="../../AC:DC?.mp3")
    assert song["name"] == "AC_DC_.mp3" and song["duration"] == 12.5


def test_generate_passes_every_option(client, captured):
    song = upload(client)
    image = upload(client, "image", "fundo.png", png_bytes())
    options = {
        "background_type": "image", "background_image_id": image["id"], "background_blur": 10, "font": "anton",
        "fill_mode": "word", "word_pop": True, "gradient_colors": ["#000000", "#FFFFFF"], "title": "Título",
        "language": "pt", "resolution": "1280x720", "countdown": "bar",
    }
    job = client.post("/api/jobs", json={"mode": "mix", "audio": song["id"], "lyrics": "la la", "options": options}).json()
    assert job["state"] in ("queued", "running", "done")
    job = wait_job(client, job["id"])
    assert job["state"] == "done", job
    opts = captured["opts"]
    assert opts.background_type == "image" and opts.background_image.endswith("fundo.png")
    assert (opts.font, opts.fill_mode, opts.word_pop, opts.countdown) == ("anton", "word", True, "bar")
    assert (opts.lyrics, opts.language, opts.title, opts.resolution) == ("la la", "pt", "Título", "1280x720")
    assert captured["source"].mix.name == "Minha Música.mp3" and captured["anchors"] is None
    result = job["result"]
    assert result["warning"] == "cuidado" and result["lines"] == 1 and result["mode"] == "alignment"
    assert client.get(result["video"]["url"]).content == b"video"
    download = client.get(result["subtitles"]["download_url"])
    assert "attachment" in download.headers["content-disposition"]


@pytest.mark.parametrize("body, message", [
    ({"mode": "mix"}, "Envie uma música"),
    ({"mode": "stems", "vocals": "x"}, "Arquivo enviado não encontrado"),
    ({"mode": "mix", "audio": "nao-existe"}, "Arquivo enviado não encontrado"),
])
def test_generate_rejects_missing_audio(client, body, message):
    res = client.post("/api/jobs", json=body)
    assert res.status_code == 400 and message in res.json()["detail"]


def test_generate_rejects_bad_options(client):
    song = upload(client)
    for options, message in [({"background_type": "image"}, "imagem de fundo"),
                             ({"background_type": "image", "background_image_id": "sumiu"}, "Arquivo enviado"),
                             ({"font": "comic"}, "Fonte"),
                             ({"cor_do_ceu": "azul"}, "desconhecidas"), ({"font_size": 999}, "Tamanho da fonte")]:
        res = client.post("/api/jobs", json={"audio": song["id"], "options": options})
        assert res.status_code == 400 and message in res.json()["detail"], options


def test_sync_generation_uses_the_marks(client, captured, monkeypatch):
    song = upload(client)
    monkeypatch.setattr(pipeline, "player_audio", lambda source: source.mix)
    loaded = client.post("/api/sync/load", json={"mode": "mix", "audio": song["id"], "lyrics": "um\n\n[Refrão]\ndois"}).json()
    assert loaded["lines"] == ["um", "dois"]
    assert client.get(loaded["audio_url"]).status_code == 200
    sync = {"rows": [[1, "0:01.50", "0:03", "um"], [2, "4", "", "dois"]], "lines": loaded["lines"],
            "source_key": loaded["source_key"]}
    job = client.post("/api/jobs", json={"audio": song["id"], "lyrics": "um\ndois", "sync": sync}).json()
    assert wait_job(client, job["id"])["state"] == "done"
    assert captured["anchors"] == {0: 1.5, 1: 4.0} and captured["ends"] == {0: 3.0}


def test_sync_generation_rejects_changed_lyrics_and_bad_marks(client):
    song = upload(client)
    key = [str(pipeline.AudioSource.from_inputs("mix", client.app.state.uploads.path(song["id"])).mix),
           "None", "None"]
    base = {"audio": song["id"], "lyrics": "um\ndois"}
    res = client.post("/api/jobs", json={**base, "sync": {"rows": [], "lines": ["outra"], "source_key": key}})
    assert res.status_code == 400 and "mudou" in res.json()["detail"]
    res = client.post("/api/jobs", json={**base, "sync": {"rows": [[1, "5", "", "um"], [2, "4", "", "dois"]],
                                                       "lines": ["um", "dois"], "source_key": key}})
    assert res.status_code == 400 and "ordem" in res.json()["detail"]
    res = client.post("/api/jobs", json={**base, "sync": {"rows": [[1, "", "", "um"]], "lines": ["um", "dois"],
                                                       "source_key": key}})
    assert res.status_code == 400 and "pelo menos uma linha" in res.json()["detail"]


def test_sync_load_needs_lyrics(client):
    song = upload(client)
    res = client.post("/api/sync/load", json={"audio": song["id"], "lyrics": "  "})
    assert res.status_code == 400 and "letra" in res.json()["detail"]


def test_job_errors_are_reported(client, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("O FFmpeg não conseguiu gerar o vídeo")
    monkeypatch.setattr(pipeline, "run", broken)
    song = upload(client)
    job = wait_job(client, client.post("/api/jobs", json={"audio": song["id"]}).json()["id"])
    assert job["state"] == "error" and "FFmpeg" in job["error"]
    assert client.get("/api/jobs/active").json()["job"] is None


def test_output_route_only_serves_generated_files(client):
    out = paths.OUTPUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    (out / "a.mp4").write_bytes(b"ok")
    (out / "segredo.txt").write_bytes(b"nao")
    (out.parent / "fora.mp4").write_bytes(b"nao")
    assert client.get("/api/output/a.mp4").content == b"ok"
    assert client.get("/api/output/segredo.txt").status_code == 404
    assert client.get("/api/output/..%2Ffora.mp4").status_code == 404


def test_storage_info_and_clear(client):
    cache_root, out = paths.CACHE_DIR, paths.OUTPUT_DIR
    (cache_root / ("a" * 64)).mkdir(parents=True)
    (cache_root / ("a" * 64) / "vocals.wav").write_bytes(b"x" * 100)
    out.mkdir(parents=True, exist_ok=True)
    (out / "v.mp4").write_bytes(b"x" * 50)
    info = client.get("/api/storage").json()
    assert info["cache"] == {"count": 1, "bytes": 100} and info["output"] == {"count": 1, "bytes": 50}
    res = client.post("/api/storage/clear", json={"kind": "cache"}).json()
    assert res["freed"] == 100 and res["storage"]["cache"]["count"] == 0
    assert client.post("/api/storage/clear", json={"kind": "tudo"}).status_code == 400


def test_config_offers_title_animations_and_no_cover(client):
    cfg = client.get("/api/config").json()
    assert cfg["choices"]["title_style"] == ["cinema", "karaoke", "maquina", "show"]
    assert cfg["choices"]["outro_adornment"] == ["none", "sublinhado", "notas", "moldura"]
    assert cfg["choices"]["fill_mode"] == ["sweep", "word", "jump"] and "ball" in cfg["choices"]["countdown"]
    assert cfg["defaults"]["title_style"] == "cinema" and "cover" not in cfg["choices"]["background_type"]
    assert cfg["defaults"]["pause_counter"] is False
    assert client.post("/api/preview", json={}).status_code in (404, 405)   # a prévia exata saiu


def test_config_sends_the_video_measures_the_preview_repeats(client):
    from onemoresong.ass.layout import POSITION_CENTER
    from onemoresong.ass.timeline import BRAND_SECONDS
    layout = client.get("/api/config").json()["layout"]
    assert layout["position_center"] == POSITION_CENTER and layout["brand_seconds"] == BRAND_SECONDS
    assert layout["stages"] == {k: list(v) for k, v in pipeline.STAGES.items()}


def test_brand_files_are_served(client):
    res = client.get("/marca/1moresong-icone.svg")
    assert res.status_code == 200 and "<svg" in res.text
    assert client.get("/marca/favicon.svg").status_code == 200


def test_generation_saves_the_publish_state(client, captured):
    song = upload(client)
    job = client.post("/api/jobs", json={"mode": "mix", "audio": song["id"],
                                         "options": {"title": "Blood", "artist": "Starbenders"}}).json()
    job = wait_job(client, job["id"])
    assert job["state"] == "done", job
    assert job["result"]["publish"] == "x - karaoke.mp4"
    import json
    state = json.loads((paths.OUTPUT_DIR / "x - karaoke.publicar.json").read_text(encoding="utf-8"))
    assert state["song"] == "Blood" and state["artist"] == "Starbenders"


# ---------- etapa Publicar ----------

@pytest.fixture
def published(client, captured):
    """Gera um vídeo (de mentira) com música e banda e devolve o nome dele."""
    song = upload(client)
    job = client.post("/api/jobs", json={"mode": "mix", "audio": song["id"],
                                         "options": {"title": "Blood", "artist": "Starbenders"}}).json()
    assert wait_job(client, job["id"])["state"] == "done"
    return "x - karaoke.mp4"


def test_publish_get_returns_texts_and_thumbnail(client, published):
    res = client.get(f"/api/publish/{published}")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["texts"]["title"] == "Blood - Starbenders (Karaoke)"
    assert data["state"]["style"] == "palco" and data["styles"] == ["palco", "capa", "neon", "faixa"]
    assert data["youtube"]["enabled"] is False
    img = client.get(data["thumb_url"])
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"


def test_publish_post_changes_style_and_texts(client, published):
    from PIL import Image
    res = client.post(f"/api/publish/{published}", json={"song": "Blood", "artist": "Starbenders", "style": "neon",
                                                         "title": "Meu título"})
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["state"]["style"] == "neon" and data["texts"]["title"] == "Meu título"
    with Image.open(io.BytesIO(client.get(data["thumb_url"]).content)) as im:
        assert im.size == (1280, 720)
    back = client.post(f"/api/publish/{published}", json={"song": "Blood", "artist": "Starbenders",
                                                          "style": "neon", "title": None}).json()
    assert back["texts"]["title"] == "Blood - Starbenders (Karaoke)" and back["texts"]["title_default"]


def test_publish_validates(client, published):
    body = {"song": "Blood", "artist": "Starbenders", "style": "palco"}
    assert client.post(f"/api/publish/{published}", json={**body, "style": "capa"}).status_code == 400
    res = client.post(f"/api/publish/{published}", json={**body, "title": "x" * 101})
    assert res.status_code == 400 and "100" in res.json()["detail"]
    res = client.post(f"/api/publish/{published}", json={**body, "artist": " "})
    assert res.status_code == 400 and "banda" in res.json()["detail"]


def test_publish_cover_upload_enables_capa(client, published):
    res = client.post(f"/api/publish/{published}/cover", files={"file": ("c.png", io.BytesIO(png_bytes((900, 600))))})
    assert res.status_code == 200, res.text
    assert res.json()["state"]["cover"] == "x - karaoke.capa.jpg"
    res = client.post(f"/api/publish/{published}", json={"song": "Blood", "artist": "Starbenders", "style": "capa"})
    assert res.status_code == 200, res.text
    bad = client.post(f"/api/publish/{published}/cover", files={"file": ("c.txt", io.BytesIO(b"oi"))})
    assert bad.status_code == 400


def test_publish_rejects_names_outside_output(client, published):
    (paths.OUTPUT_DIR.parent / "segredo.mp4").write_bytes(b"x")
    for name in ("..%2Fsegredo.mp4", "nao-existe.mp4", "x%20-%20karaoke.ass"):
        assert client.get(f"/api/publish/{name}").status_code == 404, name


def test_direct_upload_is_off_until_audited(client, published):
    res = client.post(f"/api/publish/{published}/upload", json={"privacy": "private"})
    assert res.status_code == 409 and "auditoria" in res.json()["detail"]


def test_direct_upload_runs_as_a_job_and_remembers_the_id(client, published, monkeypatch):
    youtube.set_audited(True)
    (paths.CRED_DIR / "client_secret_x.json").write_text("{}")
    (paths.CRED_DIR / "token.json").write_text("{}")
    sent = {}

    def fake_upload(video, thumb, title, description, tags, privacy, progress):
        sent.update(title=title, privacy=privacy, thumb=thumb)
        progress(0.5)
        return youtube.UploadResult("abc123", True, None)

    monkeypatch.setattr(youtube, "upload", fake_upload)
    job = client.post(f"/api/publish/{published}/upload", json={"privacy": "unlisted"}).json()
    job = wait_job(client, job["id"])
    assert job["state"] == "done", job
    assert job["result"]["url"] == "https://youtu.be/abc123"
    assert job["result"]["studio_url"] == "https://studio.youtube.com/video/abc123/edit"
    assert sent["title"] == "Blood - Starbenders (Karaoke)" and sent["privacy"] == "unlisted"
    assert client.get(f"/api/publish/{published}").json()["state"]["youtube_id"] == "abc123"
    again = client.post(f"/api/publish/{published}/upload", json={"privacy": "unlisted"})
    assert again.status_code == 409 and "já foi enviado" in again.json()["detail"]
    job2 = client.post(f"/api/publish/{published}/upload", json={"privacy": "unlisted", "again": True}).json()
    assert wait_job(client, job2["id"])["state"] == "done"


def test_youtube_settings_route(client, published):
    assert client.get("/api/youtube").json()["audited"] is False
    assert client.post("/api/youtube/settings", json={"audited": True}).json()["audited"] is True


def test_publish_cover_too_big_gives_a_clear_400(client, published, monkeypatch):
    from PIL import Image
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)     # 900x600 vira "imagem gigante" para o Pillow
    res = client.post(f"/api/publish/{published}/cover", files={"file": ("c.png", io.BytesIO(png_bytes((900, 600))))})
    assert res.status_code == 400 and "grande" in res.json()["detail"]
