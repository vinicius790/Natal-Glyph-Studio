# Início rápido

## 1. Abrir o editor web

1. Extraia todo o pacote ZIP para uma pasta local.
2. Execute `INICIAR_ESTUDIO.bat` ou escolha a opção 1 em `INICIAR.bat`.
3. Mantenha a janela do servidor aberta enquanto utiliza o editor.
4. Selecione um preset e experimente os painéis de edição e a timeline.

O editor não exige Node.js nem pacotes Python de renderização. O servidor local usa a biblioteca padrão do Python 3.

## 2. Instalar o renderizador Python

Execute `scripts/windows/setup_environment.bat` ou a opção 2 do menu principal. O script cria o ambiente `.venv` e instala o projeto com as dependências de runtime, desenvolvimento e QA.

Requisitos: Python 3.10–3.13. FFmpeg só é necessário para exportar MP4. Blender só é necessário para criar um arquivo `.blend`.

## 3. Criar arquivos

Após a instalação, use os atalhos da pasta `scripts/windows/` ou os comandos `python -m natal_glyph ...` documentados no README e em `GUIA_DE_RENDER.md`.

Os novos arquivos são gravados em `build/output/`. Essa pasta é criada automaticamente e pode ser apagada sem afetar o código, presets, exemplos ou amostras oficiais da pasta `showcase/`.

## 4. Validar e empacotar

Execute `scripts/windows/validate_project.bat` para gerar o relatório em `docs/release/VALIDATION_REPORT.json`. Para construir uma distribuição, use `scripts/windows/build_release.bat`; o construtor roda a validação antes de criar o ZIP.
