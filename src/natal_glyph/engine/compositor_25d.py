"""Classic 2.5D layered Pillow compositor preserved with 100% fidelity."""
from __future__ import annotations

import math
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ..core.palette import get_palette
from ..core.settings import SceneSettings
from ..scene import Scene, create_scene
from .atlas import resolve_font
from .hud_reel import draw_hud_and_code_overlay


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _smooth(v: float) -> float:
    v = _clamp(v)
    return v * v * (3.0 - 2.0 * v)


def _project(x: float, y: float, z: float, w: int, h: int, cfg: SceneSettings) -> tuple[float, float, float]:
    c, s = math.cos(cfg.camera_yaw), math.sin(cfg.camera_yaw)
    rx, rz = x * c - z * s, x * s + z * c
    perspective = 6.9 / max(4.1, 7.0 - rz)
    zoom = cfg.camera_zoom
    sx = w * 0.5 + rx * w * 0.238 * perspective * zoom
    sy = h * 0.805 - y * h * 0.158 * perspective * zoom - rz * h * 0.010
    return sx, sy, perspective


def _gradient(w: int, h: int, cfg: SceneSettings) -> Image.Image:
    import numpy as np

    p = get_palette(cfg.palette)
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    stops = np.array([p["sky_top"], p["sky_mid"], p["sky_low"]], dtype=np.float32)
    top_mid = np.clip(y * 2, 0, 1)
    mid_low = np.clip((y - 0.5) * 2, 0, 1)
    upper = stops[0] * (1 - top_mid) + stops[1] * top_mid
    arr = np.where(y < 0.5, upper, stops[1] * (1 - mid_low) + stops[2] * mid_low)
    arr = np.repeat(arr, w, axis=1)
    yy, xx = np.mgrid[0:h, 0:w]
    vignette = np.clip(1 - (((xx - w * 0.5) / (w * 0.73)) ** 2 + ((yy - h * 0.44) / (h * 0.83)) ** 2) * 0.24, 0.56, 1)
    arr *= vignette[..., None]
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255)), "RGB")


def _radial_glow(
    size: tuple[int, int],
    specs: list[tuple[float, float, float, tuple[int, int, int], int]],
    blur: float,
) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x, y, r, color, a in specs:
        r = max(1.0, r)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(*color, a))
    return layer.filter(ImageFilter.GaussianBlur(max(1.0, blur)))


def _draw_aurora(image: Image.Image, scene: Scene, t: float, cfg: SceneSettings) -> None:
    if not cfg.show_aurora:
        return
    w, h = image.size
    p = get_palette(cfg.palette)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for start, vertical, thick, phase in scene.aurora:
        pts = []
        for j in range(31):
            x = (j / 30) * w
            wave = math.sin(j * 0.21 + phase + t * 0.23) * thick * h * 0.26 + math.sin(j * 0.08 + phase * 2 + t * 0.11) * thick * h * 0.22
            y = (vertical + wave / h) * h + math.sin(t * 0.14 + phase) * h * 0.006
            pts.append((x, y))
        color = (*p["aurora"], int(15 + 22 * math.sin(phase + t * 0.1) ** 2))
        d.line(pts, fill=color, width=max(2, int(h * thick * 0.30)), joint="curve")
        d.line([(x, y + h * thick * 0.11) for x, y in pts], fill=(*p["aurora"], 13), width=max(1, int(h * thick * 0.10)))
    layer = layer.filter(ImageFilter.GaussianBlur(max(9, int(w * 0.035))))
    image.paste(layer, (0, 0), layer)


