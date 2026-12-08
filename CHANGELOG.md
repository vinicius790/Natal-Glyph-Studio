# Histórico de alterações

## 20.0.0 — 2026-12-07 — True 3D Volumetric Glyph, WebGL2 & HDRI IBL Suite

- **Motor Botânico e Volumétrico 3D em Microglifos (`src/natal_glyph/procedural/`):**
  - Dual-RNG determinístico (`core/rng.py`) isolando a geometria 3D (`geometry_rng`) da coreografia temporal (`motion_rng`).
  - Árvore botânica 3D (`tree_botany.py`) com tronco cilíndrico estriado, andares (`tiers`), galhos curvos (`spine`), pares de sub-ramos (`sprigs`) e agulhas direcionais com normais 3D e gradiente de clorofila.
  - Decoração volumétrica 3D (`decorations.py`): bolas esféricas de microglifos com argola metálica, banda gravada e reflexo especular (`GLINT`); guirlanda com catenária gravitacional (`drape`) e faíscas; estrela 3D de 10 facetas piramidais.
  - Novos props e fractais (`props.py`, `crystals.py`, `environment.py`, `image_to_glyph.py`): presentes 3D rotacionados com sombras de contato (`footprints`), flocos fractais de Koch e cristais dendríticos de 6 braços, boneco de neve 3D opcional, floresta 3D em névoa e conversor *Image/Photo-to-Glyph* (`natal-glyph glyphify`).
- **Engine Vetorizada NumPy + Optical Bloom + Terminal ANSI (`src/natal_glyph/engine/`):**
  - `GlyphAtlas` pré-rasterizado com fonte monoespaçada autoral embarcada (`assets/fonts/NatalGlyphMono-Regular.ttf`).
  - Câmera orbital 3D (`yaw`, `pitch`, `orbit_speed`, Depth-of-Field bokeh) + *Optical Bloom* HDR multi-escala + renderização de vídeo paralela (`render/parallel.py`) com opção de *Seamless Loop*.
  - Compositor clássico 2.5D integralmente preservado (`--mode classic_25d`).
  - Overlay opcional de **Telemetry HUD** (estilo `@CODEBLOOM`) e **Code-Sync Drawer** (estilo `@CODEDREAMS`) + modo **Terminal ANSI TrueColor** ao vivo (`natal-glyph terminal`).
- **Estúdio Web v20.0 Dual-Engine + Ponte API Local (`web/` & `tools/studio/run_studio.py`):**
  - Três motores selecionáveis em tempo real: **Volumetric 3D Canvas**, **WebGL2 GPU Shader Studio** (instanced glyphs, espiral luminosa, piso de gelo refletivo e bloom GPU, zero dependências externas) e **Classic 2.5D**.
  - Schema JSON 1:1 unificado entre navegador e Python (`web/js/schema.js` + `SceneSettings.migrate()`).
  - Interações 3D: órbita por mouse/toque, *Shake Snowglobe* com acúmulo de neve, *Disperse / Assemble* e upload local *Photo-to-Glyph*.
  - Exportação PNG 4K real em canvas offscreen + ponte HTTP local (`127.0.0.1`) para acionar o renderizador Python Master e download direto de `.glb` / `.ply`.
- **Pipeline 3D Expandido & Integração OpenEXR 4K (`src/natal_glyph/io/` & `tools/blender/`):**
  - Mapa HDRI 4K CC0 (`assets/hdri/christmas_photo_studio_01_4k.exr`) integrado via `io/hdri.py` (`natal-glyph hdri-info` e `--hdri`) e configurado automaticamente no World Shader + Compositor Glare Fog Glow + Câmera DoF do Blender (`import_glb_to_blend.py`).
  - `gltf.py` atualizado com `KHR_materials_emissive_strength`, cristais 3D, presentes rotacionados e boneco de neve; `pointcloud.py` com suporte a PLY binário (`--binary`) e normais 3D (`--normals`) para Geometry Nodes.
- **16 Direções Artísticas Oficiais:** 12 presets clássicos aprimorados + 4 novos presets assinatura (`codedreams`, `ascii_pure`, `studio_hdri`, `crystal_fractal`).

## 10.0.0 — 2026-12-06 — Edição organizada

- Estrutura consolidada com separação entre código, interface, assets, referências, presets, configurações customizadas, exemplos, demonstrações e saídas temporárias.
- Exportação nativa glTF 2.0 / GLB, 12 presets e validador integral com manifesto SHA-256.

## 2.0.0 — Winter Scene Lab

- Arquitetura modular, seis presets, editor web, timeline, configurações JSON e PLY.

## 1.0.0 — Primeiro protótipo

- Árvore tipográfica procedural, decoração luminosa, neve e exportação inicial de imagem/vídeo.
