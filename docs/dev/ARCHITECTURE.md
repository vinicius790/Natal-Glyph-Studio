# Architecture and module contracts (Generation 20.0)

## System overview

Natal Glyph Studio 20.0 unifies three interactive/offline execution surfaces over a single deterministic 3D volumetric design schema (`SceneSettings`):

1. **Python Volumetric & 2.5D Engine (`src/natal_glyph/`):** vectorized NumPy glyph-atlas Z-buffer rasterizer with HDR optical bloom, camera orbit, depth-of-field bokeh, parallel FFmpeg video encoding, classic 2.5D mode and live TrueColor ANSI terminal rendering.
2. **Browser Dual-Engine Studio (`web/` + `tools/studio/run_studio.py`):** zero-CDN offline-first web studio featuring a real-time **Volumetric 3D Canvas** engine, a native **WebGL2 GPU Shader** engine (instanced glyphs, spiral trails, reflective ice floor and bloom), classic 2.5D compatibility, Telemetry HUD, Code-Sync Drawer and a `127.0.0.1` bridge to the Python master renderer.
3. **3D & HDRI Interchange (`src/natal_glyph/io/` + `tools/blender/`):** native glTF 2.0 / GLB meshes (`KHR_lights_punctual` + `KHR_materials_emissive_strength`), ASCII/binary PLY point clouds with normals for Blender Geometry Nodes, and OpenEXR 4K (`christmas_photo_studio_01_4k.exr`) IBL inspection and Blender World/Compositor setup.

## Canonical repository layout

- `src/natal_glyph/core/`: `SceneSettings` v20 (+ `migrate()`), 8 palettes, `DualRNG` (`geometry` vs `motion`), scalar/vectorized `easing` and `Cue` evaluation.
- `src/natal_glyph/procedural/`: 3D botanical fir generator (`spine`, `sprigs`, directional needles), volumetric micro-glyph baubles/garland/10-facet star topper, Koch fractal crystals, 3D rotated gifts with footprints, snowman and `image_to_glyph` converter.
- `src/natal_glyph/engine/`: pre-rasterized `GlyphAtlas` (using embedded `assets/fonts/NatalGlyphMono-Regular.ttf`), 3D orbital camera, normal/IBL lighting, `compositor_3d`, `compositor_25d`, `hud_reel` and `terminal_ansi`.
- `src/natal_glyph/render/`: `renderer.py` facade and `parallel.py` multi-worker frame streaming.
- `src/natal_glyph/io/`: `gltf.py`, `pointcloud.py`, `hdri.py` (OpenEXR 4K reader/IBL sampler) and `manifest.py`.
- `web/`: `index.html`, `css/studio.css`, `css/hud.css` and modular ES modules (`schema.js`, `glyph-atlas-2d.js`, `engine-volumetric.js`, `engine-webgl.js`, `interactions.js`, `recorder.js`, `scene-engine.js`, `app.js`).
- `assets/`: `branding/`, `fonts/`, `hdri/` (CC0 4K OpenEXR) and `reference/`.
- `presets/`: 16 validated art-direction JSON configurations.

## Determinism & Dual-RNG Contract

`DualRNG.from_seed(seed)` derives two independent SplitMix64 streams:
- `geometry`: controls static 3D coordinates, branch curvature, ornament placement and colors.
- `motion`: controls temporal `Cue` offsets, twinkle phases and sparkle choreography.

Modifying animation timing, camera orbit speed or HUD overlays never mutates the underlying 3D geometry.
