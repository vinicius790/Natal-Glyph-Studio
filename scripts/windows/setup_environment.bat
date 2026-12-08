@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
where python >nul 2>nul
if errorlevel 1 (
  echo Python nao foi encontrado. Instale Python 3.10 ou superior e habilite Add Python to PATH.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Criando ambiente virtual local...
  python -m venv .venv
  if errorlevel 1 goto :failed
)
echo Instalando o projeto e as ferramentas de desenvolvimento...
.venv\Scripts\python.exe -m pip install -e ".[dev,qa]"
if errorlevel 1 goto :failed
echo.
echo Ambiente instalado.
echo FFmpeg e necessario somente para exportar MP4. Blender e opcional para criar arquivos .blend.
where ffmpeg >nul 2>nul
if errorlevel 1 echo AVISO: FFmpeg nao esta no PATH; exportacao MP4 ficara indisponivel ate instala-lo.
where blender >nul 2>nul
if errorlevel 1 echo INFO: Blender nao esta no PATH; importacao para .blend e opcional.
echo.
pause
exit /b 0
:failed
echo.
echo A instalacao falhou. Confira Python, conexao com a internet e a mensagem de erro acima.
pause
exit /b 1
