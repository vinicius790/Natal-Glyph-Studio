# Organização do projeto e contratos de pastas (v20.0)

## Princípio

Cada pasta possui responsabilidade única e bem delimitada. Código-fonte, motores visuais, assets embarcados com licença auditada, presets oficiais, configurações pessoais, galeria oficial e área temporária de build nunca se misturam.

## Pastas canônicas

| Caminho | Responsabilidade | Regra |
|---|---|---|
| `src/natal_glyph/core/` | Schema `SceneSettings`, migração, paletas, Dual-RNG e easing | Contrato central; sem I/O pesado |
| `src/natal_glyph/procedural/` | Geometria 3D botânica, decoração, cristais Koch, props e image-to-glyph | Determinístico por `seed` |
| `src/natal_glyph/engine/` | `GlyphAtlas`, câmera 3D, iluminação/bloom, compositores 3D/2.5D, HUD e Terminal ANSI | Motores de renderização puros |
| `src/natal_glyph/render/` | Orquestração PNG/MP4/storyboard e pool paralelo | Streaming direto p/ FFmpeg |
| `src/natal_glyph/io/` | glTF 2.0/GLB, PLY ASCII/binário c/ normais, leitor OpenEXR HDRI e manifesto SHA-256 | Intercâmbio e diagnóstico |
| `web/` | Estúdio web Dual-Engine (Volumetric Canvas + WebGL2 GPU), HUD e Code View | Zero CDN externo; 100% offline-first |
| `presets/` | 16 direções artísticas oficiais | JSON sincronizado com `preset(name)` |
| `configs/custom/` | Configurações salvas pelo usuário | Ignoradas no release ZIP |
| `examples/configurations/` | Configurações-exemplo versionadas | Exemplos documentados |
| `assets/branding/` | Identidade visual SVG autoral | Licença MIT |
| `assets/fonts/` | Fonte monoespaçada autoral `NatalGlyphMono-Regular.ttf` | Garante paridade multiplataforma |
| `assets/hdri/` | Mapa OpenEXR 4K `christmas_photo_studio_01_4k.exr` | Domínio público CC0 documentado |
| `assets/reference/` | Quadro de referência privado do usuário | Contexto de estudo |
| `showcase/` | Galeria oficial validada da release | PNGs, storyboards, MP4, GLB e PLY |
| `build/output/` | Saídas temporárias e renders de trabalho | Ignorada pelo Git e pelo ZIP |
| `docs/` | Documentação (`user/`, `dev/`, `design/`, `research/`, `release/`) | Links internos verificados |
| `tests/` | Suíte automatizada `pytest` | Determinística e rápida |
| `tools/` | `quality/`, `release/`, `studio/`, `render/`, `blender/` | Automação de produção |
| `scripts/windows/` | Wrappers `.bat` para Windows | Apenas `INICIAR.bat` e `INICIAR_ESTUDIO.bat` ficam na raiz |
| `archive/v1.0/` | Histórico preservado do protótipo 1.0 | Não importado pelo pacote atual |
