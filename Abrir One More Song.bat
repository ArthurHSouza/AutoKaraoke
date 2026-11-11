@echo off
rem Abre o One More Song com dois cliques: sobe o servidor local e abre o navegador.
rem Para encerrar, feche a janela preta.
chcp 65001 >nul
title One More Song
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Nao encontrei o ambiente .venv nesta pasta.
  echo Siga a secao "Instalacao" do README.md e tente de novo.
  pause
  exit /b 1
)

rem O FFmpeg instalado pelo winget pode ainda nao estar no PATH desta sessao do Windows:
rem nesse caso, procura a pasta dele e acrescenta so para esta janela.
where ffmpeg >nul 2>nul
if errorlevel 1 (
  for /d %%D in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*") do (
    for /d %%E in ("%%D\*") do (
      if exist "%%E\bin\ffmpeg.exe" set "PATH=%%E\bin;%PATH%"
    )
  )
)

".venv\Scripts\python.exe" server.py
if errorlevel 1 pause
