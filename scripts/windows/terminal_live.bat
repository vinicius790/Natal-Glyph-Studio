@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe -m natal_glyph terminal --preset codedreams
  pause
  exit /b 0
)
where py >nul 2>nul
if not errorlevel 1 (
  set PYTHONPATH=src
  py -m natal_glyph terminal --preset codedreams
  pause
  exit /b 0
)
echo Execute scripts/windows/setup_environment.bat antes de iniciar o modo terminal.
pause
exit /b 1
