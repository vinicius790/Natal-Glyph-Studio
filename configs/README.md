# Configurações do usuário

Coloque neste diretório os arquivos JSON personalizados que deseja manter localmente. O diretório é distribuído vazio para proteger configurações pessoais e evitar que arquivos particulares sejam incluídos acidentalmente em um novo ZIP.

Para exportar uma configuração inicial:

```bash
python -m natal_glyph config cinematic --output configs/custom/cinematic-custom.json
```

Configurações de demonstração versionadas ficam em `examples/configurations/`. Os presets oficiais ficam em `presets/` e não devem ser usados como espaço de trabalho.
