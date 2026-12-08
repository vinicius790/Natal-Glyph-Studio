"""Unified rendering facade dispatching to volumetric_3d or classic_25d with parallel FFmpeg video streaming."""
from __future__ import annotations

from copy import copy
import math
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw

from ..core.settings import SceneSettings
from ..engine.atlas import resolve_font
from ..engine.compositor_25d import prepare_foliage_layer_25d, render_classic_25d_frame
from ..engine.compositor_3d import render_volumetric_frame
from ..scene import Scene, create_scene, create_volumetric_scene
from .parallel import render_frames_parallel

_FFMPEG_FALLBACK = Path(r"C:\Users\Dell\AppData\Local\Programs\Python\Python312\Scripts\ffmpeg.exe")


def _locate_ffmpeg() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    if _FFMPEG_FALLBACK.is_file():
        return str(_FFMPEG_FALLBACK)
    return None


def prepare_foliage_layer(
    scene: Scene,
    width: int,
    height: int,
    settings: SceneSettings | None = None,
) -> Image.Image:
    """Pre-rasterize the classic 2.5D glyph canopy layer (backward-compatible contract)."""
    return prepare_foliage_layer_25d(scene, width, height, settings)


def render_frame(
    t: float,
    width: int = 720,
    height: int = 1280,
    duration: float | None = None,
    scene: Scene | None = None,
    show_snow: bool | None = None,
    show_ornaments: bool | None = None,
    show_lights: bool | None = None,
    seed: int = 20261206,
    prepared_foliage: Image.Image | None = None,
    settings: SceneSettings | None = None,
) -> Image.Image:
    """Render a single deterministic frame as RGB in either volumetric_3d or classic_25d mode."""
    if width < 240 or height < 320:
        raise ValueError("Resolução mínima: 240 × 320 px")

    cfg = copy(settings) if settings is not None else SceneSettings(seed=seed)
    if show_snow is not None:
        cfg.show_snow = show_snow
    if show_ornaments is not None:
        cfg.show_ornaments = show_ornaments
    if show_lights is not None:
        cfg.show_lights = show_lights
    cfg.validate()

    eff_duration = float(duration if duration is not None else cfg.total_seconds)
    t_clamped = max(0.0, min(float(t), eff_duration))

    # If caller explicitly passed a classic 2.5D prepared_foliage layer (and didn't request volumetric_3d via settings),
    # honor classic_25d contract seamlessly; otherwise dispatch strictly on cfg.render_mode.
    if prepared_foliage is not None and settings is None:
        return render_classic_25d_frame(
            t_clamped, width, height, eff_duration, cfg, scene=scene, prepared_foliage=prepared_foliage
        )

    if cfg.render_mode == "classic_25d":
        return render_classic_25d_frame(
            t_clamped, width, height, eff_duration, cfg, scene=scene, prepared_foliage=prepared_foliage
        )

    # Volumetric 3D path: align volumetric counts if a custom-count classic Scene was passed without settings
    if scene is not None and settings is None:
        cfg.light_count = len(scene.lights)
        cfg.ornament_count = len(scene.ornaments)
        cfg.snow_count = len(scene.snow)
        if len(scene.foliage) >= 1800:
            cfg.foliage_count = min(250000, len(scene.foliage))
        else:
            cfg.foliage_count = 1800

    vol_scene = create_volumetric_scene(cfg)
    return render_volumetric_frame(t_clamped, width, height, eff_duration, cfg, vol_scene)


def render_poster(
    output: str | Path,
    width: int = 1080,
    height: int = 1920,
    time: float | None = None,
    seed: int = 20261206,
    settings: SceneSettings | None = None,
) -> Path:
    """Render a high-resolution PNG poster."""
    cfg = copy(settings) if settings is not None else SceneSettings(seed=seed)
    cfg.validate()
    t = time if time is not None else cfg.total_seconds
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)

    if cfg.render_mode == "classic_25d":
        scene = create_scene(cfg.seed, settings=cfg)
        foliage = prepare_foliage_layer(scene, width, height, cfg)
        image = render_frame(t, width, height, cfg.total_seconds, scene=scene, prepared_foliage=foliage, settings=cfg)
    else:
        create_volumetric_scene(cfg)
        image = render_frame(t, width, height, cfg.total_seconds, settings=cfg)

    image.save(path, format="PNG", optimize=True)
    return path


