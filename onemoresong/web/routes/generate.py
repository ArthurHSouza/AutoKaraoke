"""Rotas da geração: configuração, envio de arquivos, sincronização assistida, fila e vídeos gerados."""

from __future__ import annotations

import time

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from ... import cache as storage
from ... import paths, pipeline
from ...lyrics.clean import clean_lyrics
from ...lyrics.marks import marks_from_rows
from ...log import logger
from ...publish import state as publish
from ..jobs import Job, Worker
from ..payloads import config_payload, make_options, make_source, summarize
from ..uploads import Uploads

PUBLISH_SUFFIXES = (".thumb.jpg", ".capa.jpg")   # imagens da etapa Publicar servidas junto com os vídeos


def router(uploads: Uploads, worker: Worker) -> APIRouter:
    r = APIRouter(prefix="/api")

    @r.get("/config")
    def get_config():
        return config_payload()

    @r.post("/uploads")
    async def post_upload(kind: str = Form(...), file: UploadFile = File(...)):
        try:
            upload = await run_in_threadpool(uploads.save, kind, file.filename or "arquivo", file.file)
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        return upload.public()

    @r.get("/uploads/{upload_id}/file")
    def get_upload_file(upload_id: str):
        try:
            return FileResponse(uploads.get(upload_id).path)
        except ValueError:
            raise HTTPException(404, "Arquivo não encontrado.") from None

    @r.post("/sync/load")
    async def post_sync_load(body: dict):
        try:
            source = make_source(body, uploads)
            lines = clean_lyrics(body.get("lyrics") or "")
            if not lines:
                raise ValueError("Cole a letra na etapa Música e letra: a sincronização assistida precisa dela.")
            listen = await run_in_threadpool(pipeline.player_audio, source)
        except (ValueError, RuntimeError) as e:
            raise HTTPException(400, str(e)) from None
        served = uploads.serve(listen)
        return {"audio_url": f"/api/uploads/{served.id}/file", "lines": lines, "source_key": source.key()}

    @r.post("/jobs")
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
                anchors, ends = marks_from_rows(sync.get("rows") or [])
                if not anchors:
                    raise ValueError("Marque o início de pelo menos uma linha (de preferência de todas).")
        except ValueError as e:
            raise HTTPException(400, str(e)) from None

        def task(job: Job) -> dict:
            started = time.monotonic()

            def progress(fraction: float, label: str) -> None:
                job.progress, job.label = fraction, label
            result = pipeline.run(source, opts, anchors=anchors, ends=ends or None, progress=progress)
            try:   # dados da etapa Publicar; se falhar, o vídeo continua valendo
                publish.create_state(result.video, opts.title or "", opts.artist or "", source.mix)
            except Exception:  # noqa: BLE001
                logger.exception("Não consegui preparar a etapa Publicar de %s", result.video.name)
            return summarize(result, time.monotonic() - started, len(anchors or {}), len(ends or {}),
                             source.provided_stems)

        job = worker.submit("generate", task)
        return job.public(worker.position(job))

    @r.get("/jobs/active")
    def get_active_job():
        job = worker.active()
        return {"job": job.public(worker.position(job)) if job else None}

    @r.get("/jobs/{job_id}")
    def get_job(job_id: str):
        try:
            job = worker.get(job_id)
        except KeyError:
            raise HTTPException(404, "Geração não encontrada.") from None
        return job.public(worker.position(job))

    @r.get("/output/{name}")
    def get_output(name: str, download: bool = False):
        root = paths.OUTPUT_DIR.resolve()
        path = (root / name).resolve()
        allowed = path.suffix.lower() in storage.OUTPUT_SUFFIXES or path.name.lower().endswith(PUBLISH_SUFFIXES)
        if path.parent != root or not allowed or not path.is_file():
            raise HTTPException(404, "Arquivo não encontrado.")
        return FileResponse(path, filename=name if download else None,
                            content_disposition_type="attachment" if download else "inline")

    return r
