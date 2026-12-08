# Plano de desenvolvimento e evolução

## Natal Glyph Studio 20.0 — release atual concluída

- [x] **Dual-RNG determinístico** separando geometria 3D estática (`geometry_rng`) da coreografia temporal (`motion_rng`).
- [x] **Modelagem Botânica e Volumétrica 3D 100% em Microglifos**: tronco estriado, `spine`/`sprigs`/agulhas com normais 3D, bolas esféricas gravadas com *glint*, guirlanda com `drape` e faíscas, estrela 3D de 10 facetas, presentes 3D rotacionados com `footprints`, cristais fractais de Koch e boneco de neve 3D.
- [x] **Engine NumPy Vetorizada com `GlyphAtlas` e Fonte Monoespaçada Embarcada** (`assets/fonts/NatalGlyphMono-Regular.ttf`), órbita 3D, *Depth-of-Field* bokeh, *Optical Bloom* HDR multi-escala e streaming paralelo para `FFmpeg`.
- [x] **Modo Classic 2.5D preservado** (`--mode classic_25d`) para retrocompatibilidade total.
- [x] **Telemetry HUD & Code-Sync Drawer** (no estúdio web e na CLI com `--hud` e `--code-panel`).
- [x] **Modo Terminal ANSI TrueColor** (`natal-glyph terminal`) e conversor **Image/Photo-to-Glyph** (`natal-glyph glyphify` e upload local no navegador).
- [x] **Estúdio Web v20.0 Dual-Engine + API Local**: motores `Volumetric 3D Canvas`, `WebGL2 GPU Shader Studio` e `Classic 2.5D`, schema JSON 1:1 com Python, órbita interativa, *Shake Snowglobe*, *Disperse/Assemble*, exportação PNG 4K real e ponte `127.0.0.1` para PNG Master / GLB / PLY.
- [x] **Integração OpenEXR 4K (`christmas_photo_studio_01_4k.exr`) & Pipeline 3D**: amostragem IBL (`io/hdri.py`), automação World HDRI + Glare Fog Glow + DoF no Blender (`import_glb_to_blend.py`), `KHR_materials_emissive_strength` no GLB e PLY binário com normais 3D.
- [x] **16 Direções Artísticas Validadas** (incluindo `codedreams`, `ascii_pure`, `studio_hdri`, `crystal_fractal`).
