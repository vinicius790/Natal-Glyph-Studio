"""Validated, serializable scene settings for Natal Glyph Studio 20.0."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import json
import math
from pathlib import Path
from typing import Any


PRESET_NAMES = (
    "classic", "aurora", "candy", "ice", "evergreen", "cinematic",
    "midnight", "nordic", "royal", "ember", "starlight", "winter_market",
    "codedreams", "ascii_pure", "studio_hdri", "crystal_fractal",
)
PALETTES = ("classic", "aurora", "candy", "ice", "evergreen", "codedreams", "studio", "crystal")
TREE_SHAPES = ("classic", "slim", "full", "layered")
RENDER_MODES = ("volumetric_3d", "classic_25d")
ASPECTS = {"vertical": (9, 16), "square": (1, 1), "landscape": (16, 9)}


@dataclass(slots=True)
class SceneSettings:
    """A complete, deterministic design brief shared across Python, Web and 3D exporters."""

    seed: int = 20261206
    palette: str = "classic"
    tree_shape: str = "full"
    render_mode: str = "volumetric_3d"
    tree_height: float = 4.55
    tree_width: float = 1.72
    tree_tiers: int = 9
    foliage_count: int = 16800
    light_count: int = 280
    ornament_count: int = 54
    snow_count: int = 230
    star_count: int = 150
    forest_count: int = 46
    crystal_count: int = 18
    wind: float = 0.24
    glow: float = 1.0
    bloom_strength: float = 1.05
    dof_strength: float = 0.16
    snow_accumulation: float = 0.32
    camera_yaw: float = -0.06
    camera_pitch: float = 0.08
    camera_orbit_speed: float = 0.20
    camera_zoom: float = 1.0
    reveal_seconds: float = 4.1
    total_seconds: float = 9.0
    title: str = "MERRY CHRISTMAS"
    subtitle: str = "A WINTER GLYPH EXPERIENCE"
    show_snow: bool = True
    show_lights: bool = True
    show_ornaments: bool = True
    show_moon: bool = True
    show_forest: bool = True
    show_aurora: bool = True
    show_cabin: bool = True
    show_gifts: bool = True
    show_sleigh: bool = False
    show_title: bool = True
    show_snow_on_tree: bool = True
    show_garland: bool = True
    show_snowman: bool = False
    show_crystals: bool = True
    show_hud: bool = False
    show_code_panel: bool = False
    seamless_loop: bool = True
    hdri_lighting: bool = False

    def validate(self) -> "SceneSettings":
        """Validate types and ranges before geometry or rendering consumes values."""
        if not isinstance(self.seed, int) or isinstance(self.seed, bool):
            raise ValueError("seed precisa ser um número inteiro.")
        if not isinstance(self.palette, str) or self.palette not in PALETTES:
            raise ValueError(f"Paleta inválida: {self.palette}. Opções: {', '.join(PALETTES)}")
        if not isinstance(self.tree_shape, str) or self.tree_shape not in TREE_SHAPES:
            raise ValueError(f"Formato inválido: {self.tree_shape}. Opções: {', '.join(TREE_SHAPES)}")
        if not isinstance(self.render_mode, str) or self.render_mode not in RENDER_MODES:
            raise ValueError(f"Modo de render inválido: {self.render_mode}. Opções: {', '.join(RENDER_MODES)}")
        ranges = {
            "tree_height": (2.8, 6.2),
            "tree_width": (0.9, 2.6),
            "wind": (0.0, 2.0),
            "glow": (0.0, 2.5),
            "bloom_strength": (0.0, 2.5),
            "dof_strength": (0.0, 1.0),
            "snow_accumulation": (0.0, 1.0),
            "camera_yaw": (-3.2, 3.2),
            "camera_pitch": (-0.5, 0.65),
            "camera_orbit_speed": (-2.0, 2.0),
            "camera_zoom": (0.72, 1.45),
            "reveal_seconds": (1.0, 18.0),
            "total_seconds": (2.0, 30.0),
        }
        for key, (low, high) in ranges.items():
            value = getattr(self, key)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{key} precisa ser numérico.")
            value = float(value)
            if not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"{key} precisa estar entre {low} e {high}.")
            setattr(self, key, value)
        integer_ranges = {
            "tree_tiers": (4, 18),
            "foliage_count": (1800, 250000),
            "light_count": (0, 1800),
            "ornament_count": (0, 260),
            "snow_count": (0, 2400),
            "star_count": (0, 1200),
            "forest_count": (0, 160),
            "crystal_count": (0, 160),
        }
        for key, (low, high) in integer_ranges.items():
            value = getattr(self, key)
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"{key} precisa ser um número inteiro.")
            if not low <= value <= high:
                raise ValueError(f"{key} precisa estar entre {low} e {high}.")
        if self.total_seconds < self.reveal_seconds:
            raise ValueError("total_seconds não pode ser menor que reveal_seconds.")
        for key in ("title", "subtitle"):
            value = getattr(self, key)
            if not isinstance(value, str):
                raise ValueError(f"{key} precisa ser texto.")
            if len(value) > 64:
                raise ValueError(f"{key} pode conter no máximo 64 caracteres.")
        boolean_fields = (
            "show_snow", "show_lights", "show_ornaments", "show_moon",
            "show_forest", "show_aurora", "show_cabin", "show_gifts",
            "show_sleigh", "show_title", "show_snow_on_tree", "show_garland",
            "show_snowman", "show_crystals", "show_hud", "show_code_panel",
            "seamless_loop", "hdri_lighting",
        )
        for key in boolean_fields:
            if not isinstance(getattr(self, key), bool):
                raise ValueError(f"{key} precisa ser verdadeiro ou falso.")
        return self

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path

    @classmethod
    def migrate(cls, data: dict[str, Any]) -> "SceneSettings":
        """Migrate legacy browser or v1/v2/v10 JSON dictionaries into canonical v20 settings."""
        if not isinstance(data, dict):
            raise ValueError("A configuração JSON precisa ser um objeto.")
        valid = {f.name for f in fields(cls)}
        if set(data).issubset(valid):
            return cls.from_dict(data)
        mapped: dict[str, Any] = {}
        alias_map = {
            "shape": ("tree_shape", lambda v: str(v)),
            "density": ("foliage_count", lambda v: max(1800, round(16800 * float(v) / 100.0))),
            "tiers": ("tree_tiers", lambda v: int(v)),
            "width": ("tree_width", lambda v: float(v) / 100.0 if float(v) > 10 else float(v)),
            "ornaments": ("ornament_count", lambda v: int(v)),
            "lights": ("light_count", lambda v: int(v)),
            "snow": ("snow_count", lambda v: int(v)),
            "forest": ("forest_count", lambda v: int(v)),
            "yaw": ("camera_yaw", lambda v: float(v) * math.pi / 180.0 if abs(float(v)) > 3.2 else float(v)),
            "zoom": ("camera_zoom", lambda v: float(v) / 100.0 if float(v) > 5 else float(v)),
            "reveal": ("reveal_seconds", lambda v: float(v)),
            "duration": ("total_seconds", lambda v: float(v)),
            "snowOn": ("show_snow", bool),
            "forestOn": ("show_forest", bool),
            "treeSnow": ("show_snow_on_tree", bool),
            "moon": ("show_moon", bool),
            "aurora": ("show_aurora", bool),
            "cabin": ("show_cabin", bool),
            "sleigh": ("show_sleigh", bool),
            "gifts": ("show_gifts", bool),
            "garland": ("show_garland", bool),
            "showTitle": ("show_title", bool),
        }
        ignored_ui_only = {"speed", "quality", "aspect", "pulse", "titleScale"}
        unknown: list[str] = []
        for k, v in data.items():
            if k in valid:
                if k == "glow" and isinstance(v, (int, float)) and v > 2.5:
                    mapped[k] = float(v) / 100.0
                elif k == "wind" and isinstance(v, (int, float)) and v > 2.0:
                    mapped[k] = float(v) / 50.0
                else:
                    mapped[k] = v
            elif k in alias_map:
                target, fn = alias_map[k]
                mapped.setdefault(target, fn(v))
            elif k in ignored_ui_only:
                continue
            else:
                unknown.append(k)
        if unknown:
            raise ValueError("Parâmetros desconhecidos: " + ", ".join(sorted(unknown)))
        return cls.from_dict(mapped)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SceneSettings":
        if not isinstance(data, dict):
            raise ValueError("A configuração JSON precisa ser um objeto.")
        valid = {f.name for f in fields(cls)}
        unknown = sorted(set(data) - valid)
        if unknown:
            raise ValueError("Parâmetros desconhecidos: " + ", ".join(unknown))
        return cls(**data).validate()

    @classmethod
    def load(cls, path: str | Path) -> "SceneSettings":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def preset(name: str) -> SceneSettings:
    """Return one of the 16 curated built-in art directions."""
    base = SceneSettings()
    variants: dict[str, dict[str, Any]] = {
        "classic": {
            "palette": "classic", "tree_shape": "full", "glow": 1.05,
        },
        "aurora": {
            "palette": "aurora", "tree_shape": "layered",
            "show_aurora": True, "glow": 1.25, "snow_count": 280,
        },
        "candy": {
            "palette": "candy", "tree_shape": "full",
            "ornament_count": 72, "light_count": 320,
        },
        "ice": {
            "palette": "ice", "tree_shape": "slim",
            "show_snow_on_tree": True, "snow_count": 340, "glow": 1.35, "crystal_count": 34,
        },
        "evergreen": {
            "palette": "evergreen", "tree_shape": "classic",
            "tree_width": 1.82, "tree_tiers": 10, "foliage_count": 20500,
        },
        "cinematic": {
            "palette": "classic", "tree_shape": "full",
            "show_cabin": True, "show_sleigh": True, "show_aurora": True, "show_snowman": True,
            "forest_count": 64, "snow_count": 350, "total_seconds": 12.0,
        },
        "midnight": {
            "palette": "ice", "tree_shape": "slim", "tree_width": 1.42,
            "tree_tiers": 12, "foliage_count": 22400, "light_count": 420,
            "ornament_count": 28, "show_moon": False, "show_aurora": True,
            "star_count": 320, "glow": 1.65,
        },
        "nordic": {
            "palette": "evergreen", "tree_shape": "classic", "tree_width": 1.58,
            "tree_tiers": 8, "foliage_count": 15000, "light_count": 190,
            "ornament_count": 24, "snow_count": 460, "forest_count": 88,
            "show_aurora": False, "show_cabin": True, "glow": 0.82,
        },
        "royal": {
            "palette": "classic", "tree_shape": "full", "tree_width": 2.05,
            "tree_tiers": 10, "foliage_count": 23600, "light_count": 380,
            "ornament_count": 112, "snow_count": 120, "show_aurora": False,
            "glow": 1.38, "title": "A ROYAL CHRISTMAS",
        },
        "ember": {
            "palette": "evergreen", "tree_shape": "layered", "tree_tiers": 12,
            "foliage_count": 20500, "light_count": 330, "ornament_count": 88,
            "glow": 1.72, "show_moon": True, "show_aurora": False,
            "title": "EMBER & EVERGREEN",
        },
        "starlight": {
            "palette": "aurora", "tree_shape": "slim", "tree_width": 1.48,
            "tree_tiers": 13, "foliage_count": 24500, "light_count": 520,
            "ornament_count": 42, "star_count": 420, "snow_count": 300,
            "show_aurora": True, "glow": 1.82, "title": "A NIGHT OF STARS",
        },
        "winter_market": {
            "palette": "classic", "tree_shape": "full", "tree_width": 1.94,
            "tree_tiers": 9, "foliage_count": 19200, "light_count": 300,
            "ornament_count": 68, "snow_count": 520, "forest_count": 110,
            "show_cabin": True, "show_sleigh": True, "show_aurora": True, "show_snowman": True,
            "total_seconds": 14.0, "reveal_seconds": 5.0, "title": "WINTER VILLAGE",
        },
        "codedreams": {
            "palette": "codedreams", "tree_shape": "layered", "render_mode": "volumetric_3d",
            "tree_height": 4.85, "tree_width": 1.92, "tree_tiers": 15,
            "foliage_count": 48000, "light_count": 460, "ornament_count": 68,
            "snow_count": 420, "star_count": 220, "forest_count": 78, "crystal_count": 24,
            "glow": 1.45, "bloom_strength": 1.35, "dof_strength": 0.24,
            "camera_orbit_speed": 0.28, "show_aurora": False, "show_moon": False,
            "show_cabin": False, "show_gifts": True, "total_seconds": 16.0,
            "reveal_seconds": 6.2, "title": "MERRY CHRISTMAS",
            "subtitle": "VOLUMETRIC 3D GLYPH COMPOSITION",
        },
        "ascii_pure": {
            "palette": "classic", "tree_shape": "classic", "render_mode": "volumetric_3d",
            "tree_tiers": 11, "foliage_count": 28000, "light_count": 310,
            "ornament_count": 48, "snow_count": 180, "star_count": 280, "forest_count": 0,
            "crystal_count": 0, "glow": 0.65, "bloom_strength": 0.35, "dof_strength": 0.0,
            "show_moon": False, "show_aurora": False, "show_cabin": False,
            "show_crystals": False, "camera_orbit_speed": 0.36,
            "title": "NOITE DE NATAL", "subtitle": "PURE MONOSPACE GLYPH EDITION",
        },
        "studio_hdri": {
            "palette": "studio", "tree_shape": "full", "render_mode": "volumetric_3d",
            "tree_tiers": 13, "foliage_count": 38000, "light_count": 390,
            "ornament_count": 92, "snow_count": 160, "forest_count": 32,
            "glow": 1.42, "bloom_strength": 1.4, "dof_strength": 0.32,
            "hdri_lighting": True, "show_moon": False, "show_aurora": False, "show_cabin": False,
            "title": "STUDIO EDITION", "subtitle": "4K EXR HDRI ILLUMINATED SCENE",
        },
        "crystal_fractal": {
            "palette": "crystal", "tree_shape": "slim", "render_mode": "volumetric_3d",
            "tree_tiers": 12, "tree_width": 1.54, "foliage_count": 32000,
            "light_count": 410, "ornament_count": 56, "snow_count": 480,
            "crystal_count": 64, "glow": 1.55, "bloom_strength": 1.3,
            "snow_accumulation": 0.65, "show_crystals": True, "show_aurora": True,
            "title": "KOCH CRYSTAL WINTER", "subtitle": "FRACTAL SNOW & GLACIAL GLYPHS",
        },
    }
    if name not in variants:
        raise ValueError(f"Preset desconhecido: {name}. Opções: {', '.join(variants)}")
    data = base.to_dict()
    data.update(variants[name])
    return SceneSettings.from_dict(data)
