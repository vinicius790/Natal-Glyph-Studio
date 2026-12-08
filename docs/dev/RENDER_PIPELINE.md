# Render pipeline (Generation 20.0)

## 1. Volumetric 3D Glyph Pipeline (`render_mode = "volumetric_3d"`)

1. **Atmosphere & HDRI IBL Setup:** 3-stop linear night sky gradient + vignette, optional aurora ribbons, moon disc and optional IBL key/fill/rim coloration sampled from `assets/hdri/christmas_photo_studio_01_4k.exr`.
2. **Dual-RNG Procedural Assembly:** cached immutable `VolumetricScene` containing 3D positions `(x, y, z)`, normals `(nx, ny, nz)`, glyph indices, base linear RGB, point sizes, cue timings `(start, duration, phase, kind)` and additive halo emitters.
3. **Temporal Cue Evaluation (`evaluate_cues_np`):** vectorized quintic/elastic/stream/wipe evaluation computing per-element `alpha`, `scale` and vertical `dy` offsets at timestamp `t`.
4. **3D Orbital Camera & Depth-of-Field (`engine/camera.py`):** yaw (`camera_yaw + orbit(t)` with optional seamless 360° loop alignment), pitch, perspective projection and focal-plane bokeh sizing.
5. **Normal & Depth Shading (`engine/lighting.py`):** Lambertian + rim shading on needles/trunk, high-exponent specular `GLINT` on spherical baubles and exponential atmospheric fog on distant 3D pines.
6. **Vectorized Glyph-Atlas Splatting (`engine/compositor_3d.py`):** back-to-front depth-ordered blitting from pre-rasterized `GlyphAtlas` mip levels onto an HDR `float32` linear buffer, including Koch fractal snow crystals and falling snow.
7. **Multi-Scale Optical Bloom & Tone Mapping:** additive halos + 3-scale Gaussian bloom pyramid composited in linear HDR space before soft filmic tone mapping to `uint8` sRGB.
8. **Typography & Optional Reels Overlays (`engine/hud_reel.py`):** title/subtitle card plus optional `@CODEBLOOM`-style Telemetry HUD and `@CODEDREAMS`-style synchronized Python code panel.

## 2. Classic 2.5D Compositor (`render_mode = "classic_25d"`)

Preserves the 16-pass stylized Pillow compositor from v10.0 (`engine/compositor_25d.py`) for editorial vector/glyph hybrid posters.

## 3. Parallel Video Streaming (`render/parallel.py`)

Frames are rendered concurrently across worker threads (NumPy and Pillow release the GIL during heavy array/image operations) and piped in strict frame order directly into `ffmpeg` stdin as raw RGB24 bytes — producing H.264 `yuv420p` MP4 files with `+faststart` and zero temporary disk frames.
