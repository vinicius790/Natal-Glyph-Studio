@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" goto :not_installed
.venv\Scripts\python.exe -m pytest -q
if errorlevel 1 goto :failed
echo Todos os testes foram aprovados.
pause
exit /b 0
:not_installed
echo Execute scripts/windows/setup_environment.bat ou a opcao 2 de INICIAR.bat antes dos testes.
pause
exit /b 1
:failed
echo Um ou mais testes falharam. Consulte o resultado acima.
pause
exit /b 1
