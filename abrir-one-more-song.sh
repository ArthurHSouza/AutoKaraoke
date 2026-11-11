#!/usr/bin/env bash
# Abre o One More Song: sobe o servidor local e abre o navegador.
# No gerenciador de arquivos, clique com o botão direito > "Executar como programa"
# (ou rode ./abrir-one-more-song.sh no terminal). Para encerrar, feche o terminal ou aperte Ctrl+C.
cd "$(dirname "$(readlink -f "$0")")" || exit 1

if [ ! -x .venv/bin/python ]; then
  echo "Não encontrei o ambiente .venv nesta pasta. Siga a seção \"Instalação\" do README.md."
  read -r -p "Aperte Enter para fechar."
  exit 1
fi

.venv/bin/python server.py || read -r -p "Aperte Enter para fechar."
