# Third-party notices and provenance

## 1. Project-authored material (MIT License)

The Python package (`src/natal_glyph/`), browser creative studio (`web/`), procedural 3D volumetric glyph & crystal generators, NumPy atlas rasterizer, WebGL2 shaders, embedded monospace font (`assets/fonts/NatalGlyphMono-Regular.ttf`), original SVG identity assets (`assets/branding/`), tests (`tests/`) and automation tools (`tools/`, `scripts/`) are authored originally for **Natal Glyph Studio** and covered by the MIT license in [`LICENSE`](LICENSE).

## 2. Bundled CC0 1.0 Public Domain Asset

- **Asset:** `assets/hdri/christmas_photo_studio_01_4k.exr` (`4096 × 2048` OpenEXR equirectangular HDRI)
- **Origin:** Poly Haven (`christmas_photo_studio_01`, Sergej Majboroda / Poly Haven contributors — https://polyhaven.com/a/christmas_photo_studio_01)
- **License:** **CC0 1.0 Universal (Public Domain Dedication)** — free for commercial and non-commercial distribution without restriction. Used for Image-Based Lighting (IBL) sampling in Python and automatic World HDRI environment setup in Blender (`tools/blender/import_glb_to_blend.py`).

## 3. Study & architectural inspiration references (no unlicensed code copied)

The research catalog in [`docs/research/GUIA_DE_REFERENCIAS_PROJETO_NATALINO.md`](docs/research/GUIA_DE_REFERENCIAS_PROJETO_NATALINO.md) documents external repositories, tutorials and visual references analyzed during design. All algorithms in `Natal-Glyph-Studio` were written from scratch for this codebase:

- **Conceptual & visual study references (clean-room authored implementation):**
  - `applelog/ascii-art-studio` (https://github.com/applelog/ascii-art-studio) — acknowledged as conceptual inspiration for glyph-grid pre-rasterization and piece staging (`ascii-art-studio by applelog — https://github.com/applelog/ascii-art-studio`). No source files from `ascii-art-studio` are copied or redistributed here.
  - `winchxyz/afterglyph` (MIT), `cconsta1/christmas-scene` (MIT), `HairuFan/interactive-xmas-tree` (MIT), `willow788/christmas-snowglobe` (MIT), `sontek/snowmachine` (BSD-3-Clause), `TurtleSmoke/Advent-of-Code` (MIT) — conceptual inspiration for client-side image-to-glyph sculpting, winter bloom atmosphere, particle dispersion/snowglobe shake and ANSI terminal snow.
  - Repositories without an explicit open license (`gustavocampelo/christmas-tree`, `Veba-n/procedural-christmas-tree`, `ApenasCaio/Christmas-Tree-3D`, `manikantapalla2728/particle-rose`, `TpppT/merry-christmas-tree`, `jessicacousins/animated-christmas-tree`) were strictly treated as visual/UX observation material; zero code or assets were copied from them.

## 4. User-provided private reference

`assets/reference/quadro_referencia_usuario.jpg` is a private reference frame supplied by the user for art-direction comparison. It is not stock media and is not licensed for separate redistribution under MIT. External study folders outside `Natal-Glyph-Studio/` (`../Referências/` and `../Repositórios/`) remain strictly outside the distributable package and release ZIP.

## 5. Reproducibility & Integrity

`docs/release/FILE_MANIFEST.json` records SHA-256 hashes for every distributed file in the repository (excluding the manifest itself and `VALIDATION_REPORT.json`). `tools/release/build_release.py` validates all checks before building the ZIP and emits a `.sha256` checksum alongside the archive.