def _draw_background(
    image: Image.Image, scene: Scene, t: float, cfg: SceneSettings
) -> list[tuple[float, float, float, tuple[int, int, int], int]]:
    w, h = image.size
    p = get_palette(cfg.palette)
    glow: list[tuple[float, float, float, tuple[int, int, int], int]] = []
    _draw_aurora(image, scene, t, cfg)
    d = ImageDraw.Draw(image, "RGBA")
    if cfg.show_moon:
        mx, my, mr = w * 0.805, h * 0.185, w * 0.047
        glow.append((mx, my, mr * 3.1, p["moon"], 33))
        moon = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        md = ImageDraw.Draw(moon)
        md.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(*p["moon"], 255), outline=(255, 255, 244, 190), width=max(1, w // 700))
        maria = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        rd = ImageDraw.Draw(maria)
        base = p["moon"]
        tones = [
            tuple(int(c * 0.925) for c in base),
            tuple(int(c * 0.955) for c in base),
            tuple(int(c * 0.90) for c in base),
        ]
        patches = [
            (-0.34, 0.20, 0.21, 0.13, 0),
            (0.23, -0.31, 0.15, 0.10, 1),
            (0.18, 0.38, 0.24, 0.11, 2),
            (-0.12, -0.43, 0.10, 0.08, 1),
            (-0.40, -0.16, 0.09, 0.16, 2),
        ]
        for ox, oy, rx, ry, tone in patches:
            px, py = mx + ox * mr, my + oy * mr
            rd.ellipse((px - rx * mr, py - ry * mr, px + rx * mr, py + ry * mr), fill=(*tones[tone], 245))
        crater_x, crater_y = mx - 0.23 * mr, my + 0.39 * mr
        rd.ellipse((crater_x - mr * 0.075, crater_y - mr * 0.055, crater_x + mr * 0.075, crater_y + mr * 0.055), outline=(255, 252, 236, 95), width=max(1, w // 1000))
        maria.putalpha(ImageChops.multiply(maria.getchannel("A"), moon.getchannel("A")))
        moon.alpha_composite(maria)
        image.paste(moon.convert("RGB"), (0, 0), moon.getchannel("A"))
    d = ImageDraw.Draw(image, "RGBA")
    for i, (rx, ry, strength, phase) in enumerate(scene.stars):
        x, y = rx * w, ry * h * 0.69
        pulse = 0.52 + 0.48 * math.sin(t * 1.25 + phase)
        r = max(0.7, (0.65 + strength * 1.2) * w / 900)
        alpha = int((65 + 160 * strength) * pulse)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(204, 221, 255, alpha))
        if strength > 0.92 and i % 5 == 0:
            d.line((x - r * 3, y, x + r * 3, y), fill=(226, 237, 255, alpha // 2), width=max(1, w // 1100))
            d.line((x, y - r * 3, x, y + r * 3), fill=(226, 237, 255, alpha // 2), width=max(1, w // 1100))
    if cfg.show_forest:
        for depth_layer in range(3):
            factor = 0.66 + depth_layer * 0.2
            layer_alpha = 80 + depth_layer * 42
            for idx, (xw, hf, wf, depth, phase) in enumerate(scene.forest):
                cx = w * 0.5 + xw * w * 0.19 * factor
                base_y = h * (0.806 - depth * 0.043 + depth_layer * 0.004)
                th = h * (0.095 + hf * 0.108) * factor
                tw = w * (0.014 + wf * 0.024) * factor
                sway = math.sin(t * 0.12 + phase) * w * 0.0012
                pts = [
                    (cx, base_y - th),
                    (cx - tw * 0.19 + sway, base_y - th * 0.69),
                    (cx - tw * 0.63, base_y - th * 0.69),
                    (cx - tw * 0.34 + sway, base_y - th * 0.39),
                    (cx - tw, base_y - th * 0.39),
                    (cx, base_y),
                    (cx + tw, base_y - th * 0.39),
                    (cx + tw * 0.34 + sway, base_y - th * 0.39),
                    (cx + tw * 0.63, base_y - th * 0.69),
                    (cx + tw * 0.19 + sway, base_y - th * 0.69),
                ]
                color = (4 + depth_layer * 2, 10 + depth_layer * 4, 21 + depth_layer * 6, int(layer_alpha + depth * 45))
                d.polygon(pts, fill=color)
                if idx % 7 == 0 and depth_layer == 2:
                    d.line((cx, base_y - th * 0.28, cx, base_y - th * 0.42), fill=(119, 146, 175, 20), width=max(1, w // 900))
    horizon = h * 0.815
    d.polygon([
        (0, horizon - h * 0.04), (w * 0.15, horizon - h * 0.12), (w * 0.28, horizon - h * 0.06),
        (w * 0.43, horizon - h * 0.14), (w * 0.62, horizon - h * 0.055), (w * 0.79, horizon - h * 0.13),
        (w, horizon - h * 0.05), (w, h), (0, h),
    ], fill=(*p["ground"], 255))
    d.ellipse((-w * 0.25, horizon - h * 0.025, w * 1.25, h * 1.08), fill=(p["ground"][0] + 8, p["ground"][1] + 11, p["ground"][2] + 17, 255))
    d.ellipse((-w * 0.16, horizon + h * 0.035, w * 1.16, h * 1.12), fill=(p["snow"][0] // 3, p["snow"][1] // 3, p["snow"][2] // 3, 100))
    mist = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    md = ImageDraw.Draw(mist)
    md.rectangle((0, horizon - h * 0.11, w, horizon + h * 0.045), fill=(*p["snow"], 20))
    mist = mist.filter(ImageFilter.GaussianBlur(max(8, int(h * 0.018))))
    image.paste(mist, (0, 0), mist)
    if cfg.show_cabin:
        cx, base_y = w * 0.105, h * 0.775
        bw, bh = w * 0.092, h * 0.078
        cabin = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cd = ImageDraw.Draw(cabin)
        cd.rectangle((cx - bw * 0.5, base_y - bh * 0.72, cx + bw * 0.5, base_y), fill=(*p["cabin"], 240), outline=(10, 13, 25, 230), width=max(1, w // 700))
        cd.polygon([(cx - bw * 0.62, base_y - bh * 0.68), (cx, base_y - bh * 1.25), (cx + bw * 0.62, base_y - bh * 0.68)], fill=(32, 26, 35, 245))
        cd.rectangle((cx - bw * 0.11, base_y - bh * 0.38, cx + bw * 0.11, base_y), fill=(34, 24, 26, 255))
        for wx in (-0.30, 0.30):
            cd.rectangle((cx + bw * wx - bw * 0.07, base_y - bh * 0.60, cx + bw * wx + bw * 0.07, base_y - bh * 0.37), fill=(255, 192, 104, 230))
            glow.append((cx + bw * wx, base_y - bh * 0.49, bw * 0.25, (255, 177, 86), 45))
        cd.line((cx + bw * 0.28, base_y - bh * 1.08, cx + bw * 0.28, base_y - bh * 1.42), fill=(32, 27, 31, 255), width=max(2, w // 450))
        image.paste(cabin, (0, 0), cabin)
    return glow


def _draw_gift(
    d: ImageDraw.ImageDraw, cx: float, base: float, bw: float, bh: float,
    color: tuple[int, int, int], ribbon: tuple[int, int, int],
) -> None:
    skew = bw * 0.19
    x0, x1 = cx - bw / 2, cx + bw / 2
    y0, y1 = base - bh, base
    top = [(x0, y0 + skew), (cx, y0), (x1, y0 + skew), (cx, y0 + skew * 2)]
    front = [(x0, y0 + skew), (cx, y0 + skew * 2), (cx, y1), (x0, y1 - skew * 0.10)]
    side = [(cx, y0 + skew * 2), (x1, y0 + skew), (x1, y1 - skew * 0.10), (cx, y1)]
    shade = lambda c, k: tuple(max(0, min(255, int(v * k))) for v in c)
    d.polygon(side, fill=shade(color, 0.62), outline=(12, 16, 29, 220))
    d.polygon(front, fill=shade(color, 0.86), outline=(12, 16, 29, 220))
    d.polygon(top, fill=shade(color, 1.16), outline=(255, 245, 221, 75))
    d.line((cx, y0 + skew * 0.82, cx, y1), fill=ribbon, width=max(2, int(bw * 0.075)))
    d.line((x0 + bw * 0.11, y0 + skew * 1.15, x1 - bw * 0.11, y0 + skew * 1.15), fill=ribbon, width=max(2, int(bw * 0.068)))
    d.line((cx - bw * 0.025, y0 + skew * 2, cx - bw * 0.025, y1), fill=tuple(min(255, int(c * 1.16)) for c in ribbon), width=max(1, int(bw * 0.012)))
    lw = max(2, int(bw * 0.042))
    d.ellipse((cx - bw * 0.24, y0 - bh * 0.10, cx - bw * 0.015, y0 + bh * 0.055), outline=ribbon, width=lw)
    d.ellipse((cx + bw * 0.015, y0 - bh * 0.10, cx + bw * 0.24, y0 + bh * 0.055), outline=ribbon, width=lw)
    d.ellipse((cx - bw * 0.045, y0 - bh * 0.025, cx + bw * 0.045, y0 + bh * 0.065), fill=shade(ribbon, 0.92))
    d.polygon([(cx - bw * 0.04, y0 + bh * 0.04), (cx - bw * 0.19, y0 + bh * 0.28), (cx - bw * 0.10, y0 + bh * 0.24)], fill=ribbon)
    d.polygon([(cx + bw * 0.04, y0 + bh * 0.04), (cx + bw * 0.18, y0 + bh * 0.27), (cx + bw * 0.09, y0 + bh * 0.24)], fill=shade(ribbon, 0.82))


def _draw_sleigh(image: Image.Image, t: float, cfg: SceneSettings) -> None:
    if not cfg.show_sleigh:
        return
    w, h = image.size
    d = ImageDraw.Draw(image, "RGBA")
    phase = (t * 0.105) % 1.0
    x = (phase * 1.42 - 0.20) * w
    y = h * (0.265 + 0.018 * math.sin(t * 0.9))
    unit = w * 0.092
    dark = (13, 19, 32, 245)
    red = (151, 31, 47, 250)
    gold = (223, 180, 99, 245)
    for n in range(2):
        ox = x + unit * (0.58 + n * 0.39)
        body_y = y + unit * 0.04
        d.ellipse((ox - unit * 0.25, body_y - unit * 0.17, ox + unit * 0.22, body_y + unit * 0.13), fill=dark)
        d.polygon([(ox + unit * 0.04, body_y - unit * 0.08), (ox + unit * 0.25, body_y - unit * 0.29), (ox + unit * 0.37, body_y - unit * 0.30), (ox + unit * 0.26, body_y - unit * 0.16)], fill=dark)
        d.ellipse((ox + unit * 0.27, body_y - unit * 0.34, ox + unit * 0.41, body_y - unit * 0.19), fill=dark)
        for leg, dx in enumerate((-0.14, 0.08)):
            stride = math.sin(t * 7 + n * 1.7 + leg * 2.1) * unit * 0.12
            d.line((ox + dx * unit, body_y + unit * 0.08, ox + dx * unit + stride, body_y + unit * 0.38), fill=dark, width=max(2, int(unit * 0.045)))
            d.line((ox + dx * unit + stride, body_y + unit * 0.38, ox + dx * unit + stride + unit * 0.08, body_y + unit * 0.49), fill=dark, width=max(2, int(unit * 0.035)))
        d.line((ox + unit * 0.34, body_y - unit * 0.30, ox + unit * 0.33, body_y - unit * 0.53, ox + unit * 0.18, body_y - unit * 0.62), fill=gold, width=max(2, int(unit * 0.035)))
        d.line((ox + unit * 0.33, body_y - unit * 0.48, ox + unit * 0.48, body_y - unit * 0.59), fill=gold, width=max(2, int(unit * 0.03)))
        if n == 0:
            d.ellipse((ox + unit * 0.38, body_y - unit * 0.31, ox + unit * 0.45, body_y - unit * 0.24), fill=(244, 57, 62, 255))
    sx = x - unit * 0.12
    d.line((sx + unit * 0.38, y + unit * 0.01, x + unit * 0.53, y + unit * 0.02, x + unit * 0.65, y - unit * 0.10), fill=gold, width=max(1, int(unit * 0.025)))
    d.polygon([(sx - unit * 0.48, y - unit * 0.14), (sx + unit * 0.38, y - unit * 0.14), (sx + unit * 0.52, y - unit * 0.33), (sx + unit * 0.40, y + unit * 0.01), (sx - unit * 0.43, y + unit * 0.04)], fill=red, outline=gold)
    d.arc((sx - unit * 0.60, y - unit * 0.06, sx + unit * 0.59, y + unit * 0.31), 8, 177, fill=gold, width=max(2, int(unit * 0.04)))
    d.ellipse((sx - unit * 0.03, y - unit * 0.49, sx + unit * 0.25, y - unit * 0.18), fill=red)
    d.ellipse((sx + unit * 0.05, y - unit * 0.61, sx + unit * 0.24, y - unit * 0.43), fill=(224, 197, 168, 250))
    d.polygon([(sx + unit * 0.02, y - unit * 0.57), (sx + unit * 0.27, y - unit * 0.58), (sx + unit * 0.35, y - unit * 0.79), (sx + unit * 0.11, y - unit * 0.73)], fill=(176, 35, 48, 255))
    d.ellipse((sx + unit * 0.30, y - unit * 0.80, sx + unit * 0.39, y - unit * 0.71), fill=(245, 238, 221, 255))
    d.ellipse((sx + unit * 0.06, y - unit * 0.45, sx + unit * 0.24, y - unit * 0.32), fill=(236, 230, 215, 245))
    d.ellipse((sx - unit * 0.25, y - unit * 0.42, sx - unit * 0.02, y - unit * 0.15), fill=(115, 73, 48, 245), outline=gold, width=max(1, int(unit * 0.018)))


def prepare_foliage_layer_25d(
    scene: Scene,
    width: int,
    height: int,
    settings: SceneSettings | None = None,
) -> Image.Image:
    """Pre-rasterize the classic 2.5D glyph canopy."""
    cfg = settings or SceneSettings()
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    base = max(6, int(11 * width / 720))
    font = resolve_font(base, mono=True)
    for leaf in sorted(scene.foliage, key=lambda q: q.z):
        x, y, _ = _project(leaf.x, leaf.y, leaf.z, width, height, cfg)
        try:
            d.text((x, y), leaf.char, font=font, fill=(*leaf.color, 235), anchor="mm")
        except ValueError:
            d.text((x, y), leaf.char, font=font, fill=(*leaf.color, 235))
    return layer


def render_classic_25d_frame(
    t: float,
    width: int,
    height: int,
    duration: float,
    cfg: SceneSettings,
    scene: Scene | None = None,
    prepared_foliage: Image.Image | None = None,
) -> Image.Image:
    """Render a classic 2.5D layered frame in Pillow."""
    scene = scene or create_scene(cfg.seed, settings=cfg)
    image = _gradient(width, height, cfg)
    scale = width / 720.0
    p = get_palette(cfg.palette)
    glow = _draw_background(image, scene, t, cfg)
    _draw_sleigh(image, t, cfg)

    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse((width * 0.19, height * 0.785, width * 0.82, height * 0.855), fill=(2, 5, 12, 130))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(8, int(width * 0.03))))
    image.paste(shadow, (0, 0), shadow)
    d = ImageDraw.Draw(image, "RGBA")

    reveal = _smooth((t - 0.35) / cfg.reveal_seconds)
    tree_h = cfg.tree_height
    reveal_h = tree_h * reveal
    tx, base_y, _ = _project(0, 0.02, -0.04, width, height, cfg)
    _, top_y, _ = _project(0, 0.72, -0.04, width, height, cfg)
    trunk_w = width * 0.034 * cfg.camera_zoom
    if reveal > 0.01:
        visible_top = base_y - (base_y - top_y) * min(1.0, reveal * 7.0)
        d.rounded_rectangle(
            (tx - trunk_w / 2, visible_top, tx + trunk_w / 2, base_y),
            radius=max(2, int(7 * scale)),
            fill=(87, 54, 34, 255),
            outline=(153, 105, 64, 185),
            width=max(1, int(scale)),
        )
        for i in range(4):
            x = tx - trunk_w * 0.30 + i * trunk_w * 0.18
            d.line((x, visible_top + 4 * scale, x, base_y - 4 * scale), fill=(145, 99, 59, 100), width=max(1, int(scale)))

    for b in sorted(scene.branches, key=lambda q: (q.z1 + q.z2) * 0.5):
        if b.y1 > reveal_h + 0.05:
            continue
        x1, y1, _ = _project(b.x1, b.y1, b.z1, width, height, cfg)
        x2, y2, _ = _project(b.x2, b.y2, b.z2, width, height, cfg)
        d.line((x1, y1, x2, y2), fill=(*b.color, 95), width=max(1, int(b.width * scale)))

    foliage_layer = prepared_foliage or prepare_foliage_layer_25d(scene, width, height, cfg)
    cutoff = int(_project(0, reveal_h, 0, width, height, cfg)[1])
    cutoff = max(0, min(height, cutoff))
    if cutoff < height:
        visible = foliage_layer.crop((0, cutoff, width, height))
        image.paste(visible, (0, cutoff), visible.getchannel("A"))

    if cfg.show_snow_on_tree and reveal > 0.92:
        for tier in range(cfg.tree_tiers):
            y = 0.34 + tier * (tree_h - 0.55) / cfg.tree_tiers
            rad = cfg.tree_width * (1 - y / tree_h) * 0.94
            for k in range(5):
                xx = math.cos(k * math.tau / 5 + tier * 0.7) * rad
                zz = math.sin(k * math.tau / 5 + tier * 0.7) * rad * 0.78
                px, py, _ = _project(xx, y, zz, width, height, cfg)
                d.line((px - width * 0.013, py, px + width * 0.018, py - width * 0.003), fill=(*p["snow"], 95), width=max(1, int(scale * 1.5)))

    if 0.02 < reveal < 0.995:
        for j in range(26):
            a = j / 26 * math.tau + t * 0.28
            r = cfg.tree_width * (1 - reveal_h / tree_h)
            x, y, _ = _project(math.cos(a) * r, reveal_h, math.sin(a) * r * 0.8, width, height, cfg)
            glow.append((x, y, 4.2 * scale, (205, 246, 183), 105))

    light_progress = _smooth((t - 1.65) / max(0.8, cfg.reveal_seconds * 0.58))
    if cfg.show_lights and cfg.show_garland and light_progress > 0.015:
        visible_lights = [q for q in scene.lights if q.phase <= light_progress]
        coords = [_project(q.x, q.y, q.z, width, height, cfg)[:2] for q in visible_lights]
        if len(coords) > 1:
            for i in range(len(coords) - 1):
                alpha = 78 if i % 3 else 115
                d.line((coords[i][0], coords[i][1], coords[i + 1][0], coords[i + 1][1]), fill=(*p["gold"], alpha), width=max(1, int(1.2 * scale)))
    if cfg.show_lights and light_progress > 0:
        for lamp in scene.lights:
            if lamp.phase > light_progress:
                continue
            x, y, pr = _project(lamp.x, lamp.y, lamp.z, width, height, cfg)
            pulse = 0.72 + 0.28 * math.sin(t * 3.2 + lamp.phase * math.tau * 3)
            radius = max(1.2, 2.35 * scale * pr * pulse)
            glow.append((x, y, 9.5 * scale * pr, p["bulb"], int(105 * cfg.glow)))
            d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(*p["bulb_hot"], 255), outline=(*p["bulb"], 245), width=max(1, int(scale)))

    ornament_progress = _smooth((t - 2.75) / max(0.7, cfg.reveal_seconds * 0.38))
    if cfg.show_ornaments and ornament_progress > 0:
        count = int(len(scene.ornaments) * ornament_progress)
        for o in scene.ornaments[:count]:
            x, y, pr = _project(o.x, o.y, o.z, width, height, cfg)
            r = max(3.0, o.radius * width * 0.235 * pr)
            pulse = 0.94 + 0.06 * math.sin(t * 2.7 + o.phase)
            r *= pulse
            glow.append((x, y, r * 2.8, o.color, int(100 * cfg.glow)))
            d.line((x, y - r * 1.3, x, y - r * 0.83), fill=(225, 203, 145, 210), width=max(1, int(scale)))
            d.ellipse((x - r * 0.22, y - r * 1.12, x + r * 0.22, y - r * 0.78), fill=(207, 175, 109, 245))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(*o.color, 255), outline=(255, 235, 190, 220), width=max(1, int(scale)))
            d.ellipse((x - r * 0.57, y - r * 0.69, x - r * 0.11, y - r * 0.20), fill=(255, 255, 240, 220))
            d.arc((x - r * 0.77, y - r * 0.78, x + r * 0.76, y + r * 0.76), 205, 305, fill=(255, 255, 255, 170), width=max(1, int(scale)))

    star_progress = _smooth((t - (cfg.reveal_seconds + 0.10)) / 0.8)
    if star_progress > 0:
        sx, sy, _ = _project(0, tree_h + 0.10, -0.015, width, height, cfg)
        pulse = 0.96 + 0.06 * math.sin(t * 3.8)
        radius = width * 0.028 * (0.28 + 0.72 * star_progress) * pulse
        glow.extend([
            (sx, sy, radius * 3.8, p["gold"], int(56 * cfg.glow)),
            (sx, sy, radius * 1.65, p["bulb_hot"], int(110 * cfg.glow)),
        ])
        for i in range(12):
            ang = i * math.tau / 12 + t * 0.03
            inner = radius * 1.1
            outer = radius * (2.0 if i % 2 == 0 else 1.55)
            d.line((sx + math.cos(ang) * inner, sy + math.sin(ang) * inner, sx + math.cos(ang) * outer, sy + math.sin(ang) * outer), fill=(*p["gold"], int(130 * star_progress)), width=max(1, int(scale)))
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rr = radius if i % 2 == 0 else radius * 0.43
            pts.append((sx + math.cos(ang) * rr, sy + math.sin(ang) * rr))
        d.polygon(pts, fill=(*p["gold"], 255), outline=(255, 250, 218, 255))
        d.ellipse((sx - radius * 0.20, sy - radius * 0.20, sx + radius * 0.20, sy + radius * 0.20), fill=(255, 255, 239, 255))

    gift_progress = _smooth((t - (cfg.reveal_seconds + 0.35)) / 0.65)
    if cfg.show_gifts and gift_progress > 0:
        specs = [
            (-0.92, 0.28, 0.205, 0.54, p["red"], p["gold"]),
            (0.76, 0.22, 0.195, 0.58, p["gold"], p["red"]),
            (0.02, 0.04, 0.245, 0.49, p["silver"], p["red"]),
            (1.11, 0.36, 0.165, 0.40, p["foliage"], p["gold"]),
            (-1.25, 0.40, 0.165, 0.36, p["silver"], p["foliage"]),
        ]
        for i, spec in enumerate(specs):
            if gift_progress < (i + 1) / len(specs) * 0.96:
                continue
            gx, gy, _ = _project(spec[0], 0.045, spec[1], width, height, cfg)
            _draw_gift(d, gx, gy, width * spec[2], height * spec[3] / 6.5, spec[4], spec[5])

    if glow:
        image = Image.alpha_composite(
            image.convert("RGBA"),
            _radial_glow(image.size, glow, max(4, int(width * 0.012 * max(0.25, cfg.glow)))),
        ).convert("RGB")
    d = ImageDraw.Draw(image, "RGBA")

    if cfg.show_snow:
        for f in scene.snow:
            fy = (f.y - t * f.speed * (1.65 + cfg.wind)) % (tree_h + 1.2) - 0.3
            fx = f.x + math.sin(t * 0.55 + f.phase) * f.drift * (1 + cfg.wind)
            x, y, pr = _project(fx, fy, f.z, width, height, cfg)
            r = max(0.7, f.radius * scale * pr * (1 + max(0, f.z) * 0.12))
            alpha = int(95 + 125 * (0.5 + 0.5 * math.sin(t * 1.8 + f.phase)))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(*p["snow"], alpha))
            if r > 1.7:
                d.line((x - r * 1.7, y, x + r * 1.7, y), fill=(*p["snow"], alpha // 2), width=1)

    for i, (rx, ry, sz) in enumerate(scene.ground_sparkles):
        x = rx * width + math.sin(t * 0.22 + i) * width * 0.002
        y = ry * height
        r = sz * scale * (0.55 + 0.45 * math.sin(t * 1.5 + i))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(*p["snow"], int(65 + 90 * (0.5 + 0.5 * math.sin(t + i)))))
    for line in range(5):
        yy = height * (0.855 + line * 0.024)
        d.arc((width * (0.04 + line * 0.025), yy - height * 0.025, width * (0.96 - line * 0.025), yy + height * 0.055), 190, 345, fill=(*p["snow"], 16 + line * 3), width=max(1, int(scale)))

    if cfg.show_title:
        alpha = int(225 * _smooth((t - (cfg.reveal_seconds + 0.9)) / 0.65))
        if alpha:
            title_font = resolve_font(max(16, int(width * 0.038)), mono=False)
            subtitle_font = resolve_font(max(8, int(width * 0.0115)), mono=True)
            rule_y = height * 0.902
            d.line((width * 0.23, rule_y, width * 0.39, rule_y), fill=(*p["gold"], int(alpha * 0.42)), width=max(1, int(scale)))
            d.line((width * 0.61, rule_y, width * 0.77, rule_y), fill=(*p["gold"], int(alpha * 0.42)), width=max(1, int(scale)))
            d.text((width * 0.5, height * 0.914), cfg.title, font=title_font, fill=(255, 239, 201, alpha), anchor="mm", stroke_width=max(0, int(scale)), stroke_fill=(7, 12, 24, 90))
            d.text((width * 0.5, height * 0.944), cfg.subtitle, font=subtitle_font, fill=(190, 207, 231, int(alpha * 0.78)), anchor="mm")

    out = image.convert("RGB")
    if cfg.show_hud or cfg.show_code_panel:
        out = draw_hud_and_code_overlay(out, t, cfg, {
            "points": len(scene.foliage) + len(scene.lights) + len(scene.ornaments),
            "glyphs": len(scene.foliage),
            "halos": len(glow),
        })
    return out
