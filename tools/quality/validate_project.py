"""Strict release gate for Natal Glyph Studio 20.0 source, UI, HDRI, media and 3D exports."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REPORT: dict[str, Any] = {
    "project": "Natal Glyph Studio",
    "version": "20.0.0",
    "checks": {},
    "warnings": [],
}


def run(name: str, command: list[str], cwd: Path = ROOT) -> bool:
    """Run a quality command and retain a bounded diagnostic transcript."""
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
            timeout=300,
        )
        passed = result.returncode == 0
        REPORT["checks"][name] = {
            "passed": passed,
            "returncode": result.returncode,
            "stdout": result.stdout[-6000:],
            "stderr": result.stderr[-3000:],
        }
        return passed
    except (OSError, subprocess.TimeoutExpired) as exc:
        REPORT["checks"][name] = {"passed": False, "error": repr(exc)}
        return False


class _LocalReferenceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.local_assets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if attributes.get("id"):
            self.ids.append(str(attributes["id"]))
        for key in ("src", "href"):
            value = attributes.get(key) or ""
            if value and not value.startswith(("#", "http://", "https://", "data:", "mailto:", "javascript:")):
                self.local_assets.append(value)


def _check_web_markup() -> dict[str, Any]:
    html_path = ROOT / "web" / "index.html"
    html = html_path.read_text(encoding="utf-8")
    parser = _LocalReferenceParser()
    parser.feed(html)
    duplicates = sorted(key for key, count in Counter(parser.ids).items() if count > 1)
    missing: list[str] = []
    outside_root: list[str] = []

    for value in parser.local_assets:
        relative = value.split("#", 1)[0].split("?", 1)[0]
        if not relative:
            continue
        resolved = (html_path.parent / relative).resolve()
        try:
            resolved.relative_to(ROOT.resolve())
        except ValueError:
            outside_root.append(value)
            continue
        if not resolved.is_file():
            missing.append(value)

    app_js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
    refs = set(re.findall(r"\$\(['\"]([^'\"]+)['\"]\)", app_js))
    missing_ids = sorted(refs - set(parser.ids))
    scene_js = (ROOT / "web" / "js" / "scene-engine.js").read_text(encoding="utf-8")
    browser_presets = set(re.findall(r"^  ([a-z_]+):\{", scene_js, re.M))
    cards = set(re.findall(r'data-preset="([a-z_]+)"', html))
    missing_cards = sorted(browser_presets - cards)
    orphan_cards = sorted(cards - browser_presets)

    passed = not any((duplicates, missing, outside_root, missing_ids, missing_cards, orphan_cards))
    return {
        "passed": passed,
        "duplicate_ids": duplicates,
        "missing_local_assets": missing,
        "references_outside_project": outside_root,
        "missing_javascript_ids": missing_ids,
        "preset_without_card": missing_cards,
        "card_without_preset": orphan_cards,
        "html_id_count": len(set(parser.ids)),
        "preset_count": len(browser_presets),
    }


def _check_glb(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "passed": False,
        "path": path.relative_to(ROOT).as_posix(),
        "bytes": path.stat().st_size if path.is_file() else 0,
    }
    if not path.is_file():
        return result
    try:
        blob = path.read_bytes()
        if len(blob) < 28:
            raise ValueError("Arquivo GLB menor que o cabeçalho mínimo.")
        magic, version, total = struct.unpack_from("<4sII", blob, 0)
        json_length, json_type = struct.unpack_from("<I4s", blob, 12)
        json_end = 20 + json_length
        if json_end + 8 > len(blob):
            raise ValueError("Chunk JSON ultrapassa o tamanho do arquivo.")
        document = json.loads(blob[20:json_end])
        binary_length, binary_type = struct.unpack_from("<I4s", blob, json_end)
        binary_start = json_end + 8
        binary_end = binary_start + binary_length
        if binary_end != len(blob):
            raise ValueError("Chunk binário não termina no limite do arquivo.")

        meshes = document.get("meshes", [])
        accessors = document.get("accessors", [])
        for mesh in meshes:
            for primitive in mesh.get("primitives", []):
                attributes = primitive.get("attributes", {})
                if "POSITION" not in attributes or "NORMAL" not in attributes:
                    raise ValueError("Malha sem atributos POSITION/NORMAL.")
                for accessor_index in [*attributes.values(), primitive.get("indices", -1)]:
                    if not isinstance(accessor_index, int) or not 0 <= accessor_index < len(accessors):
                        raise ValueError("Índice de accessor GLB inválido.")

        result.update(
            {
                "magic": magic.decode("ascii", errors="replace"),
                "glb_version": version,
                "total_length_valid": total == len(blob),
                "json_chunk": json_type.decode("ascii", errors="replace"),
                "binary_chunk": binary_type.decode("ascii", errors="replace"),
                "mesh_count": len(meshes),
                "material_count": len(document.get("materials", [])),
                "node_count": len(document.get("nodes", [])),
                "animation_count": len(document.get("animations", [])),
                "extensions_used": document.get("extensionsUsed", []),
                "generator": document.get("asset", {}).get("generator"),
                "buffer_bytes": document.get("buffers", [{}])[0].get("byteLength", 0),
            }
        )
        valid = (
            magic == b"glTF"
            and version == 2
            and total == len(blob)
            and json_type == b"JSON"
            and binary_type == b"BIN\0"
            and document.get("asset", {}).get("version") == "2.0"
            and result["mesh_count"] >= 10
            and result["material_count"] >= 10
            and result["animation_count"] >= 1
            and result["buffer_bytes"] <= binary_length
        )
        result["passed"] = bool(valid)
        try:
            import trimesh

            scene = trimesh.load(path, force="scene")
            checks = {name: bool(mesh.is_winding_consistent) for name, mesh in scene.geometry.items()}
            result["mesh_validation"] = {
                "validator": "trimesh",
                "geometry_count": len(checks),
                "all_windings_consistent": all(checks.values()),
                "mesh_checks": checks,
            }
            result["passed"] = result["passed"] and bool(checks) and all(checks.values())
        except ImportError:
            result["mesh_validation"] = {
                "validator": "structural-only",
                "note": "Instale a dependência opcional trimesh para análise geométrica adicional.",
            }
    except Exception as exc:
        result["error"] = repr(exc)
    return result


def _inspect_mp4_boxes(path: Path) -> dict[str, Any]:
    """Fallback structural MP4/H.264 box inspector when ffprobe is not on PATH."""
    blob = path.read_bytes()
    has_ftyp = blob[4:8] == b"ftyp"
    stsd_idx = blob.find(b"stsd")
    avc1_idx = blob.find(b"avc1", max(0, stsd_idx)) if stsd_idx != -1 else -1
    width = height = None
    if avc1_idx != -1 and avc1_idx + 32 <= len(blob):
        w, h = struct.unpack_from(">HH", blob, avc1_idx + 28)
        width, height = int(w), int(h)
    return {
        "validator": "iso-bmff-structural",
        "codec_name": "h264" if avc1_idx != -1 else "unknown",
        "width": width,
        "height": height,
        "passed": bool(has_ftyp and avc1_idx != -1 and width == 720 and height == 1280),
    }


def _check_rendered_outputs() -> dict[str, Any]:
    from PIL import Image

    expected_images = {
        "poster": ROOT / "showcase" / "images" / "poster-classic-v10.png",
        "poster_v20": ROOT / "showcase" / "images" / "poster-codedreams-v20.png",
        "storyboard": ROOT / "showcase" / "gallery" / "storyboard-classic.png",
    }
    images: dict[str, Any] = {}
    passed = True
    for label, path in expected_images.items():
        ok = path.is_file() and path.stat().st_size > 1000
        dimensions = None
        if ok:
            with Image.open(path) as image:
                dimensions = list(image.size)
                ok = image.format == "PNG" and image.width >= 720 and image.height >= 720
                image.verify()
        images[label] = {
            "passed": bool(ok),
            "bytes": path.stat().st_size if path.exists() else 0,
            "dimensions": dimensions,
        }
        passed &= bool(ok)

    from natal_glyph.core.settings import PRESET_NAMES

    gallery = []
    for name in PRESET_NAMES:
        path = ROOT / "showcase" / "gallery" / f"{name}.png"
        ok = path.is_file() and path.stat().st_size > 1000
        if ok:
            try:
                with Image.open(path) as image:
                    image.verify()
            except Exception:
                ok = False
        gallery.append({"name": name, "passed": bool(ok), "bytes": path.stat().st_size if path.exists() else 0})
        passed &= bool(ok)

    glb = _check_glb(ROOT / "showcase" / "3d" / "natal-glyph-cinematic-v10.glb")
    passed &= bool(glb["passed"])
    images["glb_scene"] = glb

    ply_path = ROOT / "showcase" / "pointclouds" / "scene-classic.ply"
    ply_ok = ply_path.is_file() and ply_path.stat().st_size > 1000
    if ply_ok:
        ply_head = ply_path.read_text(encoding="ascii", errors="replace")[:500]
        ply_ok = ply_head.startswith("ply\nformat ascii 1.0\n") and "element vertex" in ply_head
    images["pointcloud_ply"] = {"passed": bool(ply_ok), "bytes": ply_path.stat().st_size if ply_path.exists() else 0}
    passed &= bool(ply_ok)

    video_path = ROOT / "showcase" / "videos" / "natal-glyph-studio-v10-preview.mp4"
    video_info: dict[str, Any] = {"passed": False, "bytes": video_path.stat().st_size if video_path.exists() else 0}
    ffprobe = shutil.which("ffprobe")
    if video_path.is_file() and ffprobe:
        result = subprocess.run(
            [
                ffprobe,
                "-v", "error",
                "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,duration",
                "-of", "json",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            stream = next((item for item in data.get("streams", []) if item.get("codec_type") == "video"), {})
            video_info.update({key: stream.get(key) for key in ("codec_name", "width", "height", "r_frame_rate", "duration")})
            video_info["passed"] = (
                stream.get("codec_name") == "h264"
                and stream.get("width") == 720
                and stream.get("height") == 1280
            )
    elif video_path.is_file():
        video_info.update(_inspect_mp4_boxes(video_path))
    else:
        video_info["note"] = "Vídeo de showcase ausente."
    passed &= bool(video_info["passed"])
    return {"passed": bool(passed), "images": images, "gallery": gallery, "video": video_info}


def _check_project_layout() -> dict[str, Any]:
    required_directories = [
        "src/natal_glyph",
        "src/natal_glyph/core",
        "src/natal_glyph/procedural",
        "src/natal_glyph/engine",
        "src/natal_glyph/render",
        "src/natal_glyph/io",
        "web/css",
        "web/js",
        "presets",
        "configs/custom",
        "examples/configurations",
        "assets/branding",
        "assets/fonts",
        "assets/hdri",
        "assets/reference",
        "showcase/images",
        "showcase/gallery",
        "showcase/videos",
        "showcase/3d",
        "showcase/pointclouds",
        "docs/user",
        "docs/dev",
        "docs/design",
        "docs/research",
        "docs/release",
        "tests",
        "tools/quality",
        "tools/release",
        "tools/studio",
        "tools/render",
        "tools/blender",
        "scripts/windows",
        "archive/v1.0",
    ]
    missing_directories = [name for name in required_directories if not (ROOT / name).is_dir()]
    obsolete_directories = [
        name for name in ("output", "reference", "research", "config") if (ROOT / name).exists()
    ]
    root_launchers = sorted(path.name for path in ROOT.glob("*.bat"))
    unexpected_root_launchers = sorted(set(root_launchers) - {"INICIAR.bat", "INICIAR_ESTUDIO.bat"})
    return {
        "passed": not (missing_directories or obsolete_directories or unexpected_root_launchers),
        "missing_directories": missing_directories,
        "obsolete_directories": obsolete_directories,
        "root_batch_files": root_launchers,
        "unexpected_root_batch_files": unexpected_root_launchers,
    }


def _check_windows_scripts() -> dict[str, Any]:
    """Validate all documented Windows entry points and their project-relative calls."""
    expected_scripts = {
        "open_studio.bat", "setup_environment.bat", "render_poster.bat",
        "render_video.bat", "render_storyboard.bat", "export_3d.bat",
        "import_blender.bat", "run_tests.bat", "validate_project.bat",
        "build_release.bat", "terminal_live.bat",
    }
    script_dir = ROOT / "scripts" / "windows"
    present = {path.name for path in script_dir.glob("*.bat")}
    missing = sorted(expected_scripts - present)
    invalid_headers = []
    missing_calls = []
    missing_tool_references = []
    for path in sorted(script_dir.glob("*.bat")):
        content = path.read_text(encoding="utf-8-sig", errors="replace")
        if "@echo off" not in content.lower() or 'cd /d "%~dp0..\\.."' not in content.lower():
            invalid_headers.append(path.relative_to(ROOT).as_posix())
        for raw in re.findall(r"(?im)^\s*call\s+([^&\r\n]+)", content):
            target = raw.strip().strip('"').replace("\\", "/")
            if target.lower().startswith("scripts/windows/") and not (ROOT / target).is_file():
                missing_calls.append({"file": path.name, "target": target})
        for raw in re.findall(r"(?i)(?:python(?:\.exe)?|py(?:\.exe)?|--python)\s+([^\s&]+\.py)", content):
            target = raw.strip('"').replace("\\", "/")
            if not (ROOT / target).is_file():
                missing_tool_references.append({"file": path.name, "target": target})

    root_launchers = {path.name for path in ROOT.glob("*.bat")}
    required_root = {"INICIAR.bat", "INICIAR_ESTUDIO.bat"}
    if not required_root.issubset(root_launchers):
        missing.extend(sorted(required_root - root_launchers))
    root_menu = (ROOT / "INICIAR.bat").read_text(encoding="utf-8-sig")
    menu_targets = set(re.findall(r"call\s+(scripts\\windows\\[\w.]+\.bat)", root_menu, re.I))
    missing_menu_targets = sorted(
        target.replace("\\", "/") for target in menu_targets
        if not (ROOT / target.replace("\\", "/")).is_file()
    )
    passed = not (missing or invalid_headers or missing_calls or missing_tool_references or missing_menu_targets)
    return {
        "passed": passed,
        "missing_scripts": missing,
        "invalid_script_headers": invalid_headers,
        "broken_batch_calls": missing_calls,
        "broken_python_tool_references": missing_tool_references,
        "broken_menu_targets": missing_menu_targets,
        "script_count": len(present),
    }


def _check_markdown_links() -> dict[str, Any]:
    """Ensure relative links in active documentation resolve inside this project."""
    link_pattern = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
    broken = []
    outside_project = []
    scanned = 0
    for markdown in ROOT.rglob("*.md"):
        if "archive" in markdown.relative_to(ROOT).parts:
            continue
        scanned += 1
        text = markdown.read_text(encoding="utf-8", errors="replace")
        for raw in link_pattern.findall(text):
            target = raw.strip().strip("<>").split("#", 1)[0].split("?", 1)[0]
            if not target or target.startswith(("http://", "https://", "mailto:", "data:")):
                continue
            resolved = (markdown.parent / target).resolve()
            try:
                resolved.relative_to(ROOT.resolve())
            except ValueError:
                outside_project.append({"file": markdown.relative_to(ROOT).as_posix(), "link": raw})
                continue
            if not resolved.exists():
                broken.append({"file": markdown.relative_to(ROOT).as_posix(), "link": raw})
    return {
        "passed": not broken and not outside_project,
        "markdown_files_scanned": scanned,
        "broken_links": broken,
        "links_outside_project": outside_project,
    }


def _check_reference_integrity() -> dict[str, Any]:
    """Check all non-self paths recorded by the SHA-256 file manifest."""
    manifest_path = ROOT / "docs" / "release" / "FILE_MANIFEST.json"
    if not manifest_path.is_file():
        return {"passed": False, "error": "Manifesto de arquivos ausente."}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        rows = manifest.get("files", [])
        missing = []
        changed = []
        for row in rows:
            file_path = ROOT / row["path"]
            if not file_path.is_file():
                missing.append(row["path"])
                continue
            payload = file_path.read_bytes()
            if len(payload) != row["bytes"] or hashlib.sha256(payload).hexdigest() != row["sha256"]:
                changed.append(row["path"])
        return {
            "passed": not missing and not changed,
            "manifest_entries": len(rows),
            "missing_files": missing,
            "changed_files": changed,
            "manifest_note": "O próprio manifesto fica excluído do hash para evitar autorreferência.",
        }
    except Exception as exc:
        return {"passed": False, "error": repr(exc)}


def main() -> int:
    sys.path.insert(0, str(ROOT / "src"))
    from natal_glyph import __version__, create_scene, preset
    from natal_glyph.core.settings import PRESET_NAMES
    from natal_glyph.io.hdri import inspect_exr_header
    from natal_glyph.io.manifest import diagnostics

    REPORT["version"] = __version__
    preset_checks = []
    for name in PRESET_NAMES:
        try:
            settings = preset(name).validate()
            json_path = ROOT / "presets" / f"{name}.json"
            if not json_path.is_file():
                raise FileNotFoundError(json_path)
            json_settings = json.loads(json_path.read_text(encoding="utf-8"))
            parsed_json = type(settings).from_dict(json_settings)
            if parsed_json.to_dict() != settings.to_dict():
                raise ValueError("O JSON do preset diverge da configuração definida no pacote Python.")
            preset_checks.append({"name": name, "passed": True})
        except Exception as exc:
            preset_checks.append({"name": name, "passed": False, "error": repr(exc)})

    scene = create_scene(settings=preset("classic"))
    REPORT["checks"]["presets_and_scene"] = {
        "passed": len(preset_checks) == 16 and all(item["passed"] for item in preset_checks)
        and len(scene.foliage) > 15000 and len(scene.branches) > 100,
        "presets": preset_checks,
        "glyphs": len(scene.foliage),
        "branches": len(scene.branches),
        "lights": len(scene.lights),
        "ornaments": len(scene.ornaments),
        "snow": len(scene.snow),
        "stars": len(scene.stars),
        "forest_trees": len(scene.forest),
    }

    exr_path = ROOT / "assets" / "hdri" / "christmas_photo_studio_01_4k.exr"
    exr_info = inspect_exr_header(exr_path)
    REPORT["checks"]["hdri_exr"] = {
        "passed": bool(exr_info.get("valid") and exr_info.get("width") == 4096 and exr_info.get("height") == 2048),
        "header": exr_info,
    }

    REPORT["environment"] = diagnostics()
    REPORT["checks"]["project_layout"] = _check_project_layout()
    REPORT["checks"]["windows_scripts"] = _check_windows_scripts()
    REPORT["checks"]["markdown_links"] = _check_markdown_links()
    run("pytest", [sys.executable, "-m", "pytest", "-q"])

    node = shutil.which("node")
    if node:
        js_files = sorted((ROOT / "web" / "js").glob("*.js"))
        js_passed = True
        for js_file in js_files:
            rel = js_file.relative_to(ROOT).as_posix()
            js_passed &= run(f"js_{js_file.stem}", [node, "--check", rel])
        REPORT["checks"]["javascript"] = {"passed": js_passed, "checked_files": len(js_files)}
    else:
        REPORT["warnings"].append("Node.js não encontrado; sintaxe JavaScript não foi verificada.")

    REPORT["checks"]["web_markup"] = _check_web_markup()
    REPORT["checks"]["rendered_outputs"] = _check_rendered_outputs()
    required_files = [
        "README.md", "LICENSE", "pyproject.toml", "INICIAR.bat", "web/index.html",
        "presets/classic.json", "presets/codedreams.json", "docs/dev/ARCHITECTURE.md",
        "archive/v1.0/scene.py", "docs/research/GUIA_DE_REFERENCIAS_PROJETO_NATALINO.md",
        "src/natal_glyph/io/gltf.py", "src/natal_glyph/io/hdri.py",
        "assets/fonts/NatalGlyphMono-Regular.ttf", "assets/hdri/christmas_photo_studio_01_4k.exr",
        "tools/blender/import_glb_to_blend.py", "scripts/windows/export_3d.bat",
        "docs/release/FILE_MANIFEST.json", "docs/release/RELEASE_INDEX.json",
    ]
    REPORT["checks"]["required_files"] = {
        "passed": all((ROOT / name).is_file() for name in required_files),
        "files": required_files,
    }
    REPORT["checks"]["file_manifest"] = _check_reference_integrity()

    overall = all(
        item.get("passed", True)
        for item in REPORT["checks"].values()
        if isinstance(item, dict)
    )
    REPORT["status"] = "PASS" if overall else "FAIL"
    target = ROOT / "docs" / "release" / "VALIDATION_REPORT.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(REPORT, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(REPORT, ensure_ascii=False, indent=2))
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
