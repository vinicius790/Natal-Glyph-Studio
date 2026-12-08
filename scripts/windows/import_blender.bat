@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
where blender >nul 2>nul
if errorlevel 1 (
  echo Blender nao foi encontrado no PATH. Instale o Blender ou adicione sua pasta ao PATH.
  pause
  exit /b 1
)
if not exist "build\output\natal-glyph-cinematic.glb" (
  echo Exportando cena GLB primeiro...
  call scripts\windows\export_3d.bat
  if errorlevel 1 exit /b 1
)
blender --background --python tools\blender\import_glb_to_blend.py -- build\output\natal-glyph-cinematic.glb build\output\Natal_Glyph_Studio.blend
if errorlevel 1 (
  echo Falha ao importar a cena no Blender.
  pause
  exit /b 1
)
echo Arquivo .blend criado em build\output.
pause
