"""Command-line interface for Natal Glyph Studio 20.0 checks, live views and creative exports."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .core.settings import PRESET_NAMES, RENDER_MODES, SceneSettings, preset
from .io.gltf import export_scene_glb, export_scene_gltf
from .io.manifest import diagnostics, write_manifest
from .io.pointcloud import export_scene_ply
from .render.renderer import render_contact_sheet, render_poster, render_video
from .scene import create_scene


def _settings(args: argparse.Namespace) -> SceneSettings:
    """Resolve a scene from a custom JSON (with migration), a named preset, or base settings."""
    config_path = getattr(args, "config", None)
    preset_name = getattr(args, "preset", None)

    if config_path:
        raw = json.loads(Path(config_path).read_text(encoding="utf-8"))
        settings = SceneSettings.migrate(raw)
    elif preset_name:
        settings = preset(preset_name)
    else:
        settings = SceneSettings()

    seed = getattr(args, "seed", None)
    duration = getattr(args, "duration", None)
    mode = getattr(args, "mode", None)
    hud = getattr(args, "hud", False)
    code_panel = getattr(args, "code_panel", False)
    hdri = getattr(args, "hdri", False)
    if seed is not None:
        settings.seed = seed
    if duration is not None:
        settings.total_seconds = duration
    if mode is not None:
        settings.render_mode = mode
    if hud:
        settings.show_hud = True
    if code_panel:
        settings.show_code_panel = True
    if hdri:
        settings.hdri_lighting = True
    return settings.validate()


def _add_design_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--preset", choices=PRESET_NAMES, default=None)
    parser.add_argument("--config", help="Arquivo JSON criado pelo estúdio web ou 'natal-glyph config'.")
    parser.add_argument("--seed", type=int, default=None, help="Semente para reprodução determinística.")
    parser.add_argument("--duration", type=float, default=None, help="Duração da cena em segundos.")
    parser.add_argument("--mode", choices=RENDER_MODES, default=None, help="Motor visual (volumetric_3d ou classic_25d).")
    parser.add_argument("--hud", action="store_true", help="Ativar HUD lateral de telemetria (@CODEBLOOM style).")
    parser.add_argument("--code-panel", action="store_true", help="Ativar gaveta inferior de código sincronizado (@CODEDREAMS style).")
    parser.add_argument("--hdri", action="store_true", help="Iluminar usando amostragem IBL do HDRI OpenEXR 4K.")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="natal-glyph",
        description="Natal Glyph Studio 20.0 — estúdio 3D volumétrico de arte natalina procedural.",
    )
    parser.add_argument("--version", action="version", version=f"Natal Glyph Studio {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    poster = commands.add_parser("poster", help="Renderizar pôster PNG em alta resolução.")
    poster.add_argument("-o", "--output", default="build/output/poster-4k.png")
    poster.add_argument("--width", type=int, default=1080)
    poster.add_argument("--height", type=int, default=1920)
    poster.add_argument("--time", type=float, default=None)
    _add_design_args(poster)

    video = commands.add_parser("video", help="Renderizar animação MP4 H.264 multiprocessada.")
    video.add_argument("-o", "--output", default="build/output/natal-glyph-master.mp4")
    video.add_argument("--width", type=int, default=720)
    video.add_argument("--height", type=int, default=1280)
    video.add_argument("--fps", type=int, default=24)
    video.add_argument("--crf", type=int, default=18)
    video.add_argument(
        "--encoding-preset",
        default="veryfast",
        choices=("ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow"),
    )
    _add_design_args(video)

    storyboard = commands.add_parser("storyboard", help="Gerar folha de contato da animação.")
    storyboard.add_argument("-o", "--output", default="build/output/storyboard.png")
    storyboard.add_argument("--frames", type=int, default=12)
    _add_design_args(storyboard)

    terminal = commands.add_parser("terminal", help="Animar a árvore 3D de glifos TrueColor direto no terminal.")
    terminal.add_argument("--cols", type=int, default=96)
    terminal.add_argument("--rows", type=int, default=40)
    terminal.add_argument("--fps", type=int, default=15)
    terminal.add_argument("--frames", type=int, default=None, help="Limitar número de quadros (útil em testes/CI).")
    _add_design_args(terminal)

    glyphify = commands.add_parser("glyphify", help="Converter qualquer imagem/foto em escultura 3D de glifos.")
    glyphify.add_argument("image", help="Caminho da imagem de entrada (PNG/JPG/WEBP).")
    glyphify.add_argument("-o", "--output", default="build/output/glyphified.png")
    glyphify.add_argument("--width", type=int, default=1080)
    glyphify.add_argument("--height", type=int, default=1080)
    glyphify.add_argument("--max-points", type=int, default=18000)
    glyphify.add_argument("--yaw", type=float, default=0.18)

    hdri_cmd = commands.add_parser("hdri-info", help="Inspecionar cabeçalho e iluminação IBL de um arquivo OpenEXR (.exr).")
    hdri_cmd.add_argument(
        "--path",
        default="assets/hdri/christmas_photo_studio_01_4k.exr",
        help="Caminho do arquivo .exr.",
    )

    config = commands.add_parser("config", help="Exportar um preset para JSON editável.")
    config.add_argument("name", choices=PRESET_NAMES, nargs="?", default="classic")
    config.add_argument("-o", "--output", default="configs/custom/scene.json")

    check = commands.add_parser("check", help="Diagnóstico de ambiente, cena, HDRI e renderizador.")
    check.add_argument("--output", default=None, help="Opcional: salvar o diagnóstico em JSON.")
    check.add_argument("--seed", type=int, default=20261206)

    pointcloud = commands.add_parser("pointcloud", help="Exportar a geometria procedural colorida em PLY.")
    pointcloud.add_argument("-o", "--output", default="build/output/scene-classic.ply")
    pointcloud.add_argument("--binary", action="store_true", help="Salvar em formato binary_little_endian compacto.")
    pointcloud.add_argument("--normals", action="store_true", help="Incluir vetores normais (nx, ny, nz) p/ Geometry Nodes.")
    _add_design_args(pointcloud)

    glb = commands.add_parser("export-glb", help="Exportar cena poligonal PBR em glTF Binary (.glb).")
    glb.add_argument("-o", "--output", default="build/output/natal-glyph-scene.glb")
    _add_design_args(glb)

    gltf = commands.add_parser("export-gltf", help="Exportar documento glTF 2.0 e buffer .bin externo.")
    gltf.add_argument("-o", "--output", default="build/output/natal-glyph-scene.gltf")
    _add_design_args(gltf)

    manifest = commands.add_parser("manifest", help="Gerar manifesto SHA-256 dos arquivos do projeto.")
    manifest.add_argument("--root", default=".")
    manifest.add_argument("-o", "--output", default="docs/release/FILE_MANIFEST.json")

    commands.add_parser("presets", help="Listar as 16 direções artísticas disponíveis.")
    return parser


def _print_check(seed: int, output_path: str | None) -> int:
    report: dict[str, Any] = diagnostics()
    scene = create_scene(seed)
    report["version"] = __version__
    report["preset_count"] = len(PRESET_NAMES)
    report["scene"] = {
        "foliage_glyphs": len(scene.foliage),
        "branch_segments": len(scene.branches),
        "lights": len(scene.lights),
        "ornaments": len(scene.ornaments),
        "snowflakes": len(scene.snow),
        "stars": len(scene.stars),
        "forest_trees": len(scene.forest),
    }
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    if output_path:
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(serialized + "\n", encoding="utf-8")
    print(serialized)
    return 0 if report["status"] == "ok" else 2


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "poster":
            settings = _settings(args)
            output = render_poster(
                args.output, args.width, args.height, args.time, settings.seed, settings
            )
            print(
                f"Pôster criado: {output.resolve()} "
                f"({args.width}x{args.height}, paleta={settings.palette}, modo={settings.render_mode})"
            )
        elif args.command == "video":
            settings = _settings(args)
            output = render_video(
                args.output,
                args.width,
                args.height,
                args.fps,
                settings.total_seconds,
                settings.seed,
                args.crf,
                settings,
                args.encoding_preset,
            )
            print(
                f"Vídeo criado: {output.resolve()} "
                f"({args.width}x{args.height}, {args.fps} fps, {settings.total_seconds:.1f}s)"
            )
        elif args.command == "storyboard":
            settings = _settings(args)
            output = render_contact_sheet(args.output, args.frames, settings=settings)
            print(f"Storyboard criado: {output.resolve()}")
        elif args.command == "terminal":
            from .engine.terminal_ansi import run_terminal_animation

            settings = _settings(args)
            run_terminal_animation(
                settings=settings,
                duration=settings.total_seconds,
                fps=args.fps,
                cols=args.cols,
                rows=args.rows,
                max_frames=args.frames,
            )
        elif args.command == "glyphify":
            from .procedural.image_to_glyph import render_glyphified_image

            output = render_glyphified_image(
                args.image,
                args.output,
                width=args.width,
                height=args.height,
                max_points=args.max_points,
                yaw=args.yaw,
            )
            print(f"Imagem convertida em escultura de glifos: {output.resolve()}")
        elif args.command == "hdri-info":
            from dataclasses import asdict
            from .io.hdri import inspect_exr_header, sample_ibl_environment

            header = inspect_exr_header(args.path)
            ibl = sample_ibl_environment(args.path)
            print(json.dumps({"header": header, "ibl": asdict(ibl)}, ensure_ascii=False, indent=2))
        elif args.command == "config":
            output = preset(args.name).save(args.output)
            print(f"Configuração criada: {output.resolve()}")
        elif args.command == "check":
            return _print_check(args.seed, args.output)
        elif args.command == "pointcloud":
            settings = _settings(args)
            output = export_scene_ply(
                args.output,
                settings,
                binary=bool(args.binary),
                include_normals=bool(args.normals),
            )
            print(f"Nuvem PLY criada: {output.resolve()} ({output.stat().st_size:,} bytes)")
        elif args.command == "export-glb":
            settings = _settings(args)
            output = export_scene_glb(args.output, settings)
            print(f"Cena GLB criada: {output.resolve()} ({output.stat().st_size:,} bytes)")
        elif args.command == "export-gltf":
            settings = _settings(args)
            output, buffer = export_scene_gltf(args.output, settings)
            print(f"Cena glTF criada: {output.resolve()} + {buffer.name} ({buffer.stat().st_size:,} bytes)")
        elif args.command == "manifest":
            output = write_manifest(args.root, args.output)
            print(f"Manifesto criado: {output.resolve()}")
        elif args.command == "presets":
            print(json.dumps({name: preset(name).to_dict() for name in PRESET_NAMES}, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
