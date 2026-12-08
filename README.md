# Natal Glyph Studio 20.0

**Estúdio 3D volumétrico de arte natalina procedural** — composição botânica em microglifos 3D, renderização NumPy com *Optical Bloom* HDR, estúdio web Dual-Engine (Volumetric Canvas + WebGL2 GPU), modo Terminal ANSI TrueColor, iluminação IBL OpenEXR 4K e exportação 3D glTF 2.0 / GLB / PLY.

> **Ponto de entrada no Windows:** execute `INICIAR.bat` e escolha uma ação. Para abrir diretamente o estúdio web com a API local ativa, execute `INICIAR_ESTUDIO.bat`.

## 1. O que é este projeto

O **Natal Glyph Studio 20.0** reúne um estúdio criativo local *offline-first* (sem dependências externas de CDN), um motor procedural 3D determinístico em Python/NumPy, dezesseis direções artísticas calibradas, modo Terminal TrueColor, conversor *Image/Photo-to-Glyph*, mapa HDRI OpenEXR 4K CC0 integrado e exportadores nativos para pipelines 3D (Blender, MeshLab, visualizadores PBR).

Toda a cena — tronco estriado, galhos curvos (`spine`), sub-ramos (`sprigs`), agulhas direcionais, bolas metálicas esféricas com reflexo especular (`GLINT`), guirlanda com catenária (`drape`), estrela 3D de 10 facetas, caixas de presente volumétricas rotacionadas, flocos fractais de Koch e boneco de neve — é gerada de forma determinística via **Dual-RNG** (isolando geometria 3D da coreografia temporal).

## 2. Começar rapidamente

### Abrir o estúdio web (Volumetric 3D + WebGL2 GPU + API Local)

1. Execute `INICIAR_ESTUDIO.bat` (ou `INICIAR.bat` → opção `1`).
2. Escolha entre os **3 motores de viewport**: `Volumetric 3D`, `WebGL2 GPU` ou `Classic 2.5D`.
3. Explore os **16 presets**, orbite a câmera em 3D arrastando o mouse, teste o **Shake Snowglobe**, o slider **Disperse / Assemble**, o **Telemetry HUD** (`H`), o **Code-Sync Drawer** (`C`) e o upload **Photo-to-Glyph**.
4. Exporte PNG em 4K nativo, grave vídeo WebM ou acione diretamente o motor Python Master / exportação `.GLB` e `.PLY` pela ponte local `127.0.0.1`.

### Preparar o renderizador Python

1. Instale Python **3.10 a 3.14**.
2. Execute `scripts/windows/setup_environment.bat` (ou a opção `2` do `INICIAR.bat`).
3. Para exportar vídeo MP4/H.264, tenha `ffmpeg` disponível.
4. O Blender é opcional — usado apenas para converter automaticamente o `.glb` + HDRI `.exr` 4K em um projeto `.blend` pronto com *Glare Fog Glow* e *Depth of Field*.

## 3. As 16 Direções Artísticas (`presets/`)

| Preset | Direção | Característica predominante |
|---|---|---|
| `classic` | Clássico | Verde profundo, rubi, ouro e luz quente |
| `aurora` | Aurora | Atmosfera teal/ciano e fitas boreais |
| `candy` | Doce | Contraste rosa, ameixa e ornamentos saturados |
| `ice` | Gelo | Azuis glaciais, prata e cristais de Koch |
| `evergreen` | Evergreen | Pinheiro natural denso e âmbar discreto |
| `cinematic` | Cinematográfico | Cenário expandido, cabana, boneco de neve e trenó |
| `midnight` | Meia-noite | Céu profundo, silhueta esguia e alto brilho |
| `nordic` | Nórdico | Minimalismo frio e floresta densa |
| `royal` | Real | Copa ampla e abundância de joias clássicas |
| `ember` | Brasas | Verde escuro e incandescência quente |
| `starlight` | Luz das estrelas | Campo estelar intenso e cintilação fria |
| `winter_market` | Vila de inverno | Narrativa completa com cabana, boneco e trenó |
| `codedreams` | **CodeDreams 3D** | **Pinheiro botânico hiper-denso (~48k+ microglifos), órbita 3D, glints e floresta em névoa** |
| `ascii_pure` | **ASCII Puro** | **Grade monoespaçada nítida de alto contraste sobre breu estrelado** |
| `studio_hdri` | **Estúdio HDRI 4K** | **Iluminação IBL calibrada pelo OpenEXR 4K com bokeh cremoso** |
| `crystal_fractal` | **Cristal Fractal** | **Flocos fractais de Koch em múltiplas camadas e acúmulo glacial** |

