@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" goto :not_installed
.venv\Scripts\python.exe tools\release\build_release.py
if errorlevel 1 goto :failed
echo.
echo ZIP validado criado na pasta acima do projeto.
pause
exit /b 0
:not_installed
echo Execute scripts/windows/setup_environment.bat ou a opcao 2 de INICIAR.bat antes de gerar o release.
pause
exit /b 1
:failed
echo O release nao foi criado. Corrija as falhas de validacao primeiro.
pause
exit /b 1
