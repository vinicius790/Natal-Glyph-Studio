"""Run inside Blender: import a generated GLB and save a production-ready .blend scene.

Configures:
  1. 4K OpenEXR HDRI World lighting (`ShaderNodeTexEnvironment` -> `ShaderNodeBackground`
     mixed via `ShaderNodeLightPath` `Is Camera Ray` so ornaments & star topper reflect rich
     warm studio highlights while the camera sees a deep nocturnal sky).
  2. Smooth photographic Depth of Field (`dof.use_dof = True`) on the imported main camera.
  3. Built-in Blender Compositor bloom (`CompositorNodeGlare` set to `FOG_GLOW`) across
     Blender 3.6, 4.x and 5.x node trees.

Usage (Windows / Linux / macOS):
  blender --background --python tools/blender/import_glb_to_blend.py -- input.glb output.blend [--hdri path/to/map.exr]
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import bpy  # type: ignore[import-not-found]


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HDRI = PROJECT_ROOT / "assets" / "hdri" / "christmas_photo_studio_01_4k.exr"


def _parse_args(argv: list[str]) -> argparse.Namespace:
    raw = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser(
        prog="import_glb_to_blend.py",
        description="Import a Natal Glyph Studio GLB into a configured cinematic .blend file.",
    )
    parser.add_argument("source", type=Path, help="Caminho do arquivo .glb de entrada")
    parser.add_argument("target", type=Path, help="Caminho do arquivo .blend de saída")
    parser.add_argument(
        "--hdri",
        type=Path,
        default=None,
        help="Mapa HDRI OpenEXR opcional (usa assets/hdri/christmas_photo_studio_01_4k.exr automaticamente se existir)",
    )
    if len(raw) < 2:
        raise SystemExit("Uso: import_glb_to_blend.py -- entrada.glb saida.blend [--hdri caminho.exr]")
    return parser.parse_args(raw)


def _configure_world_hdri(scene: bpy.types.Scene, hdri_path: Path | None) -> None:
    world = scene.world or bpy.data.worlds.new("NatalGlyphWorld")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    out_node = nodes.new(type="ShaderNodeOutputWorld")
    out_node.location = (520, 0)

    night_bg = nodes.new(type="ShaderNodeBackground")
    night_bg.name = "Nocturnal_Camera_Sky"
    night_bg.location = (60, -120)
    night_bg.inputs["Color"].default_value = (0.010, 0.018, 0.044, 1.0)
    night_bg.inputs["Strength"].default_value = 0.85

    if hdri_path is not None and hdri_path.is_file():
        tex_coord = nodes.new(type="ShaderNodeTexCoord")
        tex_coord.location = (-620, 140)

        env_tex = nodes.new(type="ShaderNodeTexEnvironment")
        env_tex.name = "Studio_4K_HDRI"
        env_tex.location = (-360, 140)
        env_tex.image = bpy.data.images.load(str(hdri_path), check_existing=True)

        hdri_bg = nodes.new(type="ShaderNodeBackground")
        hdri_bg.name = "IBL_PBR_Reflections"
        hdri_bg.location = (-60, 140)
        hdri_bg.inputs["Strength"].default_value = 1.15

        light_path = nodes.new(type="ShaderNodeLightPath")
        light_path.location = (-60, 360)

        mix_shader = nodes.new(type="ShaderNodeMixShader")
        mix_shader.location = (290, 40)

        links.new(tex_coord.outputs["Generated"], env_tex.inputs["Vector"])
        links.new(env_tex.outputs["Color"], hdri_bg.inputs["Color"])
        # Factor = Is Camera Ray -> Slot 1 (HDRI IBL for glossy/diffuse bounces), Slot 2 (dark night sky for camera)
        links.new(light_path.outputs["Is Camera Ray"], mix_shader.inputs["Fac"])
        links.new(hdri_bg.outputs["Background"], mix_shader.inputs[1])
        links.new(night_bg.outputs["Background"], mix_shader.inputs[2])
        links.new(mix_shader.outputs["Shader"], out_node.inputs["Surface"])
    else:
        links.new(night_bg.outputs["Background"], out_node.inputs["Surface"])


def _configure_camera_dof(scene: bpy.types.Scene) -> None:
    cam_obj = scene.camera
    if cam_obj is None:
        for obj in scene.objects:
            if obj.type == "CAMERA":
                cam_obj = obj
                scene.camera = obj
                break
    if cam_obj is None or cam_obj.data is None:
        return

    cam_data = cam_obj.data
    cam_data.dof.use_dof = True
    # Focus smoothly on the center of the Christmas tree (~10.8m away from [0, 3.15, 10.8])
    cam_data.dof.focus_distance = 10.8
    cam_data.dof.aperture_fstop = 2.8
    if hasattr(cam_data.dof, "aperture_blades"):
        cam_data.dof.aperture_blades = 7


def _configure_compositor_bloom(scene: bpy.types.Scene) -> None:
    scene.use_nodes = True
    tree = getattr(scene, "node_tree", None)
    if tree is None and hasattr(scene, "compositing_node_group"):
        if scene.compositing_node_group is None:
            scene.compositing_node_group = bpy.data.node_groups.new("NatalGlyphCompositor", "CompositorNodeTree")
        tree = scene.compositing_node_group
    if tree is None:
        return

    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    rl_node = nodes.new(type="CompositorNodeRLayers")
    rl_node.location = (-320, 0)

    glare_node = nodes.new(type="CompositorNodeGlare")
    glare_node.name = "Cinematic_Fog_Glow"
    glare_node.location = (0, 0)
    if hasattr(glare_node, "glare_type"):
        glare_node.glare_type = "FOG_GLOW"
    if hasattr(glare_node, "quality"):
        glare_node.quality = "HIGH"
    if hasattr(glare_node, "threshold"):
        glare_node.threshold = 0.82
    if hasattr(glare_node, "size"):
        glare_node.size = 7
    # Blender 4.2+ socket-driven Glare node compatibility
    for sock_name, val in (("Type", "FOG_GLOW"), ("Threshold", 0.82), ("Size", 0.55), ("Strength", 0.75)):
        if sock_name in glare_node.inputs:
            try:
                glare_node.inputs[sock_name].default_value = val
            except Exception:
                pass

    comp_node = nodes.new(type="CompositorNodeComposite")
    comp_node.location = (320, 0)

    links.new(rl_node.outputs["Image"], glare_node.inputs["Image"])
    links.new(glare_node.outputs["Image"], comp_node.inputs["Image"])


def main() -> None:
    opts = _parse_args(sys.argv)
    source = opts.source.resolve()
    target = opts.target.resolve()
    if not source.is_file():
        raise SystemExit(f"Arquivo GLB não encontrado: {source}")

    hdri_path: Path | None = None
    if opts.hdri is not None:
        resolved_hdri = opts.hdri.resolve()
        if not resolved_hdri.is_file():
            raise SystemExit(f"Arquivo HDRI OpenEXR não encontrado: {resolved_hdri}")
        hdri_path = resolved_hdri
    elif DEFAULT_HDRI.is_file():
        hdri_path = DEFAULT_HDRI.resolve()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))

    scene = bpy.context.scene
    engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"

    _configure_world_hdri(scene, hdri_path)
    _configure_camera_dof(scene)
    _configure_compositor_bloom(scene)

    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    hdri_msg = f" (HDRI: {hdri_path.name})" if hdri_path else ""
    print(f"Cena Blender salva: {target}{hdri_msg}")


if __name__ == "__main__":
    main()
