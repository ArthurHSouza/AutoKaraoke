"""Interface web do AutoKaraoke. Rode com: .venv/bin/python server.py

Abre em http://127.0.0.1:7860 (AUTOKARAOKE_PORT muda a porta). Só aceita conexões deste
computador. A interface antiga em Gradio continua em app.py.
"""

from __future__ import annotations

import os
import shutil
import sys
import threading
import webbrowser

import uvicorn

from autokaraoke.web import create_app

HOST = "127.0.0.1"   # só neste computador


def main() -> None:
    missing = [tool for tool in ("ffmpeg", "ffprobe") if shutil.which(tool) is None]
    if missing:
        sys.exit(f"Não encontrei {' e '.join(missing)} no PATH. Instale o FFmpeg; se acabou de instalar, "
                 "abra um terminal novo (no VS Code, reinicie o VS Code) e rode de novo.")
    port = int(os.environ.get("AUTOKARAOKE_PORT", "7860"))
    url = f"http://{HOST}:{port}"
    if os.environ.get("AUTOKARAOKE_NO_BROWSER") != "1":
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    print(f"AutoKaraoke em {url}")
    uvicorn.run(create_app(), host=HOST, port=port, log_level="warning")


if __name__ == "__main__":
    main()
