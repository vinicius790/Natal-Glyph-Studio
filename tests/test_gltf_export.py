import json
import struct
from pathlib import Path

from natal_glyph.core.settings import SceneSettings, PRESET_NAMES, preset
from natal_glyph.io.gltf import export_scene_glb, export_scene_gltf


def small_scene():
    return SceneSettings(
        foliage_count=1800, light_count=24, ornament_count=8,
        snow_count=12, star_count=20, forest_count=4, tree_tiers=5,
    )


def parse_glb(path: Path):
    blob=path.read_bytes()
    magic,version,total=struct.unpack_from("<4sII",blob,0)
    assert magic==b"glTF" and version==2 and total==len(blob)
    json_length,json_type=struct.unpack_from("<I4s",blob,12)
    assert json_type==b"JSON"
    document=json.loads(blob[20:20+json_length])
    bin_offset=20+json_length
    bin_length,bin_type=struct.unpack_from("<I4s",blob,bin_offset)
    assert bin_type==b"BIN\0"
    return document,blob[bin_offset+8:bin_offset+8+bin_length]


def test_glb_is_a_self_contained_animated_gltf(tmp_path):
    output=export_scene_glb(tmp_path/"scene.glb",small_scene())
    doc,binary=parse_glb(output)
    assert doc["asset"]["version"]=="2.0"
    assert doc["asset"]["generator"]=="Natal Glyph Studio 20.0.0"
    assert len(doc["meshes"])>=10
    assert len(doc["materials"])>=10
    assert doc["animations"][0]["name"]=="Topper_Spin_And_Twinkle"
    assert "KHR_lights_punctual" in doc["extensionsUsed"]
    assert "KHR_materials_emissive_strength" in doc["extensionsUsed"]
    assert doc["buffers"][0]["byteLength"]<=len(binary)
    for mesh in doc["meshes"]:
        primitive=mesh["primitives"][0]
        assert "POSITION" in primitive["attributes"]
        assert "NORMAL" in primitive["attributes"]
        assert "indices" in primitive


def test_gltf_json_and_external_buffer_round_trip(tmp_path):
    path,buffer=export_scene_gltf(tmp_path/"scene.gltf",small_scene())
    doc=json.loads(path.read_text(encoding="utf-8"))
    assert doc["buffers"][0]["uri"]==buffer.name
    assert doc["buffers"][0]["byteLength"]==buffer.stat().st_size
    assert len(doc["nodes"])>=12


def test_sixteen_art_directions_are_valid_and_unique():
    configs=[preset(name) for name in PRESET_NAMES]
    assert len(configs)==16
    assert all(config.validate() is config for config in configs)
    assert len({(c.palette,c.tree_shape,c.ornament_count,c.light_count,c.snow_count) for c in configs})>=14
    assert preset("winter_market").show_sleigh
    assert preset("royal").ornament_count>preset("classic").ornament_count
