"""Orquestra as etapas: separação -> letra -> legenda -> vídeo, com cache e progresso."""

from __future__ import annotations

import re
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from .cache import OUTPUT_ROOT, cache_dir_for, cache_dir_for_stems
from .config import KaraokeOptions
from .lyrics import TimedLyrics, get_timed_lyrics
from .render import extract_cover, probe_duration, render_video
from .separation import MIX_NAME, Stems, mix_stems, separate, use_provided_stems
from .subtitles import audio_offset, audio_padding, build_ass

OUTPUT_DIR = OUTPUT_ROOT

# Fatia da barra de progresso de cada etapa (início, fim). A separação não informa progresso
# interno; a renderização informa (pelo -progress do FFmpeg).
STAGES = {
    "separation": (0.00, 0.55),
    "lyrics": (0.55, 0.75),
    "subtitles": (0.75, 0.78),
    "render": (0.78, 1.00),
}
STAGE_LABELS = {
    "separation": "Separando a voz do instrumental",
    "lyrics": "Sincronizando a letra",
    "subtitles": "Gerando a legenda",
    "render": "Gerando o vídeo",
}
PROVIDED_STEMS_LABEL = "Preparando as faixas enviadas"

Progress = Callable[[float, str], None]


@dataclass(frozen=True)
class AudioSource:
    """De onde vem o áudio: a música completa (o programa separa) ou vocal + instrumental já separados."""
    mix: Path | None = None
    vocals: Path | None = None
    instrumental: Path | None = None

    @classmethod
    def from_inputs(cls, mode: str, mix=None, vocals=None, instrumental=None) -> AudioSource:
        if mode == "stems":
            if not vocals or not instrumental:
                raise ValueError("Envie as duas faixas: o vocal (só a voz) e o instrumental.")
            if Path(vocals) == Path(instrumental):
                raise ValueError("O vocal e o instrumental precisam ser arquivos diferentes.")
            source = cls(vocals=Path(vocals), instrumental=Path(instrumental))
        else:
            if not mix:
                raise ValueError("Envie uma música (MP3) primeiro.")
            source = cls(mix=Path(mix))
        for path in (source.mix, source.vocals, source.instrumental):
            if path is not None and not path.is_file():
                raise ValueError("Arquivo de música não encontrado.")
        return source

    @property
    def provided_stems(self) -> bool:
        return self.mix is None

    @property
    def name_source(self) -> Path:
        """Arquivo cujo nome batiza o vídeo (no modo de faixas, o instrumental)."""
        return self.mix or self.instrumental

    def key(self) -> list[str]:
        """Identifica a origem (para saber se mudou depois de carregar a sincronização assistida)."""
        return [str(p) for p in (self.mix, self.vocals, self.instrumental)]


@dataclass
class KaraokeResult:
    video: Path
    subtitles: Path
    lyrics: TimedLyrics


def safe_stem(path: str | Path) -> str:
    """Nome de arquivo seguro a partir do nome da música (mantém acentos e espaços)."""
    stem = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", Path(path).stem).strip(" .")
    return stem or "musica"


def _as_source(source: AudioSource | str | Path) -> AudioSource:
    if isinstance(source, AudioSource):
        return source
    path = Path(source)
    if not path.is_file():
        raise ValueError("Arquivo de música não encontrado.")
    return AudioSource(mix=path)


def prepare_stems(source: AudioSource) -> tuple[Path, Stems]:
    """Etapa 1: separa a música, ou prepara as faixas enviadas. Devolve (pasta de cache, stems)."""
    if source.provided_stems:
        cache_dir = cache_dir_for_stems(source.vocals, source.instrumental)
        return cache_dir, use_provided_stems(source.vocals, source.instrumental, cache_dir)
    cache_dir = cache_dir_for(source.mix)
    return cache_dir, separate(source.mix, cache_dir)


def player_audio(source: AudioSource) -> Path:
    """Áudio para ouvir na sincronização assistida: a música original ou a mistura das faixas."""
    if not source.provided_stems:
        return source.mix
    cache_dir, stems = prepare_stems(source)
    return mix_stems(stems, cache_dir / MIX_NAME)


def run(source: AudioSource | str | Path, opts: KaraokeOptions, anchors: dict[int, float] | None = None,
        progress: Progress | None = None, output_dir: Path = OUTPUT_DIR,
        ends: dict[int, float] | None = None) -> KaraokeResult:
    """Gera o karaokê completo. As etapas 1 e 2 vêm do cache quando a música já foi processada.

    anchors/ends: início e fim (opcional) das linhas marcadas na sincronização assistida.
    """
    source = _as_source(source)

    def report(stage: str, fraction: float = 0.0, label: str | None = None) -> None:
        if progress:
            start, end = STAGES[stage]
            progress(start + (end - start) * fraction, label or STAGE_LABELS[stage])

    with tempfile.TemporaryDirectory(prefix="autokaraoke-capa-") as tmp:
        # Capa do álbum: confere antes de separar, para não esperar 1 minuto e descobrir que não tem capa.
        opts = with_cover(opts, source, Path(tmp))

        report("separation", label=PROVIDED_STEMS_LABEL if source.provided_stems else None)
        cache_dir, stems = prepare_stems(source)

        report("lyrics")
        timed = get_timed_lyrics(stems.vocals, cache_dir, lyrics=opts.lyrics, language=opts.language,
                                 anchors=anchors, ends=ends)

        report("subtitles")
        stem = safe_stem(source.name_source)
        output_dir.mkdir(parents=True, exist_ok=True)
        music_duration = probe_duration(stems.instrumental) if opts.outro else None
        ass_path = build_ass(timed.lines, opts, output_dir / f"{stem} - karaoke.ass", music_duration=music_duration)

        report("render")
        video = render_video(stems.instrumental, ass_path, opts, output_dir / f"{stem} - karaoke.mp4",
                             progress=lambda f: report("render", f),
                             audio_delay=audio_offset(timed.lines, opts),       # tela de título, se houver
                             audio_padding=audio_padding(timed.lines, opts, music_duration))  # tela final
    return KaraokeResult(video, ass_path, timed)


NO_COVER = "Esta música não tem capa embutida no arquivo. Escolha outro tipo de fundo."


def cover_source(source: AudioSource) -> Path:
    """Arquivo de onde sai a capa: a música completa ou, no modo de faixas, o instrumental."""
    return source.mix or source.instrumental


def with_cover(opts: KaraokeOptions, source: AudioSource, folder: Path) -> KaraokeOptions:
    """No fundo "capa do álbum", extrai a capa e a usa como imagem de fundo."""
    if opts.background_type != "cover":
        return opts
    cover = extract_cover(cover_source(source), folder / "capa.png")
    if cover is None:
        raise ValueError(NO_COVER)
    return replace(opts, background_image=str(cover))
