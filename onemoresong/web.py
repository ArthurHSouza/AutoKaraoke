"""Servidor da interface web (pasta frontend/) e a API JSON que ela usa.

A interface só conversa com este servidor, que roda neste computador (127.0.0.1): nada é enviado
para fora. As gerações passam por uma fila de um item por vez, porque a GPU é uma só; a limpeza
do armazenamento usa a mesma fila, para nunca apagar arquivos de uma geração em andamento.

Rotas principais:
  GET  /api/config            opções padrão, limites, fontes, idiomas
  POST /api/uploads           envia um arquivo (música, faixa, imagem ou vídeo de fundo)
  POST /api/sync/load         prepara a sincronização assistida (áudio para ouvir + linhas)
  POST /api/jobs              começa uma geração; GET /api/jobs/{id} acompanha
  GET  /api/output/{nome}     vídeos e legendas gerados
  GET  /api/storage           espaço usado; POST /api/storage/clear apaga cache ou vídeos
  GET  /api/publish/{vídeo}   etapa Publicar: thumbnail, textos e situação do envio ao YouTube
  POST /api/publish/{vídeo}   muda música, banda, estilo ou textos (e redesenha a thumbnail)
  POST /api/publish/{vídeo}/cover   envia a capa do estilo Capa
  POST /api/publish/{vídeo}/upload  envio direto ao YouTube (desligado até a auditoria do projeto)
  GET  /api/youtube           situação do envio direto; POST /api/youtube/settings e /api/youtube/connect
"""

from __future__ import annotations

import queue
import re
from contextlib import asynccontextmanager
import shutil
import tempfile
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

from . import cache as storage
from . import pipeline, publish, publish_text, sync_ui, thumbnail, youtube
from .cache import PROJECT_ROOT
from .config import (
    BACKGROUND_TYPES, BLUR_MAX, BOX_OPACITY_MAX, COUNTDOWNS, DIM_MAX, FILL_MODES, FONT_SIZE_MAX, FONT_SIZE_MIN,
    GLOW_MAX, GRADIENT_COLORS_MAX, GRADIENT_COLORS_MIN, GRADIENT_SPEED_MAX, GRADIENT_TYPES, LETTER_SPACING_MAX,
    LETTER_SPACING_MIN, OUTLINE_MAX, OUTLINE_MIN, POSITIONS, RESOLUTIONS, SHADOW_MAX, TITLE_ADORNMENTS, TITLE_STYLES,
    BRAND_CORNERS, VISUALIZER_POSITIONS, VISUALIZERS, KaraokeOptions,
)
from .fonts import FONT_DIR, FONTS
from .lyrics import clean_lyrics
from .render import probe_duration
from .subtitles import _em_per_ass_size

FRONTEND_DIR = PROJECT_ROOT / "frontend"
BRAND_DIR = PROJECT_ROOT / "assets" / "marca"   # logo One More Song (SVG/PNG)
MODELS_DIR = PROJECT_ROOT / "models"

LANGUAGES = [
    ("auto", "Automático"), ("pt", "Português"), ("en", "Inglês"), ("es", "Espanhol"), ("fr", "Francês"),
    ("it", "Italiano"), ("de", "Alemão"), ("ja", "Japonês"), ("ko", "Coreano"),
]
LANGUAGE_NAMES = dict(LANGUAGES)

UPLOAD_KINDS = {
    "audio": {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".opus", ".aac"},
    "image": {".jpg", ".jpeg", ".png", ".webp", ".bmp"},
    "video": {".mp4", ".mov", ".webm", ".mkv", ".m4v"},
}
KIND_NAMES = {"audio": "áudio", "image": "imagem", "video": "vídeo"}

# Campos de KaraokeOptions que a interface pode mandar (os caminhos de fundo vêm como id de upload).
OPTION_FIELDS = {f.name for f in fields(KaraokeOptions)} - {"background_image", "background_video"}


# ---------- Arquivos enviados ----------

