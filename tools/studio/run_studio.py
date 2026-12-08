"""Launch the Natal Glyph Studio 20.0 browser workspace + local Python creative API."""
from __future__ import annotations

from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import sys
import webbrowser
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

PORT_START = int(os.environ.get("NATAL_GLYPH_PORT", "8000"))
PORT_ATTEMPTS = 10
MAX_JSON_BYTES = 512 * 1024
HDRI_ASSET = ROOT / "assets" / "hdri" / "christmas_photo_studio_01_4k.exr"
OUTPUT_DIR = ROOT / "build" / "output"


def _resolve_settings(payload: dict[str, Any]):
    from natal_glyph.core.settings import SceneSettings

    raw = payload.get("settings")
    if isinstance(raw, dict):
        return SceneSettings.migrate(raw)
    return SceneSettings().validate()


class StudioRequestHandler(SimpleHTTPRequestHandler):
    """Serves static project files on 127.0.0.1 plus safe local-only v20.0 creative API endpoints."""

    def _send_json(self, status: int, data: dict[str, Any]) -> None:
        body = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_binary_file(self, file_path: Path, content_type: str, download_name: str) -> None:
        blob = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(blob)))
        self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(blob)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0:
            return {}
        if length > MAX_JSON_BYTES:
            raise ValueError("Payload JSON excede o limite permitido.")
        raw = self.rfile.read(length)
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("O corpo da requisição JSON precisa ser um objeto.")
        return parsed

    def do_GET(self) -> None:  # noqa: N802
        clean_path = self.path.split("?", 1)[0]
        if clean_path == "/api/status":
            from natal_glyph import __version__

            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "application": "Natal Glyph Studio",
                    "version": __version__ if __version__.startswith("20.") else "20.0.0",
                    "python": sys.version.split()[0],
                    "ffmpeg_available": bool(shutil.which("ffmpeg")),
                    "ffmpeg_path": shutil.which("ffmpeg"),
                    "hdri_exr_available": HDRI_ASSET.is_file(),
                    "hdri_exr_path": HDRI_ASSET.relative_to(ROOT).as_posix() if HDRI_ASSET.is_file() else None,
                },
            )
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        clean_path = self.path.split("?", 1)[0]
        if clean_path not in {"/api/render/poster", "/api/export/glb", "/api/export/ply"}:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Endpoint desconhecido: {clean_path}"})
            return

        try:
            payload = self._read_json_body()
            settings = _resolve_settings(payload)
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

            if clean_path == "/api/render/poster":
                from natal_glyph.render.renderer import render_poster

                width = max(320, min(4320, int(payload.get("width", 1080))))
                height = max(320, min(4320, int(payload.get("height", 1920))))
                width += width % 2
                height += height % 2
                time_raw = payload.get("time")
                time_val = float(time_raw) if isinstance(time_raw, (int, float)) else None
                target = OUTPUT_DIR / f"studio-poster-{width}x{height}.png"
                render_poster(target, width=width, height=height, time=time_val, settings=settings)
                self._send_binary_file(target, "image/png", target.name)
                return

            if clean_path == "/api/export/glb":
                from natal_glyph.io.gltf import export_scene_glb

                target = OUTPUT_DIR / f"natal-glyph-{settings.palette}-v20.glb"
                export_scene_glb(target, settings=settings)
                self._send_binary_file(target, "model/gltf-binary", target.name)
                return

            if clean_path == "/api/export/ply":
                from natal_glyph.io.pointcloud import export_scene_ply

                target = OUTPUT_DIR / f"natal-glyph-{settings.palette}-v20.ply"
                export_scene_ply(target, settings=settings)
                self._send_binary_file(target, "application/octet-stream", target.name)
                return

        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:  # pragma: no cover - defensive runtime barrier
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})


def create_server(host: str = "127.0.0.1", port_start: int = PORT_START, attempts: int = PORT_ATTEMPTS) -> ThreadingHTTPServer:
    os.chdir(ROOT)
    last_error: OSError | None = None
    for port in range(port_start, port_start + attempts):
        try:
            return ThreadingHTTPServer((host, port), StudioRequestHandler)
        except OSError as exc:
            last_error = exc
    raise SystemExit(
        f"Não foi possível iniciar o servidor local nas portas "
        f"{port_start}–{port_start + attempts - 1}: {last_error}"
    )


def main() -> int:
    server = create_server()
    address = f"http://127.0.0.1:{server.server_address[1]}/web/"
    print(f"Natal Glyph Studio 20.0: {address}", flush=True)
    print("API Python local ativa (/api/status, /api/render/poster, /api/export/glb, /api/export/ply).", flush=True)
    print("Mantenha esta janela aberta durante o uso. Pressione Ctrl+C para encerrar.", flush=True)
    if os.environ.get("NATAL_GLYPH_NO_BROWSER") != "1":
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
