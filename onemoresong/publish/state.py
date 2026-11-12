"""Estado da etapa Publicar, salvo ao lado do vídeo em output/.

Para "X - karaoke.mp4" ficam:
  X - karaoke.publicar.json   música, banda, estilo, textos editados e o id no YouTube
  X - karaoke.thumb.jpg       a thumbnail gerada
  X - karaoke.capa.jpg        a capa (do MP3 ou enviada), já em quadrado
Assim a etapa volta igual depois de recarregar a página ou reiniciar o servidor. A limpeza de
vídeos (cache.clear_output) apaga esses arquivos junto.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from . import text as publish_text
from .thumbnail import square_cover


@dataclass
class PublishState:
    video: str                         # nome do .mp4 em output/
    song: str
    artist: str
    style: str = "palco"
    cover: str | None = None           # nome do arquivo da capa em output/
    title: str | None = None           # None = texto padrão
    description: str | None = None
    tags: list[str] | None = None
    youtube_id: str | None = None      # preenchido depois do envio direto


def _base(video: Path) -> Path:
    return video.with_suffix("")


def state_path(video: Path) -> Path:
    return _base(video).with_name(_base(video).name + ".publicar.json")


def thumb_path(video: Path) -> Path:
    return _base(video).with_name(_base(video).name + ".thumb.jpg")


def cover_path(video: Path) -> Path:
    return _base(video).with_name(_base(video).name + ".capa.jpg")


def extract_cover(audio: Path, out: Path) -> Path | None:
    """Capa embutida no arquivo de áudio, cortada em quadrado. None se não houver (ou sem FFmpeg)."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not Path(audio).is_file():
        return None
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "capa.png"
        proc = subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(audio), "-an", "-frames:v", "1", str(raw)],
                              capture_output=True)
        if proc.returncode != 0 or not raw.is_file() or raw.stat().st_size == 0:
            return None
        try:
            return square_cover(raw, out)
        except OSError:
            return None


def save_state(state: PublishState, video: Path) -> None:
    path = state_path(video)
    data = json.dumps(asdict(state), ensure_ascii=False, indent=2)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".publicar-", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(data)
    os.replace(tmp, path)


def load_state(video: Path) -> PublishState:
    data = json.loads(state_path(video).read_text(encoding="utf-8"))
    known = {f.name for f in fields(PublishState)}
    return PublishState(**{k: v for k, v in data.items() if k in known})


def create_state(video: Path, song: str, artist: str, audio: Path | None) -> PublishState:
    """Estado inicial logo depois de gerar o vídeo; aproveita a capa do MP3, se houver."""
    state = PublishState(video=video.name, song=(song or "").strip(), artist=(artist or "").strip())
    if audio is not None and extract_cover(audio, cover_path(video)):
        state.cover = cover_path(video).name
    save_state(state, video)
    return state


def texts(state: PublishState) -> dict:
    """Título, descrição e tags: os editados ou, se não houver, os padrões montados da música/banda."""
    return {
        "title": state.title if state.title is not None else publish_text.build_title(state.song, state.artist),
        "title_default": state.title is None,
        "description": (state.description if state.description is not None
                        else publish_text.build_description(state.song, state.artist)),
        "description_default": state.description is None,
        "tags": state.tags if state.tags is not None else publish_text.build_tags(state.song, state.artist),
        "tags_default": state.tags is None,
    }
