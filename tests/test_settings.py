import json
import pytest
from natal_glyph.core.settings import PRESET_NAMES, SceneSettings, preset


def test_all_presets_are_valid_and_distinct():
    names = PRESET_NAMES
    configs = [preset(name) for name in names]
    assert all(c.validate() is c for c in configs)
    assert len({c.palette for c in configs}) == 8
    assert len(configs) == 16
    assert preset("cinematic").show_sleigh is True
    assert preset("codedreams").render_mode == "volumetric_3d"


def test_config_round_trip(tmp_path):
    config = preset("aurora")
    path = config.save(tmp_path / "scene.json")
    restored = SceneSettings.load(path)
    assert restored.to_dict() == config.to_dict()


def test_unknown_config_keys_are_rejected():
    with pytest.raises(ValueError, match="desconhecidos"):
        SceneSettings.from_dict({"palette": "classic", "glowww": 1.0})


def test_invalid_ranges_are_rejected():
    with pytest.raises(ValueError, match="tree_tiers"):
        SceneSettings(tree_tiers=30).validate()


def test_invalid_duration_relationship_is_rejected():
    with pytest.raises(ValueError, match="menor"):
        SceneSettings(reveal_seconds=10, total_seconds=5).validate()


def test_config_rejects_wrong_numeric_types():
    with pytest.raises(ValueError, match="tree_tiers.*inteiro"):
        SceneSettings(tree_tiers=9.5).validate()
    with pytest.raises(ValueError, match="tree_height.*numérico"):
        SceneSettings(tree_height="4.5").validate()
    with pytest.raises(ValueError, match="seed.*inteiro"):
        SceneSettings(seed=True).validate()


def test_config_rejects_non_boolean_visibility_flags():
    with pytest.raises(ValueError, match="show_snow.*verdadeiro ou falso"):
        SceneSettings(show_snow="false").validate()


def test_config_rejects_non_object_json_payloads():
    with pytest.raises(ValueError, match="objeto"):
        SceneSettings.from_dict([{"palette": "classic"}])
