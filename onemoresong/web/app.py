"""Servidor da interface web (pasta frontend/) e a API JSON que ela usa.

A interface só conversa com este servidor, que roda neste computador (127.0.0.1): nada é enviado
para fora. As gerações passam por uma fila de um item por vez (jobs.py), porque a GPU é uma só; a
limpeza do armazenamento e o envio ao YouTube usam a mesma fila.

Rotas (em routes/):
  generate.py  GET /api/config; POST /api/uploads; POST /api/sync/load; POST /api/jobs, GET /api/jobs/{id};
               GET /api/output/{nome}
  publish.py   GET/POST /api/publish/{vídeo}, POST .../cover e .../upload; GET /api/youtube,
               POST /api/youtube/settings e /api/youtube/connect
  storage.py   GET /api/storage; POST /api/storage/clear
"""

from __future__ import annotations

import shutil
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .. import paths
from .jobs import Worker
from .routes import generate, publish, storage
from .uploads import Uploads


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

    app.include_router(generate.router(uploads, worker))
    app.include_router(publish.router(worker))
    app.include_router(storage.router(worker))

    app.mount("/fonts", StaticFiles(directory=paths.FONT_DIR), name="fonts")
    app.mount("/marca", StaticFiles(directory=paths.BRAND_DIR), name="marca")
    app.mount("/", StaticFiles(directory=paths.FRONTEND_DIR, html=True), name="frontend")
    return app
