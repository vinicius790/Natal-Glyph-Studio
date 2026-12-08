"""Centralized color systems. All colors are authored for Natal Glyph Studio."""
from __future__ import annotations

PALETTES: dict[str, dict[str, tuple[int, int, int]]] = {
    "classic": {
        "sky_top": (3, 6, 20), "sky_mid": (10, 18, 39), "sky_low": (24, 39, 65),
        "foliage_dark": (9, 48, 31), "foliage": (18, 93, 48), "foliage_light": (63, 146, 77),
        "foliage_snow": (172, 204, 195), "bulb": (255, 215, 129), "bulb_hot": (255, 245, 204),
        "red": (190, 28, 46), "gold": (226, 174, 62), "silver": (205, 218, 235),
        "snow": (209, 225, 248), "ground": (31, 47, 77), "moon": (248, 238, 213),
        "aurora": (64, 159, 152), "cabin": (53, 36, 37), "trunk": (92, 58, 36),
    },
    "aurora": {
        "sky_top": (2, 9, 28), "sky_mid": (6, 29, 54), "sky_low": (16, 48, 75),
        "foliage_dark": (7, 45, 45), "foliage": (13, 105, 89), "foliage_light": (73, 177, 139),
        "foliage_snow": (171, 218, 212), "bulb": (149, 243, 217), "bulb_hot": (230, 255, 240),
        "red": (224, 73, 97), "gold": (245, 202, 111), "silver": (195, 235, 239),
        "snow": (201, 232, 248), "ground": (20, 50, 76), "moon": (222, 244, 244),
        "aurora": (65, 220, 176), "cabin": (40, 49, 57), "trunk": (78, 56, 44),
    },
    "candy": {
        "sky_top": (17, 4, 25), "sky_mid": (35, 12, 42), "sky_low": (63, 25, 53),
        "foliage_dark": (39, 26, 51), "foliage": (89, 49, 99), "foliage_light": (159, 94, 139),
        "foliage_snow": (221, 197, 226), "bulb": (255, 169, 197), "bulb_hot": (255, 238, 233),
        "red": (232, 62, 110), "gold": (255, 204, 115), "silver": (229, 210, 238),
        "snow": (245, 221, 244), "ground": (58, 38, 75), "moon": (255, 225, 222),
        "aurora": (208, 112, 195), "cabin": (63, 35, 53), "trunk": (94, 54, 68),
    },
    "ice": {
        "sky_top": (3, 9, 25), "sky_mid": (10, 28, 58), "sky_low": (24, 61, 97),
        "foliage_dark": (11, 45, 68), "foliage": (27, 91, 132), "foliage_light": (93, 165, 196),
        "foliage_snow": (210, 237, 249), "bulb": (167, 222, 255), "bulb_hot": (242, 252, 255),
        "red": (178, 54, 78), "gold": (205, 225, 241), "silver": (210, 233, 249),
        "snow": (222, 242, 255), "ground": (27, 52, 85), "moon": (225, 243, 255),
        "aurora": (84, 176, 237), "cabin": (39, 49, 68), "trunk": (74, 64, 68),
    },
    "evergreen": {
        "sky_top": (5, 9, 19), "sky_mid": (12, 24, 31), "sky_low": (25, 43, 45),
        "foliage_dark": (5, 39, 23), "foliage": (12, 76, 38), "foliage_light": (44, 123, 62),
        "foliage_snow": (145, 183, 157), "bulb": (255, 192, 102), "bulb_hot": (255, 238, 189),
        "red": (160, 29, 35), "gold": (187, 136, 45), "silver": (177, 195, 185),
        "snow": (187, 205, 212), "ground": (23, 39, 47), "moon": (234, 224, 196),
        "aurora": (74, 141, 104), "cabin": (42, 35, 25), "trunk": (82, 51, 29),
    },
    "codedreams": {
        "sky_top": (6, 9, 22), "sky_mid": (14, 22, 46), "sky_low": (26, 37, 68),
        "foliage_dark": (11, 56, 31), "foliage": (28, 116, 58), "foliage_light": (88, 188, 104),
        "foliage_snow": (186, 220, 208), "bulb": (255, 222, 138), "bulb_hot": (255, 249, 216),
        "red": (208, 34, 48), "gold": (242, 188, 72), "silver": (218, 228, 242),
        "snow": (220, 232, 248), "ground": (34, 46, 74), "moon": (246, 238, 218),
        "aurora": (78, 156, 178), "cabin": (52, 38, 38), "trunk": (86, 54, 31),
    },
    "studio": {
        "sky_top": (12, 10, 14), "sky_mid": (24, 19, 26), "sky_low": (42, 33, 38),
        "foliage_dark": (8, 46, 26), "foliage": (22, 102, 52), "foliage_light": (78, 166, 92),
        "foliage_snow": (215, 222, 216), "bulb": (255, 214, 135), "bulb_hot": (255, 248, 224),
        "red": (198, 28, 42), "gold": (244, 194, 84), "silver": (232, 236, 242),
        "snow": (240, 238, 236), "ground": (38, 34, 40), "moon": (255, 241, 216),
        "aurora": (196, 146, 88), "cabin": (64, 44, 36), "trunk": (98, 62, 38),
    },
    "crystal": {
        "sky_top": (2, 6, 18), "sky_mid": (7, 20, 46), "sky_low": (16, 44, 82),
        "foliage_dark": (9, 38, 62), "foliage": (22, 82, 126), "foliage_light": (106, 188, 228),
        "foliage_snow": (228, 246, 255), "bulb": (182, 234, 255), "bulb_hot": (248, 254, 255),
        "red": (152, 84, 198), "gold": (196, 228, 255), "silver": (232, 246, 255),
        "snow": (235, 248, 255), "ground": (20, 42, 74), "moon": (238, 248, 255),
        "aurora": (96, 204, 255), "cabin": (34, 46, 68), "trunk": (66, 68, 82),
    },
}


def get_palette(name: str) -> dict[str, tuple[int, int, int]]:
    return PALETTES.get(name, PALETTES["classic"])
