@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe tools\studio\run_studio.py
  exit /b %errorlevel%
)
where py >nul 2>nul
if not errorlevel 1 (
  py tools\studio\run_studio.py
  exit /b %errorlevel%
)
where python >nul 2>nul
if errorlevel 1 (
  echo Python nao foi encontrado. Instale Python 3.10 ou superior.
  pause
  exit /b 1
)
python tools\studio\run_studio.py
if errorlevel 1 (
  echo Nao foi possivel iniciar o estudio.
  pause
  exit /b 1
)
