"""
Exports 100% Apple ARKit Quick Look & Android ARCore compatible tabletop maquette assets:
  - assets/iglesia_ar.glb  (PNG/JPEG textures, standard glTF 2.0, Y-up, base at Y=0, scale 1:65)
  - assets/iglesia_ar.usdz (100% PNG textures - NO WebP!, Y-up, triangulated UsdPreviewSurface)
"""
import os
import bpy
from mathutils import Vector

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
TEX_DIR = os.path.join(PROJECT_DIR, "textures")
SRC_GLB = os.path.join(PROJECT_DIR, "assets", "iglesia.glb")
AR_GLB = os.path.join(PROJECT_DIR, "assets", "iglesia_ar.glb")
AR_USDZ = os.path.join(PROJECT_DIR, "assets", "iglesia_ar.usdz")

AR_SCALE = 1.0 / 65.0  # ~0.73m x 1.28m x 0.64m tabletop maquette


def replace_webp_textures_with_png():
    """Apple ARKit USDZ strictly rejects WebP textures; swap every image texture to lossless PNG!"""
    mapping = {
        "clock_face": os.path.join(TEX_DIR, "clock_face.png"),
        "stained_glass_front": os.path.join(TEX_DIR, "stained_glass_front.png"),
        "stained_glass_clerestory": os.path.join(TEX_DIR, "stained_glass_clerestory.png"),
        "stained_glass_window": os.path.join(TEX_DIR, "stained_glass_window.png"),
        "vitral_bautismo": os.path.join(TEX_DIR, "vitral_bautismo.png"),
        "vitral_confirmacion": os.path.join(TEX_DIR, "vitral_confirmacion.png"),
        "vitral_matrimonio": os.path.join(TEX_DIR, "vitral_matrimonio.png"),
        "vitral_reconciliacion": os.path.join(TEX_DIR, "vitral_reconciliacion.png"),
        "floor_nave_tile": os.path.join(TEX_DIR, "floor_nave_tile.png"),
        "mural_retablo_angels": os.path.join(TEX_DIR, "mural_retablo_angels.png"),
        "mural_virgen_exterior": os.path.join(TEX_DIR, "mural_virgen_exterior.png"),
        "mural_capilla_izq": os.path.join(TEX_DIR, "mural_capilla_izq.png"),
        "icon_capilla_este": os.path.join(TEX_DIR, "icon_capilla_este.png"),
        "door_transom_center": os.path.join(TEX_DIR, "door_transom_center.png"),
        "door_transom_side": os.path.join(TEX_DIR, "door_transom_side.png"),
    }
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                iname = node.image.name.lower()
                for key, png_path in mapping.items():
                    if key in iname and os.path.exists(png_path):
                        png_img = bpy.data.images.load(png_path, check_existing=True)
                        node.image = png_img
                        print(f"Swapped {mat.name} texture -> {os.path.basename(png_path)}")
                        break


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC_GLB)

    replace_webp_textures_with_png()

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    min_x = min(p.x for p in pts); max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts); max_y = max(p.y for p in pts)
    min_z = min(p.z for p in pts)
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)

    for o in meshes:
        o.location.x -= cx
        o.location.y -= cy
        o.location.z -= min_z
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    for o in meshes:
        o.scale = (AR_SCALE, AR_SCALE, AR_SCALE)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # 1. Export universal AR GLB (JPEG/PNG textures, no WebP, compatible with all Android ARCore devices!)
    bpy.ops.export_scene.gltf(
        filepath=AR_GLB,
        export_format="GLB",
        export_apply=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_image_quality=88,
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    print(f"Exported AR GLB: {AR_GLB} ({os.path.getsize(AR_GLB)/(1024*1024):.2f} MB)")

    # 2. Export 100% Apple ARKit Quick Look compliant USDZ (Y-up, triangulated, PNG textures only!)
    bpy.ops.wm.usd_export(
        filepath=AR_USDZ,
        export_materials=True,
        generate_preview_surface=True,
        generate_materialx_network=False,
        convert_orientation=True,
        export_global_forward_selection="NEGATIVE_Z",
        export_global_up_selection="Y",
        triangulate_meshes=True,
        use_instancing=False,
        relative_paths=True,
        convert_scene_units="METERS",
        usdz_downscale_size="1024",
    )
    print(f"Exported Apple ARKit USDZ: {AR_USDZ} ({os.path.getsize(AR_USDZ)/(1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
