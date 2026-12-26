"""
Exports AR-optimized tabletop maquette assets (scale 1:65 -> ~0.95 m long, base resting at Y=0):
  - assets/iglesia_ar.glb  (Android ARCore Scene Viewer & WebXR, Draco-compressed)
  - assets/iglesia_ar.usdz (iPhone/iPad native Apple ARKit Quick Look)
"""
import os
import bpy
from mathutils import Vector

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
SRC_GLB = os.path.join(PROJECT_DIR, "assets", "iglesia.glb")
AR_GLB = os.path.join(PROJECT_DIR, "assets", "iglesia_ar.glb")
AR_USDZ = os.path.join(PROJECT_DIR, "assets", "iglesia_ar.usdz")

AR_SCALE = 1.0 / 65.0  # 59m church -> ~0.91 m tabletop maquette (~0.64 m tall with plinth + cross)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC_GLB)

    # Measure world bounding box of imported meshes (Blender Z-up!)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    pts = []
    for o in meshes:
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    min_x = min(p.x for p in pts); max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts); max_y = max(p.y for p in pts)
    min_z = min(p.z for p in pts); max_z = max(p.z for p in pts)
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5

    # Create root parent to center XY and ground base cleanly at Z = 0, scaled to tabletop AR maquette!
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        # Clear any glTF parent empty while keeping world transform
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

    # Verify final AR physical size in meters
    pts2 = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    sx = max(p.x for p in pts2) - min(p.x for p in pts2)
    sy = max(p.y for p in pts2) - min(p.y for p in pts2)
    sz = max(p.z for p in pts2) - min(p.z for p in pts2)
    z0 = min(p.z for p in pts2)
    print(f"AR MAQUETTE SIZE: {sx:.3f}m x {sy:.3f}m x {sz:.3f}m (base Z={z0:.4f}m)")

    # 1. Export Android / WebXR AR GLB (Draco compressed)
    bpy.ops.export_scene.gltf(
        filepath=AR_GLB,
        export_format="GLB",
        export_apply=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=85,
        export_yup=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    print(f"Exported AR GLB: {AR_GLB} ({os.path.getsize(AR_GLB)/(1024*1024):.2f} MB)")

    # 2. Export iPhone / iPad Native ARKit USDZ
    bpy.ops.wm.usd_export(
        filepath=AR_USDZ,
        export_materials=True,
        generate_preview_surface=True,
        use_instancing=False,
        relative_paths=True,
    )
    print(f"Exported AR USDZ: {AR_USDZ} ({os.path.getsize(AR_USDZ)/(1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
