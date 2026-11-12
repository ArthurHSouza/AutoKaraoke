"""Arquivos enviados pela interface nesta sessão (música, faixas, imagem ou vídeo de fundo)."""

from __future__ import annotations

import shutil
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from ..media import probe_duration
from ..pipeline import safe_filename

UPLOAD_KINDS = {
    "audio": {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".opus", ".aac"},
    "image": {".jpg", ".jpeg", ".png", ".webp", ".bmp"},
    "video": {".mp4", ".mov", ".webm", ".mkv", ".m4v"},
}
KIND_NAMES = {"audio": "áudio", "image": "imagem", "video": "vídeo"}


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
    return safe_filename(Path(name or "arquivo").name)


class Uploads:
    """Arquivos enviados nesta sessão, numa pasta temporária (apagada ao fechar o servidor)."""

    def __init__(self, root: Path):
        self.root = root
        self._items: dict[str, Upload] = {}
        self._lock = threading.Lock()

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
        with self._lock:
            self._items[upload_id] = upload
        return upload

    def serve(self, path: Path, kind: str = "audio") -> Upload:
        """Serve pela rota de uploads um arquivo que já existe (ex.: a mistura das faixas no cache).
        Reaproveita o registro se o arquivo já é servido."""
        path = Path(path)
        with self._lock:
            for upload in self._items.values():
                if upload.path == path:
                    return upload
            upload = Upload(uuid.uuid4().hex, kind, path, path.name, path.stat().st_size)
            self._items[upload.id] = upload
        return upload

    def _inspect(self, upload: Upload) -> None:
        if upload.kind == "image":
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
        with self._lock:
            upload = self._items.get(upload_id or "")
        if upload is None or not upload.path.is_file():
            raise ValueError("Arquivo enviado não encontrado. Envie de novo.")
        if kind and upload.kind != kind:
            raise ValueError(f"Esperava um arquivo de {KIND_NAMES[kind]}.")
        return upload

    def path(self, upload_id: str | None, kind: str | None = None) -> Path | None:
        return self.get(upload_id, kind).path if upload_id else None
