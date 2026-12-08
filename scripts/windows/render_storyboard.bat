@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" goto :not_installed
.venv\Scripts\python.exe -m natal_glyph storyboard --preset cinematic --output build\output\storyboard-cinematic.png --frames 16
if errorlevel 1 goto :failed
echo Storyboard criado em build\output\storyboard-cinematic.png
pause
exit /b 0
:not_installed
echo Execute scripts/windows/setup_environment.bat ou a opcao 2 de INICIAR.bat antes de renderizar.
pause
exit /b 1
:failed
echo Falha ao gerar o storyboard.
pause
exit /b 1