@dataclass
class Upload:
    id: str
    kind: str
    path: Path
    name: str
    size: int
    duration: float | None = None
    width: int | None = None
    height: int | None = None

    def public(self) -> dict:
        return {
            "id": self.id, "kind": self.kind, "name": self.name, "size": self.size,
            "duration": self.duration, "width": self.width, "height": self.height,
            "url": f"/api/uploads/{self.id}/file",
        }


def _safe_name(name: str) -> str:
    name = Path(name or "arquivo").name
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name).strip(" .")
    return name or "arquivo"


class Uploads:
    """Arquivos enviados nesta sessão, numa pasta temporária (apagada ao fechar o servidor)."""

    def __init__(self, root: Path):
        self.root = root
        self.items: dict[str, Upload] = {}
        self.lock = threading.Lock()

    def save(self, kind: str, filename: str, data_file) -> Upload:
        if kind not in UPLOAD_KINDS:
            raise ValueError(f"Tipo de arquivo inválido: {kind!r}")
        name = _safe_name(filename)
        if Path(name).suffix.lower() not in UPLOAD_KINDS[kind]:
            allowed = ", ".join(sorted(e.lstrip(".").upper() for e in UPLOAD_KINDS[kind]))
            raise ValueError(f"“{name}” não parece ser um arquivo de {KIND_NAMES[kind]}. Use {allowed}.")
        upload_id = uuid.uuid4().hex
        folder = self.root / upload_id
        folder.mkdir(parents=True)
        path = folder / name
        with open(path, "wb") as out:
            shutil.copyfileobj(data_file, out, 1 << 20)
        upload = Upload(upload_id, kind, path, name, path.stat().st_size)
        try:
            self._inspect(upload)
        except ValueError:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        with self.lock:
            self.items[upload_id] = upload
        return upload

    def register(self, path: Path, kind: str = "audio") -> Upload:
        """Serve um arquivo que já existe (ex.: a mistura das faixas no cache) pela mesma rota."""
        upload = Upload(uuid.uuid4().hex, kind, Path(path), Path(path).name, Path(path).stat().st_size)
        with self.lock:
            self.items[upload.id] = upload
        return upload

    def _inspect(self, upload: Upload) -> None:
        if upload.kind == "image":
            from PIL import Image, UnidentifiedImageError
            try:
                with Image.open(upload.path) as image:
                    image.verify()
                with Image.open(upload.path) as image:
                    upload.width, upload.height = image.size
            except (UnidentifiedImageError, OSError):
                raise ValueError(f"Não consegui abrir “{upload.name}” como imagem. Use JPG, PNG ou WEBP.") from None
            return
        try:
            upload.duration = probe_duration(upload.path)
        except FileNotFoundError:
            raise ValueError("O FFmpeg (ffprobe) não foi encontrado. Instale o FFmpeg e reinicie o servidor "
                             "num terminal novo.") from None
        except Exception:
            raise ValueError(f"Não consegui ler “{upload.name}” como {KIND_NAMES[upload.kind]}.") from None

    def get(self, upload_id: str | None, kind: str | None = None) -> Upload:
        with self.lock:
            upload = self.items.get(upload_id or "")
        if upload is None or not upload.path.is_file():
            raise ValueError("Arquivo enviado não encontrado. Envie de novo.")
        if kind and upload.kind != kind:
            raise ValueError(f"Esperava um arquivo de {KIND_NAMES[kind]}.")
        return upload

    def path(self, upload_id: str | None, kind: str | None = None) -> Path | None:
        return self.get(upload_id, kind).path if upload_id else None


# ---------- Fila de trabalhos (uma geração por vez) ----------

@dataclass
class Job:
    id: str
    kind: str                 # "generate" ou "clear"
    state: str = "queued"     # queued | running | done | error
    progress: float = 0.0
    label: str = "Na fila"
    result: dict | None = None
    error: str | None = None
    created: float = field(default_factory=time.time)
    started: float | None = None
    finished: float | None = None

    def public(self, position: int = 0) -> dict:
        data = {k: v for k, v in asdict(self).items()}
        data["queue_position"] = position
        return data


