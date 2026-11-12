"""Rotas do armazenamento: espaço usado e limpeza do cache ou dos vídeos."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from ... import cache as storage
from ..jobs import Worker
from ..payloads import storage_info


def router(worker: Worker) -> APIRouter:
    r = APIRouter(prefix="/api")

    @r.get("/storage")
    def get_storage():
        return storage_info()

    @r.post("/storage/clear")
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

    return r
