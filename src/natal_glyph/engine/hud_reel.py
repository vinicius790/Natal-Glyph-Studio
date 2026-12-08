"""Minimalist @CODEBLOOM.PY telemetry HUD and @CODEDREAMSART live Python code drawer overlays."""
from __future__ import annotations

from typing import Any
from PIL import Image, ImageDraw

from ..core.palette import get_palette
from ..core.settings import SceneSettings
from .atlas import resolve_font

_CODE_STAGES: tuple[tuple[float, str, tuple[tuple[str, str], ...]], ...] = (
    (0.0, "# STAGE 01 · DUAL-RNG & BOTANICAL SPINE", (
        ("kw", "rng = DualRNG.from_seed(cfg.seed)"),
        ("fn", "spine_y = y0 - droop * u**1.45 + lift * u**3.2"),
        ("cm", "# paired lateral sprigs + directional needles"),
        ("st", "glyphs.splat(NEEDLES, cue=CUE_GROW)"),
    )),
    (0.32, "# STAGE 02 · CATENARY GARLAND & BAUBLES", (
        ("kw", "drape = 4.0 * swag * (1.0 - swag)"),
        ("fn", "helix = wrap_spiral(turns=tiers*0.72, drape=drape)"),
        ("st", "ornaments.scatter(fibonacci_sphere(34), CUE_POP)"),
        ("cm", "# warm emissive bulbs + specular glint halos"),
    )),
    (0.68, "# STAGE 03 · 10-FACET TOPPER & KOCH CRYSTALS", (
        ("kw", "star = pyramidal_star(facets=10, cue=CUE_STREAM)"),
        ("fn", "crystals = koch_snowflake(order=2) | dendritic_6()"),
        ("st", "hdr = apply_optical_bloom(zbuf_canvas, pyramid=(2,4,8))"),
        ("cm", "# 360° seamless orbit · volumetric microglyph HDR"),
    )),
)


def draw_hud_and_code_overlay(
    image: Image.Image,
    t: float,
    cfg: SceneSettings,
    stats: dict[str, Any],
) -> Image.Image:
    """Draw optional lateral @CODEBLOOM.PY HUD telemetry and/or bottom @CODEDREAMSART code drawer."""
    if not cfg.show_hud and not cfg.show_code_panel:
        return image

    w, h = image.size
    scale = max(0.65, w / 720.0)
    pal = get_palette(cfg.palette)
    accent = pal["gold"]
    cyan = pal["aurora"]

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_sm = resolve_font(max(9, int(round(11 * scale))), mono=True)
    font_hd = resolve_font(max(10, int(round(12 * scale))), mono=True)

    # 1. Minimalist lateral HUD (@CODEBLOOM.PY style)
    if cfg.show_hud:
        pad_x = int(20 * scale)
        pad_y = int(22 * scale)
        box_w = int(198 * scale)
        row_h = int(18 * scale)
        rows = [
            ("POINTS", f"{int(stats.get('points', 0)):,}"),
            ("GLYPHS", f"{int(stats.get('glyphs', 0)):,}"),
            ("HALOS", f"{int(stats.get('halos', 0)):,}"),
            ("MODE", cfg.render_mode.upper()[:10]),
            ("WIND", f"{cfg.wind:0.2f} m/s"),
            ("BLOOM", f"{cfg.bloom_strength:0.2f} HDR"),
            ("FRAME", f"{int(stats.get('frame', round(t * 24))):04d} · {t:0.2f}s"),
            ("SEED", str(cfg.seed)),
        ]
        box_h = int(38 * scale) + len(rows) * row_h

        draw.rounded_rectangle(
            (pad_x, pad_y, pad_x + box_w, pad_y + box_h),
            radius=max(4, int(8 * scale)),
            fill=(6, 11, 22, 168),
            outline=(*accent, 120),
            width=1,
        )
        draw.text(
            (pad_x + int(12 * scale), pad_y + int(10 * scale)),
            "NATAL.GLYPH // TELEMETRY",
            font=font_hd,
            fill=(*accent, 235),
        )
        sep_y = pad_y + int(27 * scale)
        draw.line((pad_x + int(10 * scale), sep_y, pad_x + box_w - int(10 * scale), sep_y), fill=(*accent, 75), width=1)

        for idx, (label, val) in enumerate(rows):
            ry = pad_y + int(33 * scale) + idx * row_h
            draw.text((pad_x + int(12 * scale), ry), label, font=font_sm, fill=(148, 170, 200, 210))
            draw.text((pad_x + box_w - int(12 * scale), ry), val, font=font_sm, fill=(235, 244, 255, 240), anchor="ra")

    # 2. Bottom synchronized Python code drawer (@CODEDREAMSART style)
    if cfg.show_code_panel:
        progress = min(1.0, max(0.0, t / max(0.5, cfg.reveal_seconds * 1.15)))
        active_stage = _CODE_STAGES[0]
        for threshold, header, lines in _CODE_STAGES:
            if progress >= threshold:
                active_stage = (threshold, header, lines)

        margin = int(20 * scale)
        panel_h = int(112 * scale)
        y_top = h - margin - panel_h - (int(78 * scale) if cfg.show_title else 0)
        y_bot = y_top + panel_h

        draw.rounded_rectangle(
            (margin, y_top, w - margin, y_bot),
            radius=max(5, int(9 * scale)),
            fill=(5, 9, 19, 184),
            outline=(*cyan, 115),
            width=1,
        )
        # Window traffic-light dots + active stage header
        dot_y = y_top + int(14 * scale)
        for di, dcol in enumerate(((224, 82, 99), (235, 190, 92), (88, 208, 152))):
            dx = margin + int((14 + di * 12) * scale)
            r = max(2, int(3.2 * scale))
            draw.ellipse((dx - r, dot_y - r, dx + r, dot_y + r), fill=(*dcol, 215))

        draw.text(
            (margin + int(56 * scale), y_top + int(8 * scale)),
            active_stage[1],
            font=font_sm,
            fill=(*accent, 230),
        )

        color_map = {
            "kw": (130, 214, 255, 240),
            "fn": (255, 224, 150, 240),
            "st": (146, 238, 186, 240),
            "cm": (132, 152, 182, 195),
        }
        line_step = int(18 * scale)
        # Typewriter character reveal synchronized with t
        visible_chars = max(12, int((t * 42.0) % 220) + 28)
        budget = visible_chars
        for li, (kind, code_line) in enumerate(active_stage[2]):
            if budget <= 0:
                break
            shown = code_line[:budget]
            budget -= len(shown)
            ly = y_top + int(30 * scale) + li * line_step
            draw.text(
                (margin + int(14 * scale), ly),
                f"{li + 1:02d} │ {shown}",
                font=font_sm,
                fill=color_map.get(kind, (220, 232, 248, 235)),
            )

    combined = Image.alpha_composite(image.convert("RGBA"), overlay)
    return combined.convert("RGB")
