from pathlib import Path

from natal_glyph.cli import main


def test_cli_config_export(tmp_path):
    output = tmp_path / "preset.json"
    assert main(["config", "aurora", "--output", str(output)]) == 0
    assert output.exists()


def test_cli_check(capsys):
    assert main(["check"]) == 0
    text = capsys.readouterr().out
    assert '"status": "ok"' in text
    assert '"branch_segments"' in text


def test_cli_pointcloud_export(tmp_path):
    output = tmp_path / "scene.ply"
    assert main(["pointcloud", "--preset", "classic", "--output", str(output)]) == 0
    content = output.read_text(encoding="ascii")
    assert content.startswith("ply\nformat ascii 1.0\n")
    assert "element vertex " in content and "element edge " in content
    assert "comment Coordinates are in scene units" in content


def test_cli_lists_glb_and_gltf_exports():
    from natal_glyph.cli import _parser
    commands = _parser()._subparsers._group_actions[0].choices
    assert "export-glb" in commands
    assert "export-gltf" in commands



def test_cli_defaults_write_into_build_workspace():
    from natal_glyph.cli import _parser

    parser = _parser()
    commands = parser._subparsers._group_actions[0].choices
    assert commands["poster"].get_default("output") == "build/output/poster-4k.png"
    assert commands["video"].get_default("output") == "build/output/natal-glyph-master.mp4"
    assert commands["pointcloud"].get_default("output") == "build/output/scene-classic.ply"
    assert commands["config"].get_default("output") == "configs/custom/scene.json"


def test_manifest_skips_self_and_volatile_report(tmp_path):
    import json

    from natal_glyph.io.manifest import write_manifest

    release = tmp_path / "docs" / "release"
    release.mkdir(parents=True)
    (tmp_path / "README.md").write_text("readme", encoding="utf-8")
    (release / "VALIDATION_REPORT.json").write_text("volatile", encoding="utf-8")
    custom = tmp_path / "configs" / "custom"
    custom.mkdir(parents=True)
    (custom / "personal-scene.json").write_text("{\"private\": true}", encoding="utf-8")
    target = release / "FILE_MANIFEST.json"

    write_manifest(tmp_path, target)
    payload = json.loads(target.read_text(encoding="utf-8"))
    paths = {row["path"] for row in payload["files"]}
    assert "README.md" in paths
    assert "docs/release/VALIDATION_REPORT.json" not in paths
    assert "docs/release/FILE_MANIFEST.json" not in paths
    assert "configs/custom/personal-scene.json" not in paths


def test_release_file_filter_excludes_personal_and_sensitive_files(tmp_path):
    import importlib.util

    source = Path(__file__).resolve().parents[1] / "tools" / "release" / "build_release.py"
    spec = importlib.util.spec_from_file_location("natal_release_builder", source)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    (tmp_path / "README.md").write_text("public", encoding="utf-8")
    custom = tmp_path / "configs" / "custom"
    custom.mkdir(parents=True)
    (custom / "README.md").write_text("custom config guide", encoding="utf-8")
    (custom / "private.json").write_text("{\\\"secret\\\": true}", encoding="utf-8")
    (tmp_path / ".env.local").write_text("TOKEN=private", encoding="utf-8")
    (tmp_path / "cert.pem").write_text("private key material", encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "module.py").write_text("VALUE = 1", encoding="utf-8")
    (tmp_path / "build").mkdir()
    (tmp_path / "build" / "temporary.png").write_bytes(b"temp")

    selected = {path.relative_to(tmp_path).as_posix() for path in module._included_files(tmp_path)}
    assert "README.md" in selected
    assert "configs/custom/README.md" in selected
    assert "src/module.py" in selected
    assert "configs/custom/private.json" not in selected
    assert ".env.local" not in selected
    assert "cert.pem" not in selected
    assert "build/temporary.png" not in selected