## 4. Estrutura do repositório

```text
Natal-Glyph-Studio/
├── INICIAR.bat                  # menu principal Windows (11 ações)
├── INICIAR_ESTUDIO.bat          # atalho direto para o estúdio web + API local
├── README.md                    # visão geral e guia rápido
├── pyproject.toml               # metadados e dependências (numpy + Pillow)
├── src/natal_glyph/             # pacote Python principal (v20.0.0)
│   ├── core/                    # SceneSettings v20, migração, paletas, Dual-RNG e easing/cues
│   ├── procedural/              # botânica 3D, decoração 3D, presentes, cristais Koch, image-to-glyph
│   ├── engine/                  # GlyphAtlas, câmera 3D/DoF, bloom HDR, compositor 3D/2.5D, HUD e Terminal ANSI
│   ├── render/                  # pipeline PNG/MP4/storyboard e execução paralela
│   ├── io/                      # glTF 2.0/GLB, PLY ASCII/binário c/ normais, leitor OpenEXR HDRI e manifesto
│   ├── scene.py                 # fachada determinística de cena 3D e volumétrica
│   └── cli.py                   # interface completa de linha de comando
├── web/                         # estúdio web Dual-Engine (Volumetric Canvas + WebGL2 GPU), HUD e Code View
├── presets/                     # 16 direções artísticas validadas em JSON
├── configs/custom/              # configurações criadas pelo usuário
├── examples/configurations/     # configurações-exemplo versionadas
├── assets/                      # identidade SVG, fonte monoespaçada MIT, HDRI EXR 4K CC0 e referência
├── showcase/                    # galeria oficial validada (PNGs, storyboards, MP4, GLB, PLY)
├── docs/                        # documentação organizada (user, dev, design, research, release)
├── tests/                       # suíte automatizada pytest
├── tools/                       # validador QA, empacotador ZIP, galeria, servidor local e importador Blender
├── scripts/windows/             # scripts .bat modulares
└── archive/v1.0/                # histórico preservado do protótipo 1.0
```

## 5. CLI Python Completa

```bash
# Diagnóstico completo de ambiente, cena e bibliotecas
python -m natal_glyph check

# Listar os 16 presets
python -m natal_glyph presets

# Renderizar pôster vertical 3D volumétrico (ou --mode classic_25d)
python -m natal_glyph poster --preset codedreams --output build/output/codedreams.png --width 1080 --height 1920

# Renderizar pôster com Telemetry HUD e Code-Sync Panel (estilo Reels/Shorts)
python -m natal_glyph poster --preset codedreams --hud --code-panel --output build/output/reel-frame.png

# Renderizar vídeo MP4 H.264 paralelo (requer FFmpeg)
python -m natal_glyph video --preset codedreams --output build/output/codedreams.mp4 --width 720 --height 1280 --fps 24

# Animar árvore 3D giratória TrueColor direto no terminal!
python -m natal_glyph terminal --preset codedreams --cols 96 --rows 40

# Converter qualquer foto/imagem em escultura 3D de glifos luminosos
python -m natal_glyph glyphify assets/branding/generated/studio-mark.svg --output build/output/glyphified.png

# Inspecionar cabeçalho e iluminação IBL do mapa OpenEXR 4K
python -m natal_glyph hdri-info --path assets/hdri/christmas_photo_studio_01_4k.exr

# Exportar cena 3D PBR (.glb / .gltf) e nuvem de pontos (.ply ASCII ou binário c/ normais)
python -m natal_glyph export-glb --preset cinematic --output build/output/cinematic.glb
python -m natal_glyph pointcloud --preset codedreams --binary --normals --output build/output/codedreams-normals.ply
```

## 6. Testes, Validação e Build de Release

```bash
python -m pytest -q
python tools/quality/validate_project.py
python tools/release/build_release.py --output ../Natal_Glyph_Studio_v20.0_Organizado.zip
```

Consulte [`CONTRIBUTING.md`](CONTRIBUTING.md), [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), [`docs/dev/ARCHITECTURE.md`](docs/dev/ARCHITECTURE.md), [`docs/dev/RENDER_PIPELINE.md`](docs/dev/RENDER_PIPELINE.md) e [`docs/user/GUIA_DE_RENDER.md`](docs/user/GUIA_DE_RENDER.md) para detalhes técnicos completos.
