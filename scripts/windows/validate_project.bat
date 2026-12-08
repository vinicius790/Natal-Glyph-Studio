@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" goto :not_installed
.venv\Scripts\python.exe tools\quality\validate_project.py
if errorlevel 1 goto :failed
echo.
echo Validacao concluida. Relatorio: docs\release\VALIDATION_REPORT.json
pause
exit /b 0
:not_installed
echo Execute scripts/windows/setup_environment.bat ou a opcao 2 de INICIAR.bat antes de validar.
pause
exit /b 1
:failed
echo A validacao encontrou problemas. Consulte docs\release\VALIDATION_REPORT.json.
pause
exit /b 1
