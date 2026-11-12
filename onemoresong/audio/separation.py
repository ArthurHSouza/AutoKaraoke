"""Etapa 1: separa a voz do instrumental com o audio-separator."""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .. import paths
from ..media import probe_duration
from ..timing import format_time

# BS-RoFormer Viperx 1297: melhor SDR de instrumental (16.5) entre os modelos que geram voz + instrumental.
DEFAULT_MODEL = "model_bs_roformer_ep_317_sdr_12.9755.ckpt"
MODELS_SUBDIR = "separator"   # dentro de paths.MODELS_DIR

VOCALS_NAME = "vocals.wav"
INSTRUMENTAL_NAME = "instrumental.wav"

_separators: dict[str, object] = {}


@dataclass(frozen=True)
class Stems:
    vocals: Path
    instrumental: Path


def _get_separator(model: str, output_dir: Path):
    """Carrega o modelo uma vez só e o reaproveita entre chamadas."""
    from audio_separator.separator import Separator  # import pesado, só quando necessário

    separator = _separators.get(model)
    if separator is None:
        model_dir = paths.MODELS_DIR / MODELS_SUBDIR
        model_dir.mkdir(parents=True, exist_ok=True)
        separator = Separator(
            log_level=logging.WARNING,
            model_file_dir=str(model_dir),
            output_dir=str(output_dir),
            output_format="WAV",
            # fp16 na GPU: ~2x mais rápido; testado com resultado idêntico ao fp32 (diferença de -92 dB).
            use_autocast=True,
        )
        separator.load_model(model_filename=model)
        _separators[model] = separator
    separator.output_dir = str(output_dir)
    if getattr(separator, "model_instance", None) is not None:
        separator.model_instance.output_dir = str(output_dir)
    return separator


def separate(audio_path: str | Path, out_dir: str | Path, model: str = DEFAULT_MODEL) -> Stems:
    """Gera out_dir/vocals.wav e out_dir/instrumental.wav. Pula se já existirem."""
    out_dir = Path(out_dir)
    stems = Stems(vocals=out_dir / VOCALS_NAME, instrumental=out_dir / INSTRUMENTAL_NAME)
    if stems.vocals.is_file() and stems.instrumental.is_file():
        return stems

    out_dir.mkdir(parents=True, exist_ok=True)
    # Escreve numa pasta temporária e só move no fim, para não deixar cache pela metade se falhar.
    with tempfile.TemporaryDirectory(dir=out_dir, prefix=".sep-") as tmp:
        tmp_dir = Path(tmp)
        separator = _get_separator(model, tmp_dir)
        outputs = separator.separate(
            str(audio_path),
            custom_output_names={"Vocals": "vocals", "Instrumental": "instrumental"},
        )
        produced = {Path(p).name: (tmp_dir / Path(p).name) for p in outputs}
        missing = [n for n in (VOCALS_NAME, INSTRUMENTAL_NAME) if not produced.get(n, tmp_dir / n).is_file()]
        if missing:
            raise RuntimeError(
                f"A separação não gerou {', '.join(missing)}. Arquivos gerados: {sorted(produced)}"
            )
        shutil.move(tmp_dir / VOCALS_NAME, stems.vocals)
        shutil.move(tmp_dir / INSTRUMENTAL_NAME, stems.instrumental)
    return stems


# ---------- Faixas separadas enviadas pelo usuário ----------

MAX_DURATION_DIFF = 0.5   # s; codificadores de MP3 acrescentam ~50 ms, faixas diferentes passam disso
MIX_NAME = "mix.mp3"


def _to_wav(src: Path, dst: Path) -> None:
    """Converte qualquer formato que o FFmpeg leia para WAV 44,1 kHz estéreo (o formato dos stems)."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ar", "44100", "-ac", "2",
                    "-c:a", "pcm_s16le", str(dst)], check=True, capture_output=True)


def use_provided_stems(vocals_src: str | Path, instrumental_src: str | Path, out_dir: str | Path) -> Stems:
    """Usa o vocal e o instrumental que o usuário separou: confere a duração e converte para WAV."""
    out_dir = Path(out_dir)
    stems = Stems(vocals=out_dir / VOCALS_NAME, instrumental=out_dir / INSTRUMENTAL_NAME)
    if stems.vocals.is_file() and stems.instrumental.is_file():
        return stems

    try:
        vocals_len, instrumental_len = probe_duration(vocals_src), probe_duration(instrumental_src)
    except (subprocess.CalledProcessError, ValueError):
        raise ValueError("Não foi possível ler uma das faixas enviadas. Use WAV, FLAC ou MP3.") from None
    if abs(vocals_len - instrumental_len) > MAX_DURATION_DIFF:
        raise ValueError(
            f"O vocal ({format_time(vocals_len)}) e o instrumental ({format_time(instrumental_len)}) têm "
            "durações diferentes. As duas faixas precisam vir da mesma versão da música e começar no mesmo "
            "ponto; senão a letra fica fora de sincronia."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_dir, prefix=".stems-") as tmp:
        tmp_dir = Path(tmp)
        _to_wav(Path(vocals_src), tmp_dir / VOCALS_NAME)
        _to_wav(Path(instrumental_src), tmp_dir / INSTRUMENTAL_NAME)
        shutil.move(tmp_dir / VOCALS_NAME, stems.vocals)
        shutil.move(tmp_dir / INSTRUMENTAL_NAME, stems.instrumental)
    return stems


def mix_stems(stems: Stems, out_path: str | Path) -> Path:
    """Mistura vocal + instrumental (MP3) para ouvir a música inteira na sincronização assistida."""
    out_path = Path(out_path)
    if out_path.is_file():
        return out_path
    tmp_path = out_path.with_name(".tmp-" + out_path.name)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(stems.vocals), "-i", str(stems.instrumental),
        "-filter_complex", "amix=inputs=2:normalize=0,alimiter=limit=0.95",
        "-c:a", "libmp3lame", "-b:a", "192k", str(tmp_path),
    ], check=True, capture_output=True)
    tmp_path.replace(out_path)
    return out_path
