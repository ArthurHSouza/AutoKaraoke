"""Etapa 4: monta o vídeo com FFmpeg (fundo + legenda ASS + instrumental).

O fundo pode ser uma cor, um gradiente animado, uma imagem (ou a capa do MP3), ou um vídeo em
loop, com desfoque, escurecimento, zoom lento, grão, vinheta e um visualizador que reage ao
instrumental. Tudo vira um único -filter_complex.
"""

from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

from .config import KaraokeOptions, hex_to_ffmpeg
from .subtitles import FONT_DIR, REFERENCE_HEIGHT

FPS = 30
AUDIO_BITRATE = "192k"

# Encoders em ordem de preferência: GPU (NVENC) primeiro, CPU (libx264) como plano B.
ENCODERS: list[tuple[str, list[str]]] = [
    ("h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "23", "-b:v", "0"]),
    ("libx264", ["-c:v", "libx264", "-preset", "medium", "-crf", "20"]),
]

GRADIENT_SPEED_UNIT = 0.006   # velocidade 1 da interface = 0,006 do filtro gradients (rotação por quadro)
MOTION_PERIOD = 24            # s: um ciclo completo do zoom lento (aproxima e afasta)
MOTION_ZOOM = (1.06, 0.05)    # zoom = 1,06 ± 0,05
MOTION_SUPERSAMPLE = 1.5      # o zoompan trabalha numa imagem 1,5x maior: o movimento fica sem tremer
VISUALIZER_HEIGHT = 0.18      # fração da altura do vídeo (embaixo ou no alto)
VISUALIZER_WIDTH = 0.12       # fração da largura do vídeo (nas laterais)
VISUALIZER_ALPHA = 0.55
BARS = 64                     # colunas do visualizador de barras
GRAIN_STRENGTH = 9
VIGNETTE_ANGLE = "PI/4.5"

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


# ---------- Fundo ----------

def background_input(opts: KaraokeOptions) -> list[str]:
    """Argumentos da entrada 0 do FFmpeg: a fonte do fundo."""
    width, height = opts.size
    kind = opts.background_type
    if kind == "gradient":
        colors = ":".join(f"c{i}={hex_to_ffmpeg(c)}" for i, c in enumerate(opts.gradient_colors))
        speed = min(1.0, opts.gradient_speed * GRADIENT_SPEED_UNIT)
        source = (f"gradients=s={width}x{height}:r={FPS}:n={len(opts.gradient_colors)}:{colors}"
                  f":x0=0:y0=0:x1={width}:y1={height}:speed={speed:g}:type={opts.gradient_type}")
        return ["-f", "lavfi", "-i", source]
    if kind == "image":
        return ["-loop", "1", "-framerate", str(FPS), "-i", str(opts.background_image)]
    if kind == "video":
        return ["-stream_loop", "-1", "-i", str(opts.background_video)]
    return ["-f", "lavfi", "-i", f"color=c={hex_to_ffmpeg(opts.background_color)}:s={width}x{height}:r={FPS}"]


def background_filters(opts: KaraokeOptions) -> list[str]:
    """Filtros aplicados ao fundo: enquadramento, zoom lento, desfoque, escurecimento, vinheta, grão."""
    width, height = opts.size
    scale = height / REFERENCE_HEIGHT
    kind = opts.background_type
    filters: list[str] = []
    if kind in ("image", "video"):
        if kind == "video":
            filters.append(f"fps={FPS}")
        if opts.background_motion and kind != "video":
            big_w, big_h = round(width * MOTION_SUPERSAMPLE) // 2 * 2, round(height * MOTION_SUPERSAMPLE) // 2 * 2
            base, swing = MOTION_ZOOM
            filters += [
                f"scale={big_w}:{big_h}:force_original_aspect_ratio=increase", f"crop={big_w}:{big_h}",
                (f"zoompan=z='{base}+{swing}*sin(2*PI*on/{FPS * MOTION_PERIOD})'"
                 f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={width}x{height}:fps={FPS}"),
            ]
        else:
            filters += [f"scale={width}:{height}:force_original_aspect_ratio=increase", f"crop={width}:{height}"]
        filters.append("setsar=1")
    if opts.background_blur > 0:
        filters.append(f"gblur=sigma={opts.background_blur * scale / 2:.2f}")
    if opts.background_dim > 0:
        filters.append(f"drawbox=c=black@{opts.background_dim:.2f}:t=fill")
    if opts.vignette:
        filters.append(f"vignette=angle={VIGNETTE_ANGLE}")
    if opts.grain:
        filters.append(f"noise=alls={GRAIN_STRENGTH}:allf=t+u")
    filters.append("format=yuv420p")
    return filters


def visualizer_side(opts: KaraokeOptions) -> str:
    """Lado do visualizador; "auto" fica embaixo, ou no alto quando a letra está embaixo."""
    if opts.visualizer_position != "auto":
        return opts.visualizer_position
    return "top" if opts.position == "bottom" else "bottom"


def visualizer_box(opts: KaraokeOptions) -> tuple[int, int, int, int]:
    """(x, y, largura, altura) do visualizador no quadro."""
    width, height = opts.size
    side = visualizer_side(opts)
    if side in ("left", "right"):
        thick = round(width * VISUALIZER_WIDTH) // 2 * 2
        return (0 if side == "left" else width - thick), 0, thick, height
    thick = round(height * VISUALIZER_HEIGHT) // 2 * 2
    return 0, (0 if side == "top" else height - thick), width, thick


def visualizer_filters(opts: KaraokeOptions, audio_label: str, out_label: str) -> list[str]:
    """Visualizador que reage ao áudio: ondas (showwaves) ou barras (showcqt em colunas).

    É desenhado como uma faixa horizontal com as barras saindo da borda de baixo; no alto ela é
    espelhada (as barras descem do topo) e nas laterais é girada 90°, saindo da borda da tela.
    """
    side = visualizer_side(opts)
    _, _, box_w, box_h = visualizer_box(opts)
    length, thick = (box_h, box_w) if side in ("left", "right") else (box_w, box_h)
    color = hex_to_ffmpeg(opts.visualizer_color)
    turn = {"top": ",vflip", "left": ",transpose=clock", "right": ",transpose=cclock"}.get(side, "")
    if opts.visualizer == "waves":
        return [f"[{audio_label}]showwaves=s={length}x{thick}:mode=cline:draw=full:rate={FPS}:colors={color}"
                f":scale=sqrt,format=rgba,colorchannelmixer=aa={VISUALIZER_ALPHA}{turn}[{out_label}]"]
    # Barras: o espectro (showcqt) vira uma máscara de colunas com um vão entre elas, pintada na cor
    # escolhida. É espelhado (graves no meio, agudos nas pontas) para ocupar o comprimento todo.
    half = BARS // 2
    return [
        f"[{audio_label}]showcqt=s=960x{thick}:fps={FPS}:sono_h=0:axis=0:bar_g=1.5:bar_v=12:count=1,format=gray,"
        f"scale={half}:{thick}:flags=area,lut=c0='if(gt(val,40),255,0)',split[vright][vleft0]",
        "[vleft0]hflip[vleft]",
        f"[vleft][vright]hstack,"
        f"scale={BARS * 4}:{thick}:flags=neighbor,geq=lum='if(eq(mod(X,4),3),0,lum(X,Y))',"
        f"scale={length}:{thick}:flags=neighbor[vmask]",
        f"color=c={color}:s={length}x{thick}:r={FPS}[vcolor]",
        f"[vcolor][vmask]alphamerge,colorchannelmixer=aa={VISUALIZER_ALPHA}{turn}[{out_label}]",
    ]


def filter_graph(opts: KaraokeOptions, ass_path: Path | None, audio_input: str | None,
                 audio_delay: float = 0.0, audio_padding: float = 0.0,
                 audio_output: bool = True) -> tuple[str, str | None]:
    """Monta o -filter_complex. Devolve (grafo, rótulo do áudio de saída ou None).

    audio_output=False (prévia): o áudio só alimenta o visualizador e não sai do grafo.
    """
    width, height = opts.size
    chains = [f"[0:v]{','.join(background_filters(opts))}[bg]"]
    audio_out = None
    if audio_input is not None and not audio_output:
        if opts.visualizer != "none":
            chains.append(f"[{audio_input}]anull[aviz]")
    elif audio_input is not None:
        audio_filters = []
        # Tela de título antes da música: atrasa o instrumental (a legenda já vem deslocada).
        if audio_delay > 0:
            audio_filters.append(f"adelay={round(audio_delay * 1000)}:all=1")
        # Tela final depois da música: completa com silêncio.
        if audio_padding > 0:
            audio_filters.append(f"apad=pad_dur={audio_padding:g}")
        if opts.visualizer != "none":
            audio_filters.append("asplit=2[aout][aviz]")
            chains.append(f"[{audio_input}]{','.join(audio_filters)}")
            audio_out = "aout"
        elif audio_filters:
            chains.append(f"[{audio_input}]{','.join(audio_filters)}[aout]")
            audio_out = "aout"
    video = "bg"
    if opts.visualizer != "none" and audio_input is not None:
        chains += visualizer_filters(opts, "aviz", "vis")
        x, y, _, _ = visualizer_box(opts)
        chains.append(f"[bg][vis]overlay={x}:{y}:format=auto[bgv]")
        video = "bgv"
    if ass_path is not None:
        chains.append(f"[{video}]ass={escape_filter_value(str(ass_path))}:fontsdir={escape_filter_value(str(FONT_DIR))}[v]")
    else:
        chains.append(f"[{video}]null[v]")
    return ";".join(chains), audio_out


def build_command(instrumental: Path, ass_path: Path, opts: KaraokeOptions, out_path: Path,
                  encoder_args: list[str], audio_delay: float = 0.0, audio_padding: float = 0.0,
                  duration: float | None = None) -> list[str]:
    graph, audio_out = filter_graph(opts, ass_path, "1:a", audio_delay, audio_padding)
    return [
        "ffmpeg", "-y", "-hide_banner", "-nostats", "-v", "error", "-progress", "pipe:1",
        *background_input(opts),
        "-i", str(instrumental),
        "-filter_complex", graph,
        "-map", "[v]", "-map", f"[{audio_out}]" if audio_out else "1:a",
        *encoder_args, "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", AUDIO_BITRATE,
        # O fundo é infinito (cor, gradiente, imagem ou vídeo em loop): o tamanho do vídeo vem do áudio.
        *(["-t", f"{duration:.3f}"] if duration else ["-shortest"]),
        "-movflags", "+faststart",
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
PREVIEW_AT = 1.1     # s: a linha de exemplo está cantada pela metade


def render_preview(opts: KaraokeOptions, out_png: str | Path, screen: str = "lyrics") -> Path:
    """Desenha um quadro de exemplo com o visual escolhido.

    screen="lyrics": linha cantada pela metade; screen="title": a tela de abertura (precisa de
    título ou artista). O visualizador reage a um ruído rosa, só para mostrar onde ele fica.
    """
    from .subtitles import build_ass
    from .timing import Line, Word

    out_png = Path(out_png)
    if screen == "title" and (opts.title or opts.artist):
        # Letra começando bem depois: a abertura fica na tela no instante mostrado.
        words = [Word(text, 20 + i * 0.5, 20 + (i + 1) * 0.5) for i, text in enumerate(PREVIEW_TEXT)]
        at = 1.5
    else:
        words = [Word(text, i * 0.5, (i + 1) * 0.5) for i, text in enumerate(PREVIEW_TEXT)]
        at = PREVIEW_AT
    preview_opts = opts if screen == "title" else _without_title(opts)
    ass = build_ass([Line(words)], preview_opts, out_png.with_suffix(".ass"), brand=False)
    audio = ["-f", "lavfi", "-i", "anoisesrc=d=4:c=pink:a=0.35"] if opts.visualizer != "none" else []
    graph, _ = filter_graph(opts, ass, "1:a" if audio else None, audio_output=False)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", *background_input(opts), *audio,
        "-filter_complex", graph, "-map", "[v]", "-ss", str(at), "-frames:v", "1", str(out_png),
    ], check=True, capture_output=True)
    return out_png


def _without_title(opts: KaraokeOptions) -> KaraokeOptions:
    from dataclasses import replace
    return replace(opts, title=None, artist=None, outro=False)


def render_video(instrumental: str | Path, ass_path: str | Path, opts: KaraokeOptions,
                 out_path: str | Path, progress: ProgressCallback | None = None,
                 audio_delay: float = 0.0, audio_padding: float = 0.0) -> Path:
    """Gera o MP4 do karaokê. Usa a GPU (NVENC) se possível; senão, a CPU (libx264)."""
    instrumental, ass_path, out_path = Path(instrumental), Path(ass_path), Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    duration = probe_duration(instrumental) + audio_delay + audio_padding

    errors = []
    for name, encoder_args in ENCODERS:
        command = build_command(instrumental, ass_path, opts, out_path, encoder_args, audio_delay,
                                audio_padding, duration)
        code, log = _run(command, duration, progress)
        if code == 0:
            if progress:
                progress(1.0)
            return out_path
        errors.append(f"[{name}] {log.strip()}")
    out_path.unlink(missing_ok=True)
    raise RuntimeError("O FFmpeg não conseguiu gerar o vídeo:\n" + "\n".join(errors))
