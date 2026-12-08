"""Environment and project diagnostics written as portable JSON."""
from __future__ import annotations
import hashlib
import json
import platform
import shutil
import sys
from pathlib import Path
from typing import Any


def diagnostics() -> dict[str, Any]:
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        candidate = Path(r"C:\Users\Dell\AppData\Local\Programs\Python\Python312\Scripts\ffmpeg.exe")
        if candidate.is_file():
            ffmpeg_path = str(candidate)
    report: dict[str, Any] = {
        "application": "Natal Glyph Studio", "python": sys.version.split()[0],
        "platform": platform.platform(), "architecture": platform.machine(),
        "ffmpeg": ffmpeg_path, "status": "ok",
    }
    try:
        import numpy, PIL
        report["numpy"] = numpy.__version__; report["pillow"] = PIL.__version__
    except ImportError as exc:
        report["status"] = "missing-dependency"; report["dependency_error"] = str(exc)
    return report


def write_manifest(root: str | Path, output: str | Path) -> Path:
    root = Path(root).resolve()
    target = Path(output).resolve()
    ignored_dirs = {
        ".git", ".venv", "venv", "__pycache__", ".pytest_cache",
        ".ruff_cache", ".mypy_cache", "build", "dist", "node_modules",
    }
    ignored_names = {".DS_Store", "Thumbs.db", "desktop.ini", ".env", "id_rsa", "id_ed25519"}
    ignored_suffixes = {".pyc", ".pyo", ".tmp", ".log", ".pem", ".key", ".p12", ".pfx"}
    rows = []
    generated_metadata = {
        "docs/release/FILE_MANIFEST.json",
        "docs/release/VALIDATION_REPORT.json",
    }
    for file in sorted(root.rglob("*")):
        if not file.is_file():
            continue
        relative = file.relative_to(root)
        if relative.as_posix() in generated_metadata:
            continue
        if any(part in ignored_dirs or part.endswith(".egg-info") for part in relative.parts):
            continue
        if relative.parts[:2] == ("configs", "custom") and file.name not in {"README.md", ".gitkeep"}:
            continue
        if file.name in ignored_names or file.name.startswith(".env.") or file.suffix.lower() in ignored_suffixes:
            continue
        if file.resolve() == target:
            continue
        payload = file.read_bytes()
        rows.append({
            "path": relative.as_posix(),
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        })
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps({"files": rows, "file_count": len(rows)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return target
