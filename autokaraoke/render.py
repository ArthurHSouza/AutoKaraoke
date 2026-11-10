"""Etapa 4: monta o vídeo com FFmpeg (fundo colorido + legenda ASS + instrumental)."""

from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

from .config import KaraokeOptions, hex_to_ffmpeg
from .subtitles import FONT_DIR

FPS = 30
AUDIO_BITRATE = "192k"

# Encoders em ordem de preferência: GPU (NVENC) primeiro, CPU (libx264) como plano B.
ENCODERS: list[tuple[str, list[str]]] = [
    ("h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "23", "-b:v", "0"]),
    ("libx264", ["-c:v", "libx264", "-preset", "medium", "-crf", "20"]),
]

ProgressCallback = Callable[[float], None]


def escape_filter_value(value: str) -> str:
    """Escapa um valor de opção de filtro do FFmpeg (ex.: caminho do .ass).

    São dois níveis (ver "Notes on filtergraph escaping" na documentação do FFmpeg):
    1) dentro do valor da opção: \\ ' e : ;  2) na descrição do filtro: \\ ' [ ] , ;
    """
    level1 = value.replace("\\", "\\\\").replace("'", "\\'").replace(":", "\\:")
    return "".join("\\" + c if c in "\\'[],;" else c for c in level1)


def probe_duration(path: str | Path) -> float:
    """Duração do arquivo de mídia em segundos (ffprobe)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def build_command(instrumental: Path, ass_path: Path, opts: KaraokeOptions, out_path: Path,
                  encoder_args: list[str], audio_delay: float = 0.0) -> list[str]:
    width, height = opts.size
    video_filter = f"ass={escape_filter_value(str(ass_path))}:fontsdir={escape_filter_value(str(FONT_DIR))}"
    return [
        "ffmpeg", "-y", "-hide_banner", "-nostats", "-v", "error", "-progress", "pipe:1",
        "-f", "lavfi", "-i", f"color=c={hex_to_ffmpeg(opts.background_color)}:s={width}x{height}:r={FPS}",
        "-i", str(instrumental),
        "-map", "0:v", "-map", "1:a",
        "-vf", video_filter,
        # Tela de título antes da música: atrasa o instrumental (a legenda já vem deslocada).
        *(["-af", f"adelay={round(audio_delay * 1000)}:all=1"] if audio_delay > 0 else []),
        *encoder_args, "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", AUDIO_BITRATE,
        "-shortest", "-movflags", "+faststart",
        str(out_path),
    ]


def _run(cmd: list[str], duration: float, progress: ProgressCallback | None) -> tuple[int, str]:
    """Executa o FFmpeg lendo o progresso; devolve (código de saída, fim do log de erro)."""
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as err:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err, text=True)
        assert proc.stdout is not None
        for raw in proc.stdout:
            key, _, value = raw.strip().partition("=")
            if progress and key == "out_time_us" and value.isdigit() and duration > 0:
                progress(min(int(value) / 1e6 / duration, 1.0))
        code = proc.wait()
        err.seek(0)
        return code, err.read()[-2000:]


PREVIEW_TEXT = ["Assim fica", "a sua", "legenda", "de karaokê"]


def render_preview(opts: KaraokeOptions, out_png: str | Path) -> Path:
    """Desenha um quadro de exemplo com as cores escolhidas (linha cantada pela metade)."""
    from .subtitles import build_ass
    from .timing import Line, Word

    out_png = Path(out_png)
    words = [Word(text, i * 0.5, (i + 1) * 0.5) for i, text in enumerate(PREVIEW_TEXT)]
    ass = build_ass([Line(words)], opts, out_png.with_suffix(".ass"))
    width, height = opts.size
    video_filter = f"ass={escape_filter_value(str(ass))}:fontsdir={escape_filter_value(str(FONT_DIR))}"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"color=c={hex_to_ffmpeg(opts.background_color)}:s={width}x{height}:r={FPS}:d=2",
        "-vf", video_filter, "-ss", "1.1", "-frames:v", "1", str(out_png),
    ], check=True, capture_output=True)
    return out_png


def render_video(instrumental: str | Path, ass_path: str | Path, opts: KaraokeOptions,
                 out_path: str | Path, progress: ProgressCallback | None = None,
                 audio_delay: float = 0.0) -> Path:
    """Gera o MP4 do karaokê. Usa a GPU (NVENC) se possível; senão, a CPU (libx264)."""
    instrumental, ass_path, out_path = Path(instrumental), Path(ass_path), Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    duration = probe_duration(instrumental) + audio_delay

    errors = []
    for name, encoder_args in ENCODERS:
        command = build_command(instrumental, ass_path, opts, out_path, encoder_args, audio_delay)
        code, log = _run(command, duration, progress)
        if code == 0:
            if progress:
                progress(1.0)
            return out_path
        errors.append(f"[{name}] {log.strip()}")
    out_path.unlink(missing_ok=True)
    raise RuntimeError("O FFmpeg não conseguiu gerar o vídeo:\n" + "\n".join(errors))
