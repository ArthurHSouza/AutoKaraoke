"""Configuração comum dos testes."""

import pytest

from onemoresong import paths


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    """Todas as pastas de dados (modelos, cache, vídeos, credenciais, logs) numa pasta temporária:
    nenhum teste mexe nos arquivos de verdade do usuário."""
    root = tmp_path / "dados"
    monkeypatch.setattr(paths, "DATA_DIR", root)
    for name, folder in (("MODELS_DIR", "models"), ("CACHE_DIR", "cache"), ("OUTPUT_DIR", "output"),
                         ("CRED_DIR", "credenciais"), ("LOG_DIR", "logs")):
        monkeypatch.setattr(paths, name, root / folder)
    return root