class Worker:
    """Executa os trabalhos em ordem, um de cada vez, numa thread separada."""

    def __init__(self):
        self.jobs: dict[str, Job] = {}
        self.pending: queue.Queue[tuple[Job, Callable[[Job], dict]]] = queue.Queue()
        self.order: list[str] = []
        self.lock = threading.Lock()
        threading.Thread(target=self._loop, name="onemoresong-worker", daemon=True).start()

    def submit(self, kind: str, task: Callable[[Job], dict]) -> Job:
        job = Job(uuid.uuid4().hex, kind)
        with self.lock:
            self.jobs[job.id] = job
            self.order.append(job.id)
        self.pending.put((job, task))
        return job

    def position(self, job: Job) -> int:
        """Quantos trabalhos estão na frente (0 = é a vez dele)."""
        with self.lock:
            ahead = [j for j in self.order if j != job.id and self.jobs[j].state in ("queued", "running")]
            mine = self.order.index(job.id)
            return len([j for j in ahead if self.order.index(j) < mine])

    def get(self, job_id: str) -> Job:
        job = self.jobs.get(job_id)
        if job is None:
            raise KeyError(job_id)
        return job

    def active(self) -> Job | None:
        """A geração mais recente que ainda não terminou (para a interface retomar depois de recarregar)."""
        with self.lock:
            for job_id in reversed(self.order):
                job = self.jobs[job_id]
                if job.kind == "generate" and job.state in ("queued", "running"):
                    return job
        return None

    def wait(self, job: Job, timeout: float | None = None) -> Job:
        deadline = None if timeout is None else time.monotonic() + timeout
        while job.state in ("queued", "running"):
            if deadline is not None and time.monotonic() > deadline:
                break
            time.sleep(0.05)
        return job

    def _loop(self) -> None:
        while True:
            job, task = self.pending.get()
            job.state, job.started, job.label = "running", time.time(), "Começando"
            try:
                job.result = task(job)
                job.state, job.progress, job.label = "done", 1.0, "Pronto"
            except (ValueError, RuntimeError) as e:
                job.state, job.error = "error", str(e)
            except Exception as e:  # erro inesperado: mostra a mensagem em vez de travar a fila
                job.state, job.error = "error", f"Erro inesperado: {e}"
            finally:
                job.finished = time.time()


# ---------- Conversões entre a interface e o programa ----------

def make_options(raw: dict[str, Any], uploads: Uploads, lyrics: str | None = None) -> KaraokeOptions:
    unknown = set(raw) - OPTION_FIELDS - {"background_image_id", "background_video_id"}
    if unknown:
        raise ValueError(f"Opções desconhecidas: {', '.join(sorted(unknown))}")
    values = {k: v for k, v in raw.items() if k in OPTION_FIELDS}
    if "gradient_colors" in values and isinstance(values["gradient_colors"], list):
        values["gradient_colors"] = tuple(values["gradient_colors"])
    if lyrics is not None:
        values["lyrics"] = lyrics
    kind = values.get("background_type")
    if kind == "image":
        values["background_image"] = str(uploads.path(raw.get("background_image_id"), "image") or "")
    if kind == "video":
        values["background_video"] = str(uploads.path(raw.get("background_video_id"), "video") or "")
    return KaraokeOptions(**values)


def make_source(body: dict, uploads: Uploads) -> pipeline.AudioSource:
    mode = body.get("mode", "mix")
    if mode == "stems":
        vocals = uploads.path(body.get("vocals"), "audio") if body.get("vocals") else None
        instrumental = uploads.path(body.get("instrumental"), "audio") if body.get("instrumental") else None
        return pipeline.AudioSource.from_inputs("stems", None, vocals, instrumental)
    audio = uploads.path(body.get("audio"), "audio") if body.get("audio") else None
    return pipeline.AudioSource.from_inputs("mix", audio)


