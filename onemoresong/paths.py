"""Todas as pastas que o programa usa, num lugar só.

Os módulos leem daqui na hora do uso (`paths.OUTPUT_DIR`, não `from .paths import OUTPUT_DIR`), então
um teste que troca uma pasta aqui troca para o programa inteiro.

Pastas de dados (modelos, cache, vídeos, credenciais) ficam por padrão na pasta do projeto. Para
guardá-las em outro lugar (ex.: fora de uma pasta sincronizada pelo OneDrive ou Dropbox, que travam
arquivos grandes enquanto sobem para a nuvem), defina a variável de ambiente ONEMORESONG_DATA_DIR.
"""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Arquivos do programa (vão no Git)
ASSETS_DIR = PROJECT_ROOT / "assets"
FONT_DIR = ASSETS_DIR / "fonts"
BRAND_DIR = ASSETS_DIR / "marca"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# Dados gerados ou baixados (fora do Git)
DATA_DIR = Path(os.environ.get("ONEMORESONG_DATA_DIR") or PROJECT_ROOT).expanduser().resolve()
MODELS_DIR = DATA_DIR / "models"
CACHE_DIR = DATA_DIR / "cache"
OUTPUT_DIR = DATA_DIR / "output"
CRED_DIR = DATA_DIR / "credenciais"
LOG_DIR = DATA_DIR / "logs"
