"""Cache dos resultados pesados (stems e tempos da letra), indexado pelo hash do áudio,
e limpeza do espaço em disco (cache e vídeos gerados)."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CACHE_ROOT = PROJECT_ROOT / "cache"
OUTPUT_ROOT = PROJECT_ROOT / "output"

_SONG_DIR = re.compile(r"^[0-9a-f]{64}$")      # pastas de cache: SHA-256 do MP3
OUTPUT_SUFFIXES = {".mp4", ".ass"}              # o que o programa grava em output/
PUBLISH_SUFFIXES = (".publicar.json", ".thumb.jpg", ".capa.jpg")   # etapa Publicar (ao lado do vídeo)


def sha256_file(path: str | Path, chunk_size: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def cache_dir_for(audio_path: str | Path, root: Path = CACHE_ROOT) -> Path:
    """Pasta de cache exclusiva deste arquivo de áudio (criada se não existir)."""
    directory = root / sha256_file(audio_path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def cache_dir_for_stems(vocals_path: str | Path, instrumental_path: str | Path, root: Path = CACHE_ROOT) -> Path:
    """Pasta de cache para um par vocal + instrumental enviado pelo usuário.

    O nome é o SHA-256 dos hashes dos dois arquivos, na ordem (vocal, instrumental): trocar as
    faixas de lugar gera outra pasta, e o nome continua com 64 caracteres hexadecimais (a limpeza
    de cache reconhece só esse formato).
    """
    key = f"stems:{sha256_file(vocals_path)}:{sha256_file(instrumental_path)}"
    directory = root / hashlib.sha256(key.encode()).hexdigest()
    directory.mkdir(parents=True, exist_ok=True)
    return directory


# ---------- Espaço em disco ----------

@dataclass(frozen=True)
class Usage:
    count: int   # músicas no cache ou arquivos em output/
    bytes: int


def _tree_size(path: Path) -> int:
    """Tamanho de uma pasta, sem seguir links simbólicos."""
    total = 0
    for dirpath, _, filenames in os.walk(path, followlinks=False):
        for name in filenames:
            try:
                total += os.lstat(os.path.join(dirpath, name)).st_size
            except OSError:
                pass
    return total


def _song_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return [p for p in root.iterdir() if _SONG_DIR.match(p.name) and p.is_dir() and not p.is_symlink()]


def _output_files(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return [p for p in root.iterdir()
            if (p.suffix.lower() in OUTPUT_SUFFIXES or p.name.lower().endswith(PUBLISH_SUFFIXES))
            and p.is_file() and not p.is_symlink()]


def cache_usage(root: Path | None = None) -> Usage:
    dirs = _song_dirs(root or CACHE_ROOT)
    return Usage(len(dirs), sum(_tree_size(d) for d in dirs))


def output_usage(root: Path | None = None) -> Usage:
    files = _output_files(root or OUTPUT_ROOT)
    return Usage(len(files), sum(f.stat().st_size for f in files))


def clear_cache(root: Path | None = None) -> Usage:
    """Apaga o cache de todas as músicas (stems e tempos). Devolve o que foi removido.

    Só remove pastas com nome de hash; qualquer outra coisa em cache/ é mantida.
    """
    root = root or CACHE_ROOT  # lido na hora da chamada (permite apontar para outra pasta em testes)
    removed = cache_usage(root)
    for directory in _song_dirs(root):
        shutil.rmtree(directory)
    return removed


def clear_output(root: Path | None = None) -> Usage:
    """Apaga os vídeos e legendas gerados (.mp4 e .ass) em output/, com a thumbnail, a capa e o estado da
    etapa Publicar. Devolve o que foi removido."""
    root = root or OUTPUT_ROOT
    removed = output_usage(root)
    for file in _output_files(root):
        file.unlink(missing_ok=True)
    return removed


def format_bytes(n: int) -> str:
    """1536 -> '1.5 KB'; 68_000_000 -> '64.8 MB'."""
    size = float(n)
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"