def summarize(result: pipeline.KaraokeResult, seconds: float, n_anchors: int, n_ends: int,
              provided_stems: bool) -> dict:
    timed = result.lyrics
    files = []
    for path in (result.video, result.subtitles):
        files.append({"name": path.name, "size": path.stat().st_size if path.is_file() else 0,
                      "url": f"/api/output/{path.name}", "download_url": f"/api/output/{path.name}?download=1"})
    return {
        "seconds": round(seconds), "lines": len(timed.lines), "mode": timed.mode,
        "language": timed.language, "language_name": LANGUAGE_NAMES.get(timed.language or "", timed.language),
        "language_prob": timed.language_prob, "anchors": n_anchors, "ends": n_ends,
        "provided_stems": provided_stems, "warning": timed.warning,
        "video": files[0], "subtitles": files[1], "publish": result.video.name,
    }


# ---------- Etapa Publicar ----------

COVER_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def publish_video(name: str) -> Path:
    """Caminho do vídeo em output/ que tem estado de publicação (KeyError se não houver)."""
    root = pipeline.OUTPUT_DIR.resolve()
    path = (root / name).resolve()
    if path.parent != root or path.suffix.lower() != ".mp4" or not path.is_file()             or not publish.state_path(path).is_file():
        raise KeyError(name)
    return path


def _output_url(path: Path) -> str:
    return f"/api/output/{quote(path.name)}?v={path.stat().st_mtime_ns}"


def render_publish_thumb(state: publish.PublishState, video: Path) -> list[str]:
    """Redesenha a thumbnail do estado; devolve os avisos (ValueError se não dá para desenhar)."""
    cover = video.parent / state.cover if state.cover else None
    return thumbnail.render_thumbnail(state.song, state.artist, state.style, publish.thumb_path(video), cover).warnings


def publish_payload(state: publish.PublishState, video: Path, warnings: list[str]) -> dict:
    thumb, cover = publish.thumb_path(video), video.parent / state.cover if state.cover else None
    return {
        "state": asdict(state), "texts": publish.texts(state), "warnings": warnings,
        "thumb_url": _output_url(thumb) if thumb.is_file() else None,
        "cover_url": _output_url(cover) if cover and cover.is_file() else None,
        "video_url": f"/api/output/{quote(video.name)}", "styles": list(thumbnail.THUMB_STYLES),
        "youtube": youtube.status(),
    }


def apply_publish_changes(state: publish.PublishState, body: dict) -> publish.PublishState:
    """Novo estado com as mudanças do body (chave com null = voltar ao texto padrão). ValueError se inválido."""
    new = publish.PublishState(**asdict(state))
    for key in ("song", "artist", "style"):
        if key in body:
            setattr(new, key, str(body[key] or "").strip())
    if not new.song:
        raise ValueError("Preencha o nome da música.")
    if not new.artist:
        raise ValueError("Preencha o nome da banda.")
    if new.style not in thumbnail.THUMB_STYLES:
        raise ValueError(f"Estilo de thumbnail desconhecido: {new.style}.")
    if new.style == "capa" and not new.cover:
        raise ValueError("O estilo Capa precisa de uma capa: envie uma imagem.")
    if "title" in body:
        new.title = None if body["title"] is None else str(body["title"])
        if new.title is not None and (err := publish_text.title_error(new.title)):
            raise ValueError(err)
    if "description" in body:
        new.description = None if body["description"] is None else str(body["description"])
    if "tags" in body:
        tags = body["tags"]
        if tags is not None and (not isinstance(tags, list) or not all(isinstance(t, str) for t in tags)):
            raise ValueError("As tags precisam ser uma lista de textos.")
        new.tags = None if tags is None else [t.strip() for t in tags if t.strip()]
    return new


def storage_info() -> dict:
    songs, videos = storage.cache_usage(), storage.output_usage()
    models = storage._tree_size(MODELS_DIR) if MODELS_DIR.is_dir() else 0
    return {
        "cache": {"count": songs.count, "bytes": songs.bytes},
        "output": {"count": videos.count, "bytes": videos.bytes},
        "models": {"bytes": models},
    }


