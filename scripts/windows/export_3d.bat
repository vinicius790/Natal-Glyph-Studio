@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" goto :not_installed
.venv\Scripts\python.exe -m natal_glyph export-glb --preset cinematic --output build\output\natal-glyph-cinematic.glb
if errorlevel 1 goto :failed
echo Cena GLB criada em build\output\natal-glyph-cinematic.glb
pause
exit /b 0
:not_installed
echo Execute scripts/windows/setup_environment.bat ou a opcao 2 de INICIAR.bat antes de exportar a cena.
pause
exit /b 1
:failed
echo Falha ao exportar a cena GLB.
pause
exit /b 1
