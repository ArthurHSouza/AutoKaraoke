"""Interface web do One More Song.

Rode com o Python do .venv (Windows: .venv\\Scripts\\python.exe server.py; Linux: .venv/bin/python server.py),
ou com dois cliques em "Abrir One More Song.bat" (Windows) ou "abrir-one-more-song.sh" (Linux).
Abre em http://127.0.0.1:7860 (ONEMORESONG_PORT muda a porta) e só aceita conexões deste computador.
ONEMORESONG_NO_BROWSER=1 não abre o navegador; ONEMORESONG_DATA_DIR guarda modelos, cache e vídeos
em outra pasta (ver onemoresong/paths.py).
"""

from __future__ import annotations

import os
import shutil
import socket
import sys
import threading
import webbrowser

HOST = "127.0.0.1"   # só neste computador


def already_running(port: int) -> bool:
    """Já tem algo respondendo nesta porta (ex.: o atalho foi clicado duas vezes)?"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, port)) == 0


def main() -> None:
    port = int(os.environ.get("ONEMORESONG_PORT", "7860"))
    url = f"http://{HOST}:{port}"
    open_browser = os.environ.get("ONEMORESONG_NO_BROWSER") != "1"
    if already_running(port):
        print(f"O One More Song já está aberto em {url}.")
        if open_browser:
            webbrowser.open(url)
        return
    missing = [tool for tool in ("ffmpeg", "ffprobe") if shutil.which(tool) is None]
    if missing:
        sys.exit(f"Não encontrei {' e '.join(missing)} no PATH. Instale o FFmpeg; se acabou de instalar, "
                 "abra um terminal novo (no VS Code, reinicie o VS Code) e rode de novo.")

    import uvicorn
    from onemoresong.log import setup_logging
    from onemoresong.web import create_app

    setup_logging()

    if open_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    print(f"One More Song em {url}")
    print("Para encerrar, feche esta janela (ou aperte Ctrl+C).")
    uvicorn.run(create_app(), host=HOST, port=port, log_level="warning")


if __name__ == "__main__":
    main()
