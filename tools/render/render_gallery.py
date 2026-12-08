"""Generate all 16 curated art-direction examples and storyboards in showcase/."""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from natal_glyph.core.settings import PRESET_NAMES, preset
from natal_glyph.render.renderer import render_contact_sheet, render_poster


def main() -> int:
    output = ROOT / "showcase" / "gallery"
    output.mkdir(parents=True, exist_ok=True)
    primary = {"classic", "aurora", "candy", "ice", "evergreen", "cinematic", "codedreams", "studio_hdri"}
    for name in PRESET_NAMES:
        size = (720, 1280) if name in primary else (540, 960)
        target = render_poster(output / f"{name}.png", *size, settings=preset(name))
        print(f"{name}: {target}")
    render_contact_sheet(
        output / "storyboard-classic.png", frames=12, width=240, height=426, settings=preset("classic")
    )
    render_contact_sheet(
        output / "storyboard-cinematic.png", frames=16, width=270, height=480, settings=preset("cinematic")
    )
    render_contact_sheet(
        output / "storyboard-codedreams.png", frames=16, width=270, height=480, settings=preset("codedreams")
    )
    images_dir = ROOT / "showcase" / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    render_poster(images_dir / "poster-classic-v10.png", 1080, 1920, settings=preset("classic"))
    render_poster(images_dir / "poster-cinematic-v10.png", 1080, 1920, settings=preset("cinematic"))
    render_poster(images_dir / "poster-codedreams-v20.png", 1080, 1920, settings=preset("codedreams"))
    print(f"Galeria concluída: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
