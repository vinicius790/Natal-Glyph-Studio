@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
:menu
cls
echo ============================================================
echo        NATAL GLYPH STUDIO 20.0 — 3D VOLUMETRIC SUITE
echo ============================================================
echo.
echo  [1] Abrir estudio web (Volumetric 3D + WebGL2 + API Local)
echo  [2] Instalar renderizador e ferramentas (.venv)
echo  [3] Gerar poster PNG (Master 1080x1920)
echo  [4] Gerar video MP4 H.264 (requer FFmpeg)
echo  [5] Gerar storyboard de animacao
echo  [6] Exportar cena 3D GLB + PLY
echo  [7] Importar cena no Blender com HDRI EXR 4K (opcional)
echo  [8] Executar testes automatizados (pytest)
echo  [9] Validar projeto completo (QA Gate + SHA-256)
echo  [A] Construir ZIP de distribuicao
echo  [B] Modo Terminal ANSI TrueColor ao vivo
echo  [0] Sair
echo.
choice /c 123456789AB0 /n /m "Selecione uma opcao: "
if errorlevel 12 goto :end
if errorlevel 11 goto :terminal
if errorlevel 10 goto :build
if errorlevel 9 goto :validate
if errorlevel 8 goto :tests
if errorlevel 7 goto :blender
if errorlevel 6 goto :export3d
if errorlevel 5 goto :storyboard
if errorlevel 4 goto :video
if errorlevel 3 goto :poster
if errorlevel 2 goto :setup
if errorlevel 1 goto :studio
:studio
call scripts\windows\open_studio.bat
goto :menu
:setup
call scripts\windows\setup_environment.bat
goto :menu
:poster
call scripts\windows\render_poster.bat
goto :menu
:video
call scripts\windows\render_video.bat
goto :menu
:storyboard
call scripts\windows\render_storyboard.bat
goto :menu
:export3d
call scripts\windows\export_3d.bat
goto :menu
:blender
call scripts\windows\import_blender.bat
goto :menu
:tests
call scripts\windows\run_tests.bat
goto :menu
:validate
call scripts\windows\validate_project.bat
goto :menu
:build
call scripts\windows\build_release.bat
goto :menu
:terminal
call scripts\windows\terminal_live.bat
goto :menu
:end
endlocal
