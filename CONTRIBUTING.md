# Contribuição e manutenção

## Princípios

1. Preserve o determinismo: a mesma configuração e semente devem gerar a mesma geometria estática.
2. Centralize a validação dos parâmetros em `src/natal_glyph/core/settings.py`.
3. Não duplique paletas ou parâmetros entre renderizadores sem documentar a decisão.
4. Controles da interface devem estar ligados a estado e comportamento reais.
5. Adicione testes para novos comportamentos, parâmetros, comandos e formatos.
6. Não incorpore código, fontes, imagens, modelos, HDRIs ou áudio externos sem licença e atribuição registradas.
7. Respeite a organização definida em `docs/dev/ORGANIZACAO_DO_PROJETO.md`.

## Ambiente de desenvolvimento

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev,qa]"
python -m pytest -q
```

## Verificações antes de abrir uma alteração

```bash
python -m pytest -q
python tools/quality/validate_project.py
node --check web/js/scene-engine.js
node --check web/js/app.js
```

O Node.js é opcional para executar o editor, mas é usado para checar sintaxe JavaScript. O FFmpeg é necessário para validar/exportar MP4. `trimesh` é uma dependência opcional de QA geométrico.

## Checklist de pull request

- [ ] Novos parâmetros têm validação e padrão definido.
- [ ] Os doze presets continuam válidos e coerentes com seus JSONs.
- [ ] Testes cobrem a nova funcionalidade.
- [ ] Editor web e Python continuam compatíveis com o modelo de configuração.
- [ ] `python tools/quality/validate_project.py` passa.
- [ ] README, guias, estrutura e changelog foram atualizados.
- [ ] Fontes e direitos de materiais externos foram verificados.
- [ ] Nenhum cache, ambiente virtual, segredo ou render temporário foi adicionado.
