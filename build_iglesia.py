"""
Modular, reproducible Blender 5.2+ architectural generator (v4 — Photo-Matched) for the
Iglesia Matriz de Piñas (El Oro, Ecuador), built from exact CAD dimensions in
ACAD-IGLESIA.dxf + calibrated against 59 real interior & exterior captures
(capturas_iglesia_retorno).

Coordinate system (meters, right-handed Z-up):
  X = 0.00 : Axis A (West / Left outer nave wall)
  X = 4.95 : Axis B (Left inner colonnade / Bell tower right boundary)
  X = 14.24: Axis C (Right inner colonnade)
  X = 19.27: Axis D (East / Right outer nave wall)
  X = 24.81: Axis E (East annex / "casa" & vaulted chapel wing)
  Y = 0.00 : Axis 14 (Front facade / South)
  Y = 59.04: Axis 1  (Rear wall / North)
  Z = 0.00 : Nave floor level (N = +-0.00)

Run headlessly:
  blender --background --factory-startup --python C:\wama\IGLESIA_FF\build_iglesia.py -- --render
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
TEX_DIR = os.path.join(PROJECT_DIR, "textures")
BLEND_OUT = os.path.join(PROJECT_DIR, "iglesia_3d.blend")
RENDER_DIR = os.path.join(PROJECT_DIR, "renders", "v4")
os.makedirs(RENDER_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# ARCHITECTURAL CONSTANTS (from ACAD-IGLESIA.dxf, in meters)
# ---------------------------------------------------------------------------
AXES_X = {
    "A": 0.00,
    "B": 4.95,
    "C": 14.24,
    "D": 19.27,
    "E": 24.81,
}
AXES_Y = {
    14: 0.00,
    13: 3.09,
    12: 6.77,
    11: 8.35,
    10: 13.24,
    9: 18.08,
    8: 23.00,
    7: 27.86,
    6: 32.99,
    5: 37.60,
    4: 42.96,
    3: 48.07,
    2: 53.40,
    1: 59.04,
}

WALL_T = 0.45
NAVE_W = AXES_X["D"]  # 19.27 m
NAVE_LEN = AXES_Y[1]  # 59.04 m
SIDE_ROOF_Z = 6.42
CENTRAL_ROOF_Z = 11.27
CHURCH_CENTER_X = (AXES_X["B"] + AXES_X["C"]) * 0.5  # 9.595 m

# Crossing Dome
DOME_CX = 9.59
DOME_CY = 40.27
DOME_DRUM_Z0 = 11.27
DOME_DRUM_Z1 = 15.17
DOME_TOP_Z = 21.48
DOME_R = 2.82

# Bell Tower
TOWER_CX = 2.65
TOWER_CY = 2.65
TOWER_BASE_Z = 6.52
TOWER_TOP_Z = 31.48
TOWER_CROSS_TOP_Z = 36.14


def street_z_west(y: float) -> float:
    """Sloped sidewalk/street height along West facade (Z=0 is nave floor)."""
    return -2.45 - (max(0.0, y) / 59.04) * 1.58


# ---------------------------------------------------------------------------
# SCENE & GEOMETRY HELPERS
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def get_collection(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col_name: str):
    col = get_collection(col_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def set_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_bevel(obj, width=0.022, segments=2):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32)
    return mod


def make_box(name, center, size, col_name, mat=None, bevel=0.018, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    link_obj(obj, col_name)
    if mat:
        set_mat(obj, mat)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
    return obj


def make_uv_quad(name, p_bl, p_br, p_tr, p_tl, col_name, mat, uv_scale=(1.0, 1.0)):
    """Create a clean UV-mapped quad with exact corner positions (BL, BR, TR, TL)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new(p) for p in (p_bl, p_br, p_tr, p_tl)]
    f = bm.faces.new(vs)
    su, sv = uv_scale
    for loop, uv in zip(f.loops, [(0, 0), (su, 0), (su, sv), (0, sv)]):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_name)
    set_mat(obj, mat)
    return obj


def make_xz_prism(name, pts_xz, y0, y1, col_name, mat=None, bevel=0.02):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for (x, z) in pts_xz]
    back = [bm.verts.new((x, y1, z)) for (x, z) in pts_xz]
    bm.faces.new(front)
    bm.faces.new(back[::-1])
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front[i], back[i], back[j], front[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_name)
    if mat:
        set_mat(obj, mat)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
    return obj


def make_cylinder(name, center, radius, depth, verts, col_name, mat=None, rot=(0, 0, 0), smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=verts,
        radius1=radius, radius2=radius, depth=depth
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    link_obj(obj, col_name)
    if mat:
        set_mat(obj, mat)
    return obj


def make_cone(name, center, r_bot, r_top, depth, verts, col_name, mat=None, rot=(0, 0, 0), smooth=False):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=verts,
        radius1=r_bot, radius2=r_top, depth=depth
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    link_obj(obj, col_name)
    if mat:
        set_mat(obj, mat)
    return obj


# ---------------------------------------------------------------------------
# PHOTOREALISTIC PBR MATERIALS (Photo-Calibrated from 59 Real Captures)
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    def new_mat(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (600, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (260, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m, nt, bsdf

    def add_world_stucco(nt, bsdf, base_rgb, dark_rgb, roughness=0.78, bump_dist=0.007, grime_z_scale=0.18, weather_strength=0.18):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-900, 0)

        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.location = (-600, -220)
        n_fine.inputs["Scale"].default_value = 18.0
        n_fine.inputs["Detail"].default_value = 6.0
        n_fine.inputs["Roughness"].default_value = 0.62
        nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-720, 120)
        mp.inputs["Scale"].default_value = (1.2, 1.2, grime_z_scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        n_streak = nt.nodes.new("ShaderNodeTexNoise")
        n_streak.location = (-500, 120)
        n_streak.inputs["Scale"].default_value = 0.55
        n_streak.inputs["Detail"].default_value = 5.0
        n_streak.inputs["Roughness"].default_value = 0.60
        nt.links.new(mp.outputs["Vector"], n_streak.inputs["Vector"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.location = (-360, 320)
        ao.samples = 2
        ao.inputs["Distance"].default_value = 0.85

        mix_w = nt.nodes.new("ShaderNodeMix")
        mix_w.data_type = "RGBA"
        mix_w.location = (-160, 140)
        mix_w.inputs["A"].default_value = (*base_rgb, 1.0)
        mix_w.inputs["B"].default_value = (*dark_rgb, 1.0)

        math_fac = nt.nodes.new("ShaderNodeMath")
        math_fac.operation = "MULTIPLY"
        math_fac.location = (-320, 120)
        math_fac.inputs[1].default_value = weather_strength
        nt.links.new(n_streak.outputs["Fac"], math_fac.inputs[0])
        nt.links.new(math_fac.outputs["Value"], mix_w.inputs["Factor"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.location = (40, 200)
        mix_ao.inputs["Factor"].default_value = 0.32
        nt.links.new(mix_w.outputs["Result"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.location = (-120, -60)
        mr.inputs["From Min"].default_value = 0.2
        mr.inputs["From Max"].default_value = 0.8
        mr.inputs["To Min"].default_value = max(0.32, roughness - 0.10)
        mr.inputs["To Max"].default_value = min(0.95, roughness + 0.08)
        nt.links.new(n_streak.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (20, -240)
        bump.inputs["Strength"].default_value = 0.20
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    def add_image_mat(name, filename, fallback_rgb=(0.5, 0.5, 0.5), roughness=0.22,
                      emission=0.0, coat=0.0, transmission=0.0):
        m, nt, bsdf = new_mat(name)
        tex_path = os.path.join(TEX_DIR, filename)
        if os.path.exists(tex_path):
            img = bpy.data.images.load(tex_path, check_existing=True)
            img.pack()
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.location = (-240, 120)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            if emission > 0:
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = emission
        else:
            bsdf.inputs["Base Color"].default_value = (*fallback_rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        if coat > 0:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = 0.06
        if transmission > 0:
            bsdf.inputs["Transmission Weight"].default_value = transmission
            bsdf.inputs["IOR"].default_value = 1.52
        return m

    # --- EXTERIOR ARCHITECTURAL MATERIALS (Calibrated to E02-E16) ---
    m, nt, bsdf = new_mat("Mat_White_Concrete")
    add_world_stucco(nt, bsdf, (0.85, 0.86, 0.85), (0.64, 0.65, 0.63), roughness=0.72, bump_dist=0.005, weather_strength=0.16)
    mats["white_concrete"] = m

    # Main front facade pale icy blue-white ceramic mosaic (matches E02, E03, E08!)
    m, nt, bsdf = new_mat("Mat_Facade_BlueGray")
    add_world_stucco(nt, bsdf, (0.68, 0.75, 0.79), (0.50, 0.56, 0.60), roughness=0.68, bump_dist=0.006, grime_z_scale=0.15, weather_strength=0.20)
    mats["facade_stucco"] = m

    # Exterior side walls warm cream/off-white stucco (matches E09, E10, E11!)
    m, nt, bsdf = new_mat("Mat_Exterior_Cream")
    add_world_stucco(nt, bsdf, (0.84, 0.81, 0.75), (0.66, 0.62, 0.56), roughness=0.78, bump_dist=0.008, grime_z_scale=0.14, weather_strength=0.22)
    mats["exterior_cream"] = m

    # Vibrant turquoise-sky dome shell (matches E08, E10, I10!)
    m, nt, bsdf = new_mat("Mat_Dome_Turquoise")
    add_world_stucco(nt, bsdf, (0.09, 0.48, 0.72), (0.05, 0.34, 0.54), roughness=0.42, bump_dist=0.004, weather_strength=0.15)
    mats["dome_turquoise"] = m

    # Signature Piñas sky-blue accent trim (tower louver inner faces, West cornice cap, interior cornice & window jambs!)
    m, nt, bsdf = new_mat("Mat_Sky_Trim")
    add_world_stucco(nt, bsdf, (0.12, 0.56, 0.82), (0.07, 0.40, 0.62), roughness=0.50, bump_dist=0.004, weather_strength=0.12)
    mats["sky_trim"] = m

    # Canopy pale slate-blue soffit (matches E02!)
    m, nt, bsdf = new_mat("Mat_Canopy_Soffit")
    add_world_stucco(nt, bsdf, (0.44, 0.55, 0.60), (0.34, 0.43, 0.48), roughness=0.72, bump_dist=0.005, weather_strength=0.14)
    mats["canopy_soffit"] = m

    # Concrete retaining plinth & sidewalk
    m, nt, bsdf = new_mat("Mat_Concrete_Plinth")
    add_world_stucco(nt, bsdf, (0.58, 0.56, 0.52), (0.38, 0.36, 0.33), roughness=0.86, bump_dist=0.012, weather_strength=0.30)
    mats["concrete_plinth"] = m

    # Front grey stone-paver steps (matches E02, E03, E04!)
    m, nt, bsdf = new_mat("Mat_Stairs_Gray")
    add_world_stucco(nt, bsdf, (0.30, 0.31, 0.32), (0.18, 0.19, 0.20), roughness=0.82, bump_dist=0.012, weather_strength=0.34)
    mats["stairs"] = m

    # Terracotta / maroon mosaic base dado along front piers (matches E02!)
    m, nt, bsdf = new_mat("Mat_Base_Dado")
    add_world_stucco(nt, bsdf, (0.30, 0.12, 0.10), (0.18, 0.06, 0.05), roughness=0.65, bump_dist=0.008, weather_strength=0.22)
    mats["base_dado"] = m

    # Asphalt street
    m, nt, bsdf = new_mat("Mat_Asphalt_Street")
    add_world_stucco(nt, bsdf, (0.09, 0.09, 0.095), (0.045, 0.045, 0.05), roughness=0.90, bump_dist=0.020, grime_z_scale=1.0, weather_strength=0.40)
    mats["asphalt"] = m

    # Dark wrought iron (doors, grilles, tower staircase, mullions)
    m, nt, bsdf = new_mat("Mat_Dark_Iron")
    bsdf.inputs["Base Color"].default_value = (0.042, 0.045, 0.050, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.82
    bsdf.inputs["Roughness"].default_value = 0.35
    mats["dark_iron"] = m

    # Polished stainless-steel handrails (matches E02, E03!)
    m, nt, bsdf = new_mat("Mat_Steel_Railing")
    bsdf.inputs["Base Color"].default_value = (0.64, 0.66, 0.68, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["steel_railing"] = m

    # Silver-white wrought iron reliefs on doors (matches E16, I23!)
    m, nt, bsdf = new_mat("Mat_White_Scrollwork")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.58
    bsdf.inputs["Roughness"].default_value = 0.28
    mats["white_iron"] = m

    # Roof concrete slab
    m, nt, bsdf = new_mat("Mat_Roof_Concrete")
    add_world_stucco(nt, bsdf, (0.50, 0.51, 0.50), (0.34, 0.35, 0.34), roughness=0.88, bump_dist=0.015, grime_z_scale=1.0, weather_strength=0.35)
    mats["roof_concrete"] = m

    # Planter greenery
    m, nt, bsdf = new_mat("Mat_Foliage_Green")
    add_world_stucco(nt, bsdf, (0.10, 0.28, 0.08), (0.05, 0.16, 0.04), roughness=0.65, bump_dist=0.02, grime_z_scale=1.0, weather_strength=0.38)
    mats["foliage"] = m

    # --- INTERIOR ARCHITECTURAL & LITURGICAL MATERIALS (Calibrated to I01-I44) ---
    # Rich varnished mahogany/cedar wood (pointed arch soffits, columns, pews, sanctuary steps, East chapel retablo!)
    m, nt, bsdf = new_mat("Mat_Mahogany_Wood")
    add_world_stucco(nt, bsdf, (0.20, 0.072, 0.030), (0.11, 0.036, 0.014), roughness=0.32, bump_dist=0.003, grime_z_scale=3.0, weather_strength=0.28)
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Coat Roughness"].default_value = 0.16
    mats["wood"] = m

    # Warm cream/peach interior walls & transverse vault ribs (matches I02, I10, I38!)
    m, nt, bsdf = new_mat("Mat_Interior_Cream")
    add_world_stucco(nt, bsdf, (0.82, 0.74, 0.63), (0.72, 0.63, 0.52), roughness=0.76, bump_dist=0.004, weather_strength=0.10)
    mats["interior_cream"] = m

    # Bright ivory-white interior vaults, pilasters, choir, retablo white bodywork
    m, nt, bsdf = new_mat("Mat_Interior_Plaster")
    add_world_stucco(nt, bsdf, (0.90, 0.88, 0.84), (0.80, 0.78, 0.73), roughness=0.72, bump_dist=0.003, weather_strength=0.08)
    mats["interior_plaster"] = m

    # Brushed liturgical gold leaf (Retablo Mayor pinnacles, tracery, crockets, altar crosses!)
    m, nt, bsdf = new_mat("Mat_Gold_Leaf")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.50, 0.10, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["gold"] = m

    # Deep crimson velvet / liturgical carpet (aisle runner, central retablo niche, sede upholstery!)
    m, nt, bsdf = new_mat("Mat_Crimson_Velvet")
    add_world_stucco(nt, bsdf, (0.22, 0.008, 0.012), (0.12, 0.004, 0.006), roughness=0.84, bump_dist=0.004, grime_z_scale=1.5, weather_strength=0.20)
    mats["crimson"] = m

    # Polished cream marble (column plinths, altar colonnettes)
    m, nt, bsdf = new_mat("Mat_Marble_Cream")
    add_world_stucco(nt, bsdf, (0.82, 0.78, 0.72), (0.68, 0.63, 0.56), roughness=0.18, bump_dist=0.002, grime_z_scale=1.0, weather_strength=0.18)
    mats["marble"] = m

    # Dark charcoal marble aisle border & exterior stone plaques (matches I02, E10!)
    m, nt, bsdf = new_mat("Mat_Dark_Marble_Trim")
    add_world_stucco(nt, bsdf, (0.11, 0.13, 0.15), (0.06, 0.07, 0.08), roughness=0.22, bump_dist=0.003, grime_z_scale=1.0, weather_strength=0.25)
    mats["dark_marble"] = m

    # Altar celadon-green ceramic tile base (matches I30!)
    m, nt, bsdf = new_mat("Mat_Altar_GreenTile")
    add_world_stucco(nt, bsdf, (0.50, 0.60, 0.48), (0.40, 0.50, 0.39), roughness=0.26, bump_dist=0.003, weather_strength=0.14)
    mats["altar_green"] = m

    # Crisp white linen altar cloth (matches I30!)
    m, nt, bsdf = new_mat("Mat_Altar_Linen")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.94, 0.92, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    mats["altar_linen"] = m

    # Dark navy padded pew kneelers (matches I02!)
    m, nt, bsdf = new_mat("Mat_Pew_Cushion")
    bsdf.inputs["Base Color"].default_value = (0.05, 0.09, 0.18, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.46
    mats["pew_cushion"] = m

    # East side chapel soft pink-cloud barrel vault plaster (matches I18, I44!)
    m, nt, bsdf = new_mat("Mat_Chapel_Vault_Pink")
    add_world_stucco(nt, bsdf, (0.83, 0.74, 0.72), (0.70, 0.60, 0.59), roughness=0.78, bump_dist=0.004, weather_strength=0.28)
    mats["chapel_vault"] = m

    # Luminous skylight / warm glow oculus
    m, nt, bsdf = new_mat("Mat_Skylight_Glow")
    bsdf.inputs["Base Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.95, 0.97, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 4.5
    bsdf.inputs["Roughness"].default_value = 0.15
    mats["skylight"] = m

    # Warm gold niche glow (inside Retablo Mayor niches!)
    m, nt, bsdf = new_mat("Mat_Niche_Glow")
    bsdf.inputs["Base Color"].default_value = (0.98, 0.90, 0.72, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.86, 0.58, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.45
    mats["niche_glow"] = m

    # Dark glass
    m, nt, bsdf = new_mat("Mat_Dark_Glass")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.06, 0.09, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Transmission Weight"].default_value = 0.55
    bsdf.inputs["IOR"].default_value = 1.52
    mats["dark_glass"] = m

    # --- IMAGE-TEXTURED MATERIALS (All packed PNGs from real photos!) ---
    mats["clock_face"] = add_image_mat("Mat_Clock_Face", "clock_face.png", (0.86, 0.90, 0.92), roughness=0.16, coat=0.80)
    mats["stained_front"] = add_image_mat("Mat_StainedGlass_Front", "stained_glass_front.png", (0.14, 0.24, 0.58), roughness=0.10, emission=0.45, coat=0.85, transmission=0.25)
    mats["stained_clerestory"] = add_image_mat("Mat_StainedGlass_Clerestory", "stained_glass_clerestory.png", (0.82, 0.92, 0.88), roughness=0.14, emission=1.15, coat=0.60, transmission=0.20)

    # Four REAL Sacraments Stained Glass Windows!
    mats["vitral_1"] = add_image_mat("Mat_Vitral_Bautismo", "vitral_bautismo.png", (0.20, 0.42, 0.72), roughness=0.10, emission=1.10, coat=0.75, transmission=0.20)
    mats["vitral_2"] = add_image_mat("Mat_Vitral_Confirmacion", "vitral_confirmacion.png", (0.28, 0.44, 0.76), roughness=0.10, emission=1.10, coat=0.75, transmission=0.20)
    mats["vitral_3"] = add_image_mat("Mat_Vitral_Matrimonio", "vitral_matrimonio.png", (0.26, 0.48, 0.74), roughness=0.10, emission=1.10, coat=0.75, transmission=0.20)
    mats["vitral_4"] = add_image_mat("Mat_Vitral_Reconciliacion", "vitral_reconciliacion.png", (0.24, 0.36, 0.68), roughness=0.10, emission=1.10, coat=0.75, transmission=0.20)
    mats["stained_window"] = mats["vitral_2"]

    # Real Murals, Icons, Floor Tile & Door Transoms!
    mats["floor_nave"] = add_image_mat("Mat_Floor_Nave", "floor_nave_tile.png", (0.82, 0.78, 0.72), roughness=0.20, coat=0.35)
    mats["mural_retablo"] = add_image_mat("Mat_Mural_Retablo", "mural_retablo_angels.png", (0.48, 0.72, 0.88), roughness=0.68, emission=0.12)
    mats["mural_virgen_ext"] = add_image_mat("Mat_Mural_Virgen_Ext", "mural_virgen_exterior.png", (0.76, 0.82, 0.86), roughness=0.38, coat=0.25)
    mats["mural_capilla_izq"] = add_image_mat("Mat_Mural_Capilla_Izq", "mural_capilla_izq.png", (0.68, 0.72, 0.76), roughness=0.32, emission=0.08)
    mats["icon_capilla_este"] = add_image_mat("Mat_Icon_Capilla_Este", "icon_capilla_este.png", (0.74, 0.58, 0.28), roughness=0.30, emission=0.10)
    mats["transom_center"] = add_image_mat("Mat_Door_Transom_Center", "door_transom_center.png", (0.76, 0.78, 0.80), roughness=0.28, emission=0.18)
    mats["transom_side"] = add_image_mat("Mat_Door_Transom_Side", "door_transom_side.png", (0.76, 0.78, 0.80), roughness=0.28, emission=0.15)

    return mats


# ---------------------------------------------------------------------------
# 1. TERRAIN, SLOPED STREET, PLINTH, GREY STONE STAIRS & RAILINGS (E02-E05)
# ---------------------------------------------------------------------------
def build_site_and_access(mats):
    col = "01_Terreno_Accesos"

    # Extended sloped street & surrounding plaza ground
    mesh = bpy.data.meshes.new("Street_Surface")
    bm = bmesh.new()
    xs = [-90.0, -24.0, -4.0, -0.5, 19.8, 35.0, 95.0]
    ys = [-90.0, -24.0, -6.0, 0.0, 15.0, 35.0, 59.04, 120.0]

    def ground_z(x, y):
        y_clamped = max(-10.0, min(65.0, y))
        z_w = street_z_west(max(-6.0, y_clamped))
        if y < 6.0 and x > 0.0:
            slope_e = min(x, 28.0) * 0.11
            return z_w + slope_e * max(0.0, 1.0 - max(0.0, y) / 10.0)
        elif x > 19.5:
            return z_w + 1.8
        return z_w

    grid = [[bm.verts.new((x, y, ground_z(x, y))) for x in xs] for y in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    street = bpy.data.objects.new("Street_Surface", mesh)
    link_obj(street, col)
    set_mat(street, mats["asphalt"])

    # Raised foundation plinth beneath entire church (top cleanly below Z=0.0 so interior tiled floor has zero z-fighting!)
    make_box("Church_Plinth_Main", (NAVE_W * 0.5, NAVE_LEN * 0.5, -2.33), (NAVE_W + 0.9, NAVE_LEN + 0.9, 4.60), col, mats["concrete_plinth"], bevel=0.03)

    # West pedestrian sidewalk/ramp alongside the church
    mesh = bpy.data.meshes.new("West_Sidewalk_Ramp")
    bm = bmesh.new()

    def ramp_z(y):
        return -0.65 - (max(0.0, y) / 59.04) * 2.25

    ny = 12
    v_in_t, v_out_t, v_in_b, v_out_b = [], [], [], []
    for k in range(ny + 1):
        y = -1.2 + (60.7 * k / ny)
        zt = ramp_z(y)
        zb = street_z_west(y) - 0.5
        v_in_t.append(bm.verts.new((-0.35, y, zt)))
        v_out_t.append(bm.verts.new((-2.55, y, zt)))
        v_in_b.append(bm.verts.new((-0.35, y, zb)))
        v_out_b.append(bm.verts.new((-2.55, y, zb)))
    for k in range(ny):
        bm.faces.new([v_out_t[k], v_in_t[k], v_in_t[k + 1], v_out_t[k + 1]])
        bm.faces.new([v_out_b[k], v_out_t[k], v_out_t[k + 1], v_out_b[k + 1]])
    bm.faces.new([v_out_b[0], v_in_b[0], v_in_t[0], v_out_t[0]])
    bm.faces.new([v_in_b[-1], v_out_b[-1], v_out_t[-1], v_in_t[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    ramp_obj = bpy.data.objects.new("West_Sidewalk_Ramp", mesh)
    link_obj(ramp_obj, col)
    set_mat(ramp_obj, mats["concrete_plinth"])

    # Stainless-steel handrail along West sidewalk ramp
    rail_posts = 22
    for k in range(rail_posts + 1):
        y = -0.8 + (59.5 * k / rail_posts)
        zt = ramp_z(y)
        make_cylinder(f"West_Rail_Post_{k}", (-2.42, y, zt + 0.48), 0.025, 0.96, 8, col, mats["steel_railing"])
    for h_off in (0.50, 0.95):
        p0 = Vector((-2.42, -0.8, ramp_z(-0.8) + h_off))
        p1 = Vector((-2.42, 58.7, ramp_z(58.7) + h_off))
        vec = p1 - p0
        ang_x = math.atan2(vec.z, vec.y)
        make_box(f"West_Rail_Bar_{int(h_off*100)}", (p0 + p1) * 0.5, (0.045, vec.length, 0.045), col, mats["steel_railing"], bevel=0.005, rot=(ang_x, 0, 0))

    # Front Porch / Atrium Landing
    make_box("Front_Atrium_Landing", (9.65, -1.60, -2.475), (20.8, 3.20, 4.65), col, mats["concrete_plinth"], bevel=0.02)

    # Maroon/terracotta granite base dado on front piers (matches E02!)
    for di, (dx0, dx1) in enumerate([(-0.42, 1.15), (4.30, 7.35), (11.85, 15.15), (18.30, 19.70)]):
        make_box(f"Front_Base_Dado_{di}", ((dx0 + dx1) * 0.5, -0.04, 0.28), (dx1 - dx0, 0.14, 0.68), col, mats["base_dado"], bevel=0.01)

    # Wide Front Grand Staircase in realistic GREY STONE PAVERS (matches E02, E03, E04!)
    for s in range(8):
        z_top = -0.15 - (s + 1) * 0.1625
        y_c = -3.20 - s * 0.34
        z_bot = -4.20
        h = z_top - z_bot
        make_box(f"Front_Stair_Upper_{s}", (7.6, y_c, z_bot + h * 0.5), (5.6, 0.38, h), col, mats["stairs"], bevel=0.01)
    make_box("Front_Stair_MidLanding", (7.6, -6.9, -2.85), (7.4, 2.3, 2.80), col, mats["stairs"], bevel=0.02)
    for s in range(7):
        z_top = -1.45 - (s + 1) * 0.155
        y_c = -8.15 - s * 0.35
        w = 7.6 + s * 0.35
        z_bot = -4.20
        h = z_top - z_bot
        make_box(f"Front_Stair_Lower_{s}", (7.4, y_c, z_bot + h * 0.5), (w, 0.40, h), col, mats["stairs"], bevel=0.01)

    # East-side Front Staircase (matches E05!)
    for s in range(9):
        z_top = -0.15 - (s + 1) * 0.145
        y_c = -3.20 - s * 0.33
        z_bot = -4.20
        h = z_top - z_bot
        make_box(f"Front_Stair_East_{s}", (14.4, y_c, z_bot + h * 0.5), (4.6, 0.36, h), col, mats["stairs"], bevel=0.01)

    # Decorative Planters with organic shrubs (matches E04/E05!)
    for idx, (px, py, z_top, pw, pd) in enumerate([
        (3.8, -4.4, -0.20, 2.0, 2.4),
        (11.4, -5.2, -0.60, 2.1, 2.6),
    ]):
        z_bot = -4.20
        h = z_top - z_bot
        make_box(f"Front_Planter_Box_{idx}", (px, py, z_bot + h * 0.5), (pw, pd, h), col, mats["white_concrete"], bevel=0.02)
        make_box(f"Front_Planter_Soil_{idx}", (px, py, z_top + 0.02), (pw - 0.22, pd - 0.22, 0.08), col, mats["wood"], bevel=0.01)
        shrub_offsets = [
            (-0.45, -0.55, 0.22, 0.34), (0.38, -0.45, 0.26, 0.38),
            (-0.12, 0.10, 0.32, 0.42),  (0.42, 0.52, 0.24, 0.32),
            (-0.42, 0.55, 0.20, 0.30),  (0.05, -0.65, 0.18, 0.26),
        ]
        bm_s = bmesh.new()
        mesh_s = bpy.data.meshes.new(f"Front_Planter_Shrub_{idx}")
        for ox, oy, oz, rad in shrub_offsets:
            m_tr = Matrix.Translation((px + ox, py + oy, z_top + oz)) @ Matrix.Diagonal((rad, rad, rad * 0.82, 1.0))
            bmesh.ops.create_icosphere(bm_s, subdivisions=2, radius=1.0, matrix=m_tr)
        bm_s.to_mesh(mesh_s)
        bm_s.free()
        for poly in mesh_s.polygons:
            poly.use_smooth = True
        sobj = bpy.data.objects.new(f"Front_Planter_Shrub_{idx}", mesh_s)
        link_obj(sobj, col)
        set_mat(sobj, mats["foliage"])

    # Stainless-steel front terrace handrails (matches E02, E03!)
    for rx0, rx1 in [(-0.2, 4.7), (10.5, 11.9), (16.8, 19.8)]:
        mid_x = (rx0 + rx1) * 0.5
        length = abs(rx1 - rx0)
        make_box(f"Front_GuardRail_{rx0:.1f}", (mid_x, -3.05, 0.78), (length, 0.045, 0.045), col, mats["steel_railing"], bevel=0.005)
        make_box(f"Front_GuardRailMid_{rx0:.1f}", (mid_x, -3.05, 0.40), (length, 0.035, 0.035), col, mats["steel_railing"], bevel=0.005)
        n_posts = max(2, int(length / 1.4) + 1)
        for p in range(n_posts):
            px = rx0 + (rx1 - rx0) * (p / max(1, n_posts - 1))
            make_cylinder(f"Front_GuardPost_{rx0:.1f}_{p}", (px, -3.05, 0.32), 0.022, 0.96, 8, col, mats["steel_railing"])


# ---------------------------------------------------------------------------
# 2. ICONIC TAPERED LOUVERED BELL TOWER WITH SKY-BLUE INNER ACCENTS (E07, E08)
# ---------------------------------------------------------------------------
def tower_half_width(z: float) -> float:
    if z <= 28.68:
        t = max(0.0, min(1.0, (z - TOWER_BASE_Z) / (28.68 - TOWER_BASE_Z)))
        return 2.725 * (1.0 - t) + 1.575 * t
    else:
        t = max(0.0, min(1.0, (z - 28.68) / (31.48 - 28.68)))
        return 1.575 * (1.0 - t) + 1.05 * t


def build_bell_tower(mats):
    col = "02_Torre_Campanario"
    cx, cy = TOWER_CX, TOWER_CY

    # 1. Four continuous tapered white-tile corner columns
    col_t = 0.42
    for sx in (-1, 1):
        for sy in (-1, 1):
            mesh = bpy.data.meshes.new(f"Tower_CornerPier_{sx}_{sy}")
            bm = bmesh.new()
            z_levels = [6.52, 28.68, 31.48]
            rings = []
            for z in z_levels:
                hw = tower_half_width(z)
                ox, oy = cx + sx * hw, cy + sy * hw
                ix, iy = cx + sx * (hw - col_t), cy + sy * (hw - col_t)
                x0, x1 = min(ox, ix), max(ox, ix)
                y0, y1 = min(oy, iy), max(oy, iy)
                rings.append([
                    bm.verts.new((x0, y0, z)), bm.verts.new((x1, y0, z)),
                    bm.verts.new((x1, y1, z)), bm.verts.new((x0, y1, z)),
                ])
            bm.faces.new(rings[0][::-1])
            bm.faces.new(rings[-1])
            for k in range(len(rings) - 1):
                r0, r1 = rings[k], rings[k + 1]
                for i in range(4):
                    j = (i + 1) % 4
                    bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
            obj = bpy.data.objects.new(f"Tower_CornerPier_{sx}_{sy}", mesh)
            link_obj(obj, col)
            set_mat(obj, mats["white_concrete"])
            add_bevel(obj, width=0.02, segments=2)

    # 2. Horizontal ring beams / floor slabs
    slab_levels = [
        (6.52, 0.34, 0.14),
        (11.50, 0.85, 0.00),
        (16.71, 0.85, 0.00),
        (20.90, 0.85, 0.00),
        (25.32, 0.36, 0.18),
        (28.48, 0.26, 0.18),
        (31.28, 0.26, 0.18),
    ]
    for idx, (z_bot, thickness, overhang) in enumerate(slab_levels):
        hw = tower_half_width(z_bot + thickness * 0.5) + overhang
        make_box(f"Tower_Slab_{idx}", (cx, cy, z_bot + thickness * 0.5), (hw * 2.0, hw * 2.0, thickness), col, mats["white_concrete"], bevel=0.02)
        if idx == 4:
            make_box("Tower_SlabEar_BelowClock", (cx - hw - 0.28, cy, z_bot + thickness * 0.5), (0.70, hw * 1.1, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)
        elif idx == 5:
            make_box("Tower_SlabEar_AboveClock", (cx + hw + 0.26, cy, z_bot + thickness * 0.5), (0.65, hw * 1.1, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)
        elif idx == 6:
            make_box("Tower_SlabEar_Top", (cx - hw - 0.16, cy, z_bot + thickness * 0.5), (0.45, hw * 1.0, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)

    # 3. Vertical white louvers + Signature SKY-BLUE recessed louver inner fins (matches E08 & E07!)
    louver_tiers = [
        ("Tramo1", 6.82, 11.50, 8),
        ("Tramo2", 12.35, 16.71, 8),
        ("Tramo3", 17.56, 20.90, 7),
        ("Tramo4", 21.75, 25.32, 7),
        ("Tramo6", 28.74, 31.28, 5),
    ]
    for tier_name, z0, z1, n_louvers in louver_tiers:
        hw0 = tower_half_width(z0)
        hw1 = tower_half_width(z1)
        bm_w = bmesh.new()
        bm_b = bmesh.new()
        blade_w = 0.095
        blade_d = 0.18

        for face_idx in range(4):
            for k in range(n_louvers):
                u = -1.0 + 2.0 * (k + 1) / (n_louvers + 1)
                span0 = hw0 - col_t - 0.05
                span1 = hw1 - col_t - 0.05
                s0, s1 = u * span0, u * span1

                # Outer white louver blade + recessed sky-blue inner reveal fin (giving E08's unmistakable blue-and-white vertical stripes!)
                for is_blue, inset, bw, bd in [(False, blade_d * 0.52, blade_w, blade_d * 0.55),
                                               (True,  blade_d * 1.15, blade_w * 1.15, blade_d * 0.72)]:
                    bm = bm_b if is_blue else bm_w
                    if face_idx == 0:
                        p0 = Vector((cx + s0, cy - hw0 + inset, z0))
                        p1 = Vector((cx + s1, cy - hw1 + inset, z1))
                        dx, dy = bw * 0.5, bd * 0.5
                    elif face_idx == 1:
                        p0 = Vector((cx + s0, cy + hw0 - inset, z0))
                        p1 = Vector((cx + s1, cy + hw1 - inset, z1))
                        dx, dy = bw * 0.5, bd * 0.5
                    elif face_idx == 2:
                        p0 = Vector((cx - hw0 + inset, cy + s0, z0))
                        p1 = Vector((cx - hw1 + inset, cy + s1, z1))
                        dx, dy = bd * 0.5, bw * 0.5
                    else:
                        p0 = Vector((cx + hw0 - inset, cy + s0, z0))
                        p1 = Vector((cx + hw1 - inset, cy + s1, z1))
                        dx, dy = bd * 0.5, bw * 0.5

                    b_verts = [
                        bm.verts.new((p0.x - dx, p0.y - dy, p0.z)),
                        bm.verts.new((p0.x + dx, p0.y - dy, p0.z)),
                        bm.verts.new((p0.x + dx, p0.y + dy, p0.z)),
                        bm.verts.new((p0.x - dx, p0.y + dy, p0.z)),
                    ]
                    t_verts = [
                        bm.verts.new((p1.x - dx, p1.y - dy, p1.z)),
                        bm.verts.new((p1.x + dx, p1.y - dy, p1.z)),
                        bm.verts.new((p1.x + dx, p1.y + dy, p1.z)),
                        bm.verts.new((p1.x - dx, p1.y + dy, p1.z)),
                    ]
                    bm.faces.new(b_verts[::-1])
                    bm.faces.new(t_verts)
                    for i in range(4):
                        j = (i + 1) % 4
                        bm.faces.new([b_verts[i], b_verts[j], t_verts[j], t_verts[i]])

        for suffix, bm_cur, mat_cur in [("White", bm_w, mats["white_concrete"]), ("Blue", bm_b, mats["sky_trim"])]:
            bmesh.ops.recalc_face_normals(bm_cur, faces=bm_cur.faces)
            mesh = bpy.data.meshes.new(f"Tower_Louvers_{tier_name}_{suffix}")
            bm_cur.to_mesh(mesh)
            bm_cur.free()
            obj = bpy.data.objects.new(f"Tower_Louvers_{tier_name}_{suffix}", mesh)
            link_obj(obj, col)
            set_mat(obj, mat_cur)

    # 4. Interior Dark Steel Zig-Zag Staircase
    for f_idx, (za, zb, direction) in enumerate([
        (6.8, 11.5, -1), (11.5, 16.7, 1), (16.7, 20.9, -1), (20.9, 25.3, 1)
    ]):
        hw = tower_half_width((za + zb) * 0.5) - 0.75
        p0 = Vector((cx - direction * hw * 0.7, cy - hw * 0.4, za))
        p1 = Vector((cx + direction * hw * 0.7, cy + hw * 0.4, zb))
        vec = p1 - p0
        yaw = math.atan2(vec.y, vec.x)
        pitch = -math.atan2(vec.z, math.hypot(vec.x, vec.y))
        make_box(f"Tower_Stair_Flight_{f_idx}", (p0 + p1) * 0.5, (vec.length, 0.75, 0.16), col, mats["dark_iron"], bevel=0.0, rot=(0, pitch, yaw))
        make_box(f"Tower_Stair_Landing_{f_idx}", (cx, cy, zb - 0.15), (hw * 1.4, hw * 1.4, 0.12), col, mats["dark_iron"], bevel=0.0)

    # 5. Staggered Cantilevered Corner Cubes WITH turquoise/sky-blue underside soffits (matches E08!)
    cantilever_levels = [
        (11.50, 1.87, [(+1, -1), (-1, +1)]),
        (16.71, 1.76, [(-1, -1), (+1, +1)]),
        (20.90, 1.65, [(+1, -1), (-1, +1)]),
    ]
    for lvl_i, (z0, sz, corners) in enumerate(cantilever_levels):
        zc = z0 + sz * 0.5
        hw = tower_half_width(zc)
        for ci, (sx, sy) in enumerate(corners):
            bx = cx + sx * (hw + sz * 0.12)
            by = cy + sy * (hw + sz * 0.12)
            make_box(f"Tower_CantileverBox_L{lvl_i}_{ci}", (bx, by, zc), (sz, sz, sz), col, mats["white_concrete"], bevel=0.03)
            # Crisp sky-blue underside plate (clearly visible looking up in E08!)
            make_box(f"Tower_CantileverSoffit_L{lvl_i}_{ci}", (bx, by, z0 - 0.02), (sz - 0.08, sz - 0.08, 0.06), col, mats["sky_trim"], bevel=0.0)

    # 6. Clock Chamber (Z=25.76..28.48) with 4 photo-calibrated clock dials
    z_clk_c = 27.12
    clk_h = 2.72
    hw_clk = tower_half_width(z_clk_c) - 0.18
    make_box("Tower_Clock_Housing", (cx, cy, z_clk_c), (hw_clk * 1.85, hw_clk * 1.85, clk_h), col, mats["dark_iron"], bevel=0.01)

    dial_sz = 1.78
    face_specs = [
        ("South", (cx, cy - hw_clk + 0.02, z_clk_c), (math.radians(90), 0, 0)),
        ("North", (cx, cy + hw_clk - 0.02, z_clk_c), (math.radians(90), 0, math.radians(180))),
        ("West",  (cx - hw_clk + 0.02, cy, z_clk_c), (math.radians(90), 0, math.radians(-90))),
        ("East",  (cx + hw_clk - 0.02, cy, z_clk_c), (math.radians(90), 0, math.radians(90))),
    ]
    for fname, pos, rot in face_specs:
        make_box(f"Tower_ClockFrame_{fname}", pos, (dial_sz + 0.22, 0.10, dial_sz + 0.22), col, mats["sky_trim"], bevel=0.01, rot=(0, 0, rot[2]))
        mesh = bpy.data.meshes.new(f"Tower_ClockDial_{fname}")
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        h = dial_sz * 0.5
        f = bm.faces.new([bm.verts.new((-h, -h, 0)), bm.verts.new((h, -h, 0)), bm.verts.new((h, h, 0)), bm.verts.new((-h, h, 0))])
        for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            loop[uv_layer].uv = uv
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Tower_ClockDial_{fname}", mesh)
        n_dir = Euler(rot, 'XYZ').to_matrix() @ Vector((0, 0, -1))
        obj.location = Vector(pos) - n_dir * 0.06
        obj.rotation_euler = rot
        link_obj(obj, col)
        set_mat(obj, mats["clock_face"])

    # 7. Monumental White Cross on top
    make_box("Tower_Cross_Pedestal", (cx, cy, 31.68), (1.05, 1.05, 0.42), col, mats["white_concrete"], bevel=0.02)
    make_box("Tower_Cross_Vertical", (cx, cy, 33.81), (0.52, 0.44, 4.66), col, mats["white_concrete"], bevel=0.03)
    make_box("Tower_Cross_Horizontal", (cx, cy, 34.72), (2.84, 0.44, 0.52), col, mats["white_concrete"], bevel=0.03)


# ---------------------------------------------------------------------------
# 3. FRONT FACADE, ORNATE WROUGHT-IRON PORTALS, BRACKETED CANOPY & VITRAL (E02-E16)
# ---------------------------------------------------------------------------
def build_front_facade(mats):
    col = "03_Fachada_Principal"

    wall_segments = [
        ("Front_Wall_FarLeft",    (-0.45, 1.65),  (0.0, 6.52)),
        ("Front_Wall_MidLeft",    (3.80,  7.87),  (0.0, 6.52)),
        ("Front_Wall_MidRight",   (11.32, 15.65), (0.0, 6.52)),
        ("Front_Wall_FarRight",   (17.82, 19.72), (0.0, 6.52)),
        ("Front_Wall_OverLeft",   (1.65,  3.80),  (3.70, 6.52)),
        ("Front_Wall_OverCenter", (7.87,  11.32), (4.70, 6.52)),
        ("Front_Wall_OverRight",  (15.65, 17.82), (3.70, 6.52)),
    ]
    for name, (x0, x1), (z0, z1) in wall_segments:
        make_box(name, ((x0 + x1) * 0.5, 0.22, (z0 + z1) * 0.5), (x1 - x0, WALL_T, z1 - z0), col, mats["facade_stucco"], bevel=0.015)

    pilaster_xs = [-0.30, 5.25, 6.60, 12.60, 14.30, 19.55]
    for idx, px in enumerate(pilaster_xs):
        w = 0.58 if idx in (0, 1, 5) else 0.42
        make_box(f"Front_Pilaster_{idx}", (px, -0.10, 3.20), (w, 0.36, 6.42), col, mats["white_concrete"], bevel=0.02)

    # Recessed stepped architectural portals + REAL wrought-iron doors & transoms (E02, E15, E16, I23!)
    portals = [
        ("Left",   2.725, 2.15, 3.70, False),
        ("Center", 9.595, 3.45, 4.70, True),
        ("Right",  16.735, 2.17, 3.70, False),
    ]
    for pname, px, pw, ph, is_main in portals:
        for step_i, (pad, depth) in enumerate([(0.55, 0.14), (0.35, 0.22), (0.16, 0.28)]):
            w_o, h_o, t = pw + pad * 2, ph + pad, 0.18
            # Non-overlapping jambs (stop cleanly below top lintel so zero coplanar z-fighting!)
            j_h = h_o - t
            make_box(f"Portal_{pname}_L{step_i}", (px - w_o * 0.5 + t * 0.5, -depth * 0.5, j_h * 0.5), (t, depth, j_h), col, mats["white_concrete"], bevel=0.01)
            make_box(f"Portal_{pname}_R{step_i}", (px + w_o * 0.5 - t * 0.5, -depth * 0.5, j_h * 0.5), (t, depth, j_h), col, mats["white_concrete"], bevel=0.01)
            make_box(f"Portal_{pname}_T{step_i}", (px, -depth * 0.5, h_o - t * 0.5), (w_o, depth, t), col, mats["white_concrete"], bevel=0.01)

        ft = 0.09
        make_box(f"Portal_{pname}_FrameL", (px - pw * 0.5 + ft * 0.5, 0.14, ph * 0.5), (ft, 0.22, ph), col, mats["dark_iron"], bevel=0.006)
        make_box(f"Portal_{pname}_FrameR", (px + pw * 0.5 - ft * 0.5, 0.14, ph * 0.5), (ft, 0.22, ph), col, mats["dark_iron"], bevel=0.006)
        make_box(f"Portal_{pname}_FrameT", (px, 0.14, ph - ft * 0.5), (pw, 0.22, ft), col, mats["dark_iron"], bevel=0.006)

        transom_h = 0.88 if is_main else 0.72
        door_h = ph - transom_h
        make_box(f"Portal_{pname}_TransomBar", (px, 0.16, door_h), (pw, 0.14, 0.10), col, mats["dark_iron"], bevel=0.005)

        # UV-mapped ornamental wrought-iron transom (Holy Spirit dove sunburst on center, cupola/scrollwork on sides!)
        tw_half = (pw - 0.18) * 0.5
        t_mat = mats["transom_center"] if is_main else mats["transom_side"]
        make_uv_quad(
            f"Portal_{pname}_TransomArt_Ext",
            (px - tw_half, 0.18, door_h + 0.05),
            (px + tw_half, 0.18, door_h + 0.05),
            (px + tw_half, 0.18, ph - 0.08),
            (px - tw_half, 0.18, ph - 0.08),
            col, t_mat
        )
        make_uv_quad(
            f"Portal_{pname}_TransomArt_Int",
            (px + tw_half, 0.22, door_h + 0.05),
            (px - tw_half, 0.22, door_h + 0.05),
            (px - tw_half, 0.22, ph - 0.08),
            (px + tw_half, 0.22, ph - 0.08),
            col, t_mat
        )

        # Ornate black wrought-iron double doors with silver figurative relief plates (matching E02, E16, I23!)
        for sgn, lname in [(-1, "L"), (1, "R")]:
            lx = px + sgn * (pw * 0.245)
            lw = pw * 0.45
            make_box(f"Portal_{pname}_DoorLeaf_{lname}", (lx, 0.28, door_h * 0.5), (lw, 0.07, door_h - 0.06), col, mats["dark_iron"], bevel=0.008)
            # Silver decorative relief panels & sunburst rays matching I23 & E16
            make_box(f"Portal_{pname}_ReliefBorder_{lname}", (lx, 0.235, door_h * 0.5), (lw - 0.22, 0.025, door_h - 0.34), col, mats["white_iron"], bevel=0.004)
            make_box(f"Portal_{pname}_ReliefInner_{lname}", (lx, 0.222, door_h * 0.5), (lw - 0.32, 0.025, door_h - 0.46), col, mats["dark_iron"], bevel=0.004)
            # Central emblem medallion
            make_cylinder(f"Portal_{pname}_Medallion_{lname}", (lx, 0.208, door_h * 0.56), min(lw * 0.30, 0.36), 0.03, 16, col, mats["white_iron"], rot=(math.radians(90), 0, 0))
            make_box(f"Portal_{pname}_CrossV_{lname}", (lx, 0.195, door_h * 0.56), (0.06, 0.03, 0.44), col, mats["dark_iron"], bevel=0.003)
            make_box(f"Portal_{pname}_CrossH_{lname}", (lx, 0.195, door_h * 0.60), (0.28, 0.03, 0.06), col, mats["dark_iron"], bevel=0.003)

    # Horizontal projecting concrete canopy / alero over front facade WITH 4 sculpted underside ribs (E02!)
    make_box("Front_Canopy_Main", (12.6, -0.58, 6.46), (14.8, 1.85, 0.24), col, mats["white_concrete"], bevel=0.02)
    make_box("Front_Canopy_Soffit", (9.60, -0.92, 6.32), (8.20, 1.50, 0.06), col, mats["canopy_soffit"], bevel=0.0)
    # 4 concrete structural bracket ribs clearly visible under the canopy in E02!
    for ri, rx in enumerate([6.10, 8.43, 10.76, 13.10]):
        make_box(f"Front_Canopy_Rib_{ri}", (rx, -0.82, 6.22), (0.22, 1.65, 0.24), col, mats["white_concrete"], bevel=0.01)
    make_box("Front_Canopy_TowerBase", (2.65, -0.25, 6.48), (6.0, 1.10, 0.28), col, mats["white_concrete"], bevel=0.02)

    # Asymmetric Modernist Triangular Gable & Rose/Fish/Flames Triangular Stained Glass (E02!)
    peak_x, peak_z = 9.59, 13.78
    gable_pts = [
        (4.75, 6.52), (19.72, 6.52), (19.72, 8.35),
        (13.65, 11.75), (peak_x, peak_z), (4.75, 8.45),
    ]
    make_xz_prism("Front_Gable_Wall", gable_pts, 0.05, 0.65, col, mats["facade_stucco"], bevel=0.02)

    l_p0, l_p1 = Vector((5.15, -0.45, 8.42)), Vector((peak_x, -0.45, peak_z + 0.25))
    vec_l = l_p1 - l_p0
    make_box("Front_Gable_Eave_Left", (l_p0 + l_p1) * 0.5, (vec_l.length + 0.3, 1.30, 0.22), col, mats["white_concrete"], bevel=0.015, rot=(0, -math.atan2(vec_l.z, vec_l.x), 0))

    ov_p0, ov_p1 = Vector((peak_x - 0.10, -0.50, peak_z + 0.22)), Vector((13.05, -0.50, 12.25))
    vec_ov = ov_p1 - ov_p0
    make_box("Front_Gable_Eave_Overhang", (ov_p0 + ov_p1) * 0.5, (vec_ov.length, 1.45, 0.22), col, mats["white_concrete"], bevel=0.015, rot=(0, -math.atan2(vec_ov.z, vec_ov.x), 0))

    r_p0, r_p1 = Vector((12.75, -0.35, 11.88)), Vector((20.10, -0.35, 8.20))
    vec_r = r_p1 - r_p0
    make_box("Front_Gable_Eave_Right", (r_p0 + r_p1) * 0.5, (vec_r.length, 1.10, 0.22), col, mats["white_concrete"], bevel=0.015, rot=(0, -math.atan2(vec_r.z, vec_r.x), 0))

    vx0, vx1 = peak_x - 3.05, peak_x + 3.05
    vz0, vz1 = 8.50, 12.55
    tri_edges = [
        (Vector((vx0 - 0.25, -0.14, vz0 - 0.08)), Vector((vx1 + 0.25, -0.14, vz0 - 0.08))),
        (Vector((vx0 - 0.20, -0.14, vz0 - 0.05)), Vector((peak_x, -0.14, vz1 + 0.22))),
        (Vector((vx1 + 0.20, -0.14, vz0 - 0.05)), Vector((peak_x, -0.14, vz1 + 0.22))),
    ]
    for ei, (ea, eb) in enumerate(tri_edges):
        ev = eb - ea
        eang = math.atan2(ev.z, ev.x)
        make_box(f"Front_Vitral_Frame_{ei}", (ea + eb) * 0.5, (ev.length, 0.42, 0.28), col, mats["white_concrete"], bevel=0.015, rot=(0, -eang, 0))
        make_box(f"Front_Vitral_InnerFrame_{ei}", (ea + eb) * 0.5 + Vector((0, 0.08, 0)), (ev.length - 0.15, 0.22, 0.12), col, mats["dark_iron"], bevel=0.005, rot=(0, -eang, 0))

    # Exterior + Interior triangular stained glass faces
    for side_tag, y_pos, flip in [("Exterior", -0.02, False), ("Interior", 0.68, True)]:
        mesh = bpy.data.meshes.new(f"Front_Triangular_StainedGlass_{side_tag}")
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        v_bl = bm.verts.new((vx0, y_pos, vz0))
        v_br = bm.verts.new((vx1, y_pos, vz0))
        v_ap = bm.verts.new((peak_x, y_pos, vz1))
        if flip:
            f = bm.faces.new([v_br, v_bl, v_ap])
            uvs = [(0.96, 0.06), (0.04, 0.06), (0.50, 0.95)]
        else:
            f = bm.faces.new([v_bl, v_br, v_ap])
            uvs = [(0.04, 0.06), (0.96, 0.06), (0.50, 0.95)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
        bm.to_mesh(mesh)
        bm.free()
        vitral = bpy.data.objects.new(f"Front_Triangular_StainedGlass_{side_tag}", mesh)
        link_obj(vitral, col)
        set_mat(vitral, mats["stained_front"])

    for mf in (0.35, 0.65):
        zm = vz0 + (vz1 - vz0) * mf
        half_w = (vx1 - vx0) * 0.5 * (1.0 - mf)
        make_box(f"Vitral_Mullion_H_{mf}", (peak_x, -0.06, zm), (half_w * 2.0, 0.07, 0.06), col, mats["dark_iron"], bevel=0.005)
        make_box(f"Vitral_IntMullion_H_{mf}", (peak_x, 0.71, zm), (half_w * 2.0, 0.06, 0.06), col, mats["dark_iron"], bevel=0.004)
    make_box("Vitral_Mullion_CenterV", (peak_x, -0.06, (vz0 + vz1) * 0.5), (0.07, 0.07, vz1 - vz0 - 0.1), col, mats["dark_iron"], bevel=0.005)
    make_box("Vitral_IntMullion_CenterV", (peak_x, 0.71, (vz0 + vz1) * 0.5), (0.06, 0.06, vz1 - vz0 - 0.1), col, mats["dark_iron"], bevel=0.004)


# ---------------------------------------------------------------------------
# 4. TRUE STEPPED-PYRAMID (ESCALONADO) WINDOWS, NAVE WALLS & CLERESTORY (E09-E11, I15, I31-I35)
# ---------------------------------------------------------------------------
def build_stepped_window(name, center, width, height, normal_axis, col_name, mats,
                         glass_mat, frame_mat=None):
    """Photo-matched 3-tier stepped-pyramid (escalonado) window (E10, I15, I31-I35)."""
    rot_z = {"-X": math.radians(-90), "+X": math.radians(90), "+Y": math.radians(180), "-Y": 0.0}[normal_axis]
    parent = bpy.data.objects.new(name + "_Root", None)
    parent.location = center
    parent.rotation_euler = (0, 0, rot_z)
    link_obj(parent, col_name)

    f_mat = frame_mat or mats["white_concrete"]
    hw = width * 0.5
    hh = height * 0.5
    # Exact 3-step ziggurat silhouette matching E10, I15, I31, I32, I33, I34, I35:
    z_bot = -hh
    z_s1 = hh - height * 0.24   # top of main wide body
    z_s2 = hh - height * 0.11   # top of middle step
    z_top = hh                  # top of crown square
    w1 = hw * 0.62
    w2 = hw * 0.30

    def child_box(cname, loc, sz, mat, bevel=0.008):
        o = make_box(cname, loc, sz, col_name, mat, bevel=bevel)
        o.parent = parent
        return o

    # Stepped perimeter surround molding (non-overlapping segments -> ZERO coplanar z-fighting!)
    ft = 0.13
    fd = 0.24
    fy = -0.12
    # Bottom sill
    child_box(f"{name}_Sill", (0, fy - 0.03, z_bot - ft * 0.5), (width + ft * 2.4, fd + 0.08, ft), f_mat)
    # Main left & right jambs (stop cleanly at z_s1)
    h_main = z_s1 - z_bot
    child_box(f"{name}_JambL1", (-hw - ft * 0.5, fy, z_bot + h_main * 0.5), (ft, fd, h_main), f_mat)
    child_box(f"{name}_JambR1", ( hw + ft * 0.5, fy, z_bot + h_main * 0.5), (ft, fd, h_main), f_mat)
    # Step 1 horizontal ledges + Step 2 vertical jambs (non-overlapping!)
    h_s2 = z_s2 - (z_s1 + ft)
    child_box(f"{name}_Step1L", (-(hw + w1 + ft) * 0.5, fy, z_s1 + ft * 0.5), (hw - w1 + ft, fd, ft), f_mat)
    child_box(f"{name}_Step1R", ( (hw + w1 + ft) * 0.5, fy, z_s1 + ft * 0.5), (hw - w1 + ft, fd, ft), f_mat)
    if h_s2 > 0.02:
        child_box(f"{name}_JambL2", (-w1 - ft * 0.5, fy, z_s1 + ft + h_s2 * 0.5), (ft, fd, h_s2), f_mat)
        child_box(f"{name}_JambR2", ( w1 + ft * 0.5, fy, z_s1 + ft + h_s2 * 0.5), (ft, fd, h_s2), f_mat)
    # Step 2 horizontal ledges + Crown jambs & top lintel (non-overlapping!)
    h_s3 = z_top - (z_s2 + ft)
    child_box(f"{name}_Step2L", (-(w1 + w2 + ft) * 0.5, fy, z_s2 + ft * 0.5), (w1 - w2 + ft, fd, ft), f_mat)
    child_box(f"{name}_Step2R", ( (w1 + w2 + ft) * 0.5, fy, z_s2 + ft * 0.5), (w1 - w2 + ft, fd, ft), f_mat)
    if h_s3 > 0.02:
        child_box(f"{name}_JambL3", (-w2 - ft * 0.5, fy, z_s2 + ft + h_s3 * 0.5), (ft, fd, h_s3), f_mat)
        child_box(f"{name}_JambR3", ( w2 + ft * 0.5, fy, z_s2 + ft + h_s3 * 0.5), (ft, fd, h_s3), f_mat)
    child_box(f"{name}_TopCap", (0, fy, z_top + ft * 0.5), (w2 * 2.0 + ft * 2.0, fd, ft), f_mat)

    # Exact 12-vertex stepped polygon glass pane with clean planar UVs (0..1, 0..1)
    mesh = bpy.data.meshes.new(f"{name}_GlassMesh")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    pts = [
        (-hw, z_bot), (hw, z_bot), (hw, z_s1),
        (w1, z_s1), (w1, z_s2), (w2, z_s2), (w2, z_top),
        (-w2, z_top), (-w2, z_s2), (-w1, z_s2), (-w1, z_s1), (-hw, z_s1),
    ]
    verts = [bm.verts.new((px, -0.07, pz)) for (px, pz) in pts]
    f = bm.faces.new(verts)
    for loop, (px, pz) in zip(f.loops, pts):
        loop[uv_layer].uv = ((px + hw) / width, (pz + hh) / height)
    bm.to_mesh(mesh)
    bm.free()
    g_obj = bpy.data.objects.new(f"{name}_Glass", mesh)
    g_obj.parent = parent
    link_obj(g_obj, col_name)
    set_mat(g_obj, glass_mat)

    # Crisp dark iron structural mullions (2 vertical + 3 horizontal matching I15, I31-I33!)
    for mx in (-w1, w1):
        child_box(f"{name}_MulV_{mx:.2f}", (mx, -0.095, (z_bot + z_s1) * 0.5), (0.045, 0.06, z_s1 - z_bot), mats["dark_iron"], bevel=0.003)
    for frac in (0.20, 0.50, 0.76):
        mz = z_bot + height * frac
        mw = width if mz <= z_s1 else w1 * 2.0
        child_box(f"{name}_MulH_{frac:.2f}", (0, -0.095, mz), (mw - 0.04, 0.06, 0.045), mats["dark_iron"], bevel=0.003)


def build_nave_and_clerestory(mats):
    col = "04_Nave_y_Clerestorio"

    # West Lower Nave Wall (warm cream exterior stucco + interior plaster lining!)
    make_box("Nave_Wall_West_Lower", (0.0, 29.74, SIDE_ROOF_Z * 0.5), (WALL_T, 58.6, SIDE_ROOF_Z), col, mats["exterior_cream"], bevel=0.015)
    # Interior warm cream plaster lining along West wall so inside looks warm cream (matching I13-I15!)
    make_box("Nave_Wall_West_IntLining", (0.23, 29.74, SIDE_ROOF_Z * 0.5), (0.04, 58.2, SIDE_ROOF_Z - 0.08), col, mats["interior_cream"], bevel=0.0)

    # East Lower Nave Wall (open arches into East Side Chapel between Y=34.0..46.8!)
    make_box("Nave_Wall_East_Lower_Front", (AXES_X["D"], 17.22, SIDE_ROOF_Z * 0.5), (WALL_T, 33.55, SIDE_ROOF_Z), col, mats["exterior_cream"], bevel=0.015)
    make_box("Nave_Wall_East_IntLining_F", (AXES_X["D"] - 0.23, 17.22, SIDE_ROOF_Z * 0.5), (0.04, 33.4, SIDE_ROOF_Z - 0.08), col, mats["interior_cream"], bevel=0.0)
    make_box("Nave_Wall_East_Lower_Rear",  (AXES_X["D"], 52.92, SIDE_ROOF_Z * 0.5), (WALL_T, 12.25, SIDE_ROOF_Z), col, mats["exterior_cream"], bevel=0.015)
    make_box("Nave_Wall_East_IntLining_R", (AXES_X["D"] - 0.23, 52.92, SIDE_ROOF_Z * 0.5), (0.04, 12.1, SIDE_ROOF_Z - 0.08), col, mats["interior_cream"], bevel=0.0)
    make_box("Nave_Wall_East_ChapelLintel",(AXES_X["D"], 40.30, 5.85), (WALL_T, 12.8, 1.15), col, mats["interior_cream"], bevel=0.015)

    # West Side Pilasters along Axes 1..13
    for ax_num, y in AXES_Y.items():
        if ax_num == 14:
            continue
        z_bot = street_z_west(y) - 0.2
        h = (SIDE_ROOF_Z + 0.15) - z_bot
        make_box(f"West_Pilaster_Ax{ax_num}", (-0.30, y, z_bot + h * 0.5), (0.32, 0.46, h), col, mats["white_concrete"], bevel=0.015)

    # West Horizontal Cornice + Signature TURQUOISE PARAPET CAP (clearly visible in E09, E10, E11!)
    make_box("West_Cornice_Lower", (-0.36, 32.8, SIDE_ROOF_Z + 0.05), (0.48, 53.5, 0.34), col, mats["white_concrete"], bevel=0.015)
    make_box("West_Parapet_SkyCap", (-0.34, 32.8, SIDE_ROOF_Z + 0.34), (0.36, 53.6, 0.24), col, mats["sky_trim"], bevel=0.01)
    make_box("West_Base_Band", (-0.28, 32.8, 0.18), (0.28, 53.5, 0.36), col, mats["white_concrete"], bevel=0.01)

    # 7 West Lower Stepped Windows with REAL Sacraments Stained Glass + Interior SKY-BLUE Jamb Reveals (E10, I15, I31-I33!)
    west_win_ys = [11.21, 20.96, 25.85, 30.84, 35.71, 45.93, 51.24]
    vitral_cycle = [mats["vitral_1"], mats["vitral_2"], mats["vitral_3"], mats["vitral_4"]]
    for idx, wy in enumerate(west_win_ys):
        vmat = vitral_cycle[idx % len(vitral_cycle)]
        build_stepped_window(f"West_LowerWin_{idx}", (-0.23, wy, 3.65), 2.10, 3.30, "-X", col, mats, glass_mat=vmat, frame_mat=mats["white_concrete"])
        # Interior face with bright sky-blue painted jamb reveal (exact match to I15, I27, I31-I33!)
        build_stepped_window(f"West_LowerWin_Int_{idx}", (0.25, wy, 3.65), 2.10, 3.30, "+X", col, mats, glass_mat=vmat, frame_mat=mats["sky_trim"])
        # Commemorative historical dark-stone plaque below each window (exact match to E09, E10, E11!)
        make_box(f"West_UnderPlaqueFrame_{idx}", (-0.26, wy, 1.15), (0.12, 2.25, 0.96), col, mats["white_concrete"], bevel=0.012)
        make_box(f"West_UnderPlaqueStone_{idx}", (-0.31, wy, 1.15), (0.06, 1.98, 0.72), col, mats["dark_marble"], bevel=0.006)

    # Exterior Solid Bays on West Wall (Y=15.65 & Y=40.30) with Recessed Stepped Frame + Virgen de la Merced Ceramic Mural (E09 & E10!)
    for bi, by in enumerate([15.65, 40.30]):
        make_box(f"West_MuralBay_Border_{bi}", (-0.26, by, 2.60), (0.14, 2.35, 3.60), col, mats["white_concrete"], bevel=0.012)
        make_box(f"West_MuralBay_Recess_{bi}", (-0.30, by, 2.60), (0.08, 2.00, 3.25), col, mats["exterior_cream"], bevel=0.008)
        make_uv_quad(
            f"West_Virgen_Mural_{bi}",
            (-0.36, by + 0.85, 0.78),
            (-0.36, by - 0.85, 0.78),
            (-0.36, by - 0.85, 2.95),
            (-0.36, by + 0.85, 2.95),
            col, mats["mural_virgen_ext"]
        )

    # Side Aisle Roof Slabs
    make_box("Roof_Terraza1_West", (2.47, 32.5, SIDE_ROOF_Z - 0.15), (5.30, 53.5, 0.30), col, mats["roof_concrete"], bevel=0.015)
    make_box("Roof_Terraza2_East", (16.75, 29.7, SIDE_ROOF_Z - 0.15), (5.30, 58.6, 0.30), col, mats["roof_concrete"], bevel=0.015)

    # Central Nave Clerestory Walls (Axes B & C, Z = 6.42..11.27)
    cler_h = CENTRAL_ROOF_Z - SIDE_ROOF_Z
    cler_zc = SIDE_ROOF_Z + cler_h * 0.5
    make_box("Clerestory_Wall_West", (AXES_X["B"], 29.45, cler_zc), (WALL_T, 48.0, cler_h), col, mats["exterior_cream"], bevel=0.015)
    make_box("Clerestory_Wall_East", (AXES_X["C"], 29.45, cler_zc), (WALL_T, 48.0, cler_h), col, mats["exterior_cream"], bevel=0.015)
    # Interior warm ivory lining on clerestory walls
    make_box("Clerestory_IntLining_West", (AXES_X["B"] + 0.23, 29.45, cler_zc), (0.04, 47.6, cler_h - 0.10), col, mats["interior_cream"], bevel=0.0)
    make_box("Clerestory_IntLining_East", (AXES_X["C"] - 0.23, 29.45, cler_zc), (0.04, 47.6, cler_h - 0.10), col, mats["interior_cream"], bevel=0.0)

    # Clerestory pilasters + roof cornice + 9 STEPPED green-cross upper windows per side (I10, I34, I35!)
    cler_win_ys = [10.8, 15.65, 20.55, 25.43, 30.42, 35.30, 40.27, 45.51, 50.73]
    for side_name, wx, norm_ax, x_off in [("West", AXES_X["B"], "-X", -0.24), ("East", AXES_X["C"], "+X", 0.24)]:
        make_box(f"Clerestory_Cornice_{side_name}", (wx + x_off * 1.1, 29.45, CENTRAL_ROOF_Z + 0.08), (0.50, 48.6, 0.30), col, mats["white_concrete"], bevel=0.015)
        make_box(f"Clerestory_SkyTrim_{side_name}", (wx + x_off * 1.1, 29.45, CENTRAL_ROOF_Z + 0.30), (0.36, 48.6, 0.16), col, mats["sky_trim"], bevel=0.01)
        for ax_num in range(2, 12):
            y = AXES_Y[ax_num]
            make_box(f"Cler_Pilaster_{side_name}_{ax_num}", (wx + x_off, y, cler_zc), (0.26, 0.40, cler_h), col, mats["white_concrete"], bevel=0.015)
        for wi, wy in enumerate(cler_win_ys):
            build_stepped_window(f"Cler_Win_{side_name}_{wi}", (wx + x_off, wy, 8.75), 1.65, 2.25, norm_ax, col, mats, glass_mat=mats["stained_clerestory"], frame_mat=mats["white_concrete"])
            int_norm = "+X" if norm_ax == "-X" else "-X"
            build_stepped_window(f"Cler_Win_{side_name}_Int_{wi}", (wx - x_off, wy, 8.75), 1.65, 2.25, int_norm, col, mats, glass_mat=mats["stained_clerestory"], frame_mat=mats["interior_plaster"])

    # Central Nave Roof Slabs (split around crossing dome opening!)
    make_box("Roof_Central_Front", (CHURCH_CENTER_X, 19.0, CENTRAL_ROOF_Z - 0.16), (9.75, 37.0, 0.32), col, mats["roof_concrete"], bevel=0.015)
    make_box("Roof_Central_Rear", (CHURCH_CENTER_X, 51.0, CENTRAL_ROOF_Z - 0.16), (9.75, 16.0, 0.32), col, mats["roof_concrete"], bevel=0.015)
    make_box("Roof_Central_DomeFlankW", (AXES_X["B"] + 1.1, DOME_CY, CENTRAL_ROOF_Z - 0.16), (2.2, 5.6, 0.32), col, mats["roof_concrete"], bevel=0.01)
    make_box("Roof_Central_DomeFlankE", (AXES_X["C"] - 1.1, DOME_CY, CENTRAL_ROOF_Z - 0.16), (2.2, 5.6, 0.32), col, mats["roof_concrete"], bevel=0.01)

    ridge_pts = [
        (AXES_X["B"] - 0.1, CENTRAL_ROOF_Z - 0.2),
        (AXES_X["C"] + 0.1, CENTRAL_ROOF_Z - 0.2),
        (CHURCH_CENTER_X, 13.55),
    ]
    make_xz_prism("Roof_Front_GableVolume", ridge_pts, 0.55, 9.20, col, mats["roof_concrete"], bevel=0.015)


# ---------------------------------------------------------------------------
# 5. OCTAGONAL CROSSING DOME — EXTERIOR + SKY-BLUE INTERIOR WITH OCULUS (E10, I10!)
# ---------------------------------------------------------------------------
def build_crossing_dome(mats):
    col = "05_Cupula_Crucero"
    cx, cy = DOME_CX, DOME_CY

    def make_hollow_octagon(name, z0, z1, r_out, r_in, mat):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bo, to, bi, ti = [], [], [], []
        for k in range(8):
            ang = math.radians(k * 45 + 22.5)
            ca, sa = math.cos(ang), math.sin(ang)
            bo.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z0)))
            to.append(bm.verts.new((cx + ca * r_out, cy + sa * r_out, z1)))
            bi.append(bm.verts.new((cx + ca * r_in,  cy + sa * r_in,  z0)))
            ti.append(bm.verts.new((cx + ca * r_in,  cy + sa * r_in,  z1)))
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new([bo[k], bo[kn], to[kn], to[k]])
            bm.faces.new([bi[kn], bi[k], ti[k], ti[kn]])
            bm.faces.new([bo[k], bi[k], bi[kn], bo[kn]])
            bm.faces.new([to[k], to[kn], ti[kn], ti[k]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        o = bpy.data.objects.new(name, mesh)
        link_obj(o, col)
        set_mat(o, mat)
        return o

    make_hollow_octagon("Dome_Base_Plinth", 11.20, 11.60, DOME_R + 0.22, DOME_R - 0.30, mats["white_concrete"])

    # Solid Crossing Ceiling Pendentives sealing the 4 corners between square nave bay and octagonal dome drum! (Zero sky leaks in I10!)
    mesh_p = bpy.data.meshes.new("Dome_Ceiling_Pendentives")
    bm_p = bmesh.new()
    z_pb, z_pt = 10.75, 11.35
    r_cut = DOME_R - 0.15
    # 4 outer square corners spanning the crossing bay (X=5.15..14.05, Y=37.50..43.05)
    # Map each of the 8 octagon vertices (k=0..7 at 22.5 + 45*k deg) cleanly to the outer square ring
    sq_pts = [
        (14.10, 41.60), (14.10, 43.10), (11.40, 43.10), (7.80, 43.10),
        (5.10, 43.10),  (5.10, 41.60),  (5.10, 38.90),  (5.10, 37.45),
        (7.80, 37.45),  (11.40, 37.45), (14.10, 37.45), (14.10, 38.90),
    ]
    # Simpler exact 8-to-8 radial pendentive ring: project each octagon ray to the bounding box [5.05..14.15] x [37.45..43.10]
    in_b, in_t, out_b, out_t = [], [], [], []
    xmin, xmax, ymin, ymax = AXES_X["B"] + 0.12, AXES_X["C"] - 0.12, 37.45, 43.10
    for k in range(8):
        ang = math.radians(k * 45 + 22.5)
        ca, sa = math.cos(ang), math.sin(ang)
        ix, iy = cx + ca * r_cut, cy + sa * r_cut
        # Ray-box intersection from (cx, cy) along (ca, sa)
        tx = ((xmax - cx) / ca) if ca > 0 else ((xmin - cx) / ca)
        ty = ((ymax - cy) / sa) if sa > 0 else ((ymin - cy) / sa)
        t_hit = min(tx, ty)
        ox, oy = cx + ca * t_hit, cy + sa * t_hit
        in_b.append(bm_p.verts.new((ix, iy, z_pb)))
        in_t.append(bm_p.verts.new((ix, iy, z_pt)))
        out_b.append(bm_p.verts.new((ox, oy, z_pb)))
        out_t.append(bm_p.verts.new((ox, oy, z_pt)))
    # Also fill the 4 exact outer square corners (0-1 NE, 2-3 NW, 4-5 SW, 6-7 SE)
    corners_xy = [(xmax, ymax), (xmin, ymax), (xmin, ymin), (xmax, ymin)]
    for k in range(8):
        kn = (k + 1) % 8
        bm_p.faces.new([in_b[k], out_b[k], out_b[kn], in_b[kn]])
        bm_p.faces.new([in_t[kn], out_t[kn], out_t[k], in_t[k]])
        bm_p.faces.new([in_b[k], in_b[kn], in_t[kn], in_t[k]])
    for ci, (cx_c, cy_c) in enumerate(corners_xy):
        k0 = ci * 2
        k1 = (k0 + 1) % 8
        cb = bm_p.verts.new((cx_c, cy_c, z_pb))
        ct = bm_p.verts.new((cx_c, cy_c, z_pt))
        bm_p.faces.new([out_b[k0], cb, out_b[k1]])
        bm_p.faces.new([out_t[k1], ct, out_t[k0]])
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    bm_p.to_mesh(mesh_p)
    bm_p.free()
    pend_obj = bpy.data.objects.new("Dome_Ceiling_Pendentives", mesh_p)
    link_obj(pend_obj, col)
    set_mat(pend_obj, mats["interior_cream"])
    drum_h = DOME_DRUM_Z1 - 11.58
    # White octagonal drum exterior + bright white interior drum (matches I10!)
    make_hollow_octagon("Dome_Drum_Core", 11.58, DOME_DRUM_Z1, DOME_R, DOME_R - 0.28, mats["white_concrete"])
    # Warm peach/cream octagonal transition ring right below sky-blue dome interior (exact match to I10!)
    make_hollow_octagon("Dome_Interior_PeachRing", 15.00, 15.55, DOME_R - 0.22, DOME_R - 0.42, mats["interior_cream"])

    for k in range(8):
        ang_corner = math.radians(k * 45 + 22.5)
        px = cx + math.cos(ang_corner) * (DOME_R + 0.04)
        py = cy + math.sin(ang_corner) * (DOME_R + 0.04)
        make_box(f"Dome_Drum_Pilaster_{k}", (px, py, 11.58 + drum_h * 0.5), (0.30, 0.30, drum_h + 0.08), col, mats["white_concrete"], bevel=0.015, rot=(0, 0, ang_corner))

        # Octagonal face windows (sky-blue exterior trim + stepped green-cross clerestory glass visible INSIDE & OUTSIDE — E10 & I10!)
        ang_face = math.radians(k * 45)
        apothem_out = DOME_R * math.cos(math.pi / 8)
        apothem_in = (DOME_R - 0.29) * math.cos(math.pi / 8)
        wx_o, wy_o = cx + math.cos(ang_face) * (apothem_out + 0.03), cy + math.sin(ang_face) * (apothem_out + 0.03)
        wx_i, wy_i = cx + math.cos(ang_face) * (apothem_in - 0.02),  cy + math.sin(ang_face) * (apothem_in - 0.02)

        make_box(f"Dome_Win_Frame_{k}", (wx_o, wy_o, 13.45), (0.14, 1.32, 2.25), col, mats["sky_trim"], bevel=0.01, rot=(0, 0, ang_face))
        # Exterior & Interior UV-mapped green-cross glass panes
        for tag, (gx, gy), sgn in [("Ext", (wx_o + math.cos(ang_face) * 0.08, wy_o + math.sin(ang_face) * 0.08), 1),
                                   ("Int", (wx_i, wy_i), -1)]:
            tan_v = Vector((-math.sin(ang_face), math.cos(ang_face), 0)) * (0.52 * sgn)
            c_v = Vector((gx, gy, 13.45))
            make_uv_quad(
                f"Dome_Win_Glass_{tag}_{k}",
                c_v - tan_v + Vector((0, 0, -0.95)),
                c_v + tan_v + Vector((0, 0, -0.95)),
                c_v + tan_v + Vector((0, 0,  0.95)),
                c_v - tan_v + Vector((0, 0,  0.95)),
                col, mats["stained_clerestory"]
            )

    make_hollow_octagon("Dome_Drum_Cornice", 15.16, 15.44, DOME_R + 0.30, DOME_R - 0.28, mats["white_concrete"])

    # Curved Octagonal Turquoise Dome Shell (BOTH exterior & inner sky-blue vaulted ceiling matching I10!)
    n_seg = 14
    for is_inner, r_scale, mat_shell in [(False, 1.0, mats["dome_turquoise"]), (True, 0.90, mats["dome_turquoise"])]:
        mesh = bpy.data.meshes.new("Dome_Shell_Interior" if is_inner else "Dome_Shell_Turquoise")
        bm = bmesh.new()
        rings = []
        for s in range(n_seg + 1):
            t = s / n_seg
            r = DOME_R * r_scale * (0.20 + 0.80 * math.cos(t * math.pi * 0.5) ** 0.72)
            z = (15.48 if is_inner else 15.40) + ((DOME_TOP_Z - 0.25 if is_inner else DOME_TOP_Z) - 15.40) * math.sin(t * math.pi * 0.5)
            rings.append([
                bm.verts.new((cx + math.cos(math.radians(k * 45 + 22.5)) * r,
                              cy + math.sin(math.radians(k * 45 + 22.5)) * r, z))
                for k in range(8)
            ])
        for s in range(n_seg):
            for k in range(8):
                kn = (k + 1) % 8
                if is_inner:
                    bm.faces.new([rings[s][kn], rings[s][k], rings[s + 1][k], rings[s + 1][kn]])
                else:
                    bm.faces.new([rings[s][k], rings[s][kn], rings[s + 1][kn], rings[s + 1][k]])
        if not is_inner:
            bm.faces.new(rings[-1])
        bm.to_mesh(mesh)
        bm.free()
        dome_obj = bpy.data.objects.new(mesh.name, mesh)
        link_obj(dome_obj, col)
        set_mat(dome_obj, mat_shell)

    # Luminous circular central Oculus Skylight inside the dome apex (exact match to I10!)
    make_cylinder("Dome_Interior_Oculus_Ring", (cx, cy, DOME_TOP_Z - 0.35), 0.62, 0.16, 20, col, mats["white_concrete"])
    make_cylinder("Dome_Interior_Oculus_Glow", (cx, cy, DOME_TOP_Z - 0.30), 0.52, 0.08, 20, col, mats["skylight"])

    # Eight Raised Crisp White Structural Ribs on Exterior Dome
    for k in range(8):
        ang = math.radians(k * 45 + 22.5)
        mesh_r = bpy.data.meshes.new(f"Dome_Rib_{k}")
        bm = bmesh.new()
        rib_rings = []
        for s in range(n_seg + 1):
            t = s / n_seg
            r_base = DOME_R * (0.22 + 0.78 * math.cos(t * math.pi * 0.5) ** 0.72)
            z = 15.40 + (DOME_TOP_Z - 15.40) * math.sin(t * math.pi * 0.5)
            rad_dir = Vector((math.cos(ang), math.sin(ang), 0))
            tan_dir = Vector((-math.sin(ang), math.cos(ang), 0))
            p_in = Vector((cx, cy, z)) + rad_dir * (r_base - 0.04)
            p_out = Vector((cx, cy, z)) + rad_dir * (r_base + 0.16)
            hw = 0.095 * (1.0 - 0.25 * t)
            rib_rings.append([
                bm.verts.new(p_in - tan_dir * hw), bm.verts.new(p_out - tan_dir * hw),
                bm.verts.new(p_out + tan_dir * hw), bm.verts.new(p_in + tan_dir * hw),
            ])
        for s in range(n_seg):
            r0, r1 = rib_rings[s], rib_rings[s + 1]
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
        bm.faces.new(rib_rings[0][::-1])
        bm.faces.new(rib_rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh_r)
        bm.free()
        robj = bpy.data.objects.new(f"Dome_Rib_{k}", mesh_r)
        link_obj(robj, col)
        set_mat(robj, mats["white_concrete"])

    # Lantern Cupola & Finial Cross
    make_cylinder("Dome_Lantern_Base", (cx, cy, 21.62), 0.72, 0.30, 8, col, mats["white_concrete"], smooth=False)
    make_cylinder("Dome_Lantern_Drum", (cx, cy, 22.15), 0.56, 0.80, 8, col, mats["dark_glass"], smooth=False)
    for k in range(8):
        ang = math.radians(k * 45)
        make_box(f"Dome_Lantern_Mullion_{k}", (cx + math.cos(ang) * 0.58, cy + math.sin(ang) * 0.58, 22.15), (0.10, 0.10, 0.85), col, mats["white_concrete"], bevel=0.005)
    make_cone("Dome_Lantern_Cap", (cx, cy, 22.88), 0.68, 0.10, 0.65, 8, col, mats["dome_turquoise"])
    make_box("Dome_Finial_V", (cx, cy, 23.60), (0.09, 0.09, 0.85), col, mats["white_concrete"], bevel=0.005)
    make_box("Dome_Finial_H", (cx, cy, 23.75), (0.48, 0.09, 0.09), col, mats["white_concrete"], bevel=0.005)


# ---------------------------------------------------------------------------
# 6. EAST SIDE CHAPEL ("ÁREA DE BÓVEDAS" WITH CARVED WOOD RETABLO — I18, I19, I44) & REAR
# ---------------------------------------------------------------------------
def build_east_and_rear(mats):
    col = "06_Capilla_Este_y_Posterior"

    # Rear Sacristy / Meeting Hall Full-Height Block
    make_box("Rear_Block_Wall", (9.65, 56.22, CENTRAL_ROOF_Z * 0.5), (NAVE_W + 0.45, 5.65, CENTRAL_ROOF_Z), col, mats["exterior_cream"], bevel=0.02)
    make_box("Rear_Cornice", (9.65, 59.15, CENTRAL_ROOF_Z + 0.08), (NAVE_W + 0.90, 0.55, 0.32), col, mats["white_concrete"], bevel=0.015)

    for gi, gx in enumerate([4.4, 9.6, 14.8]):
        for sub_x, h_w in [(-0.85, 2.05), (0.0, 2.45), (0.85, 2.05)]:
            build_stepped_window(f"Rear_UpperWin_{gi}_{sub_x:.1f}", (gx + sub_x, 59.08, 7.65), 0.72, h_w, "+Y", col, mats, glass_mat=mats["stained_clerestory"])
    for si, sx in enumerate([6.4, 13.0]):
        make_box(f"Rear_LowerWin_Frame_{si}", (sx, 59.14, 1.85), (2.10, 0.24, 1.95), col, mats["white_concrete"], bevel=0.015)
        make_box(f"Rear_LowerWin_Glass_{si}", (sx, 59.25, 1.85), (1.75, 0.06, 1.60), col, mats["stained_clerestory"], bevel=0.0)
        make_box(f"Rear_LowerWin_MulV_{si}", (sx, 59.28, 1.85), (0.06, 0.06, 1.62), col, mats["dark_iron"], bevel=0.004)
        make_box(f"Rear_LowerWin_MulH_{si}", (sx, 59.28, 1.85), (1.76, 0.06, 0.06), col, mats["dark_iron"], bevel=0.004)

    # East Side Chapel ("Área de Bóvedas", X = 19.27..27.72, Y = 33.1..47.95)
    make_box("East_Chapel_Wall_S", (23.50, 33.25, 3.20), (8.45, 0.40, 6.40), col, mats["interior_cream"], bevel=0.02)
    make_box("East_Chapel_Wall_N", (23.50, 47.75, 3.20), (8.45, 0.40, 6.40), col, mats["interior_cream"], bevel=0.02)
    make_box("East_Chapel_Wall_E1", (27.55, 35.3, 3.20), (0.55, 5.2, 6.40), col, mats["interior_cream"], bevel=0.02)
    make_box("East_Chapel_Wall_E2", (27.55, 45.3, 3.20), (0.55, 5.4, 6.40), col, mats["interior_cream"], bevel=0.02)
    make_box("East_Chapel_Roof",   (23.50, 40.30, 6.25), (8.45, 14.85, 0.30), col, mats["roof_concrete"], bevel=0.02)
    make_box("East_Chapel_Floor",  (23.50, 40.30, -0.06), (8.60, 14.85, 0.16), col, mats["marble"], bevel=0.0)

    # Pinkish-cloud vaulted interior ceiling + golden scroll ribs + glowing circular skylight (matches I18 & I44!)
    make_box("East_Chapel_IntCeiling", (23.50, 40.30, 5.95), (8.00, 14.2, 0.12), col, mats["chapel_vault"], bevel=0.0)
    for ry in (36.8, 43.8):
        make_box(f"East_Chapel_GoldRib_{ry}", (23.50, ry, 5.82), (7.80, 0.22, 0.24), col, mats["gold"], bevel=0.01)
    make_cylinder("East_Chapel_SkylightRing", (22.03, 40.27, 5.88), 0.72, 0.14, 24, col, mats["gold"])
    make_cylinder("East_Chapel_SkylightGlow", (22.03, 40.27, 5.86), 0.60, 0.08, 24, col, mats["skylight"])

    # Semicircular East Apse
    mesh_ap = bpy.data.meshes.new("East_Chapel_Apse")
    bm_ap = bmesh.new()
    n_ap, r_o, r_i = 16, 2.97, 2.62
    bo, to, bi, ti = [], [], [], []
    for k in range(n_ap + 1):
        ang = -math.pi * 0.5 + math.pi * (k / n_ap)
        ca, sa = math.cos(ang), math.sin(ang)
        bo.append(bm_ap.verts.new((27.72 + ca * r_o, 40.27 + sa * r_o, 0.0)))
        to.append(bm_ap.verts.new((27.72 + ca * r_o, 40.27 + sa * r_o, 6.40)))
        bi.append(bm_ap.verts.new((27.72 + ca * r_i, 40.27 + sa * r_i, 0.0)))
        ti.append(bm_ap.verts.new((27.72 + ca * r_i, 40.27 + sa * r_i, 6.40)))
    for k in range(n_ap):
        bm_ap.faces.new([bo[k], bo[k + 1], to[k + 1], to[k]])
        bm_ap.faces.new([bi[k + 1], bi[k], ti[k], ti[k + 1]])
        bm_ap.faces.new([to[k], to[k + 1], ti[k + 1], ti[k]])
    bmesh.ops.recalc_face_normals(bm_ap, faces=bm_ap.faces)
    bm_ap.to_mesh(mesh_ap)
    bm_ap.free()
    ap_obj = bpy.data.objects.new("East_Chapel_Apse", mesh_ap)
    link_obj(ap_obj, col)
    set_mat(ap_obj, mats["exterior_cream"])
    make_cylinder("East_Chapel_ApseCap", (27.72, 40.27, 6.50), 3.12, 0.26, 24, col, mats["white_concrete"])
    make_cylinder("East_Chapel_ApseSkyRim", (27.72, 40.27, 6.66), 3.14, 0.12, 24, col, mats["sky_trim"])

    # CARVED DARK MAHOGANY GOTHIC RETABLO INSIDE EAST CHAPEL (Exact match to I19!)
    rx, ry = 27.60, 40.27
    # Base plinth & Gothic triple-arch altar table
    make_box("EastChapel_Retablo_Base", (rx, ry, 0.85), (0.65, 3.20, 1.70), col, mats["wood"], bevel=0.02)
    make_box("EastChapel_Retablo_AltarTop", (rx - 0.35, ry, 1.15), (0.85, 2.35, 0.14), col, mats["wood"], bevel=0.015)
    for ay in (ry - 0.85, ry - 0.28, ry + 0.28, ry + 0.85):
        make_cylinder(f"EastChapel_AltarCol_{ay:.2f}", (rx - 0.65, ay, 0.56), 0.06, 1.12, 10, col, mats["wood"])
    # Carved upper body + side scroll wings + 4 Gothic pinnacles
    make_box("EastChapel_Retablo_Mid", (rx + 0.10, ry, 2.75), (0.42, 1.70, 2.15), col, mats["wood"], bevel=0.02)
    for sgn in (-1, 1):
        make_box(f"EastChapel_Retablo_Wing_{sgn}", (rx + 0.12, ry + sgn * 1.18, 2.25), (0.30, 0.72, 1.15), col, mats["wood"], bevel=0.02)
        make_cone(f"EastChapel_Retablo_PinOut_{sgn}", (rx + 0.08, ry + sgn * 1.52, 3.15), 0.14, 0.02, 0.95, 4, col, mats["wood"])
        make_cone(f"EastChapel_Retablo_PinIn_{sgn}",  (rx + 0.04, ry + sgn * 0.82, 4.35), 0.16, 0.02, 1.25, 4, col, mats["wood"])
    # Tall central carved Gothic spire canopy
    make_box("EastChapel_Retablo_Canopy", (rx - 0.08, ry, 4.15), (0.55, 1.48, 0.65), col, mats["wood"], bevel=0.02)
    make_cone("EastChapel_Retablo_Spire", (rx + 0.02, ry, 5.10), 0.62, 0.04, 1.45, 4, col, mats["wood"])
    # REAL Gilded Framed Virgin Icon (from I19!) facing -X into the chapel
    make_box("EastChapel_Icon_GoldFrame", (rx - 0.13, ry, 2.80), (0.08, 1.26, 1.54), col, mats["gold"], bevel=0.01)
    make_uv_quad(
        "EastChapel_Icon_Art",
        (rx - 0.19, ry + 0.56, 2.10),
        (rx - 0.19, ry - 0.56, 2.10),
        (rx - 0.19, ry - 0.56, 3.50),
        (rx - 0.19, ry + 0.56, 3.50),
        col, mats["icon_capilla_este"]
    )
    # 2 pews inside the East Chapel facing the icon (I19!)
    for pi, px_p in enumerate([24.8, 23.6]):
        make_box(f"EastChapel_PewSeat_{pi}", (px_p, ry, 0.46), (0.42, 3.20, 0.06), col, mats["wood"], bevel=0.01)
        make_box(f"EastChapel_PewBack_{pi}", (px_p - 0.18, ry, 0.78), (0.06, 3.20, 0.54), col, mats["wood"], bevel=0.01)

    # Exterior Barrel Vaults on top of East Chapel + Lantern Cupola
    for vi, vy in enumerate([35.20, 40.27, 45.60]):
        make_cylinder(f"East_BarrelVault_{vi}", (23.25, vy, 6.35), 1.75, 6.9, 20, col, mats["roof_concrete"], rot=(0, math.radians(90), 0))
    make_cylinder("East_Cupolin_Drum", (22.03, 40.27, 7.65), 0.78, 1.45, 12, col, mats["white_concrete"])
    make_cylinder("East_Cupolin_Cap", (22.03, 40.27, 8.65), 0.85, 0.65, 12, col, mats["dome_turquoise"])

    # Attached East Annex ("Tramo de Casa")
    make_box("East_Casa_Annex", (22.04, 19.50, 2.45), (5.54, 17.0, 7.90), col, mats["exterior_cream"], bevel=0.02)
    make_box("East_Casa_RoofRim", (22.04, 19.50, 6.48), (5.75, 17.2, 0.24), col, mats["white_concrete"], bevel=0.015)


# ---------------------------------------------------------------------------
# 7. INTERIOR MASTERPIECE — GOTHIC WOOD-CLAD ARCADES, VAULTED CEILING,
#    NEO-GOTHIC RETABLO MAYOR, SIDE APSE CHAPELS, FLOOR & PEWS (I01-I44!)
# ---------------------------------------------------------------------------
def build_pointed_arch_spandrel(name, p0_xy, p1_xy, thick, z_spring, z_apex, z_top, col_name,
                                wall_mat, wood_mat, wood_trim=0.055, segs=10):
    """Build a true 2-center pointed Gothic arch spandrel wall + dark mahogany wood intrados cladding."""
    v0 = Vector((p0_xy[0], p0_xy[1], 0.0))
    v1 = Vector((p1_xy[0], p1_xy[1], 0.0))
    span_vec = v1 - v0
    span = span_vec.length
    if span < 0.4:
        return
    u_dir = span_vec.normalized()
    n_dir = Vector((-u_dir.y, u_dir.x, 0.0))  # perpendicular thickness direction
    ht = thick * 0.5

    # Generate pointed Gothic arch curve points (u from 0 -> span, z from z_spring -> z_apex -> z_spring)
    arch_pts = []
    half_s = span * 0.5
    rise = z_apex - z_spring
    # Left half: 0 .. segs
    for i in range(segs + 1):
        t = i / float(segs)
        # Smooth pointed ogive curve: rises steeply at spring, meets at crisp pointed apex
        u = half_s * (1.0 - math.cos(t * math.pi * 0.5))
        z = z_spring + rise * math.sin(t * math.pi * 0.5) ** 0.82
        arch_pts.append((u, z))
    # Right half: segs-1 .. 0
    for i in range(segs - 1, -1, -1):
        u_l, z_l = arch_pts[i]
        arch_pts.append((span - u_l, z_l))

    # 1. Cream Stucco Spandrel Wall above the pointed arch
    bm = bmesh.new()
    mesh = bpy.data.meshes.new(name + "_Spandrel")
    n_pts = len(arch_pts)
    f_bot, f_top, b_bot, b_top = [], [], [], []
    for (u, z) in arch_pts:
        base = v0 + u_dir * u
        f_bot.append(bm.verts.new(base + n_dir * ht + Vector((0, 0, z))))
        f_top.append(bm.verts.new(base + n_dir * ht + Vector((0, 0, z_top))))
        b_bot.append(bm.verts.new(base - n_dir * ht + Vector((0, 0, z))))
        b_top.append(bm.verts.new(base - n_dir * ht + Vector((0, 0, z_top))))
    for i in range(n_pts - 1):
        bm.faces.new([f_bot[i], f_bot[i + 1], f_top[i + 1], f_top[i]])
        bm.faces.new([b_bot[i + 1], b_bot[i], b_top[i], b_top[i + 1]])
        bm.faces.new([f_top[i], f_top[i + 1], b_top[i + 1], b_top[i]])
    # End vertical caps
    bm.faces.new([b_bot[0], f_bot[0], f_top[0], b_top[0]])
    bm.faces.new([f_bot[-1], b_bot[-1], b_top[-1], f_top[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name + "_Spandrel", mesh)
    link_obj(obj, col_name)
    set_mat(obj, wall_mat)

    # 2. Rich Varnished Mahogany Wood Arch Intrados & Proud Moulded Face Trim (matches I02, I12, I38, I42!)
    bm_w = bmesh.new()
    mesh_w = bpy.data.meshes.new(name + "_WoodArch")
    wt_ht = ht + 0.025  # proud slightly over stucco face like real wood trim!
    r_in, r_out = 0.0, 0.14  # wood arch band width radial into spandrel
    rings = []
    for i, (u, z) in enumerate(arch_pts):
        # Compute inward radial normal in (u, z) plane
        i_prev = max(0, i - 1)
        i_next = min(n_pts - 1, i + 1)
        du = arch_pts[i_next][0] - arch_pts[i_prev][0]
        dz = arch_pts[i_next][1] - arch_pts[i_prev][1]
        L = math.hypot(du, dz) or 1.0
        # Normal pointing upward/outward into spandrel
        nu, nz = -dz / L, du / L
        base_in = v0 + u_dir * (u + nu * (-0.01)) + Vector((0, 0, z + nz * (-0.01)))
        base_out = v0 + u_dir * (u + nu * r_out) + Vector((0, 0, min(z_top - 0.02, z + nz * r_out)))
        rings.append([
            bm_w.verts.new(base_in + n_dir * wt_ht),
            bm_w.verts.new(base_out + n_dir * wt_ht),
            bm_w.verts.new(base_out - n_dir * wt_ht),
            bm_w.verts.new(base_in - n_dir * wt_ht),
        ])
    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_w.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
    bm_w.faces.new(rings[0][::-1])
    bm_w.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    bm_w.to_mesh(mesh_w)
    bm_w.free()
    for p in mesh_w.polygons:
        p.use_smooth = True
    wobj = bpy.data.objects.new(name + "_WoodArch", mesh_w)
    link_obj(wobj, col_name)
    set_mat(wobj, wood_mat)
    es = wobj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(40)


def build_retablo_mayor_and_chapels(mats):
    """Build the Neo-Gothic White-and-Gold Main Retablo, Angel Mural, Altar & Flanking Apse Chapels (I05-I09, I25-I30)."""
    col = "07_Interior_Retablo_Capillas"
    cx = CHURCH_CENTER_X

    # 1. FULL CELESTIAL SKY & FLANKING ANGELS MURAL BACKDROP (Real photo texture from I06!)
    make_uv_quad(
        "Sanctuary_Angel_Mural",
        (AXES_X["B"] + 0.28, 53.12, 0.90),
        (AXES_X["C"] - 0.28, 53.12, 0.90),
        (AXES_X["C"] - 0.28, 53.12, 10.95),
        (AXES_X["B"] + 0.28, 53.12, 10.95),
        col, mats["mural_retablo"]
    )

    # 2. DARK VARNISHED HARDWOOD PRESBYTERY PLATFORM & 5 STEPS (matches I05, I28!)
    make_box("Interior_Sanctuary_Platform", (cx, 48.20, 0.45), (14.4, 10.0, 0.90), col, mats["wood"], bevel=0.015)
    for s in range(5):
        st_y = 43.20 - (4 - s) * 0.34
        st_h = (s + 1) * 0.18
        make_box(f"Interior_Sanctuary_Step_{s}", (cx, st_y, st_h * 0.5), (9.8, 0.36, st_h), col, mats["wood"], bevel=0.01)
        # Crimson carpet runner climbing up the center of the steps!
        make_box(f"Interior_Sanctuary_CarpetStep_{s}", (cx, st_y - 0.01, st_h + 0.008), (1.60, 0.37, 0.018), col, mats["crimson"], bevel=0.0)
    make_box("Interior_Sanctuary_CarpetTop", (cx, 45.2, 0.912), (2.20, 4.2, 0.018), col, mats["crimson"], bevel=0.0)

    # 3. AUTHENTIC ALTAR TABLE (Pale Green Ceramic Tile Base + 4 Classical Columns + White Linen Cloth — I30, I06!)
    ay = 46.80
    make_box("Interior_Altar_Base", (cx, ay, 1.40), (2.55, 0.92, 1.00), col, mats["altar_green"], bevel=0.012)
    for sx in (-1.18, 1.18):
        for sy in (-0.42, 0.42):
            make_cylinder(f"Interior_Altar_Col_{sx:.1f}_{sy:.1f}", (cx + sx, ay + sy, 1.40), 0.095, 1.00, 12, col, mats["marble"])
            make_box(f"Interior_Altar_Cap_{sx:.1f}_{sy:.1f}", (cx + sx, ay + sy, 1.88), (0.24, 0.24, 0.08), col, mats["gold"], bevel=0.008)
    # White draped linen altar cloth + top mensa + golden cross emblem & candlesticks
    make_box("Interior_Altar_TopCloth", (cx, ay, 1.97), (2.92, 1.24, 0.14), col, mats["altar_linen"], bevel=0.018)
    make_box("Interior_Altar_ClothDrapeF", (cx, ay - 0.62, 1.80), (2.92, 0.04, 0.30), col, mats["altar_linen"], bevel=0.01)
    make_box("Interior_Altar_ClothDrapeL", (cx - 1.46, ay, 1.72), (0.04, 1.24, 0.46), col, mats["altar_linen"], bevel=0.01)
    make_box("Interior_Altar_ClothDrapeR", (cx + 1.46, ay, 1.72), (0.04, 1.24, 0.46), col, mats["altar_linen"], bevel=0.01)
    for cx_c in (cx - 1.15, cx + 1.15):
        make_cylinder(f"Altar_CandleBase_{cx_c:.1f}", (cx_c, ay, 2.12), 0.07, 0.16, 10, col, mats["gold"])
        make_cylinder(f"Altar_CandleWax_{cx_c:.1f}", (cx_c, ay, 2.34), 0.032, 0.30, 10, col, mats["altar_linen"])

    # 4. MASTERPIECE 3D NEO-GOTHIC WHITE & GOLD RETABLO MAYOR (I06, I25, I26!)
    ry = 52.35
    # 4A. Lower Predella (Z=0.90..3.65, width=6.0m): white Gothic blind arcade + gold arches + crimson inlays
    make_box("Retablo_Predella_Core", (cx, ry + 0.18, 2.28), (5.80, 0.72, 2.75), col, mats["interior_plaster"], bevel=0.02)
    make_box("Retablo_Predella_Cornice", (cx, ry - 0.16, 3.68), (6.30, 0.92, 0.18), col, mats["gold"], bevel=0.015)
    make_box("Retablo_Predella_MidBelt", (cx, ry - 0.16, 2.15), (6.05, 0.82, 0.12), col, mats["gold"], bevel=0.01)
    # Blind Gothic panels & crimson vertical accents across predella
    for px_off in (-2.55, -1.75, -0.95, 0.0, 0.95, 1.75, 2.55):
        make_box(f"Retablo_Predella_Pil_{px_off:.2f}", (cx + px_off, ry - 0.19, 2.90), (0.14, 0.14, 1.48), col, mats["interior_plaster"], bevel=0.008)
        make_box(f"Retablo_Predella_GoldTrim_{px_off:.2f}", (cx + px_off, ry - 0.25, 2.90), (0.06, 0.06, 1.44), col, mats["gold"], bevel=0.004)
    for px_in in (-2.15, -1.35, 1.35, 2.15):
        make_box(f"Retablo_Predella_Crimson_{px_in:.2f}", (cx + px_in, ry - 0.18, 2.88), (0.18, 0.06, 1.15), col, mats["crimson"], bevel=0.005)
    # Flanking dark mahogany sacristy doors with gilded triangular Gothic gables (clearly seen in I25!)
    for sgn in (-1, 1):
        dx = cx + sgn * 3.45
        make_box(f"Retablo_SideDoor_{sgn}", (dx, ry + 0.30, 2.00), (1.10, 0.22, 2.20), col, mats["wood"], bevel=0.012)
        make_box(f"Retablo_SideDoorFrame_{sgn}", (dx, ry + 0.22, 2.05), (1.28, 0.16, 2.32), col, mats["interior_plaster"], bevel=0.01)
        make_cone(f"Retablo_SideDoorGable_{sgn}", (dx, ry + 0.18, 3.85), 0.72, 0.03, 1.35, 4, col, mats["gold"], rot=(0, 0, math.radians(45)))

    # Presidential Chair (Sede) & 4 Red-and-Gold Clergy Chairs in front of Predella (I25!)
    for ci, (ox, is_center) in enumerate([(-1.95, False), (-1.30, False), (0.0, True), (1.30, False), (1.95, False)]):
        ch_w = 0.72 if is_center else 0.52
        ch_h = 1.45 if is_center else 1.12
        make_box(f"Sede_Seat_{ci}", (cx + ox, ry - 0.55, 1.32), (ch_w, 0.54, 0.14), col, mats["crimson"], bevel=0.01)
        make_box(f"Sede_Back_{ci}", (cx + ox, ry - 0.30, 1.32 + ch_h * 0.42), (ch_w * 0.90, 0.10, ch_h * 0.78), col, mats["crimson"], bevel=0.01)
        make_box(f"Sede_GoldFrame_{ci}", (cx + ox, ry - 0.28, 1.32 + ch_h * 0.42), (ch_w * 1.04, 0.08, ch_h * 0.88), col, mats["gold"], bevel=0.01)

    # 4B. Main Tier — 3 Illuminated Gothic Niches (Z=3.75..6.80, matching I06, I25, I26!)
    make_box("Retablo_MainTier_Body", (cx, ry + 0.22, 5.25), (5.60, 0.65, 3.05), col, mats["interior_plaster"], bevel=0.02)
    make_box("Retablo_MainTier_Cornice", (cx, ry - 0.14, 6.82), (4.60, 0.82, 0.22), col, mats["gold"], bevel=0.015)

    # Central Grand Crimson-Backed Niche (X=cx, W=1.65, H=2.65)
    make_box("Retablo_CenterNiche_Back", (cx, ry - 0.08, 5.15), (1.68, 0.14, 2.55), col, mats["crimson"], bevel=0.01)
    make_box("Retablo_CenterNiche_GoldArch", (cx, ry - 0.22, 5.15), (1.96, 0.16, 2.75), col, mats["gold"], bevel=0.015)
    # Recessed hollow look: bring crimson forward of gold frame center
    make_box("Retablo_CenterNiche_CrimsonIn", (cx, ry - 0.26, 5.05), (1.42, 0.12, 2.25), col, mats["crimson"], bevel=0.01)
    # Sculpted golden-robed Archangel/Saint statue inside center niche
    make_cylinder("Retablo_CenterStatue_Base", (cx, ry - 0.38, 4.02), 0.26, 0.24, 12, col, mats["gold"])
    make_cone("Retablo_CenterStatue_Robe", (cx, ry - 0.38, 4.82), 0.26, 0.14, 1.36, 12, col, mats["gold"], smooth=True)
    make_cylinder("Retablo_CenterStatue_Head", (cx, ry - 0.38, 5.66), 0.11, 0.20, 12, col, mats["marble"])

    # Left & Right Illuminated Side Niches (X = cx +- 2.05)
    for sgn, robe_mat in [(-1, mats["dark_marble"]), (1, mats["marble"])]:
        nx = cx + sgn * 2.05
        make_box(f"Retablo_SideNiche_Glow_{sgn}", (nx, ry - 0.14, 5.15), (1.08, 0.14, 2.45), col, mats["niche_glow"], bevel=0.0)
        # Side piers framing each niche
        for sub_s in (-0.64, 0.64):
            make_box(f"Retablo_SideNiche_Pier_{sgn}_{sub_s:.1f}", (nx + sub_s, ry - 0.26, 5.20), (0.22, 0.34, 2.75), col, mats["interior_plaster"], bevel=0.01)
            make_box(f"Retablo_SideNiche_GoldCol_{sgn}_{sub_s:.1f}", (nx + sub_s, ry - 0.42, 5.20), (0.08, 0.08, 2.65), col, mats["gold"], bevel=0.005)
        # Soaring Gothic pointed pinnacle crowning each side niche!
        make_cone(f"Retablo_SideNiche_Spire_{sgn}", (nx, ry - 0.16, 7.65), 0.72, 0.03, 1.85, 4, col, mats["gold"], rot=(0, 0, math.radians(45)))
        make_cone(f"Retablo_SideNiche_SpireW_{sgn}", (nx, ry - 0.12, 7.55), 0.66, 0.05, 1.65, 4, col, mats["interior_plaster"], rot=(0, 0, math.radians(45)))
        # Statue inside side niche
        make_cylinder(f"Retablo_SideStatue_Base_{sgn}", (nx, ry - 0.26, 4.02), 0.20, 0.22, 10, col, mats["gold"])
        make_cone(f"Retablo_SideStatue_Robe_{sgn}", (nx, ry - 0.26, 4.82), 0.22, 0.12, 1.38, 12, col, robe_mat, smooth=True)
        make_cylinder(f"Retablo_SideStatue_Head_{sgn}", (nx, ry - 0.26, 5.64), 0.10, 0.18, 12, col, mats["marble"])

    # 8 Slender Crocketed Gothic Pinnacles / Finials across the Retablo (iconic silhouette in I06 & I25!)
    for pi, px_off in enumerate([-2.82, -1.30, -1.02, 1.02, 1.30, 2.82]):
        z_pin = 7.40 if abs(px_off) > 2.0 else 7.85
        make_box(f"Retablo_PinnacleShaft_{pi}", (cx + px_off, ry - 0.28, z_pin - 0.45), (0.16, 0.16, 1.15), col, mats["interior_plaster"], bevel=0.008)
        make_cone(f"Retablo_PinnacleTip_{pi}", (cx + px_off, ry - 0.28, z_pin + 0.55), 0.14, 0.015, 0.95, 4, col, mats["gold"])

    # 4C. Crown Baldaquín Tier — Virgen de la Merced & Soaring Gothic Spire + Cross (Z=6.85..10.45!)
    make_box("Retablo_Crown_Base", (cx, ry - 0.05, 7.02), (1.92, 0.92, 0.28), col, mats["gold"], bevel=0.015)
    make_box("Retablo_Crown_GlowBack", (cx, ry + 0.12, 7.90), (1.35, 0.14, 1.65), col, mats["niche_glow"], bevel=0.0)
    # Crimson inner curtains framing the Virgin
    for sgn in (-0.58, 0.58):
        make_box(f"Retablo_Crown_Curtain_{sgn:.1f}", (cx + sgn, ry - 0.06, 7.90), (0.24, 0.24, 1.55), col, mats["crimson"], bevel=0.01)
    # 4 slender gilded Gothic canopy piers
    for sx in (-0.82, 0.82):
        for sy in (-0.38, 0.26):
            make_box(f"Retablo_Crown_Pier_{sx:.1f}_{sy:.1f}", (cx + sx, ry + sy, 7.95), (0.14, 0.14, 1.70), col, mats["gold"], bevel=0.008)
    # Luminous Virgen de la Merced statue in white & gold!
    make_cone("Retablo_Virgen_Robe", (cx, ry - 0.10, 7.75), 0.26, 0.12, 1.25, 14, col, mats["altar_linen"], smooth=True)
    make_cylinder("Retablo_Virgen_Head", (cx, ry - 0.10, 8.48), 0.095, 0.18, 12, col, mats["marble"])
    make_cylinder("Retablo_Virgen_Crown", (cx, ry - 0.10, 8.62), 0.11, 0.08, 10, col, mats["gold"])
    # Soaring Neo-Gothic Spire & Finial Cross at the Apex!
    make_cone("Retablo_Crown_SpireGold", (cx, ry - 0.06, 9.48), 0.95, 0.04, 1.65, 4, col, mats["gold"], rot=(0, 0, math.radians(45)))
    make_cone("Retablo_Crown_SpireWhite", (cx, ry - 0.06, 9.42), 0.86, 0.06, 1.50, 4, col, mats["interior_plaster"], rot=(0, 0, math.radians(45)))
    make_box("Retablo_ApexCross_V", (cx, ry - 0.06, 10.48), (0.09, 0.08, 0.62), col, mats["gold"], bevel=0.005)
    make_box("Retablo_ApexCross_H", (cx, ry - 0.06, 10.58), (0.38, 0.08, 0.09), col, mats["gold"], bevel=0.005)

    # 5. LEFT (WEST) PRESBYTERY APSE CHAPEL — Balustrade + Tabernacle + Mosaic Mural (I27!)
    lx = 2.48
    make_box("LeftChapel_Steps", (lx, 50.6, 0.28), (4.30, 4.80, 0.56), col, mats["wood"], bevel=0.015)
    # Turned wooden communion railing (comulgatorio at Y=49.4)
    make_box("LeftChapel_RailTop", (lx, 49.40, 1.55), (4.20, 0.14, 0.08), col, mats["wood"], bevel=0.008)
    make_box("LeftChapel_RailBot", (lx, 49.40, 0.68), (4.20, 0.14, 0.08), col, mats["wood"], bevel=0.008)
    for bi in range(15):
        bx = 0.55 + bi * (3.85 / 14.0)
        make_cylinder(f"LeftChapel_Baluster_{bi}", (bx, 49.40, 1.12), 0.028, 0.84, 8, col, mats["wood"])
    # Side altar table + gilded dome tabernacle
    make_box("LeftChapel_Altar", (lx, 52.20, 1.05), (2.20, 0.85, 0.98), col, mats["altar_linen"], bevel=0.015)
    make_box("LeftChapel_Tabernacle", (lx, 52.40, 1.82), (0.58, 0.45, 0.56), col, mats["gold"], bevel=0.01)
    make_cone("LeftChapel_TabernacleDome", (lx, 52.40, 2.28), 0.30, 0.04, 0.36, 12, col, mats["marble"], smooth=True)
    # REAL Tiled Mosaic Mural on North Wall (from I27!)
    make_uv_quad(
        "LeftChapel_Mosaic_Mural",
        (0.45, 53.10, 1.55),
        (4.50, 53.10, 1.55),
        (4.50, 53.10, 5.25),
        (0.45, 53.10, 5.25),
        col, mats["mural_capilla_izq"]
    )

    # 6. RIGHT (EAST) PRESBYTERY APSE CHAPEL — Calvario Crucifixion Triptych & Paschal Candle (I07, I28!)
    ex = 16.75
    make_box("RightChapel_Steps", (ex, 50.6, 0.28), (4.30, 4.80, 0.56), col, mats["wood"], bevel=0.015)
    make_box("RightChapel_AltarBase", (ex, 52.20, 1.04), (2.55, 0.85, 0.96), col, mats["gold"], bevel=0.015)
    make_box("RightChapel_AltarTop", (ex, 52.20, 1.58), (2.75, 1.00, 0.14), col, mats["interior_plaster"], bevel=0.015)
    # White & gold Gothic triptych frame
    make_box("RightChapel_TriptychBack", (ex, 52.65, 3.15), (2.65, 0.25, 3.05), col, mats["interior_plaster"], bevel=0.015)
    make_box("RightChapel_TriptychGold", (ex, 52.50, 3.15), (2.82, 0.12, 3.20), col, mats["gold"], bevel=0.012)
    make_box("RightChapel_TriptychIn",   (ex, 52.44, 3.10), (2.32, 0.10, 2.75), col, mats["interior_plaster"], bevel=0.01)
    # Central dark-wood Crucifix + 2 flanking statues
    make_box("RightChapel_CrossV", (ex, 52.32, 3.25), (0.14, 0.10, 2.35), col, mats["wood"], bevel=0.008)
    make_box("RightChapel_CrossH", (ex, 52.32, 3.72), (1.35, 0.10, 0.14), col, mats["wood"], bevel=0.008)
    for sgn, smat in [(-0.82, mats["pew_cushion"]), (0.82, mats["wood"])]:
        make_cone(f"RightChapel_Statue_{sgn:.1f}", (ex + sgn, 52.30, 2.40), 0.18, 0.10, 1.25, 10, col, smat, smooth=True)
    # Tall Paschal Candle (Cirio Pascual visible in foreground of I07 & I28!)
    make_cylinder("RightChapel_PaschalStand", (ex + 1.45, 47.6, 0.55), 0.16, 1.10, 12, col, mats["wood"])
    make_cylinder("RightChapel_PaschalWax",   (ex + 1.45, 47.6, 1.55), 0.085, 0.95, 14, col, mats["altar_linen"])


def build_interior_base(mats):
    col = "07_Interior_Base"
    cx = CHURCH_CENTER_X

    # 1. PATTERNED DIAGONAL CREAM-MARBLE FLOOR + CHARCOAL BORDER + RED CARPET RUNNER (I02, I20, I38!)
    make_uv_quad(
        "Interior_Nave_Floor",
        (0.15, 0.45, 0.012),
        (19.12, 0.45, 0.012),
        (19.12, 53.30, 0.012),
        (0.15, 53.30, 0.012),
        col, mats["floor_nave"], uv_scale=(14.0, 38.0)
    )
    # Solid dark slab underneath floor so no light leaks from below
    make_box("Interior_Nave_SubFloor", (cx, 27.0, -0.12), (19.0, 53.0, 0.18), col, mats["concrete_plinth"], bevel=0.0)
    # Crisp dark charcoal marble border stripes flanking central aisle (exact match to I02 & I38!)
    for bx in (cx - 1.22, cx + 1.22):
        make_box(f"Interior_AisleBorder_{bx:.2f}", (bx, 21.8, 0.018), (0.14, 41.2, 0.008), col, mats["dark_marble"], bevel=0.0)
    # Permanent crimson red central aisle carpet runner (narrowed to 1.02m so diagonal marble tiles + dark border shine on both sides like I02!)
    make_box("Interior_Central_RedCarpet", (cx, 23.0, 0.024), (1.02, 38.8, 0.012), col, mats["crimson"], bevel=0.0)

    # 2. CURVED VAULTED CENTRAL NAVE CEILING + TRANSVERSE ARCH RIBS (I02, I04, I11, I34, I35, I41!)
    def make_vaulted_ceiling(name, y0, y1):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        n_arc = 14
        x0, x1 = AXES_X["B"] + 0.20, AXES_X["C"] - 0.20
        half_w = (x1 - x0) * 0.5
        z_edge = 10.25
        z_rise = 0.72
        r0, r1 = [], []
        for i in range(n_arc + 1):
            t = i / float(n_arc)
            ang = math.pi * (1.0 - t)
            x = cx + math.cos(ang) * half_w
            z = z_edge + math.sin(ang) * z_rise
            r0.append(bm.verts.new((x, y0, z)))
            r1.append(bm.verts.new((x, y1, z)))
        for i in range(n_arc):
            bm.faces.new([r0[i], r1[i], r1[i + 1], r0[i + 1]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, mesh)
        link_obj(o, col)
        set_mat(o, mats["interior_plaster"])
        return o

    # Split neatly around the crossing dome bay (Y=37.60..42.96)!
    make_vaulted_ceiling("Interior_Ceiling_Front", 0.65, 37.60)
    make_vaulted_ceiling("Interior_Ceiling_Rear", 42.96, 53.25)

    # Curved Warm-Cream Transverse Vault Ribs at every bay axis (matches I02, I10, I34, I35, I41!)
    for ax_num in range(3, 12):
        y_rib = AXES_Y[ax_num]
        bm = bmesh.new()
        mesh = bpy.data.meshes.new(f"Interior_VaultRib_Ax{ax_num}")
        n_arc = 16
        x0, x1 = AXES_X["B"] + 0.22, AXES_X["C"] - 0.22
        half_w = (x1 - x0) * 0.5
        z_spring_rib = 9.70
        z_crown_rib = 10.92
        rw, rd = 0.26, 0.34
        rings = []
        for i in range(n_arc + 1):
            t = i / float(n_arc)
            ang = math.pi * (1.0 - t)
            x_in = cx + math.cos(ang) * (half_w - 0.14)
            z_in = z_spring_rib + math.sin(ang) * (z_crown_rib - z_spring_rib) - 0.24
            x_out = cx + math.cos(ang) * (half_w + 0.05)
            z_out = z_spring_rib + math.sin(ang) * (z_crown_rib - z_spring_rib) + 0.12
            rings.append([
                bm.verts.new((x_in,  y_rib - rw * 0.5, z_in)),
                bm.verts.new((x_out, y_rib - rw * 0.5, z_out)),
                bm.verts.new((x_out, y_rib + rw * 0.5, z_out)),
                bm.verts.new((x_in,  y_rib + rw * 0.5, z_in)),
            ])
        for i in range(n_arc):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        robj = bpy.data.objects.new(f"Interior_VaultRib_Ax{ax_num}", mesh)
        link_obj(robj, col)
        set_mat(robj, mats["interior_cream"])

        # Vertical upper clerestory pilasters supporting each rib (Z=6.50..9.85)
        for sx_p in (AXES_X["B"] + 0.30, AXES_X["C"] - 0.30):
            make_box(f"Interior_ClerRibPier_{ax_num}_{sx_p:.1f}", (sx_p, y_rib, 8.18), (0.24, 0.28, 3.35), col, mats["interior_cream"], bevel=0.01)

    # 3. POINTED GOTHIC NAVE ARCADES WITH MAHOGANY WOOD CLADDING + SKY-BLUE CORNICE (I02, I12, I36-I43!)
    arcade_axes = [12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2]
    for side_name, col_x, in_sgn in [("Left", AXES_X["B"], 1.0), ("Right", AXES_X["C"], -1.0)]:
        # Continuous crisp white molded cornice + SIGNATURE SKY-BLUE TRIM BAND along full length of nave!
        make_box(f"Interior_NaveCorniceW_{side_name}", (col_x + in_sgn * 0.32, 27.0, 6.26), (0.32, 52.4, 0.24), col, mats["interior_plaster"], bevel=0.01)
        make_box(f"Interior_NaveCorniceBlue_{side_name}", (col_x + in_sgn * 0.42, 27.0, 6.46), (0.26, 52.4, 0.16), col, mats["sky_trim"], bevel=0.008)

        # Columns with marble plinths, mahogany wood cladding on bay faces, and cream-white nave pilasters!
        for ax_num in arcade_axes:
            if ax_num == 2:
                continue
            y = AXES_Y[ax_num]
            # Marble floor plinth + terracotta trim
            make_box(f"Interior_ColPlinth_{side_name}_{ax_num}", (col_x, y, 0.14), (0.76, 0.76, 0.28), col, mats["marble"], bevel=0.012)
            # Core column clad in RICH VARNISHED MAHOGANY WOOD up to springing line (Z=0.28..3.75 — exact match to I38, I39!)
            make_box(f"Interior_ColWood_{side_name}_{ax_num}", (col_x, y, 2.02), (0.58, 0.62, 3.50), col, mats["wood"], bevel=0.015)
            # Upper column pier above springing
            make_box(f"Interior_ColUpper_{side_name}_{ax_num}", (col_x, y, 5.05), (0.52, 0.56, 2.65), col, mats["interior_cream"], bevel=0.012)
            # White vertical nave-face pilaster + classic molded capital rising to cornice (matches I02, I12!)
            make_box(f"Interior_ColPilaster_{side_name}_{ax_num}", (col_x + in_sgn * 0.30, y, 3.22), (0.14, 0.42, 5.95), col, mats["interior_plaster"], bevel=0.01)
            make_box(f"Interior_ColCap_{side_name}_{ax_num}", (col_x + in_sgn * 0.34, y, 6.08), (0.24, 0.56, 0.20), col, mats["interior_plaster"], bevel=0.01)

        # Pointed Gothic longitudinal arches connecting consecutive column axes!
        for k in range(len(arcade_axes) - 1):
            ya = AXES_Y[arcade_axes[k]] + 0.28
            yb = AXES_Y[arcade_axes[k + 1]] - 0.28
            if yb - ya < 1.2:
                continue
            build_pointed_arch_spandrel(
                f"NaveArch_{side_name}_{arcade_axes[k]}_{arcade_axes[k+1]}",
                (col_x, ya), (col_x, yb),
                thick=0.50, z_spring=3.45, z_apex=5.78, z_top=6.32,
                col_name=col, wall_mat=mats["interior_cream"], wood_mat=mats["wood"], segs=9
            )

            # Framed Stations of the Cross (Vía Crucis) dark wood relief plaques on arcade spandrels (I02, I12, I36!)
            if arcade_axes[k] in (10, 9, 8, 7, 6, 5, 4):
                vy = AXES_Y[arcade_axes[k]]
                make_box(f"ViaCrucis_Frame_{side_name}_{arcade_axes[k]}",
                         (col_x + in_sgn * 0.42, vy, 4.45), (0.08, 0.54, 0.72),
                         col, mats["wood"], bevel=0.01, rot=(0, in_sgn * math.radians(12), 0))
                make_box(f"ViaCrucis_Relief_{side_name}_{arcade_axes[k]}",
                         (col_x + in_sgn * 0.46, vy, 4.45), (0.03, 0.40, 0.56),
                         col, mats["gold"], bevel=0.005, rot=(0, in_sgn * math.radians(12), 0))

    # 4. TRANSVERSE POINTED GOTHIC ARCHES ACROSS BOTH SIDE AISLES (I13, I14, I16, I17, I38, I39, I42, I43!)
    for ax_num in [11, 10, 9, 8, 7, 6, 5, 4, 3]:
        y = AXES_Y[ax_num]
        # West aisle transverse arch (Axis A -> Axis B)
        build_pointed_arch_spandrel(
            f"TransArch_West_{ax_num}",
            (0.24, y), (AXES_X["B"] - 0.26, y),
            thick=0.46, z_spring=3.15, z_apex=5.45, z_top=6.12,
            col_name=col, wall_mat=mats["interior_cream"], wood_mat=mats["wood"], segs=9
        )
        # Matching wood cladding on West outer wall pilaster beneath arch
        make_box(f"WestWall_ArchPierWood_{ax_num}", (0.34, y, 1.72), (0.28, 0.54, 3.44), col, mats["wood"], bevel=0.012)

        # East aisle transverse arch (Axis C -> Axis D)
        build_pointed_arch_spandrel(
            f"TransArch_East_{ax_num}",
            (AXES_X["C"] + 0.26, y), (AXES_X["D"] - 0.24, y),
            thick=0.46, z_spring=3.15, z_apex=5.45, z_top=6.12,
            col_name=col, wall_mat=mats["interior_cream"], wood_mat=mats["wood"], segs=9
        )
        if not (34.0 < y < 46.8):
            make_box(f"EastWall_ArchPierWood_{ax_num}", (AXES_X["D"] - 0.34, y, 1.72), (0.28, 0.54, 3.44), col, mats["wood"], bevel=0.012)

    # Side aisle flat white ceilings (below side roofs at Z=6.08)
    make_box("Interior_SideCeiling_West", (2.48, 27.0, 6.10), (4.55, 52.6, 0.10), col, mats["interior_plaster"], bevel=0.0)
    make_box("Interior_SideCeiling_East", (16.75, 27.0, 6.10), (4.55, 52.6, 0.10), col, mats["interior_plaster"], bevel=0.0)

    # 5. CHOIR LOFT (CORO) WITH COFFERED SOFFIT, BALUSTRADE & STAIRCASE (I01, I04, I24, I37!)
    make_box("Interior_Choir_Slab", (cx, 4.50, 4.45), (9.10, 7.60, 0.26), col, mats["interior_plaster"], bevel=0.015)
    # Coffered beams under choir ceiling (visible in I01 & I23!)
    for bx_c in (6.5, 8.5, 10.6, 12.6):
        make_box(f"Choir_SoffitBeam_{bx_c:.1f}", (bx_c, 4.50, 4.24), (0.26, 7.40, 0.24), col, mats["interior_plaster"], bevel=0.01)
    # Open balustrade railing on choir balcony (matching I04 & I41!)
    make_box("Interior_Choir_RailBase", (cx, 8.22, 4.72), (9.05, 0.16, 0.28), col, mats["interior_plaster"], bevel=0.01)
    make_box("Interior_Choir_RailTop",  (cx, 8.22, 5.58), (9.05, 0.18, 0.10), col, mats["wood"], bevel=0.01)
    for bi in range(28):
        bx = 5.20 + bi * (8.75 / 27.0)
        make_cylinder(f"Choir_Baluster_{bi}", (bx, 8.22, 5.18), 0.024, 0.72, 8, col, mats["interior_plaster"])
    # Visible entrance side staircase rising to the choir (matching I13, I24, I37!)
    for st in range(18):
        sy = 2.0 + st * 0.34
        sz = 0.24 + st * 0.23
        make_box(f"Choir_StairStep_{st}", (18.45, sy, sz), (1.15, 0.34, 0.12), col, mats["wood"], bevel=0.008)
    make_box("Choir_StairHandrail", (17.88, 5.0, 3.05), (0.08, 6.80, 0.08), col, mats["wood"], bevel=0.005, rot=(math.radians(34), 0, 0))

    # 6. DETAILED WOODEN PEWS + NAVY CUSHIONED KNEELERS + FRONT MODESTY SCREENS WITH GOLD CROSSES (I02, I20, I38, I40!)
    pew_cols = [
        (2.45, 2.55, False),   # West aisle
        (7.32, 3.25, True),    # Central-left
        (11.88, 3.25, True),   # Central-right
        (16.75, 2.55, False),  # East aisle
    ]
    pew_ys = [10.4 + i * 1.12 for i in range(26)]
    for ci, (px, pw, is_central) in enumerate(pew_cols):
        bm_w = bmesh.new()
        bm_c = bmesh.new()
        for py in pew_ys:
            if 22.0 < py < 24.4:  # Central cross-aisle gap
                continue
            # Seat plank
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((px, py, 0.45)) @ Matrix.Diagonal((pw, 0.40, 0.055, 1.0)))
            # Open-slat backrest (upper rail + lower rail)
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((px, py - 0.17, 0.86)) @ Matrix.Diagonal((pw, 0.055, 0.18, 1.0)))
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((px, py - 0.17, 0.62)) @ Matrix.Diagonal((pw, 0.045, 0.10, 1.0)))
            # Turned end legs + center support
            for ex in (-pw * 0.47, 0.0, pw * 0.47):
                bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((px + ex, py - 0.02, 0.44)) @ Matrix.Diagonal((0.065, 0.44, 0.88, 1.0)))
            # Front dark navy-blue cushioned kneeler (exact match to I02!)
            bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((px, py - 0.34, 0.18)) @ Matrix.Diagonal((pw - 0.14, 0.15, 0.05, 1.0)))

        mesh_w = bpy.data.meshes.new(f"Interior_Pews_Wood_{ci}")
        bm_w.to_mesh(mesh_w)
        bm_w.free()
        pw_obj = bpy.data.objects.new(f"Interior_Pews_Wood_{ci}", mesh_w)
        link_obj(pw_obj, col)
        set_mat(pw_obj, mats["wood"])

        mesh_c = bpy.data.meshes.new(f"Interior_Pews_Cushion_{ci}")
        bm_c.to_mesh(mesh_c)
        bm_c.free()
        pc_obj = bpy.data.objects.new(f"Interior_Pews_Cushion_{ci}", mesh_c)
        link_obj(pc_obj, col)
        set_mat(pc_obj, mats["pew_cushion"])

        # Front-row wooden modesty screen (mampara) with inlaid GOLD CROSS (exact match to I38!)
        if is_central:
            my = pew_ys[-1] + 0.92
            make_box(f"Pew_ModestyScreen_{ci}", (px, my, 0.50), (pw, 0.10, 0.98), col, mats["wood"], bevel=0.012)
            make_box(f"Pew_ModestyCrossV_{ci}", (px, my + 0.06, 0.54), (0.10, 0.03, 0.48), col, mats["gold"], bevel=0.004)
            make_box(f"Pew_ModestyCrossH_{ci}", (px, my + 0.06, 0.58), (0.36, 0.03, 0.10), col, mats["gold"], bevel=0.004)


# ---------------------------------------------------------------------------
# 8. CAMERAS, PHYSICAL SKY LIGHTING & CYCLES OPTIX ENGINE
# ---------------------------------------------------------------------------
def point_camera(cam_obj, loc, target, lens=28.0):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.2
    cam_obj.data.clip_end = 500.0


def setup_world_and_cameras():
    col = "08_Camaras_Iluminacion"
    scene = bpy.context.scene

    world = bpy.data.worlds.new("World_Andean_Daylight")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.65)
    sky.sun_intensity = 1.0
    sky.sun_elevation = math.radians(34.0)
    sky.sun_rotation = math.radians(212.0)
    sky.altitude = 2600.0
    sky.air_density = 1.15
    bg.inputs["Strength"].default_value = 0.045
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # Balanced warm liturgical interior lighting (rich contrast, zero highlight blowout!)
    lights_spec = [
        (CHURCH_CENTER_X, 16.0, 9.5, 1300.0, (1.0, 0.90, 0.76), 3.4),
        (CHURCH_CENTER_X, 28.0, 9.5, 1300.0, (1.0, 0.90, 0.76), 3.4),
        (CHURCH_CENTER_X, 40.3, 13.5, 1800.0, (0.94, 0.96, 1.0), 3.6),
        (CHURCH_CENTER_X, 47.5, 8.8, 1750.0, (1.0, 0.88, 0.70), 3.2),
        (CHURCH_CENTER_X, 50.6, 5.5, 750.0,  (1.0, 0.86, 0.64), 2.4),
        (2.45, 26.0, 5.4, 850.0,  (1.0, 0.92, 0.80), 2.8),
        (16.75, 26.0, 5.4, 850.0, (1.0, 0.92, 0.80), 2.8),
        (2.48, 50.8, 4.8, 900.0,  (1.0, 0.88, 0.72), 2.0),
        (16.75, 50.8, 4.8, 900.0, (1.0, 0.88, 0.72), 2.0),
        (23.8, 40.3, 5.2, 1600.0, (1.0, 0.90, 0.74), 2.8),
    ]
    for li, (lx, ly, lz, energy, rgb, sz) in enumerate(lights_spec):
        ldata = bpy.data.lights.new(f"Interior_Light_{li}", type="AREA")
        ldata.energy = energy
        ldata.color = rgb
        ldata.size = sz
        lobj = bpy.data.objects.new(f"Interior_Light_{li}", ldata)
        lobj.location = (lx, ly, lz)
        link_obj(lobj, col)

    # 9 Authored Showcase Cameras (5 Exterior/Hero + 4 Dedicated Interior Photo-Match Views!)
    cam_specs = [
        ("Cam_Hero_SW",             (-20.5, -28.0,  2.4),  (7.0, 12.0, 15.8), 23.0),
        ("Cam_Front_Elevation",     ( 7.8,  -34.0,  6.5),  (7.8,  2.0, 16.5), 26.0),
        ("Cam_Aerial_NE",           (48.0,   82.0, 28.0),  (12.0, 32.0, 11.0), 28.0),
        ("Cam_Detail_Tower",        (-9.5,  -19.5, 11.0),  (5.5,  2.5, 17.5), 32.0),
        ("Cam_Interior_Nave",       ( 9.6,   11.2,  1.85), (9.6, 52.0,  4.8), 20.0),
        ("Cam_Interior_Retablo",    ( 9.6,   41.2,  2.45), (9.6, 52.4,  5.4), 24.0),
        ("Cam_Interior_Dome",       ( 9.6,   38.5,  1.80), (9.6, 40.3, 21.0), 17.0),
        ("Cam_Interior_SideAisle",  ( 4.1,   16.5,  1.75), (14.5, 38.0, 3.6), 20.0),
        ("Cam_East_Chapel",         (21.5,   40.27, 1.80), (27.6, 40.27, 2.7), 22.0),
    ]
    cameras = []
    for cname, loc, tgt, lens in cam_specs:
        cdata = bpy.data.cameras.new(cname)
        cobj = bpy.data.objects.new(cname, cdata)
        link_obj(cobj, col)
        point_camera(cobj, loc, tgt, lens)
        cameras.append(cobj)
    scene.camera = cameras[0]
    return cameras


def configure_cycles_optix(samples=48, res_x=1280, res_y=960):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    gpu_enabled = False
    for d in prefs.devices:
        if d.type == "OPTIX":
            d.use = True
            gpu_enabled = True
        else:
            d.use = False
    if not gpu_enabled:
        prefs.compute_device_type = "CUDA"
        prefs.refresh_devices()
        for d in prefs.devices:
            if d.type == "CUDA":
                d.use = True
                gpu_enabled = True
    scene.cycles.device = "GPU" if gpu_enabled else "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.15
    print(f"Configured Cycles on {scene.cycles.device} ({prefs.compute_device_type}), samples={samples}")


def main():
    clear_scene()
    mats = build_materials()
    build_site_and_access(mats)
    build_bell_tower(mats)
    build_front_facade(mats)
    build_nave_and_clerestory(mats)
    build_crossing_dome(mats)
    build_east_and_rear(mats)
    build_interior_base(mats)
    build_retablo_mayor_and_chapels(mats)
    cameras = setup_world_and_cameras()
    configure_cycles_optix(samples=48, res_x=1280, res_y=960)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("Saved v4 blend file:", BLEND_OUT)

    if "--render" in sys.argv:
        scene = bpy.context.scene
        for cam in cameras:
            scene.camera = cam
            if cam.name == "Cam_Front_Elevation":
                scene.render.resolution_x = 960
                scene.render.resolution_y = 1152
                scene.view_settings.exposure = -0.15
            elif cam.name.startswith("Cam_Interior") or cam.name == "Cam_East_Chapel":
                scene.render.resolution_x = 1280
                scene.render.resolution_y = 900
                scene.view_settings.exposure = 0.15
            else:
                scene.render.resolution_x = 1280
                scene.render.resolution_y = 960
                scene.view_settings.exposure = -0.15
            out_path = os.path.join(RENDER_DIR, f"{cam.name}.png")
            scene.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            print("Rendered:", out_path)
        scene.camera = cameras[0]
        scene.view_settings.exposure = -0.15
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 960
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)


if __name__ == "__main__":
    main()
