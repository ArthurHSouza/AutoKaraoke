"""Modo "já tenho o vocal e o instrumental separados"."""
import shutil
import subprocess

import pytest
import soundfile as sf

from onemoresong import cache, pipeline, render
from onemoresong.config import KaraokeOptions
from onemoresong.lyrics import TimedLyrics
from onemoresong.render import probe_duration
from onemoresong.separation import mix_stems, use_provided_stems
from onemoresong.timing import Line, Word

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg")


def make_audio(path, seconds, source="sine=frequency=440", channels=1, rate=48000):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{source}:duration={seconds}",
                    "-ac", str(channels), "-ar", str(rate), str(path)], check=True)
    return path


@pytest.fixture
def stems(tmp_path):
    """Vocal em MP3 mono 48 kHz e instrumental em FLAC: formatos diferentes de propósito."""
    vocals = make_audio(tmp_path / "Minha Música (vocal).mp3", 2, "sine=frequency=440")
    instrumental = make_audio(tmp_path / "Minha Música (instrumental).flac", 2, "anoisesrc=amplitude=0.1",
                              channels=2)
    return vocals, instrumental


@needs_ffmpeg
def test_provided_stems_are_converted_to_wav(stems, tmp_path):
    vocals, instrumental = stems
    out = use_provided_stems(vocals, instrumental, tmp_path / "cache")
    for path in (out.vocals, out.instrumental):
        info = sf.info(str(path))
        assert (info.samplerate, info.channels, info.format) == (44100, 2, "WAV")
        assert info.duration == pytest.approx(2.0, abs=0.1)
    assert sorted(p.name for p in (tmp_path / "cache").iterdir()) == ["instrumental.wav", "vocals.wav"]


@needs_ffmpeg
def test_provided_stems_reuse_cache(stems, tmp_path, monkeypatch):
    vocals, instrumental = stems
    use_provided_stems(vocals, instrumental, tmp_path / "cache")
    monkeypatch.setattr("onemoresong.separation._to_wav", lambda *a: pytest.fail("não deveria converter de novo"))
    use_provided_stems(vocals, instrumental, tmp_path / "cache")


@needs_ffmpeg
def test_provided_stems_reject_different_durations(tmp_path):
    vocals = make_audio(tmp_path / "v.wav", 2)
    instrumental = make_audio(tmp_path / "i.wav", 3)
    with pytest.raises(ValueError, match="durações diferentes"):
        use_provided_stems(vocals, instrumental, tmp_path / "cache")
    assert not (tmp_path / "cache" / "vocals.wav").exists()


@needs_ffmpeg
def test_provided_stems_reject_unreadable_file(tmp_path):
    bad = tmp_path / "ruim.mp3"
    bad.write_bytes(b"isto nao e audio")
    with pytest.raises(ValueError, match="Não foi possível ler"):
        use_provided_stems(bad, make_audio(tmp_path / "i.wav", 2), tmp_path / "cache")


@needs_ffmpeg
def test_mix_stems_for_the_player(stems, tmp_path):
    out = use_provided_stems(*stems, tmp_path / "cache")
    mix = mix_stems(out, tmp_path / "cache" / "mix.mp3")
    assert probe_duration(mix) == pytest.approx(2.0, abs=0.15)
    assert mix_stems(out, mix) == mix  # já existe: reaproveita


def test_cache_dir_for_stems(tmp_path):
    a, b = tmp_path / "a.wav", tmp_path / "b.wav"
    a.write_bytes(b"vocal")
    b.write_bytes(b"instrumental")
    first = cache.cache_dir_for_stems(a, b, root=tmp_path / "cache")
    assert first == cache.cache_dir_for_stems(a, b, root=tmp_path / "cache")
    assert first != cache.cache_dir_for_stems(b, a, root=tmp_path / "cache")   # ordem importa
    assert first != cache.cache_dir_for(a, root=tmp_path / "cache")
    assert cache._SONG_DIR.match(first.name)                                    # a limpeza reconhece


def test_audio_source_validation(tmp_path):
    song = tmp_path / "s.mp3"
    song.write_bytes(b"x")
    other = tmp_path / "o.wav"
    other.write_bytes(b"y")
    assert pipeline.AudioSource.from_inputs("mix", song).mix == song
    source = pipeline.AudioSource.from_inputs("stems", None, song, other)
    assert source.provided_stems and source.name_source == other
    with pytest.raises(ValueError, match="Envie uma música"):
        pipeline.AudioSource.from_inputs("mix", None, song, other)
    with pytest.raises(ValueError, match="as duas faixas"):
        pipeline.AudioSource.from_inputs("stems", song, song, None)
    with pytest.raises(ValueError, match="arquivos diferentes"):
        pipeline.AudioSource.from_inputs("stems", None, song, song)
    with pytest.raises(ValueError, match="não encontrado"):
        pipeline.AudioSource.from_inputs("stems", None, song, tmp_path / "sumiu.wav")


@needs_ffmpeg
def test_run_with_provided_stems(stems, tmp_path, monkeypatch):
    vocals, instrumental = stems
    seen = {}

    def fake_lyrics(vocals_path, cache_dir, lyrics=None, language=None, anchors=None, ends=None):
        seen["vocals"] = vocals_path
        return TimedLyrics([Line([Word("Olá", 0.2, 1.0, 0.9)])], "alignment")

    monkeypatch.setattr(pipeline, "separate", lambda *a: pytest.fail("não deveria separar"))
    monkeypatch.setattr(pipeline, "get_timed_lyrics", fake_lyrics)
    monkeypatch.setattr(pipeline, "cache_dir_for_stems", lambda v, i: tmp_path / "cache")
    monkeypatch.setattr(render, "ENCODERS", [e for e in render.ENCODERS if e[0] == "libx264"])

    labels = []
    source = pipeline.AudioSource.from_inputs("stems", None, vocals, instrumental)
    result = pipeline.run(source, KaraokeOptions(lyrics="Olá", resolution="1280x720"),
                          progress=lambda f, d: labels.append(d), output_dir=tmp_path / "out")

    assert seen["vocals"] == tmp_path / "cache" / "vocals.wav"            # sincroniza pelo vocal enviado
    assert result.video.name == "Minha Música (instrumental) - karaoke.mp4"
    assert labels[0] == pipeline.PROVIDED_STEMS_LABEL
    # áudio = instrumental enviado, depois da abertura com a marca (a letra começa logo, então ela soma tempo)
    from onemoresong.subtitles import audio_offset
    offset = audio_offset(result.lyrics.lines, KaraokeOptions(lyrics="Olá", resolution="1280x720"))
    assert probe_duration(result.video) == pytest.approx(2.0 + offset, abs=0.15)


@needs_ffmpeg
def test_player_audio(stems, tmp_path, monkeypatch):
    song = tmp_path / "s.mp3"
    song.write_bytes(b"x")
    assert pipeline.player_audio(pipeline.AudioSource(mix=song)) == song
    monkeypatch.setattr(pipeline, "cache_dir_for_stems", lambda v, i: tmp_path / "cache")
    mix = pipeline.player_audio(pipeline.AudioSource.from_inputs("stems", None, *stems))
    assert mix == tmp_path / "cache" / "mix.mp3" and mix.is_file()
