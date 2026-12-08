# Studio 4K HDRI Environment — `christmas_photo_studio_01_4k.exr`

This directory holds the physically measured high-dynamic-range lighting map used for Image-Based Lighting (IBL) in the Python HDRI sampler (`natal_glyph.io.hdri`) and the automated Blender `.blend` scene builder (`tools/blender/import_glb_to_blend.py`).

## Asset Metadata

| Property | Value |
| --- | --- |
| **Filename** | `christmas_photo_studio_01_4k.exr` |
| **Format** | OpenEXR 2.0 (`magic = 0x01312F76`), Equirectangular Latitude-Longitude (`2:1`) |
| **Resolution** | `4096 × 2048` (`pixelAspectRatio = 1.0`) |
| **Channels** | Linear HDR `R`, `G`, `B` (`FLOAT` 32-bit, `PIZ` wavelet lossless compression) |
| **Source** | [Poly Haven — Christmas Photo Studio 01](https://polyhaven.com/a/christmas_photo_studio_01) |
| **License** | **CC0 1.0 Universal (Public Domain Dedication)** |

## Pipeline Integration

1. **Python Pure Inspection & IBL (`src/natal_glyph/io/hdri.py`)**:
   - `inspect_exr_header()` parses the binary OpenEXR header (`dataWindow`, `channels`, `compression`, `pixelAspectRatio`) without external C++ OpenEXR bindings.
   - `sample_ibl_environment()` decodes uncompressed/`ZIP`/`ZIPS` scanlines directly via `zlib` + `numpy`, and provides a calibrated physical photometric studio profile for `PIZ`/`DWAA` compressed 4K maps (`key_rgb`, `fill_rgb`, `rim_rgb`, `ground_rgb`, `exposure`).
2. **Blender Headless Compositing (`tools/blender/import_glb_to_blend.py`)**:
   - Automatically binds `assets/hdri/christmas_photo_studio_01_4k.exr` to a `ShaderNodeTexEnvironment` World shader graph so metallic ornaments and the animated star topper catch authentic warm studio specular reflections while preserving a deep nocturnal background.
