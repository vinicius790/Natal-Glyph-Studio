# Validação do projeto 10.0

Execute os comandos a partir da raiz do projeto, após instalar o ambiente: 

```bash
python -m pytest -q
python tools/quality/validate_project.py
node --check web/js/scene-engine.js
node --check web/js/app.js
```

O gate verifica os doze presets, o layout canônico, as referências locais do HTML, os IDs usados pela aplicação, a sintaxe JavaScript quando Node.js está disponível, a galeria e os storyboards, o pôster, o vídeo H.264, o PLY, a estrutura e as malhas do GLB e o manifesto SHA-256. O relatório detalhado é salvo em `docs/release/VALIDATION_REPORT.json`.

Para gerar o manifesto manualmente:

```bash
python -m natal_glyph manifest --root . --output docs/release/FILE_MANIFEST.json
```

Para criar um ZIP de distribuição, execute `scripts/windows/build_release.bat` no Windows ou `python tools/release/build_release.py --output ../Natal_Glyph_Studio_v10.0_Organizado.zip` no terminal. O construtor atualiza o manifesto, executa o validador, cria o ZIP e verifica seus membros antes de publicar o resultado.

A validação automatizada não substitui testes manuais em navegadores e Windows diferentes. A transferência para Blender também depende de uma instalação externa do Blender; abra o arquivo `.glb` de `showcase/3d/` ou use `scripts/windows/import_blender.bat`.
