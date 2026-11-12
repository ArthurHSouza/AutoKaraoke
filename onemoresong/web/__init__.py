"""Interface web: servidor FastAPI, fila de trabalhos e rotas da API (ver app.py)."""

from .app import create_app

__all__ = ["create_app"]
