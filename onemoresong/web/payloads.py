"""Conversões entre o JSON da interface e o programa, e o que a interface recebe em /api/config."""

from __future__ import annotations

from dataclasses import asdict, fields
from typing import Any

from .. import cache as storage
from .. import config, paths, pipeline
from ..ass.layout import POSITION_CENTER
from ..ass.measure import em_per_ass_size
from ..ass.timeline import BRAND_SECONDS
from ..config import KaraokeOptions
from ..fonts import FONTS
from .uploads import Uploads

LANGUAGES = [
    ("auto", "Automático"), ("pt", "Português"), ("en", "Inglês"), ("es", "Espanhol"), ("fr", "Francês"),
    ("it", "Italiano"), ("de", "Alemão"), ("ja", "Japonês"), ("ko", "Coreano"),
]
LANGUAGE_NAMES = dict(LANGUAGES)

# Campos de KaraokeOptions que a interface pode mandar (os caminhos de fundo vêm como id de upload).
OPTION_FIELDS = {f.name for f in fields(KaraokeOptions)} - {"background_image", "background_video"}


def make_options(raw: dict[str, Any], uploads: Uploads, lyrics: str | None = None) -> KaraokeOptions:
    unknown = set(raw) - OPTION_FIELDS - {"background_image_id", "background_video_id"}
    if unknown:
        raise ValueError(f"Opções desconhecidas: {', '.join(sorted(unknown))}")
    values = {k: v for k, v in raw.items() if k in OPTION_FIELDS}
    if "gradient_colors" in values and isinstance(values["gradient_colors"], list):
        values["gradient_colors"] = tuple(values["gradient_colors"])
    if lyrics is not None:
        values["lyrics"] = lyrics
    kind = values.get("background_type")
    if kind == "image":
        values["background_image"] = str(uploads.path(raw.get("background_image_id"), "image") or "")
    if kind == "video":
        values["background_video"] = str(uploads.path(raw.get("background_video_id"), "video") or "")
    return KaraokeOptions(**values)


def make_source(body: dict, uploads: Uploads) -> pipeline.AudioSource:
    mode = body.get("mode", "mix")
    if mode == "stems":
        vocals = uploads.path(body.get("vocals"), "audio") if body.get("vocals") else None
        instrumental = uploads.path(body.get("instrumental"), "audio") if body.get("instrumental") else None
        return pipeline.AudioSource.from_inputs("stems", None, vocals, instrumental)
    audio = uploads.path(body.get("audio"), "audio") if body.get("audio") else None
    return pipeline.AudioSource.from_inputs("mix", audio)


def summarize(result: pipeline.KaraokeResult, seconds: float, n_anchors: int, n_ends: int,
              provided_stems: bool) -> dict:
    timed = result.lyrics
    files = []
    for path in (result.video, result.subtitles):
        files.append({"name": path.name, "size": path.stat().st_size if path.is_file() else 0,
                      "url": f"/api/output/{path.name}", "download_url": f"/api/output/{path.name}?download=1"})
    return {
        "seconds": round(seconds), "lines": len(timed.lines), "mode": timed.mode,
        "language": timed.language, "language_name": LANGUAGE_NAMES.get(timed.language or "", timed.language),
        "language_prob": timed.language_prob, "anchors": n_anchors, "ends": n_ends,
        "provided_stems": provided_stems, "warning": timed.warning,
        "video": files[0], "subtitles": files[1], "publish": result.video.name,
    }


def storage_info() -> dict:
    songs, videos = storage.cache_usage(), storage.output_usage()
    models = storage.tree_size(paths.MODELS_DIR) if paths.MODELS_DIR.is_dir() else 0
    return {
        "cache": {"count": songs.count, "bytes": songs.bytes},
        "output": {"count": videos.count, "bytes": videos.bytes},
        "models": {"bytes": models},
    }


def config_payload() -> dict:
    defaults = {k: v for k, v in asdict(KaraokeOptions()).items() if k in OPTION_FIELDS}
    defaults["gradient_colors"] = list(defaults["gradient_colors"])
    c = config
    return {
        "defaults": defaults,
        "limits": {
            "font_size": [c.FONT_SIZE_MIN, c.FONT_SIZE_MAX], "outline_width": [c.OUTLINE_MIN, c.OUTLINE_MAX],
            "gradient_speed": [0, c.GRADIENT_SPEED_MAX],
            "gradient_colors": [c.GRADIENT_COLORS_MIN, c.GRADIENT_COLORS_MAX],
            "background_blur": [0, c.BLUR_MAX], "background_dim": [0, c.DIM_MAX],
            "letter_spacing": [c.LETTER_SPACING_MIN, c.LETTER_SPACING_MAX], "shadow": [0, c.SHADOW_MAX],
            "glow": [0, c.GLOW_MAX], "line_box": [0, c.BOX_OPACITY_MAX],
        },
        "choices": {
            "background_type": list(c.BACKGROUND_TYPES), "gradient_type": list(c.GRADIENT_TYPES),
            "visualizer": list(c.VISUALIZERS), "fill_mode": list(c.FILL_MODES), "position": list(c.POSITIONS),
            "countdown": list(c.COUNTDOWNS), "resolution": list(c.RESOLUTIONS),
            "title_style": list(c.TITLE_STYLES), "title_adornment": list(c.TITLE_ADORNMENTS),
            "outro_style": list(c.TITLE_STYLES), "outro_adornment": list(c.TITLE_ADORNMENTS),
            "brand_corner": list(c.BRAND_CORNERS), "visualizer_position": list(c.VISUALIZER_POSITIONS),
        },
        # em: tamanho do "em" para cada unidade de Fontsize do ASS (o libass mede a fonte de outro jeito
        # que o CSS); a prévia no navegador multiplica por isso para o texto sair do mesmo tamanho.
        "fonts": [{"id": f.id, "label": f.label, "vibe": f.vibe, "family": f.family, "url": f"/fonts/{f.file}",
                   "em": round(em_per_ass_size(f.path), 4)} for f in FONTS.values()],
        "languages": [{"code": code, "name": name} for code, name in LANGUAGES],
        # Medidas do vídeo que a prévia do navegador repete (assim as duas nunca divergem).
        "layout": {
            "position_center": POSITION_CENTER,
            "brand_seconds": BRAND_SECONDS,
            "stages": {stage: list(span) for stage, span in pipeline.STAGES.items()},
        },
    }
