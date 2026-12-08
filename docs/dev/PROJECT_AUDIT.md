# Project audit — Prototype 1.0, Studio 10.0 and Volumetric Suite 20.0

## Evolution summary

- **v1.0 (`archive/v1.0/`):** initial fixed-composition prototype.
- **v10.0:** modular architecture, 12 presets, clean folder structure, native glTF/GLB export and SHA-256 release validator, using a 2.5D Pillow compositor.
- **v20.0 (Current):** full 3D volumetric micro-glyph botany and props (`DualRNG`, `GlyphAtlas`, normal/specular shading, multi-scale HDR optical bloom, camera orbit & DoF), native WebGL2 GPU shader mode alongside Volumetric 2D Canvas and Classic 2.5D, 1:1 Python/Web JSON parity, Telemetry HUD & Code-Sync panel, live TrueColor ANSI terminal mode, Image-to-Glyph converter, 16 presets and 4K OpenEXR HDRI IBL integration for Python and Blender.

## Honest technical boundaries

- The Python 3D renderer is a fast vectorized CPU glyph-splatting & HDR bloom engine (`numpy` + `Pillow`), requiring no GPU drivers or C++ compilation on user machines.
- The WebGL2 mode uses native browser shaders with zero external npm/CDN dependencies and falls back automatically to the Volumetric 2D Canvas engine if WebGL2 is unavailable.
- Native `.blend` creation and H.264 `.mp4` encoding invoke local `blender` and `ffmpeg` installations respectively when present on the host system.
