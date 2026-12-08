@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" goto :not_installed
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo FFmpeg nao foi encontrado no PATH. Instale FFmpeg para exportar MP4.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m natal_glyph video --preset cinematic --output build\output\natal-glyph-master.mp4 --width 720 --height 1280 --fps 12 --duration 8 --crf 20 --encoding-preset veryfast
if errorlevel 1 goto :failed
echo Video criado em build\output\natal-glyph-master.mp4
pause
exit /b 0
:not_installed
echo Execute scripts/windows/setup_environment.bat ou a opcao 2 de INICIAR.bat antes de renderizar.
pause
exit /b 1
:failed
echo Falha ao gerar o video.
pause
exit /b 1