def render_video(
    output: str | Path,
    width: int = 720,
    height: int = 1280,
    fps: int = 18,
    duration: float | None = None,
    seed: int = 20261206,
    crf: int = 18,
    settings: SceneSettings | None = None,
    preset_name: str = "veryfast",
) -> Path:
    """Stream parallel-rendered RGB frames directly into FFmpeg stdin without temporary files."""
    ffmpeg = _locate_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não foi encontrado. Instale-o e adicione-o ao PATH.")
    if width % 2 or height % 2:
        raise ValueError("Largura e altura devem ser pares para H.264.")
    if not 6 <= fps <= 60:
        raise ValueError("FPS deve estar entre 6 e 60.")

    cfg = copy(settings) if settings is not None else SceneSettings(seed=seed)
    if duration is not None:
        cfg.total_seconds = duration
    cfg.validate()
    eff_duration = float(cfg.total_seconds)

    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)

    if cfg.render_mode == "classic_25d":
        scene = create_scene(cfg.seed, settings=cfg)
        foliage = prepare_foliage_layer(scene, width, height, cfg)

        def _frame_fn(idx: int) -> Image.Image:
            return render_classic_25d_frame(idx / fps, width, height, eff_duration, cfg, scene=scene, prepared_foliage=foliage)
    else:
        vol_scene = create_volumetric_scene(cfg)

        def _frame_fn(idx: int) -> Image.Image:
            return render_volumetric_frame(idx / fps, width, height, eff_duration, cfg, vol_scene)

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", preset_name,
        "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        total = max(1, round(fps * eff_duration))
        if proc.stdin is None:
            raise RuntimeError("Não foi possível abrir entrada do FFmpeg.")
        for raw_rgb in render_frames_parallel(total, _frame_fn):
            proc.stdin.write(raw_rgb)
        proc.stdin.close()
        error = proc.stderr.read() if proc.stderr else b""
        code = proc.wait()
        if code:
            raise RuntimeError(f"FFmpeg falhou ({code}): {error.decode('utf-8', 'replace')[-2500:]}")
    except Exception:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        path.unlink(missing_ok=True)
        raise
    return path


def render_contact_sheet(
    output: str | Path,
    frames: int = 9,
    width: int = 360,
    height: int = 640,
    settings: SceneSettings | None = None,
) -> Path:
    """Build a 3xN timeline contact sheet for visual QA and storyboarding."""
    cfg = copy(settings) if settings is not None else SceneSettings()
    cfg.validate()

    thumbs: list[Image.Image] = []
    if cfg.render_mode == "classic_25d":
        scene = create_scene(cfg.seed, settings=cfg)
        foliage = prepare_foliage_layer(scene, width, height, cfg)
        for i in range(frames):
            t = cfg.total_seconds * i / max(1, frames - 1)
            frame = render_frame(t, width, height, cfg.total_seconds, scene=scene, settings=cfg, prepared_foliage=foliage)
            frame.thumbnail((width, height), Image.Resampling.LANCZOS)
            thumbs.append(frame)
    else:
        vol_scene = create_volumetric_scene(cfg)
        for i in range(frames):
            t = cfg.total_seconds * i / max(1, frames - 1)
            frame = render_volumetric_frame(t, width, height, cfg.total_seconds, cfg, vol_scene)
            frame.thumbnail((width, height), Image.Resampling.LANCZOS)
            thumbs.append(frame)

    cols = 3
    rows = math.ceil(len(thumbs) / cols)
    pad = 18
    label_h = 28
    sheet = Image.new("RGB", (cols * width + (cols + 1) * pad, rows * (height + label_h) + (rows + 1) * pad), (7, 12, 26))
    d = ImageDraw.Draw(sheet)
    font = resolve_font(13, mono=True)
    for i, frame in enumerate(thumbs):
        x = pad + (i % cols) * (width + pad)
        y = pad + (i // cols) * (height + label_h + pad)
        sheet.paste(frame, (x, y))
        d.text(
            (x + 4, y + height + 7),
            f"FRAME {i + 1:02d} · {cfg.total_seconds * i / max(1, frames - 1):.2f}s",
            font=font,
            fill=(207, 220, 240),
        )
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, optimize=True)
    return path
