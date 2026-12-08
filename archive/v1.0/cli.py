"""Command-line entry point."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .renderer import render_poster, render_video
from .scene import create_scene


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="natal-glyph", description="Crie arte natalina procedural em glifos, PNG e MP4.")
    p.add_argument("--version", action="version", version=f"Natal Glyph Studio {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    poster = sub.add_parser("poster", help="Renderiza um pôster PNG")
    poster.add_argument("-o", "--output", default="output/poster.png")
    poster.add_argument("--width", type=int, default=1080)
    poster.add_argument("--height", type=int, default=1920)
    poster.add_argument("--time", type=float, default=7.5)
    poster.add_argument("--seed", type=int, default=20261206)
    video = sub.add_parser("video", help="Renderiza uma animação MP4 H.264")
    video.add_argument("-o", "--output", default="output/natal-glyph.mp4")
    video.add_argument("--width", type=int, default=720)
    video.add_argument("--height", type=int, default=1280)
    video.add_argument("--fps", type=int, default=18)
    video.add_argument("--duration", type=float, default=7.5)
    video.add_argument("--seed", type=int, default=20261206)
    video.add_argument("--crf", type=int, default=19)
    check = sub.add_parser("check", help="Verifica dependências e integridade da cena")
    check.add_argument("--seed", type=int, default=20261206)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "poster":
            path = render_poster(args.output, args.width, args.height, args.time, args.seed)
            print(f"PNG criado: {path.resolve()}")
        elif args.command == "video":
            path = render_video(args.output, args.width, args.height, args.fps, args.duration, args.seed, args.crf)
            print(f"MP4 criado: {path.resolve()}")
        elif args.command == "check":
            scene = create_scene(args.seed)
            report = {"version": __version__, "foliage_glyphs": len(scene.foliage),
                      "lights": len(scene.lights), "ornaments": len(scene.ornaments),
                      "snowflakes": len(scene.snow), "status": "ok"}
            try:
                import numpy, PIL
                report["numpy"] = numpy.__version__
                report["pillow"] = PIL.__version__
            except ImportError as exc:
                raise RuntimeError("Dependência ausente: " + str(exc)) from exc
            print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