def config_payload() -> dict:
    defaults = {k: v for k, v in asdict(KaraokeOptions()).items() if k in OPTION_FIELDS}
    defaults["gradient_colors"] = list(defaults["gradient_colors"])
    return {
        "defaults": defaults,
        "limits": {
            "font_size": [FONT_SIZE_MIN, FONT_SIZE_MAX], "outline_width": [OUTLINE_MIN, OUTLINE_MAX],
            "gradient_speed": [0, GRADIENT_SPEED_MAX], "gradient_colors": [GRADIENT_COLORS_MIN, GRADIENT_COLORS_MAX],
            "background_blur": [0, BLUR_MAX], "background_dim": [0, DIM_MAX],
            "letter_spacing": [LETTER_SPACING_MIN, LETTER_SPACING_MAX], "shadow": [0, SHADOW_MAX],
            "glow": [0, GLOW_MAX], "line_box": [0, BOX_OPACITY_MAX],
        },
        "choices": {
            "background_type": list(BACKGROUND_TYPES), "gradient_type": list(GRADIENT_TYPES),
            "visualizer": list(VISUALIZERS), "fill_mode": list(FILL_MODES), "position": list(POSITIONS),
            "countdown": list(COUNTDOWNS), "resolution": list(RESOLUTIONS),
            "title_style": list(TITLE_STYLES), "title_adornment": list(TITLE_ADORNMENTS),
            "outro_style": list(TITLE_STYLES), "outro_adornment": list(TITLE_ADORNMENTS),
            "brand_corner": list(BRAND_CORNERS), "visualizer_position": list(VISUALIZER_POSITIONS),
        },
        # em: tamanho do "em" para cada unidade de Fontsize do ASS (o libass mede a fonte de outro jeito
        # que o CSS); a prévia no navegador multiplica por isso para o texto sair do mesmo tamanho.
        "fonts": [{"id": f.id, "label": f.label, "vibe": f.vibe, "family": f.family, "url": f"/fonts/{f.file}",
                   "em": round(_em_per_ass_size(f.path), 4)} for f in FONTS.values()],
        "languages": [{"code": c, "name": n} for c, n in LANGUAGES],
    }


# ---------- Aplicação ----------

