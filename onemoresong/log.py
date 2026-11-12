"""Registro de erros em arquivo (paths.LOG_DIR/onemoresong.log), com o traceback completo.

A interface mostra só a mensagem em português; o arquivo guarda o detalhe para investigar depois.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from . import paths

LOG_NAME = "onemoresong.log"
MAX_BYTES = 2 * 1024 * 1024      # cada arquivo até 2 MB...
BACKUPS = 3                      # ...e guarda os 3 anteriores

logger = logging.getLogger("onemoresong")


def setup_logging(level: int = logging.INFO) -> None:
    """Liga o arquivo de log e o terminal (só avisos e erros). Chamado uma vez pelo server.py."""
    if logger.handlers:
        return
    logger.setLevel(level)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        paths.LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(paths.LOG_DIR / LOG_NAME, maxBytes=MAX_BYTES, backupCount=BACKUPS,
                                           encoding="utf-8")
        file_handler.setFormatter(fmt)
        logger.addHandler(file_handler)
    except OSError as e:   # sem permissão de escrita: segue só com o terminal
        print(f"Não consegui abrir o arquivo de log: {e}")
    console = logging.StreamHandler()
    console.setLevel(logging.WARNING)
    console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    logger.addHandler(console)
