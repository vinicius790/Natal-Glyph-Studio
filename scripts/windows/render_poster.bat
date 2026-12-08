@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" goto :not_installed
.venv\Scripts\python.exe -m natal_glyph poster --preset classic --output build\output\poster-classic.png --width 1080 --height 1920
if errorlevel 1 goto :failed
echo Poster criado em build\output\poster-classic.png
pause
exit /b 0
:not_installed
echo Execute scripts/windows/setup_environment.bat ou a opcao 2 de INICIAR.bat antes de renderizar.
pause
exit /b 1
:failed
echo Falha ao gerar o poster.
pause
exit /b 1
