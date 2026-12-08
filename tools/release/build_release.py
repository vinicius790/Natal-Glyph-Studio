"""Build a deterministic, validated distribution ZIP for Natal Glyph Studio 20.0."""
from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_ROOT = "Natal-Glyph-Studio"
EXCLUDED_DIRECTORIES = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache",
    ".mypy_cache", "build", "dist", "node_modules",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".tmp", ".log", ".swp", ".blend", ".pem", ".key", ".p12", ".pfx"}
EXCLUDED_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", ".env", ".env.local", "id_rsa", "id_ed25519"}
FIXED_ZIP_TIME = (2025, 1, 1, 0, 0, 0)


def _included_files(root: Path = ROOT) -> list[Path]:
    """Collect distributable files while excluding caches and private local data."""
    root = root.resolve()
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in EXCLUDED_DIRECTORIES or part.endswith(".egg-info") for part in relative.parts):
            continue
        if relative.parts[:2] == ("configs", "custom") and path.name not in {"README.md", ".gitkeep"}:
            continue
        if path.name.startswith(".env.") or path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
            continue
        if path.suffix.lower() in EXCLUDED_SUFFIXES or path.name in EXCLUDED_NAMES:
            continue
        files.append(path)
    return sorted(files, key=lambda item: item.relative_to(root).as_posix().casefold())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_release(destination: Path, *, skip_validation: bool = False) -> Path:
    destination = destination.expanduser().resolve()
    if destination == ROOT or ROOT in destination.parents:
        raise ValueError("O ZIP de distribuição deve ser salvo fora da pasta-fonte do projeto.")
    destination.parent.mkdir(parents=True, exist_ok=True)

    sys.path.insert(0, str(ROOT / "src"))
    from natal_glyph.io.manifest import write_manifest

    manifest_path = ROOT / "docs" / "release" / "FILE_MANIFEST.json"
    write_manifest(ROOT, manifest_path)

    if not skip_validation:
        command = [sys.executable, str(ROOT / "tools" / "quality" / "validate_project.py")]
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False, timeout=600)
        if result.returncode != 0:
            print(result.stdout[-12000:])
            print(result.stderr[-6000:], file=sys.stderr)
            raise RuntimeError("A validação do release falhou. O ZIP não foi criado.")
        print(result.stdout[-2500:])

    files = _included_files(ROOT)
    if not files:
        raise RuntimeError("Nenhum arquivo foi encontrado para empacotamento.")

    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.unlink(missing_ok=True)
    try:
        with zipfile.ZipFile(
            temporary,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
            strict_timestamps=True,
        ) as archive:
            for file_path in files:
                relative = file_path.relative_to(ROOT).as_posix()
                name = f"{ARCHIVE_ROOT}/{relative}"
                info = zipfile.ZipInfo(name, date_time=FIXED_ZIP_TIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = (0o100644 & 0xFFFF) << 16
                archive.writestr(info, file_path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

        with zipfile.ZipFile(temporary, "r") as archive:
            corrupt_member = archive.testzip()
            names = set(archive.namelist())
            required = {
                f"{ARCHIVE_ROOT}/README.md",
                f"{ARCHIVE_ROOT}/INICIAR.bat",
                f"{ARCHIVE_ROOT}/src/natal_glyph/cli.py",
                f"{ARCHIVE_ROOT}/web/index.html",
                f"{ARCHIVE_ROOT}/showcase/3d/natal-glyph-cinematic-v10.glb",
                f"{ARCHIVE_ROOT}/docs/release/FILE_MANIFEST.json",
                f"{ARCHIVE_ROOT}/docs/release/VALIDATION_REPORT.json",
            }
            if corrupt_member:
                raise RuntimeError(f"ZIP corrompido no membro: {corrupt_member}")
            missing = sorted(required - names)
            if missing:
                raise RuntimeError("Arquivos essenciais ausentes do ZIP: " + ", ".join(missing))
            if any("__pycache__/" in name or "/.venv/" in name for name in names):
                raise RuntimeError("O ZIP contém cache ou ambiente virtual que não deveria ser distribuído.")

        os.replace(temporary, destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    checksum = _sha256(destination)
    checksum_path = destination.with_suffix(destination.suffix + ".sha256")
    checksum_path.write_text(f"{checksum}  {destination.name}\n", encoding="ascii")
    print(f"Release criado: {destination}")
    print(f"Arquivos: {len(files)}")
    print(f"Tamanho: {destination.stat().st_size:,} bytes")
    print(f"SHA-256: {checksum}")
    print("Integridade ZIP: aprovada")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT.parent / "Natal_Glyph_Studio_v20.0_Organizado.zip",
        help="Caminho do ZIP final (fora da pasta-fonte).",
    )
    parser.add_argument("--skip-validation", action="store_true", help="Uso avançado: não recomendado para releases.")
    args = parser.parse_args()
    try:
        build_release(args.output, skip_validation=args.skip_validation)
        return 0
    except Exception as exc:
        print(f"FALHA NO RELEASE: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
