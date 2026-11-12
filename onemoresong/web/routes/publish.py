"""Rotas da etapa Publicar: thumbnail, capa, textos e envio direto ao YouTube."""

from __future__ import annotations

import tempfile
from dataclasses import asdict
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from PIL import Image

from ... import paths
from ...publish import state as publish
from ...publish import text as publish_text
from ...publish import thumbnail, youtube
from ..jobs import Job, Worker

COVER_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def publish_video(name: str) -> Path:
    """Caminho do vídeo em output/ que tem estado de publicação (KeyError se não houver)."""
    root = paths.OUTPUT_DIR.resolve()
    path = (root / name).resolve()
    is_video = path.parent == root and path.suffix.lower() == ".mp4" and path.is_file()
    if not is_video or not publish.state_path(path).is_file():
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


def router(worker: Worker) -> APIRouter:
    r = APIRouter(prefix="/api")
    thumb_warnings: dict[str, list[str]] = {}

    def publish_or_404(name: str) -> tuple[Path, publish.PublishState]:
        try:
            video = publish_video(name)
            return video, publish.load_state(video)
        except (KeyError, OSError, ValueError, TypeError):
            raise HTTPException(404, "Vídeo não encontrado.") from None

    @r.get("/publish/{name}")
    async def get_publish(name: str):
        video, state = publish_or_404(name)
        if not publish.thumb_path(video).is_file() and state.song and state.artist:
            try:
                thumb_warnings[name] = await run_in_threadpool(render_publish_thumb, state, video)
            except ValueError as e:
                thumb_warnings[name] = [str(e)]
        return publish_payload(state, video, thumb_warnings.get(name, []))

    @r.post("/publish/{name}")
    async def post_publish(name: str, body: dict):
        video, state = publish_or_404(name)
        try:
            new = apply_publish_changes(state, body)
            thumb_warnings[name] = await run_in_threadpool(render_publish_thumb, new, video)
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        publish.save_state(new, video)
        return publish_payload(new, video, thumb_warnings[name])

    @r.post("/publish/{name}/cover")
    async def post_publish_cover(name: str, file: UploadFile = File(...)):
        video, state = publish_or_404(name)
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in COVER_SUFFIXES:
            raise HTTPException(400, "A capa precisa ser uma imagem JPG, PNG ou WebP.")
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / ("capa" + suffix)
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

    @r.get("/youtube")
    def get_youtube():
        return youtube.status()

    @r.post("/youtube/settings")
    def post_youtube_settings(body: dict):
        return youtube.set_audited(bool(body.get("audited")))

    @r.post("/youtube/connect")
    async def post_youtube_connect():
        # fora da fila: a autorização espera o usuário no navegador e não pode segurar as gerações
        try:
            return await run_in_threadpool(youtube.connect)
        except RuntimeError as e:
            raise HTTPException(400, str(e)) from None

    @r.post("/publish/{name}/upload")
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

    return r
