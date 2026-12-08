# Guia de renderização e exportação (v20.0)

Execute os comandos na raiz de `Natal-Glyph-Studio/`.

## 1. Pôster PNG (Volumetric 3D ou Classic 2.5D)

```bash
python -m natal_glyph poster --preset codedreams --output build/output/codedreams-poster.png --width 1080 --height 1920
python -m natal_glyph poster --preset studio_hdri --hdri --hud --code-panel --output build/output/reel-showcase.png
python -m natal_glyph poster --preset classic --mode classic_25d --output build/output/classic-25d.png
```

## 2. Vídeo Master MP4 H.264 (Paralelo)

```bash
python -m natal_glyph video --preset codedreams --output build/output/codedreams-master.mp4 --width 1080 --height 1920 --fps 30 --crf 18
```

## 3. Modo Terminal ANSI TrueColor ao Vivo

```bash
python -m natal_glyph terminal --preset codedreams --cols 96 --rows 40 --fps 15
```

## 4. Escultura Image / Photo-to-Glyph

```bash
python -m natal_glyph glyphify caminho/para/foto.png --output build/output/foto-glyphs.png --width 1080 --height 1080
```

## 5. Exportação 3D GLB / glTF 2.0 + Blender HDRI EXR 4K

```bash
python -m natal_glyph export-glb --preset cinematic --output build/output/natal-glyph-cinematic.glb
python -m natal_glyph export-gltf --preset codedreams --output build/output/natal-glyph-codedreams.gltf
python -m natal_glyph hdri-info --path assets/hdri/christmas_photo_studio_01_4k.exr
```

Para converter o `.glb` em um arquivo `.blend` nativo já configurado com o mapa `assets/hdri/christmas_photo_studio_01_4k.exr` no World Shader, *Depth of Field* na câmera e *Glare Fog Glow* no Compositor:

```bash
blender --background --python tools/blender/import_glb_to_blend.py -- build/output/natal-glyph-cinematic.glb build/output/Natal_Glyph_Studio_v20.blend
```

## 6. Nuvem de pontos 3D — PLY (ASCII ou Binário com Normais)

{#nuvem-de-pontos-ply}
```bash
python -m natal_glyph pointcloud --preset classic --output build/output/scene-classic.ply
python -m natal_glyph pointcloud --preset codedreams --binary --normals --output build/output/scene-codedreams-normals.ply
```

{#exportacao-3d-glb-e-gltf}
O modo `--binary --normals` gera um arquivo compacto ideal para o nó *Instance on Points* do **Geometry Nodes** no Blender.
