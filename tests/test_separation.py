from pathlib import Path

import pytest

from onemoresong.audio import separation
from onemoresong.cache import cache_dir_for, sha256_file


def test_sha256_and_cache_dir(tmp_path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"abc")
    expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert sha256_file(audio) == expected
    directory = cache_dir_for(audio, root=tmp_path / "cache")
    assert directory == tmp_path / "cache" / expected
    assert directory.is_dir()


def test_separate_skips_when_cached(tmp_path, monkeypatch):
    (tmp_path / "vocals.wav").write_bytes(b"v")
    (tmp_path / "instrumental.wav").write_bytes(b"i")

    def fail(*args, **kwargs):
        raise AssertionError("não deveria carregar o modelo com o cache pronto")

    monkeypatch.setattr(separation, "_get_separator", fail)
    stems = separation.separate("qualquer.mp3", tmp_path)
    assert stems.vocals == tmp_path / "vocals.wav"
    assert stems.instrumental == tmp_path / "instrumental.wav"


class _FakeSeparator:
    def __init__(self, out_dir: Path, names: list[str]):
        self.out_dir, self.names = out_dir, names

    def separate(self, audio_path, custom_output_names=None):
        for name in self.names:
            (self.out_dir / name).write_bytes(b"x")
        return list(self.names)


def test_separate_moves_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(
        separation, "_get_separator",
        lambda model, out_dir: _FakeSeparator(out_dir, ["vocals.wav", "instrumental.wav"]),
    )
    stems = separation.separate("x.mp3", tmp_path)
    assert stems.vocals.read_bytes() == b"x"
    assert stems.instrumental.read_bytes() == b"x"
    # A pasta temporária some; só ficam os dois stems.
    assert sorted(p.name for p in tmp_path.iterdir()) == ["instrumental.wav", "vocals.wav"]


def test_separate_missing_stem_leaves_no_partial_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(
        separation, "_get_separator",
        lambda model, out_dir: _FakeSeparator(out_dir, ["vocals.wav"]),
    )
    with pytest.raises(RuntimeError, match="instrumental.wav"):
        separation.separate("x.mp3", tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == []
