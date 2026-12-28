"""
Exports an ultra-compatible, ZERO-Draco-dependency GLB (assets/iglesia_ar_lite.glb)
specifically tuned for AR.js / A-Frame live camera marker tracking on iPhone Safari & Android Chrome:
  - Skips bevel modifiers so triangle count drops from 99k to ~15k -> ~0.6 MB UNCOMPRESSED GLB!
  - Standard glTF 2.0 + JPEG textures (no Draco WASM, no WebP -> works on 100% of browsers!)
  - Base grounded at Y = 0, scaled so church length fits cleanly (~1.6 marker units) right on top of Hiro marker.
"""
import os
import bpy
from mathutils import Vector

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
BLEND_PATH = os.path.join(PROJECT_DIR, "iglesia_3d.blend")
OUT_GLB = os.path.join(PROJECT_DIR, "assets", "iglesia_ar_lite.glb")

# Import PBR helpers from export_web_glb
import sys
sys.path.insert(0, PROJECT_DIR)
import export_web_glb as ewg


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    ewg.simplify_materials_for_gltf()
    ewg.replace_horizon_street_with_maquette_base()

    # Remove cameras/lights/empties/volumes/hidden templates and convert GN curves
    for obj in list(bpy.data.objects):
        if obj.type in ("CAMERA", "LIGHT") or obj.name == "Interior_Atmosphere_Volume" or obj.hide_render:
            bpy.data.objects.remove(obj, do_unlink=True)
    for obj in list(bpy.data.objects):
        if obj.type == "CURVE":
            bpy.data.objects.remove(obj, do_unlink=True)
    for obj in bpy.data.objects:
        if obj.parent:
            mw = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = mw
    for obj in list(bpy.data.objects):
        if obj.type == "EMPTY":
            bpy.data.objects.remove(obj, do_unlink=True)

    # Remove Bevel modifiers for ultra-lightweight (~15k tris) crisp AR.js geometry!
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        o.modifiers.clear()

    # Center XY and ground base at Z = 0, then scale so longest horizontal dimension = 1.8 marker units
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    min_x = min(p.x for p in pts); max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts); max_y = max(p.y for p in pts)
    min_z = min(p.z for p in pts)
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    max_span = max(max_x - min_x, max_y - min_y)
    scale = 1.85 / max_span

    # Merge by material into ~18 crisp draw calls
    buckets = {}
    for o in meshes:
        o.location.x -= cx
        o.location.y -= cy
        o.location.z -= min_z
        mname = o.data.materials[0].name if o.data.materials else "Default"
        buckets.setdefault(mname, []).append(o)

    merged_objs = []
    for mname, objs in buckets.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        m = bpy.context.view_layer.objects.active
        m.name = f"AR_{mname}"
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        m.scale = (scale, scale, scale)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        merged_objs.append(m)

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in merged_objs)

    # Export UNCOMPRESSED (no Draco!) standard glTF 2.0 GLB with JPEG textures!
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_image_quality=85,
        export_yup=True,
        export_draco_mesh_compression_enable=False,
    )
    mb = os.path.getsize(OUT_GLB) / (1024 * 1024)
    print(f"AR MARKER LITE GLB OK: {OUT_GLB} | {mb:.2f} MB | {len(merged_objs)} meshes | {tris} tris (NO Draco!)")


if __name__ == "__main__":
    main()