def create_app(upload_root: Path | None = None) -> FastAPI:
    own_root = upload_root is None
    uploads = Uploads(upload_root or Path(tempfile.mkdtemp(prefix="onemoresong-uploads-")))

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        if own_root:  # os arquivos enviados só valem nesta sessão
            shutil.rmtree(uploads.root, ignore_errors=True)

    app = FastAPI(title="One More Song", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    worker = Worker()
    app.state.uploads, app.state.worker = uploads, worker

    def bad_request(e: Exception) -> HTTPException:
        return HTTPException(400, str(e))

    @app.get("/api/config")
    def get_config():
        return config_payload()

    @app.post("/api/uploads")
    async def post_upload(kind: str = Form(...), file: UploadFile = File(...)):
        try:
            upload = await run_in_threadpool(uploads.save, kind, file.filename or "arquivo", file.file)
        except ValueError as e:
            raise bad_request(e) from None
        return upload.public()

    @app.get("/api/uploads/{upload_id}/file")
    def get_upload_file(upload_id: str):
        try:
            return FileResponse(uploads.get(upload_id).path)
        except ValueError:
            raise HTTPException(404, "Arquivo não encontrado.") from None

    @app.post("/api/sync/load")
    async def post_sync_load(body: dict):
        try:
            source = make_source(body, uploads)
            lines = clean_lyrics(body.get("lyrics") or "")
            if not lines:
                raise ValueError("Cole a letra na tela Gerar: a sincronização assistida precisa dela.")
            listen = await run_in_threadpool(pipeline.player_audio, source)
        except (ValueError, RuntimeError) as e:
            raise bad_request(e) from None
        served = next((u for u in list(uploads.items.values()) if u.path == listen), None) or uploads.register(listen)
        return {"audio_url": f"/api/uploads/{served.id}/file", "lines": lines, "source_key": source.key()}

    @app.post("/api/jobs")
    def post_job(body: dict):
        try:
            source = make_source(body, uploads)
            opts = make_options(body.get("options") or {}, uploads, lyrics=body.get("lyrics"))
            anchors = ends = None
            sync = body.get("sync")
            if sync is not None:
                if source.key() != sync.get("source_key") or clean_lyrics(opts.lyrics or "") != sync.get("lines"):
                    raise ValueError("A música ou a letra mudou depois de carregar. "
                                     "Clique em “Carregar letra e música” de novo.")
                anchors, ends = sync_ui.marks_from_rows(sync.get("rows") or [])
                if not anchors:
                    raise ValueError("Marque o início de pelo menos uma linha (de preferência de todas).")
        except ValueError as e:
            raise bad_request(e) from None

        def task(job: Job) -> dict:
            started = time.monotonic()

            def progress(fraction: float, label: str) -> None:
                job.progress, job.label = fraction, label
            result = pipeline.run(source, opts, anchors=anchors, ends=ends or None, progress=progress)
            try:   # dados da etapa Publicar; se falhar, o vídeo continua valendo
                publish.create_state(result.video, opts.title or "", opts.artist or "", source.mix)
            except Exception as e:  # noqa: BLE001
                print(f"Não consegui preparar a etapa Publicar: {e}")
            return summarize(result, time.monotonic() - started, len(anchors or {}), len(ends or {}),
                             source.provided_stems)

        job = worker.submit("generate", task)
        return job.public(worker.position(job))

    @app.get("/api/jobs/active")
    def get_active_job():
        job = worker.active()
        return {"job": job.public(worker.position(job)) if job else None}

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str):
        try:
            job = worker.get(job_id)
        except KeyError:
            raise HTTPException(404, "Geração não encontrada.") from None
        return job.public(worker.position(job))

    @app.get("/api/output/{name}")
    def get_output(name: str, download: bool = False):
        root = pipeline.OUTPUT_DIR.resolve()
        path = (root / name).resolve()
        allowed = path.suffix.lower() in storage.OUTPUT_SUFFIXES or path.name.lower().endswith((".thumb.jpg", ".capa.jpg"))
        if path.parent != root or not allowed or not path.is_file():
            raise HTTPException(404, "Arquivo não encontrado.")
        return FileResponse(path, filename=name if download else None,
                            content_disposition_type="attachment" if download else "inline")

    # ----- etapa Publicar -----
    thumb_warnings: dict[str, list[str]] = {}

    def publish_or_404(name: str) -> tuple[Path, publish.PublishState]:
        try:
            video = publish_video(name)
            return video, publish.load_state(video)
        except (KeyError, OSError, ValueError, TypeError):
            raise HTTPException(404, "Vídeo não encontrado.") from None

    @app.get("/api/publish/{name}")
    async def get_publish(name: str):
        video, state = publish_or_404(name)
        if not publish.thumb_path(video).is_file() and state.song and state.artist:
            try:
                thumb_warnings[name] = await run_in_threadpool(render_publish_thumb, state, video)
            except ValueError as e:
                thumb_warnings[name] = [str(e)]
        return publish_payload(state, video, thumb_warnings.get(name, []))

    @app.post("/api/publish/{name}")
    async def post_publish(name: str, body: dict):
        video, state = publish_or_404(name)
        try:
            new = apply_publish_changes(state, body)
            thumb_warnings[name] = await run_in_threadpool(render_publish_thumb, new, video)
        except ValueError as e:
            raise bad_request(e) from None
        publish.save_state(new, video)
        return publish_payload(new, video, thumb_warnings[name])

    @app.post("/api/publish/{name}/cover")
    async def post_publish_cover(name: str, file: UploadFile = File(...)):
        video, state = publish_or_404(name)
        if Path(file.filename or "").suffix.lower() not in COVER_SUFFIXES:
            raise HTTPException(400, "A capa precisa ser uma imagem JPG, PNG ou WebP.")
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / ("capa" + Path(file.filename).suffix.lower())
            raw.write_bytes(await file.read())
            try:
                await run_in_threadpool(thumbnail.square_cover, raw, publish.cover_path(video))
            except Image.DecompressionBombError:
                raise HTTPException(400, "A imagem é grande demais. Use uma capa menor (até uns 8000×8000 pixels).") from None
            except (OSError, ValueError):
                raise HTTPException(400, "Não consegui abrir essa imagem.") from None
        state.cover = publish.cover_path(video).name
        publish.save_state(state, video)
        if state.style == "capa":
            thumb_warnings[name] = await run_in_threadpool(render_publish_thumb, state, video)
        return publish_payload(state, video, thumb_warnings.get(name, []))

    @app.get("/api/youtube")
    def get_youtube():
        return youtube.status()

    @app.post("/api/youtube/settings")
    def post_youtube_settings(body: dict):
        return youtube.set_audited(bool(body.get("audited")))

    @app.post("/api/youtube/connect")
    async def post_youtube_connect():
        # fora da fila: a autorização espera o usuário no navegador e não pode segurar as gerações
        try:
            return await run_in_threadpool(youtube.connect)
        except RuntimeError as e:
            raise bad_request(e) from None

    @app.post("/api/publish/{name}/upload")
    def post_publish_upload(name: str, body: dict):
        video, state = publish_or_404(name)
        info = youtube.status()
        if not info["enabled"]:
            raise HTTPException(409, "O envio direto está desligado até o Google aprovar a auditoria do projeto. "
                                     "Por enquanto, suba à mão.")
        if not info["connected"]:
            raise HTTPException(409, "Conecte ao YouTube antes de enviar.")
        if state.youtube_id and not body.get("again"):
            raise HTTPException(409, "Este vídeo já foi enviado. Enviar de novo cria outro vídeo no canal.")
        privacy = body.get("privacy", "private")
        if privacy not in youtube.PRIVACY:
            raise HTTPException(400, "Escolha a privacidade: privado, não listado ou público.")
        texts = publish.texts(state)

        def task(job: Job) -> dict:
            def progress(fraction: float) -> None:
                job.progress, job.label = fraction, f"Enviando ao YouTube ({round(fraction * 100)}%)"
            try:
                result = youtube.upload(video, publish.thumb_path(video), texts["title"], texts["description"],
                                        texts["tags"], privacy, progress)
            except ValueError:
                raise
            except Exception as e:  # noqa: BLE001
                raise RuntimeError(youtube.friendly_error(e)) from None
            current = publish.load_state(video)
            current.youtube_id = result.video_id
            publish.save_state(current, video)
            return {"video_id": result.video_id, "url": f"https://youtu.be/{result.video_id}",
                    "studio_url": f"https://studio.youtube.com/video/{result.video_id}/edit",
                    "thumb_ok": result.thumb_ok, "thumb_error": result.thumb_error, "privacy": privacy}

        job = worker.submit("upload", task)
        return job.public(worker.position(job))

    @app.get("/api/storage")
    def get_storage():
        return storage_info()

    @app.post("/api/storage/clear")
    async def post_storage_clear(body: dict):
        kind = body.get("kind")
        actions = {"cache": storage.clear_cache, "output": storage.clear_output}
        if kind not in actions:
            raise HTTPException(400, "Escolha o que apagar: cache ou vídeos.")
        # Mesma fila das gerações: espera a geração em andamento terminar antes de apagar.
        job = worker.submit("clear", lambda job: {"freed": actions[kind]().bytes})
        await run_in_threadpool(worker.wait, job)
        if job.state == "error":
            raise HTTPException(500, job.error or "Não consegui apagar.")
        return {"freed": job.result["freed"], "storage": storage_info()}

    app.mount("/fonts", StaticFiles(directory=FONT_DIR), name="fonts")
    app.mount("/marca", StaticFiles(directory=BRAND_DIR), name="marca")
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    return app
