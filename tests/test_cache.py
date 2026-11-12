import pytest

from onemoresong import cache

HASH_A = "a" * 64
HASH_B = "0123456789abcdef" * 4


@pytest.fixture
def project(tmp_path):
    """cache/ com 2 músicas + coisas que NÃO podem ser apagadas; output/ com vídeos e outros arquivos."""
    cache_root, output_root, outside = tmp_path / "cache", tmp_path / "output", tmp_path / "fora"
    for name, size in ((HASH_A, 1000), (HASH_B, 500)):
        song = cache_root / name
        (song / ".sep-tmp").mkdir(parents=True)
        (song / "vocals.wav").write_bytes(b"v" * size)
        (song / ".sep-tmp" / "parcial.wav").write_bytes(b"p" * 10)
    (cache_root / "notas-do-usuario").mkdir()                      # nome que não é hash
    (cache_root / "notas-do-usuario" / "x.txt").write_text("manter")
    outside.mkdir()
    (outside / "importante.wav").write_bytes(b"i" * 5000)
    try:   # link com nome de hash (no Windows, criar links exige o Modo de desenvolvedor ou administrador)
        (cache_root / ("c" * 64)).symlink_to(outside, target_is_directory=True)
    except OSError:
        pass

    output_root.mkdir()
    (output_root / "musica - karaoke.mp4").write_bytes(b"m" * 300)
    (output_root / "musica - karaoke.ass").write_bytes(b"a" * 20)
    (output_root / "minha anotação.txt").write_text("manter")
    (output_root / "subpasta").mkdir()
    (output_root / "subpasta" / "outro.mp4").write_bytes(b"s" * 50)
    return cache_root, output_root, outside


def test_usage_counts_only_program_files(project):
    cache_root, output_root, _ = project
    assert cache.cache_usage(cache_root) == cache.Usage(2, 1000 + 10 + 500 + 10)
    assert cache.output_usage(output_root) == cache.Usage(2, 320)


def test_clear_cache_removes_only_song_folders(project):
    cache_root, _, outside = project
    removed = cache.clear_cache(cache_root)
    assert removed == cache.Usage(2, 1520)
    linked = ["c" * 64] if (cache_root / ("c" * 64)).is_symlink() else []
    assert sorted(p.name for p in cache_root.iterdir()) == linked + ["notas-do-usuario"]
    assert (outside / "importante.wav").read_bytes() == b"i" * 5000   # alvo do link intacto
    assert cache.cache_usage(cache_root) == cache.Usage(0, 0)


def test_clear_output_removes_only_videos_and_subtitles(project):
    _, output_root, _ = project
    assert cache.clear_output(output_root) == cache.Usage(2, 320)
    assert sorted(p.name for p in output_root.iterdir()) == ["minha anotação.txt", "subpasta"]
    assert (output_root / "subpasta" / "outro.mp4").exists()


def test_missing_folders_are_empty(tmp_path):
    assert cache.cache_usage(tmp_path / "nada") == cache.Usage(0, 0)
    assert cache.clear_cache(tmp_path / "nada") == cache.Usage(0, 0)
    assert cache.clear_output(tmp_path / "nada") == cache.Usage(0, 0)


@pytest.mark.parametrize("n, text", [
    (0, "0 B"), (1023, "1023 B"), (1536, "1.5 KB"), (68_000_000, "64.8 MB"), (5 * 1024**3, "5.0 GB"),
])
def test_format_bytes(n, text):
    assert cache.format_bytes(n) == text
