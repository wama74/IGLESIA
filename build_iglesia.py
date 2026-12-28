"""
Modular, reproducible Blender 5.2+ architectural generator (v5 — Heritage Hyperrealism)
for the Iglesia Matriz de Piñas (El Oro, Ecuador), built from exact CAD dimensions in
ACAD-IGLESIA.dxf + calibrated against 59 real captures (capturas_iglesia_retorno).

v5 Hyperrealism Upgrades:
  - True procedural Gothic & Baroque geometry (procedural_gothic.py + Blender Geometry Nodes):
      * Cusped pointed Gothic arches, pierced openwork gables with GN crockets (frondas),
        GN cornice dentil friezes, slender octagonal crocketed needle pinnacles, fluted columns,
        sculpted draped sanctuary statues (winged Archangel, Virgen de la Merced, saints),
        Baroque volute scroll wings & diamond frieze on East Chapel retablo, Gothic Calvario
        triptych, carved Ambón (pulpit), lathe-turned Baptismal & Holy Water fonts.
  - Natural PBR materials with realistic paint sheen, anisotropic varnished mahogany wood grain,
    glazed ceramic mosaic sheen, hammered antique gold leaf, diamond-tufted ruby brocade,
    polished veined marble reflections, and chromatic stained-glass light projection.
  - Physical Cycles Volumetric Atmospheric Scattering (bounded interior medium with warm Andean
    sunlight shafts streaming through clerestory windows, stained glass & crossing dome)
    + Optical Water Caustics on the Marble Baptismal Font & Holy Water Fonts.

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
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import procedural_gothic as pg

TEX_DIR = os.path.join(PROJECT_DIR, "textures")
BLEND_OUT = os.path.join(PROJECT_DIR, "iglesia_3d.blend")
RENDER_DIR = os.path.join(PROJECT_DIR, "renders", "v5")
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

DOME_CX = 9.59
DOME_CY = 40.27
DOME_DRUM_Z0 = 11.27
DOME_DRUM_Z1 = 15.17
DOME_TOP_Z = 21.48
DOME_R = 2.82

TOWER_CX = 2.65
TOWER_CY = 2.65
TOWER_BASE_Z = 6.52
TOWER_TOP_Z = 31.48
TOWER_CROSS_TOP_Z = 36.14


def street_z_west(y: float) -> float:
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
# HYPERREALISTIC PBR MATERIALS (Shiny Satin Paint, Varnished Wood Grain,
# Hammered Gold Leaf, Tufted Brocade, Glazed Ceramic, Optical Water Caustics)
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    def new_mat(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (700, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (280, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m, nt, bsdf, out

    def add_pbr_paint(nt, bsdf, base_rgb, dark_rgb, roughness=0.48, bump_dist=0.004,
                      grime_z_scale=0.18, weather_strength=0.16, coat_weight=0.32, coat_rough=0.22,
                      noise_scale=22.0):
        """Realistic architectural satin/glossy paint or ceramic stucco with clearcoat sheen & micro-grain."""
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-960, 0)

        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.location = (-620, -240)
        n_fine.inputs["Scale"].default_value = noise_scale
        n_fine.inputs["Detail"].default_value = 7.0
        n_fine.inputs["Roughness"].default_value = 0.60
        nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-740, 120)
        mp.inputs["Scale"].default_value = (1.2, 1.2, grime_z_scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        n_streak = nt.nodes.new("ShaderNodeTexNoise")
        n_streak.location = (-520, 120)
        n_streak.inputs["Scale"].default_value = 0.65
        n_streak.inputs["Detail"].default_value = 5.0
        n_streak.inputs["Roughness"].default_value = 0.58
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
        mix_ao.inputs["Factor"].default_value = 0.34
        nt.links.new(mix_w.outputs["Result"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        # Natural glossy/satin roughness variation (so painted walls and arches catch realistic specular light!)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.location = (-120, -60)
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = max(0.14, roughness - 0.14)
        mr.inputs["To Max"].default_value = min(0.92, roughness + 0.12)
        nt.links.new(n_streak.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

        bsdf.inputs["Specular IOR Level"].default_value = 0.56
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = coat_rough

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (20, -240)
        bump.inputs["Strength"].default_value = 0.16
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    def add_image_mat(name, filename, fallback_rgb=(0.5, 0.5, 0.5), roughness=0.22,
                      emission=0.0, coat=0.35, coat_rough=0.14, stained_shadow=False, bump_strength=0.0):
        m, nt, bsdf, out = new_mat(name)
        tex_path = os.path.join(TEX_DIR, filename)
        tex = None
        if os.path.exists(tex_path):
            img = bpy.data.images.load(tex_path, check_existing=True)
            img.pack()
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.location = (-280, 120)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            if emission > 0:
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = emission
        else:
            bsdf.inputs["Base Color"].default_value = (*fallback_rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough

        if bump_strength > 0 and tex is not None:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.location = (40, -180)
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.004
            nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        # True stained-glass chromatic light transmission for Cycles sunlight beams!
        if stained_shadow and tex is not None:
            lp = nt.nodes.new("ShaderNodeLightPath")
            lp.location = (280, 320)
            transp = nt.nodes.new("ShaderNodeBsdfTransparent")
            transp.location = (280, -240)
            nt.links.new(tex.outputs["Color"], transp.inputs["Color"])
            mix_s = nt.nodes.new("ShaderNodeMixShader")
            mix_s.location = (520, 60)
            nt.links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
            nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[1])
            nt.links.new(transp.outputs["BSDF"], mix_s.inputs[2])
            nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
        return m

    # --- EXTERIOR MATERIALS (Glazed Ceramic Mosaic & Satin Architectural Enamel) ---
    m, nt, bsdf, _ = new_mat("Mat_White_Concrete")
    add_pbr_paint(nt, bsdf, (0.85, 0.86, 0.85), (0.66, 0.67, 0.65), roughness=0.52, bump_dist=0.004, weather_strength=0.14, coat_weight=0.30, coat_rough=0.22)
    mats["white_concrete"] = m

    # Front facade glazed pale-blue mosaic tile (matches E02 sheen!)
    m, nt, bsdf, _ = new_mat("Mat_Facade_BlueGray")
    add_pbr_paint(nt, bsdf, (0.68, 0.75, 0.79), (0.52, 0.58, 0.62), roughness=0.38, bump_dist=0.005, weather_strength=0.18, coat_weight=0.55, coat_rough=0.15, noise_scale=38.0)
    mats["facade_stucco"] = m

    m, nt, bsdf, _ = new_mat("Mat_Exterior_Cream")
    add_pbr_paint(nt, bsdf, (0.84, 0.81, 0.75), (0.68, 0.64, 0.58), roughness=0.58, bump_dist=0.006, weather_strength=0.20, coat_weight=0.22, coat_rough=0.28)
    mats["exterior_cream"] = m

    # Glossy glazed turquoise dome tiles (E08, E10, I10!)
    m, nt, bsdf, _ = new_mat("Mat_Dome_Turquoise")
    add_pbr_paint(nt, bsdf, (0.08, 0.48, 0.74), (0.04, 0.34, 0.56), roughness=0.26, bump_dist=0.003, weather_strength=0.12, coat_weight=0.70, coat_rough=0.12, noise_scale=30.0)
    mats["dome_turquoise"] = m

    # Glossy sky-blue enamel trim (tower louvers, interior cornice, window jambs!)
    m, nt, bsdf, _ = new_mat("Mat_Sky_Trim")
    add_pbr_paint(nt, bsdf, (0.11, 0.56, 0.84), (0.06, 0.40, 0.64), roughness=0.30, bump_dist=0.003, weather_strength=0.10, coat_weight=0.58, coat_rough=0.16)
    mats["sky_trim"] = m

    m, nt, bsdf, _ = new_mat("Mat_Canopy_Soffit")
    add_pbr_paint(nt, bsdf, (0.44, 0.55, 0.60), (0.34, 0.43, 0.48), roughness=0.56, bump_dist=0.004, weather_strength=0.14, coat_weight=0.20, coat_rough=0.28)
    mats["canopy_soffit"] = m

    m, nt, bsdf, _ = new_mat("Mat_Concrete_Plinth")
    add_pbr_paint(nt, bsdf, (0.58, 0.56, 0.52), (0.38, 0.36, 0.33), roughness=0.82, bump_dist=0.010, weather_strength=0.30, coat_weight=0.05)
    mats["concrete_plinth"] = m

    m, nt, bsdf, _ = new_mat("Mat_Stairs_Gray")
    add_pbr_paint(nt, bsdf, (0.30, 0.31, 0.32), (0.18, 0.19, 0.20), roughness=0.74, bump_dist=0.010, weather_strength=0.32, coat_weight=0.08)
    mats["stairs"] = m

    m, nt, bsdf, _ = new_mat("Mat_Base_Dado")
    add_pbr_paint(nt, bsdf, (0.30, 0.12, 0.10), (0.18, 0.06, 0.05), roughness=0.36, bump_dist=0.005, weather_strength=0.18, coat_weight=0.52, coat_rough=0.16)
    mats["base_dado"] = m

    m, nt, bsdf, _ = new_mat("Mat_Asphalt_Street")
    add_pbr_paint(nt, bsdf, (0.09, 0.09, 0.095), (0.045, 0.045, 0.05), roughness=0.88, bump_dist=0.018, grime_z_scale=1.0, weather_strength=0.40, coat_weight=0.0)
    mats["asphalt"] = m

    m, nt, bsdf, _ = new_mat("Mat_Dark_Iron")
    bsdf.inputs["Base Color"].default_value = (0.040, 0.044, 0.048, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Coat Weight"].default_value = 0.25
    mats["dark_iron"] = m

    m, nt, bsdf, _ = new_mat("Mat_Steel_Railing")
    bsdf.inputs["Base Color"].default_value = (0.72, 0.74, 0.76, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.94
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["steel_railing"] = m

    m, nt, bsdf, _ = new_mat("Mat_White_Scrollwork")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.90, 0.92, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.64
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["white_iron"] = m

    m, nt, bsdf, _ = new_mat("Mat_Roof_Concrete")
    add_pbr_paint(nt, bsdf, (0.50, 0.51, 0.50), (0.34, 0.35, 0.34), roughness=0.86, bump_dist=0.014, grime_z_scale=1.0, weather_strength=0.35, coat_weight=0.0)
    mats["roof_concrete"] = m

    m, nt, bsdf, _ = new_mat("Mat_Foliage_Green")
    add_pbr_paint(nt, bsdf, (0.10, 0.28, 0.08), (0.05, 0.16, 0.04), roughness=0.58, bump_dist=0.016, grime_z_scale=1.0, weather_strength=0.35, coat_weight=0.18)
    mats["foliage"] = m

    # --- HYPERREALISTIC INTERIOR PBR MATERIALS ---
    # 1. Lacquered Anisotropic Mahogany Wood Grain (catches gleaming specular highlights just like I02, I19, I38!)
    m, nt, bsdf, _ = new_mat("Mat_Mahogany_Wood")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-960, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-760, 0)
    mp.inputs["Scale"].default_value = (5.5, 5.5, 1.1)  # vertical wood grain fibers
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.location = (-520, 120)
    wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.wave_profile = "SIN"
    wv.inputs["Scale"].default_value = 3.2
    wv.inputs["Distortion"].default_value = 7.5
    wv.inputs["Detail"].default_value = 6.0
    wv.inputs["Detail Roughness"].default_value = 0.58
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    mix_wd = nt.nodes.new("ShaderNodeMix"); mix_wd.data_type = "RGBA"; mix_wd.location = (-220, 140)
    mix_wd.inputs["A"].default_value = (0.085, 0.025, 0.009, 1.0)
    mix_wd.inputs["B"].default_value = (0.24, 0.082, 0.032, 1.0)
    nt.links.new(wv.outputs["Fac"], mix_wd.inputs["Factor"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.location = (-220, 320); ao.samples = 2; ao.inputs["Distance"].default_value = 0.65
    mix_ao = nt.nodes.new("ShaderNodeMix"); mix_ao.data_type = "RGBA"; mix_ao.blend_type = "MULTIPLY"; mix_ao.location = (20, 180)
    mix_ao.inputs["Factor"].default_value = 0.40
    nt.links.new(mix_wd.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-160, -80)
    mr.inputs["To Min"].default_value = 0.18; mr.inputs["To Max"].default_value = 0.34
    nt.links.new(wv.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.60
    bsdf.inputs["Coat Weight"].default_value = 0.72
    bsdf.inputs["Coat Roughness"].default_value = 0.11
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.location = (20, -240)
    bmp.inputs["Strength"].default_value = 0.14; bmp.inputs["Distance"].default_value = 0.0025
    nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mats["wood"] = m

    # 2. Satin-Sheen Interior Cream & Ivory Architectural Paint ("la pintura brilla"!)
    m, nt, bsdf, _ = new_mat("Mat_Interior_Cream")
    add_pbr_paint(nt, bsdf, (0.83, 0.75, 0.64), (0.72, 0.63, 0.52), roughness=0.44, bump_dist=0.0025, weather_strength=0.10, coat_weight=0.32, coat_rough=0.22)
    mats["interior_cream"] = m

    m, nt, bsdf, _ = new_mat("Mat_Interior_Plaster")
    add_pbr_paint(nt, bsdf, (0.91, 0.89, 0.85), (0.81, 0.79, 0.74), roughness=0.38, bump_dist=0.002, weather_strength=0.08, coat_weight=0.40, coat_rough=0.18)
    mats["interior_plaster"] = m

    # 3. Hammered Ecclesiastical Antique Gold Leaf (gleaming metallic sheen + crevice patina!)
    m, nt, bsdf, _ = new_mat("Mat_Gold_Leaf")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-860, 0)
    ng = nt.nodes.new("ShaderNodeTexNoise"); ng.location = (-580, -140)
    ng.inputs["Scale"].default_value = 28.0; ng.inputs["Detail"].default_value = 8.0; ng.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], ng.inputs["Vector"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.location = (-440, 220); ao.samples = 2; ao.inputs["Distance"].default_value = 0.35
    mix_g = nt.nodes.new("ShaderNodeMix"); mix_g.data_type = "RGBA"; mix_g.location = (-120, 160)
    mix_g.inputs["A"].default_value = (0.48, 0.30, 0.05, 1.0)   # rich antique bronze in crevices
    mix_g.inputs["B"].default_value = (0.92, 0.68, 0.18, 1.0)   # gleaming 24k gilt leaf highlights
    nt.links.new(ao.outputs["AO"], mix_g.inputs["Factor"])
    nt.links.new(mix_g.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.94
    mrg = nt.nodes.new("ShaderNodeMapRange"); mrg.location = (-120, -60)
    mrg.inputs["From Min"].default_value = 0.25; mrg.inputs["From Max"].default_value = 0.75
    mrg.inputs["To Min"].default_value = 0.14; mrg.inputs["To Max"].default_value = 0.30
    nt.links.new(ng.outputs["Fac"], mrg.inputs["Value"])
    nt.links.new(mrg.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Coat Weight"].default_value = 0.28
    bsdf.inputs["Coat Roughness"].default_value = 0.12
    bmpg = nt.nodes.new("ShaderNodeBump"); bmpg.location = (40, -220)
    bmpg.inputs["Strength"].default_value = 0.12; bmpg.inputs["Distance"].default_value = 0.002
    nt.links.new(ng.outputs["Fac"], bmpg.inputs["Height"])
    nt.links.new(bmpg.outputs["Normal"], bsdf.inputs["Normal"])
    mats["gold"] = m

    # 4. Deep Crimson Velvet (carpet runner & sede upholstery)
    m, nt, bsdf, _ = new_mat("Mat_Crimson_Velvet")
    add_pbr_paint(nt, bsdf, (0.24, 0.009, 0.014), (0.12, 0.004, 0.007), roughness=0.82, bump_dist=0.003, grime_z_scale=1.5, weather_strength=0.18, coat_weight=0.0)
    bsdf.inputs["Sheen Weight"].default_value = 0.72
    bsdf.inputs["Sheen Roughness"].default_value = 0.45
    mats["crimson"] = m

    # 5. Diamond-Tufted Ruby Brocade (exact central Retablo niche backdrop from I26!)
    m, nt, bsdf, _ = new_mat("Mat_Crimson_Brocade")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-860, 0)
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.location = (-540, -100)
    vor.feature = "F1"; vor.distance = "MANHATTAN"
    vor.inputs["Scale"].default_value = 18.0
    vor.inputs["Randomness"].default_value = 0.0  # crisp diamond quilted pattern!
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    mix_br = nt.nodes.new("ShaderNodeMix"); mix_br.data_type = "RGBA"; mix_br.location = (-160, 120)
    mix_br.inputs["A"].default_value = (0.36, 0.015, 0.020, 1.0)
    mix_br.inputs["B"].default_value = (0.62, 0.045, 0.035, 1.0)
    nt.links.new(vor.outputs["Distance"], mix_br.inputs["Factor"])
    nt.links.new(mix_br.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = (0.48, 0.03, 0.02, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.28  # warm backlit ruby glow from I26!
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Sheen Weight"].default_value = 0.80
    bmpb = nt.nodes.new("ShaderNodeBump"); bmpb.location = (20, -180)
    bmpb.inputs["Strength"].default_value = 0.35; bmpb.inputs["Distance"].default_value = 0.008
    nt.links.new(vor.outputs["Distance"], bmpb.inputs["Height"])
    nt.links.new(bmpb.outputs["Normal"], bsdf.inputs["Normal"])
    mats["crimson_brocade"] = m

    # 6. Polished Veined Marble (baptismal font, plinths, altar colonnettes)
    m, nt, bsdf, _ = new_mat("Mat_Marble_Cream")
    add_pbr_paint(nt, bsdf, (0.86, 0.83, 0.77), (0.66, 0.62, 0.56), roughness=0.14, bump_dist=0.0015, grime_z_scale=1.0, weather_strength=0.22, coat_weight=0.72, coat_rough=0.06, noise_scale=6.0)
    mats["marble"] = m

    m, nt, bsdf, _ = new_mat("Mat_Dark_Marble_Trim")
    add_pbr_paint(nt, bsdf, (0.10, 0.12, 0.14), (0.04, 0.05, 0.06), roughness=0.14, bump_dist=0.002, grime_z_scale=1.0, weather_strength=0.24, coat_weight=0.75, coat_rough=0.06)
    mats["dark_marble"] = m

    # 7. Glazed Celadon Green Ceramic Altar Tile (matches I30 sheen!)
    m, nt, bsdf, _ = new_mat("Mat_Altar_GreenTile")
    add_pbr_paint(nt, bsdf, (0.48, 0.60, 0.47), (0.36, 0.48, 0.36), roughness=0.18, bump_dist=0.002, weather_strength=0.12, coat_weight=0.75, coat_rough=0.08, noise_scale=16.0)
    mats["altar_green"] = m

    m, nt, bsdf, _ = new_mat("Mat_Altar_Linen")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.94, 0.92, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Sheen Weight"].default_value = 0.45
    mats["altar_linen"] = m

    m, nt, bsdf, _ = new_mat("Mat_Pew_Cushion")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.085, 0.18, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Coat Weight"].default_value = 0.30
    mats["pew_cushion"] = m

    # Painted Skin / Polychrome Porcelain for Sanctuary Statues
    m, nt, bsdf, _ = new_mat("Mat_Statue_Porcelain")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.74, 0.64, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Coat Roughness"].default_value = 0.14
    mats["statue_skin"] = m

    m, nt, bsdf, _ = new_mat("Mat_Chapel_Vault_Pink")
    add_pbr_paint(nt, bsdf, (0.84, 0.74, 0.72), (0.70, 0.60, 0.59), roughness=0.52, bump_dist=0.003, weather_strength=0.26, coat_weight=0.24, coat_rough=0.26)
    mats["chapel_vault"] = m

    # 8. PHYSICAL WATER WITH REFRACTIVE CAUSTICS (Baptismal Font & Holy Water Fonts!)
    m, nt, bsdf, _ = new_mat("Mat_Water_Caustics")
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-720, 0)
    nw = nt.nodes.new("ShaderNodeTexNoise"); nw.location = (-440, -140)
    nw.inputs["Scale"].default_value = 24.0; nw.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], nw.inputs["Vector"])
    bsdf.inputs["Base Color"].default_value = (0.86, 0.96, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.015
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.01
    bmpw = nt.nodes.new("ShaderNodeBump"); bmpw.location = (-80, -180)
    bmpw.inputs["Strength"].default_value = 0.14; bmpw.inputs["Distance"].default_value = 0.004
    nt.links.new(nw.outputs["Fac"], bmpw.inputs["Height"])
    nt.links.new(bmpw.outputs["Normal"], bsdf.inputs["Normal"])
    mats["water"] = m

    m, nt, bsdf, _ = new_mat("Mat_Skylight_Glow")
    bsdf.inputs["Base Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.95, 0.97, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 4.2
    bsdf.inputs["Roughness"].default_value = 0.15
    mats["skylight"] = m

    m, nt, bsdf, _ = new_mat("Mat_Niche_Glow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.92, 0.74, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.86, 0.56, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.95
    bsdf.inputs["Roughness"].default_value = 0.35
    mats["niche_glow"] = m

    m, nt, bsdf, _ = new_mat("Mat_Dark_Glass")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.06, 0.09, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Transmission Weight"].default_value = 0.60
    bsdf.inputs["IOR"].default_value = 1.52
    mats["dark_glass"] = m

    # --- IMAGE-TEXTURED PBR MATERIALS (Packed real photos + chromatic shadow projection!) ---
    mats["clock_face"] = add_image_mat("Mat_Clock_Face", "clock_face.png", (0.86, 0.90, 0.92), roughness=0.14, coat=0.85, coat_rough=0.05)
    mats["stained_front"] = add_image_mat("Mat_StainedGlass_Front", "stained_glass_front.png", (0.14, 0.24, 0.58), roughness=0.08, emission=0.55, coat=0.90, stained_shadow=True)
    mats["stained_clerestory"] = add_image_mat("Mat_StainedGlass_Clerestory", "stained_glass_clerestory.png", (0.82, 0.92, 0.88), roughness=0.12, emission=1.10, coat=0.65, stained_shadow=True)

    mats["vitral_1"] = add_image_mat("Mat_Vitral_Bautismo", "vitral_bautismo.png", (0.20, 0.42, 0.72), roughness=0.08, emission=1.15, coat=0.85, stained_shadow=True)
    mats["vitral_2"] = add_image_mat("Mat_Vitral_Confirmacion", "vitral_confirmacion.png", (0.28, 0.44, 0.76), roughness=0.08, emission=1.15, coat=0.85, stained_shadow=True)
    mats["vitral_3"] = add_image_mat("Mat_Vitral_Matrimonio", "vitral_matrimonio.png", (0.26, 0.48, 0.74), roughness=0.08, emission=1.15, coat=0.85, stained_shadow=True)
    mats["vitral_4"] = add_image_mat("Mat_Vitral_Reconciliacion", "vitral_reconciliacion.png", (0.24, 0.36, 0.68), roughness=0.08, emission=1.15, coat=0.85, stained_shadow=True)
    mats["stained_window"] = mats["vitral_2"]

    # Highly polished marble nave floor reflecting stained glass, wood arches & Retablo!
    mats["floor_nave"] = add_image_mat("Mat_Floor_Nave", "floor_nave_tile.png", (0.82, 0.78, 0.72), roughness=0.14, coat=0.72, coat_rough=0.06, bump_strength=0.08)
    mats["mural_retablo"] = add_image_mat("Mat_Mural_Retablo", "mural_retablo_angels.png", (0.48, 0.72, 0.88), roughness=0.46, emission=0.14, coat=0.22, coat_rough=0.24)
    mats["mural_virgen_ext"] = add_image_mat("Mat_Mural_Virgen_Ext", "mural_virgen_exterior.png", (0.76, 0.82, 0.86), roughness=0.28, coat=0.55, coat_rough=0.14)
    mats["mural_capilla_izq"] = add_image_mat("Mat_Mural_Capilla_Izq", "mural_capilla_izq.png", (0.68, 0.72, 0.76), roughness=0.22, emission=0.10, coat=0.60, coat_rough=0.12)
    mats["icon_capilla_este"] = add_image_mat("Mat_Icon_Capilla_Este", "icon_capilla_este.png", (0.74, 0.58, 0.28), roughness=0.22, emission=0.12, coat=0.65, coat_rough=0.10)
    mats["transom_center"] = add_image_mat("Mat_Door_Transom_Center", "door_transom_center.png", (0.76, 0.78, 0.80), roughness=0.24, emission=0.18, coat=0.35)
    mats["transom_side"] = add_image_mat("Mat_Door_Transom_Side", "door_transom_side.png", (0.76, 0.78, 0.80), roughness=0.24, emission=0.15, coat=0.35)

    return mats


# ---------------------------------------------------------------------------
# 1. TERRAIN, SLOPED STREET, PLINTH, GREY STONE STAIRS & RAILINGS
# ---------------------------------------------------------------------------
def build_site_and_access(mats):
    col = "01_Terreno_Accesos"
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

    make_box("Church_Plinth_Main", (NAVE_W * 0.5, NAVE_LEN * 0.5, -2.33), (NAVE_W + 0.9, NAVE_LEN + 0.9, 4.60), col, mats["concrete_plinth"], bevel=0.03)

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

    for k in range(23):
        y = -0.8 + (59.5 * k / 22.0)
        make_cylinder(f"West_Rail_Post_{k}", (-2.42, y, ramp_z(y) + 0.48), 0.025, 0.96, 8, col, mats["steel_railing"])
    for h_off in (0.50, 0.95):
        p0 = Vector((-2.42, -0.8, ramp_z(-0.8) + h_off))
        p1 = Vector((-2.42, 58.7, ramp_z(58.7) + h_off))
        vec = p1 - p0
        make_box(f"West_Rail_Bar_{int(h_off*100)}", (p0 + p1) * 0.5, (0.045, vec.length, 0.045), col, mats["steel_railing"], bevel=0.005, rot=(math.atan2(vec.z, vec.y), 0, 0))

    make_box("Front_Atrium_Landing", (9.65, -1.60, -2.475), (20.8, 3.20, 4.65), col, mats["concrete_plinth"], bevel=0.02)

    for di, (dx0, dx1) in enumerate([(-0.42, 1.15), (4.30, 7.35), (11.85, 15.15), (18.30, 19.70)]):
        make_box(f"Front_Base_Dado_{di}", ((dx0 + dx1) * 0.5, -0.04, 0.28), (dx1 - dx0, 0.14, 0.68), col, mats["base_dado"], bevel=0.01)

    for s in range(8):
        z_top = -0.15 - (s + 1) * 0.1625
        y_c = -3.20 - s * 0.34
        h = z_top - (-4.20)
        make_box(f"Front_Stair_Upper_{s}", (7.6, y_c, -4.20 + h * 0.5), (5.6, 0.38, h), col, mats["stairs"], bevel=0.01)
    make_box("Front_Stair_MidLanding", (7.6, -6.9, -2.85), (7.4, 2.3, 2.80), col, mats["stairs"], bevel=0.02)
    for s in range(7):
        z_top = -1.45 - (s + 1) * 0.155
        y_c = -8.15 - s * 0.35
        h = z_top - (-4.20)
        make_box(f"Front_Stair_Lower_{s}", (7.4, y_c, -4.20 + h * 0.5), (7.6 + s * 0.35, 0.40, h), col, mats["stairs"], bevel=0.01)
    for s in range(9):
        z_top = -0.15 - (s + 1) * 0.145
        y_c = -3.20 - s * 0.33
        h = z_top - (-4.20)
        make_box(f"Front_Stair_East_{s}", (14.4, y_c, -4.20 + h * 0.5), (4.6, 0.36, h), col, mats["stairs"], bevel=0.01)

    for idx, (px, py, z_top, pw, pd) in enumerate([(3.8, -4.4, -0.20, 2.0, 2.4), (11.4, -5.2, -0.60, 2.1, 2.6)]):
        h = z_top - (-4.20)
        make_box(f"Front_Planter_Box_{idx}", (px, py, -4.20 + h * 0.5), (pw, pd, h), col, mats["white_concrete"], bevel=0.02)
        make_box(f"Front_Planter_Soil_{idx}", (px, py, z_top + 0.02), (pw - 0.22, pd - 0.22, 0.08), col, mats["wood"], bevel=0.01)
        bm_s = bmesh.new()
        mesh_s = bpy.data.meshes.new(f"Front_Planter_Shrub_{idx}")
        for ox, oy, oz, rad in [(-0.45, -0.55, 0.22, 0.34), (0.38, -0.45, 0.26, 0.38), (-0.12, 0.10, 0.32, 0.42),
                                (0.42, 0.52, 0.24, 0.32), (-0.42, 0.55, 0.20, 0.30), (0.05, -0.65, 0.18, 0.26)]:
            bmesh.ops.create_icosphere(bm_s, subdivisions=2, radius=1.0, matrix=Matrix.Translation((px + ox, py + oy, z_top + oz)) @ Matrix.Diagonal((rad, rad, rad * 0.82, 1.0)))
        bm_s.to_mesh(mesh_s); bm_s.free()
        for poly in mesh_s.polygons:
            poly.use_smooth = True
        sobj = bpy.data.objects.new(f"Front_Planter_Shrub_{idx}", mesh_s)
        link_obj(sobj, col); set_mat(sobj, mats["foliage"])

    for rx0, rx1 in [(-0.2, 4.7), (10.5, 11.9), (16.8, 19.8)]:
        mid_x, length = (rx0 + rx1) * 0.5, abs(rx1 - rx0)
        make_box(f"Front_GuardRail_{rx0:.1f}", (mid_x, -3.05, 0.78), (length, 0.045, 0.045), col, mats["steel_railing"], bevel=0.005)
        make_box(f"Front_GuardRailMid_{rx0:.1f}", (mid_x, -3.05, 0.40), (length, 0.035, 0.035), col, mats["steel_railing"], bevel=0.005)
        n_posts = max(2, int(length / 1.4) + 1)
        for p in range(n_posts):
            make_cylinder(f"Front_GuardPost_{rx0:.1f}_{p}", (rx0 + (rx1 - rx0) * (p / max(1, n_posts - 1)), -3.05, 0.32), 0.022, 0.96, 8, col, mats["steel_railing"])


# ---------------------------------------------------------------------------
# 2. ICONIC TAPERED LOUVERED BELL TOWER WITH SKY-BLUE INNER ACCENTS
# ---------------------------------------------------------------------------
def tower_half_width(z: float) -> float:
    if z <= 28.68:
        t = max(0.0, min(1.0, (z - TOWER_BASE_Z) / (28.68 - TOWER_BASE_Z)))
        return 2.725 * (1.0 - t) + 1.575 * t
    t = max(0.0, min(1.0, (z - 28.68) / (31.48 - 28.68)))
    return 1.575 * (1.0 - t) + 1.05 * t


def build_bell_tower(mats):
    col = "02_Torre_Campanario"
    cx, cy = TOWER_CX, TOWER_CY
    col_t = 0.42

    for sx in (-1, 1):
        for sy in (-1, 1):
            mesh = bpy.data.meshes.new(f"Tower_CornerPier_{sx}_{sy}")
            bm = bmesh.new()
            rings = []
            for z in [6.52, 28.68, 31.48]:
                hw = tower_half_width(z)
                ox, oy = cx + sx * hw, cy + sy * hw
                ix, iy = cx + sx * (hw - col_t), cy + sy * (hw - col_t)
                x0, x1 = min(ox, ix), max(ox, ix)
                y0, y1 = min(oy, iy), max(oy, iy)
                rings.append([bm.verts.new((x0, y0, z)), bm.verts.new((x1, y0, z)), bm.verts.new((x1, y1, z)), bm.verts.new((x0, y1, z))])
            bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
            for k in range(len(rings) - 1):
                for i in range(4):
                    j = (i + 1) % 4
                    bm.faces.new([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh); bm.free()
            obj = bpy.data.objects.new(f"Tower_CornerPier_{sx}_{sy}", mesh)
            link_obj(obj, col); set_mat(obj, mats["white_concrete"]); add_bevel(obj, width=0.02, segments=2)

    for idx, (z_bot, thickness, overhang) in enumerate([
        (6.52, 0.34, 0.14), (11.50, 0.85, 0.00), (16.71, 0.85, 0.00),
        (20.90, 0.85, 0.00), (25.32, 0.36, 0.18), (28.48, 0.26, 0.18), (31.28, 0.26, 0.18),
    ]):
        hw = tower_half_width(z_bot + thickness * 0.5) + overhang
        make_box(f"Tower_Slab_{idx}", (cx, cy, z_bot + thickness * 0.5), (hw * 2.0, hw * 2.0, thickness), col, mats["white_concrete"], bevel=0.02)
        if idx == 4:
            make_box("Tower_SlabEar_BelowClock", (cx - hw - 0.28, cy, z_bot + thickness * 0.5), (0.70, hw * 1.1, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)
        elif idx == 5:
            make_box("Tower_SlabEar_AboveClock", (cx + hw + 0.26, cy, z_bot + thickness * 0.5), (0.65, hw * 1.1, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)
        elif idx == 6:
            make_box("Tower_SlabEar_Top", (cx - hw - 0.16, cy, z_bot + thickness * 0.5), (0.45, hw * 1.0, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)

    for tier_name, z0, z1, n_louvers in [
        ("Tramo1", 6.82, 11.50, 8), ("Tramo2", 12.35, 16.71, 8),
        ("Tramo3", 17.56, 20.90, 7), ("Tramo4", 21.75, 25.32, 7), ("Tramo6", 28.74, 31.28, 5),
    ]:
        hw0, hw1 = tower_half_width(z0), tower_half_width(z1)
        bm_w, bm_b = bmesh.new(), bmesh.new()
        blade_w, blade_d = 0.095, 0.18
        for face_idx in range(4):
            for k in range(n_louvers):
                u = -1.0 + 2.0 * (k + 1) / (n_louvers + 1)
                s0, s1 = u * (hw0 - col_t - 0.05), u * (hw1 - col_t - 0.05)
                for is_blue, inset, bw, bd in [(False, blade_d * 0.52, blade_w, blade_d * 0.55),
                                               (True,  blade_d * 1.15, blade_w * 1.15, blade_d * 0.72)]:
                    bm = bm_b if is_blue else bm_w
                    if face_idx == 0:
                        p0, p1, dx, dy = Vector((cx + s0, cy - hw0 + inset, z0)), Vector((cx + s1, cy - hw1 + inset, z1)), bw * 0.5, bd * 0.5
                    elif face_idx == 1:
                        p0, p1, dx, dy = Vector((cx + s0, cy + hw0 - inset, z0)), Vector((cx + s1, cy + hw1 - inset, z1)), bw * 0.5, bd * 0.5
                    elif face_idx == 2:
                        p0, p1, dx, dy = Vector((cx - hw0 + inset, cy + s0, z0)), Vector((cx - hw1 + inset, cy + s1, z1)), bd * 0.5, bw * 0.5
                    else:
                        p0, p1, dx, dy = Vector((cx + hw0 - inset, cy + s0, z0)), Vector((cx + hw1 - inset, cy + s1, z1)), bd * 0.5, bw * 0.5
                    bv = [bm.verts.new((p0.x - dx, p0.y - dy, p0.z)), bm.verts.new((p0.x + dx, p0.y - dy, p0.z)),
                          bm.verts.new((p0.x + dx, p0.y + dy, p0.z)), bm.verts.new((p0.x - dx, p0.y + dy, p0.z))]
                    tv = [bm.verts.new((p1.x - dx, p1.y - dy, p1.z)), bm.verts.new((p1.x + dx, p1.y - dy, p1.z)),
                          bm.verts.new((p1.x + dx, p1.y + dy, p1.z)), bm.verts.new((p1.x - dx, p1.y + dy, p1.z))]
                    bm.faces.new(bv[::-1]); bm.faces.new(tv)
                    for i in range(4):
                        j = (i + 1) % 4
                        bm.faces.new([bv[i], bv[j], tv[j], tv[i]])
        for suffix, bm_cur, mat_cur in [("White", bm_w, mats["white_concrete"]), ("Blue", bm_b, mats["sky_trim"])]:
            bmesh.ops.recalc_face_normals(bm_cur, faces=bm_cur.faces)
            mesh = bpy.data.meshes.new(f"Tower_Louvers_{tier_name}_{suffix}")
            bm_cur.to_mesh(mesh); bm_cur.free()
            obj = bpy.data.objects.new(mesh.name, mesh)
            link_obj(obj, col); set_mat(obj, mat_cur)

    for f_idx, (za, zb, direction) in enumerate([(6.8, 11.5, -1), (11.5, 16.7, 1), (16.7, 20.9, -1), (20.9, 25.3, 1)]):
        hw = tower_half_width((za + zb) * 0.5) - 0.75
        p0 = Vector((cx - direction * hw * 0.7, cy - hw * 0.4, za))
        p1 = Vector((cx + direction * hw * 0.7, cy + hw * 0.4, zb))
        vec = p1 - p0
        make_box(f"Tower_Stair_Flight_{f_idx}", (p0 + p1) * 0.5, (vec.length, 0.75, 0.16), col, mats["dark_iron"], bevel=0.0,
                 rot=(0, -math.atan2(vec.z, math.hypot(vec.x, vec.y)), math.atan2(vec.y, vec.x)))
        make_box(f"Tower_Stair_Landing_{f_idx}", (cx, cy, zb - 0.15), (hw * 1.4, hw * 1.4, 0.12), col, mats["dark_iron"], bevel=0.0)

    for lvl_i, (z0, sz, corners) in enumerate([
        (11.50, 1.87, [(+1, -1), (-1, +1)]), (16.71, 1.76, [(-1, -1), (+1, +1)]), (20.90, 1.65, [(+1, -1), (-1, +1)]),
    ]):
        zc = z0 + sz * 0.5
        hw = tower_half_width(zc)
        for ci, (sx, sy) in enumerate(corners):
            bx, by = cx + sx * (hw + sz * 0.12), cy + sy * (hw + sz * 0.12)
            make_box(f"Tower_CantileverBox_L{lvl_i}_{ci}", (bx, by, zc), (sz, sz, sz), col, mats["white_concrete"], bevel=0.03)
            make_box(f"Tower_CantileverSoffit_L{lvl_i}_{ci}", (bx, by, z0 - 0.02), (sz - 0.08, sz - 0.08, 0.06), col, mats["sky_trim"], bevel=0.0)

    z_clk_c, clk_h = 27.12, 2.72
    hw_clk = tower_half_width(z_clk_c) - 0.18
    make_box("Tower_Clock_Housing", (cx, cy, z_clk_c), (hw_clk * 1.85, hw_clk * 1.85, clk_h), col, mats["dark_iron"], bevel=0.01)
    dial_sz = 1.78
    for fname, pos, rot in [
        ("South", (cx, cy - hw_clk + 0.02, z_clk_c), (math.radians(90), 0, 0)),
        ("North", (cx, cy + hw_clk - 0.02, z_clk_c), (math.radians(90), 0, math.radians(180))),
        ("West",  (cx - hw_clk + 0.02, cy, z_clk_c), (math.radians(90), 0, math.radians(-90))),
        ("East",  (cx + hw_clk - 0.02, cy, z_clk_c), (math.radians(90), 0, math.radians(90))),
    ]:
        make_box(f"Tower_ClockFrame_{fname}", pos, (dial_sz + 0.22, 0.10, dial_sz + 0.22), col, mats["sky_trim"], bevel=0.01, rot=(0, 0, rot[2]))
        mesh = bpy.data.meshes.new(f"Tower_ClockDial_{fname}")
        bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
        h = dial_sz * 0.5
        f = bm.faces.new([bm.verts.new((-h, -h, 0)), bm.verts.new((h, -h, 0)), bm.verts.new((h, h, 0)), bm.verts.new((-h, h, 0))])
        for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            loop[uv_layer].uv = uv
        bm.to_mesh(mesh); bm.free()
        obj = bpy.data.objects.new(mesh.name, mesh)
        n_dir = Euler(rot, 'XYZ').to_matrix() @ Vector((0, 0, -1))
        obj.location = Vector(pos) - n_dir * 0.06
        obj.rotation_euler = rot
        link_obj(obj, col); set_mat(obj, mats["clock_face"])

    make_box("Tower_Cross_Pedestal", (cx, cy, 31.68), (1.05, 1.05, 0.42), col, mats["white_concrete"], bevel=0.02)
    make_box("Tower_Cross_Vertical", (cx, cy, 33.81), (0.52, 0.44, 4.66), col, mats["white_concrete"], bevel=0.03)
    make_box("Tower_Cross_Horizontal", (cx, cy, 34.72), (2.84, 0.44, 0.52), col, mats["white_concrete"], bevel=0.03)


# ---------------------------------------------------------------------------
# 3. FRONT FACADE, PORTALS, CANOPY & TRIANGULAR VITRAL
# ---------------------------------------------------------------------------
def build_front_facade(mats):
    col = "03_Fachada_Principal"
    for name, (x0, x1), (z0, z1) in [
        ("Front_Wall_FarLeft",    (-0.45, 1.65),  (0.0, 6.52)),
        ("Front_Wall_MidLeft",    (3.80,  7.87),  (0.0, 6.52)),
        ("Front_Wall_MidRight",   (11.32, 15.65), (0.0, 6.52)),
        ("Front_Wall_FarRight",   (17.82, 19.72), (0.0, 6.52)),
        ("Front_Wall_OverLeft",   (1.65,  3.80),  (3.70, 6.52)),
        ("Front_Wall_OverCenter", (7.87,  11.32), (4.70, 6.52)),
        ("Front_Wall_OverRight",  (15.65, 17.82), (3.70, 6.52)),
    ]:
        make_box(name, ((x0 + x1) * 0.5, 0.22, (z0 + z1) * 0.5), (x1 - x0, WALL_T, z1 - z0), col, mats["facade_stucco"], bevel=0.015)

    for idx, px in enumerate([-0.30, 5.25, 6.60, 12.60, 14.30, 19.55]):
        w = 0.58 if idx in (0, 1, 5) else 0.42
        make_box(f"Front_Pilaster_{idx}", (px, -0.10, 3.20), (w, 0.36, 6.42), col, mats["white_concrete"], bevel=0.02)

    for pname, px, pw, ph, is_main in [("Left", 2.725, 2.15, 3.70, False), ("Center", 9.595, 3.45, 4.70, True), ("Right", 16.735, 2.17, 3.70, False)]:
        for step_i, (pad, depth) in enumerate([(0.55, 0.14), (0.35, 0.22), (0.16, 0.28)]):
            w_o, h_o, t = pw + pad * 2, ph + pad, 0.18
            j_h = h_o - t
            make_box(f"Portal_{pname}_L{step_i}", (px - w_o * 0.5 + t * 0.5, -depth * 0.5, j_h * 0.5), (t, depth, j_h), col, mats["white_concrete"], bevel=0.01)
            make_box(f"Portal_{pname}_R{step_i}", (px + w_o * 0.5 - t * 0.5, -depth * 0.5, j_h * 0.5), (t, depth, j_h), col, mats["white_concrete"], bevel=0.01)
            make_box(f"Portal_{pname}_T{step_i}", (px, -depth * 0.5, h_o - t * 0.5), (w_o, depth, t), col, mats["white_concrete"], bevel=0.01)

        ft = 0.09
        make_box(f"Portal_{pname}_FrameL", (px - pw * 0.5 + ft * 0.5, 0.14, (ph - ft) * 0.5), (ft, 0.22, ph - ft), col, mats["dark_iron"], bevel=0.006)
        make_box(f"Portal_{pname}_FrameR", (px + pw * 0.5 - ft * 0.5, 0.14, (ph - ft) * 0.5), (ft, 0.22, ph - ft), col, mats["dark_iron"], bevel=0.006)
        make_box(f"Portal_{pname}_FrameT", (px, 0.14, ph - ft * 0.5), (pw, 0.22, ft), col, mats["dark_iron"], bevel=0.006)

        transom_h = 0.88 if is_main else 0.72
        door_h = ph - transom_h
        make_box(f"Portal_{pname}_TransomBar", (px, 0.16, door_h), (pw, 0.14, 0.10), col, mats["dark_iron"], bevel=0.005)
        tw_half = (pw - 0.18) * 0.5
        t_mat = mats["transom_center"] if is_main else mats["transom_side"]
        make_uv_quad(f"Portal_{pname}_TransomArt_Ext", (px - tw_half, 0.18, door_h + 0.05), (px + tw_half, 0.18, door_h + 0.05), (px + tw_half, 0.18, ph - 0.08), (px - tw_half, 0.18, ph - 0.08), col, t_mat)
        make_uv_quad(f"Portal_{pname}_TransomArt_Int", (px + tw_half, 0.22, door_h + 0.05), (px - tw_half, 0.22, door_h + 0.05), (px - tw_half, 0.22, ph - 0.08), (px + tw_half, 0.22, ph - 0.08), col, t_mat)

        for sgn, lname in [(-1, "L"), (1, "R")]:
            lx, lw = px + sgn * (pw * 0.245), pw * 0.45
            make_box(f"Portal_{pname}_DoorLeaf_{lname}", (lx, 0.28, door_h * 0.5), (lw, 0.07, door_h - 0.06), col, mats["dark_iron"], bevel=0.008)
            make_box(f"Portal_{pname}_ReliefBorder_{lname}", (lx, 0.235, door_h * 0.5), (lw - 0.22, 0.025, door_h - 0.34), col, mats["white_iron"], bevel=0.004)
            make_box(f"Portal_{pname}_ReliefInner_{lname}", (lx, 0.222, door_h * 0.5), (lw - 0.32, 0.025, door_h - 0.46), col, mats["dark_iron"], bevel=0.004)
            make_cylinder(f"Portal_{pname}_Medallion_{lname}", (lx, 0.208, door_h * 0.56), min(lw * 0.30, 0.36), 0.03, 16, col, mats["white_iron"], rot=(math.radians(90), 0, 0))
            make_box(f"Portal_{pname}_CrossV_{lname}", (lx, 0.195, door_h * 0.56), (0.06, 0.03, 0.44), col, mats["dark_iron"], bevel=0.003)
            make_box(f"Portal_{pname}_CrossH_{lname}", (lx, 0.195, door_h * 0.60), (0.28, 0.03, 0.06), col, mats["dark_iron"], bevel=0.003)

    make_box("Front_Canopy_Main", (12.6, -0.58, 6.46), (14.8, 1.85, 0.24), col, mats["white_concrete"], bevel=0.02)
    make_box("Front_Canopy_Soffit", (9.60, -0.92, 6.32), (8.20, 1.50, 0.06), col, mats["canopy_soffit"], bevel=0.0)
    for ri, rx in enumerate([6.10, 8.43, 10.76, 13.10]):
        make_box(f"Front_Canopy_Rib_{ri}", (rx, -0.82, 6.22), (0.22, 1.65, 0.24), col, mats["white_concrete"], bevel=0.01)
    make_box("Front_Canopy_TowerBase", (2.65, -0.25, 6.48), (6.0, 1.10, 0.28), col, mats["white_concrete"], bevel=0.02)

    peak_x, peak_z = 9.59, 13.78
    make_xz_prism("Front_Gable_Wall", [(4.75, 6.52), (19.72, 6.52), (19.72, 8.35), (13.65, 11.75), (peak_x, peak_z), (4.75, 8.45)], 0.05, 0.65, col, mats["facade_stucco"], bevel=0.02)

    for ename, pa, pb, dd in [
        ("Front_Gable_Eave_Left",     Vector((5.15, -0.45, 8.42)),  Vector((peak_x, -0.45, peak_z + 0.25)), 1.30),
        ("Front_Gable_Eave_Overhang", Vector((peak_x - 0.10, -0.50, peak_z + 0.22)), Vector((13.05, -0.50, 12.25)), 1.45),
        ("Front_Gable_Eave_Right",    Vector((12.75, -0.35, 11.88)), Vector((20.10, -0.35, 8.20)), 1.10),
    ]:
        ev = pb - pa
        make_box(ename, (pa + pb) * 0.5, (ev.length + 0.2, dd, 0.22), col, mats["white_concrete"], bevel=0.015, rot=(0, -math.atan2(ev.z, ev.x), 0))

    vx0, vx1, vz0, vz1 = peak_x - 3.05, peak_x + 3.05, 8.50, 12.55
    for ei, (ea, eb) in enumerate([
        (Vector((vx0 - 0.25, -0.14, vz0 - 0.08)), Vector((vx1 + 0.25, -0.14, vz0 - 0.08))),
        (Vector((vx0 - 0.20, -0.14, vz0 - 0.05)), Vector((peak_x, -0.14, vz1 + 0.22))),
        (Vector((vx1 + 0.20, -0.14, vz0 - 0.05)), Vector((peak_x, -0.14, vz1 + 0.22))),
    ]):
        ev = eb - ea
        eang = math.atan2(ev.z, ev.x)
        make_box(f"Front_Vitral_Frame_{ei}", (ea + eb) * 0.5, (ev.length, 0.42, 0.28), col, mats["white_concrete"], bevel=0.015, rot=(0, -eang, 0))
        make_box(f"Front_Vitral_InnerFrame_{ei}", (ea + eb) * 0.5 + Vector((0, 0.08, 0)), (ev.length - 0.15, 0.22, 0.12), col, mats["dark_iron"], bevel=0.005, rot=(0, -eang, 0))

    for side_tag, y_pos, flip in [("Exterior", -0.02, False), ("Interior", 0.68, True)]:
        mesh = bpy.data.meshes.new(f"Front_Triangular_StainedGlass_{side_tag}")
        bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
        v_bl, v_br, v_ap = bm.verts.new((vx0, y_pos, vz0)), bm.verts.new((vx1, y_pos, vz0)), bm.verts.new((peak_x, y_pos, vz1))
        f = bm.faces.new([v_br, v_bl, v_ap] if flip else [v_bl, v_br, v_ap])
        uvs = [(0.96, 0.06), (0.04, 0.06), (0.50, 0.95)] if flip else [(0.04, 0.06), (0.96, 0.06), (0.50, 0.95)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
        bm.to_mesh(mesh); bm.free()
        vitral = bpy.data.objects.new(mesh.name, mesh)
        link_obj(vitral, col); set_mat(vitral, mats["stained_front"])

    for mf in (0.35, 0.65):
        zm = vz0 + (vz1 - vz0) * mf
        half_w = (vx1 - vx0) * 0.5 * (1.0 - mf)
        make_box(f"Vitral_Mullion_H_{mf}", (peak_x, -0.06, zm), (half_w * 2.0, 0.07, 0.06), col, mats["dark_iron"], bevel=0.005)
        make_box(f"Vitral_IntMullion_H_{mf}", (peak_x, 0.71, zm), (half_w * 2.0, 0.06, 0.06), col, mats["dark_iron"], bevel=0.004)
    make_box("Vitral_Mullion_CenterV", (peak_x, -0.06, (vz0 + vz1) * 0.5), (0.07, 0.07, vz1 - vz0 - 0.1), col, mats["dark_iron"], bevel=0.005)
    make_box("Vitral_IntMullion_CenterV", (peak_x, 0.71, (vz0 + vz1) * 0.5), (0.06, 0.06, vz1 - vz0 - 0.1), col, mats["dark_iron"], bevel=0.004)


# ---------------------------------------------------------------------------
# 4. STEPPED-PYRAMID WINDOWS, NAVE WALLS & CLERESTORY (West + East Presbytery!)
# ---------------------------------------------------------------------------
def build_stepped_window(name, center, width, height, normal_axis, col_name, mats, glass_mat, frame_mat=None):
    rot_z = {"-X": math.radians(-90), "+X": math.radians(90), "+Y": math.radians(180), "-Y": 0.0}[normal_axis]
    parent = bpy.data.objects.new(name + "_Root", None)
    parent.location = center
    parent.rotation_euler = (0, 0, rot_z)
    link_obj(parent, col_name)

    f_mat = frame_mat or mats["white_concrete"]
    hw, hh = width * 0.5, height * 0.5
    z_bot, z_s1, z_s2, z_top = -hh, hh - height * 0.24, hh - height * 0.11, hh
    w1, w2 = hw * 0.62, hw * 0.30

    def child_box(cname, loc, sz, mat, bevel=0.008):
        o = make_box(cname, loc, sz, col_name, mat, bevel=bevel)
        o.parent = parent
        return o

    ft, fd, fy = 0.13, 0.24, -0.12
    child_box(f"{name}_Sill", (0, fy - 0.03, z_bot - ft * 0.5), (width + ft * 2.4, fd + 0.08, ft), f_mat)
    h_main = z_s1 - z_bot
    child_box(f"{name}_JambL1", (-hw - ft * 0.5, fy, z_bot + h_main * 0.5), (ft, fd, h_main), f_mat)
    child_box(f"{name}_JambR1", ( hw + ft * 0.5, fy, z_bot + h_main * 0.5), (ft, fd, h_main), f_mat)
    h_s2 = z_s2 - (z_s1 + ft)
    child_box(f"{name}_Step1L", (-(hw + w1 + ft) * 0.5, fy, z_s1 + ft * 0.5), (hw - w1 + ft, fd, ft), f_mat)
    child_box(f"{name}_Step1R", ( (hw + w1 + ft) * 0.5, fy, z_s1 + ft * 0.5), (hw - w1 + ft, fd, ft), f_mat)
    if h_s2 > 0.02:
        child_box(f"{name}_JambL2", (-w1 - ft * 0.5, fy, z_s1 + ft + h_s2 * 0.5), (ft, fd, h_s2), f_mat)
        child_box(f"{name}_JambR2", ( w1 + ft * 0.5, fy, z_s1 + ft + h_s2 * 0.5), (ft, fd, h_s2), f_mat)
    h_s3 = z_top - (z_s2 + ft)
    child_box(f"{name}_Step2L", (-(w1 + w2 + ft) * 0.5, fy, z_s2 + ft * 0.5), (w1 - w2 + ft, fd, ft), f_mat)
    child_box(f"{name}_Step2R", ( (w1 + w2 + ft) * 0.5, fy, z_s2 + ft * 0.5), (w1 - w2 + ft, fd, ft), f_mat)
    if h_s3 > 0.02:
        child_box(f"{name}_JambL3", (-w2 - ft * 0.5, fy, z_s2 + ft + h_s3 * 0.5), (ft, fd, h_s3), f_mat)
        child_box(f"{name}_JambR3", ( w2 + ft * 0.5, fy, z_s2 + ft + h_s3 * 0.5), (ft, fd, h_s3), f_mat)
    child_box(f"{name}_TopCap", (0, fy, z_top + ft * 0.5), (w2 * 2.0 + ft * 2.0, fd, ft), f_mat)

    mesh = bpy.data.meshes.new(f"{name}_GlassMesh")
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    pts = [(-hw, z_bot), (hw, z_bot), (hw, z_s1), (w1, z_s1), (w1, z_s2), (w2, z_s2), (w2, z_top),
           (-w2, z_top), (-w2, z_s2), (-w1, z_s2), (-w1, z_s1), (-hw, z_s1)]
    verts = [bm.verts.new((px, -0.07, pz)) for (px, pz) in pts]
    f = bm.faces.new(verts)
    for loop, (px, pz) in zip(f.loops, pts):
        loop[uv_layer].uv = ((px + hw) / width, (pz + hh) / height)
    bm.to_mesh(mesh); bm.free()
    g_obj = bpy.data.objects.new(f"{name}_Glass", mesh)
    g_obj.parent = parent
    link_obj(g_obj, col_name); set_mat(g_obj, glass_mat)

    for mx in (-w1, w1):
        child_box(f"{name}_MulV_{mx:.2f}", (mx, -0.095, (z_bot + z_s1) * 0.5), (0.045, 0.06, z_s1 - z_bot), mats["dark_iron"], bevel=0.003)
    for frac in (0.20, 0.50, 0.76):
        mz = z_bot + height * frac
        mw = width if mz <= z_s1 else w1 * 2.0
        child_box(f"{name}_MulH_{frac:.2f}", (0, -0.095, mz), (mw - 0.04, 0.06, 0.045), mats["dark_iron"], bevel=0.003)


def build_nave_and_clerestory(mats):
    col = "04_Nave_y_Clerestorio"
    make_box("Nave_Wall_West_Lower", (0.0, 29.74, SIDE_ROOF_Z * 0.5), (WALL_T, 58.6, SIDE_ROOF_Z), col, mats["exterior_cream"], bevel=0.015)
    make_box("Nave_Wall_West_IntLining", (0.23, 29.74, SIDE_ROOF_Z * 0.5), (0.04, 58.2, SIDE_ROOF_Z - 0.08), col, mats["interior_cream"], bevel=0.0)

    make_box("Nave_Wall_East_Lower_Front", (AXES_X["D"], 17.22, SIDE_ROOF_Z * 0.5), (WALL_T, 33.55, SIDE_ROOF_Z), col, mats["exterior_cream"], bevel=0.015)
    make_box("Nave_Wall_East_IntLining_F", (AXES_X["D"] - 0.23, 17.22, SIDE_ROOF_Z * 0.5), (0.04, 33.4, SIDE_ROOF_Z - 0.08), col, mats["interior_cream"], bevel=0.0)
    make_box("Nave_Wall_East_Lower_Rear",  (AXES_X["D"], 52.92, SIDE_ROOF_Z * 0.5), (WALL_T, 12.25, SIDE_ROOF_Z), col, mats["exterior_cream"], bevel=0.015)
    make_box("Nave_Wall_East_IntLining_R", (AXES_X["D"] - 0.23, 52.92, SIDE_ROOF_Z * 0.5), (0.04, 12.1, SIDE_ROOF_Z - 0.08), col, mats["interior_cream"], bevel=0.0)
    make_box("Nave_Wall_East_ChapelLintel",(AXES_X["D"], 40.30, 5.85), (WALL_T, 12.8, 1.15), col, mats["interior_cream"], bevel=0.015)

    for ax_num, y in AXES_Y.items():
        if ax_num == 14:
            continue
        z_bot = street_z_west(y) - 0.2
        h = (SIDE_ROOF_Z + 0.15) - z_bot
        make_box(f"West_Pilaster_Ax{ax_num}", (-0.30, y, z_bot + h * 0.5), (0.32, 0.46, h), col, mats["white_concrete"], bevel=0.015)

    make_box("West_Cornice_Lower", (-0.36, 32.8, SIDE_ROOF_Z + 0.05), (0.48, 53.5, 0.34), col, mats["white_concrete"], bevel=0.015)
    make_box("West_Parapet_SkyCap", (-0.34, 32.8, SIDE_ROOF_Z + 0.34), (0.36, 53.6, 0.24), col, mats["sky_trim"], bevel=0.01)
    make_box("West_Base_Band", (-0.28, 32.8, 0.18), (0.28, 53.5, 0.36), col, mats["white_concrete"], bevel=0.01)

    # 7 West Lower Stepped Sacraments Windows
    west_win_ys = [11.21, 20.96, 25.85, 30.84, 35.71, 45.93, 51.24]
    vitral_cycle = [mats["vitral_1"], mats["vitral_2"], mats["vitral_3"], mats["vitral_4"]]
    for idx, wy in enumerate(west_win_ys):
        vmat = vitral_cycle[idx % len(vitral_cycle)]
        build_stepped_window(f"West_LowerWin_{idx}", (-0.23, wy, 3.65), 2.10, 3.30, "-X", col, mats, glass_mat=vmat, frame_mat=mats["white_concrete"])
        build_stepped_window(f"West_LowerWin_Int_{idx}", (0.25, wy, 3.65), 2.10, 3.30, "+X", col, mats, glass_mat=vmat, frame_mat=mats["sky_trim"])
        make_box(f"West_UnderPlaqueFrame_{idx}", (-0.26, wy, 1.15), (0.12, 2.25, 0.96), col, mats["white_concrete"], bevel=0.012)
        make_box(f"West_UnderPlaqueStone_{idx}", (-0.31, wy, 1.15), (0.06, 1.98, 0.72), col, mats["dark_marble"], bevel=0.006)

    # NEW v5: 2 EAST PRESBYTERY STEPPED STAINED GLASS WINDOWS (solidly seated inside Rear East Wall Y=46.8..53.2 — I09 & I28!)
    for ei, (ey, vmat) in enumerate([(48.55, mats["vitral_2"]), (51.55, mats["vitral_3"])]):
        build_stepped_window(f"East_PresbWin_Int_{ei}", (AXES_X["D"] - 0.25, ey, 3.65), 1.95, 3.20, "-X", col, mats, glass_mat=vmat, frame_mat=mats["sky_trim"])
        build_stepped_window(f"East_PresbWin_Ext_{ei}", (AXES_X["D"] + 0.23, ey, 3.65), 1.95, 3.20, "+X", col, mats, glass_mat=vmat, frame_mat=mats["white_concrete"])

    for bi, by in enumerate([15.65, 40.30]):
        make_box(f"West_MuralBay_Border_{bi}", (-0.26, by, 2.60), (0.14, 2.35, 3.60), col, mats["white_concrete"], bevel=0.012)
        make_box(f"West_MuralBay_Recess_{bi}", (-0.30, by, 2.60), (0.08, 2.00, 3.25), col, mats["exterior_cream"], bevel=0.008)
        make_uv_quad(f"West_Virgen_Mural_{bi}", (-0.36, by + 0.85, 0.78), (-0.36, by - 0.85, 0.78), (-0.36, by - 0.85, 2.95), (-0.36, by + 0.85, 2.95), col, mats["mural_virgen_ext"])

    make_box("Roof_Terraza1_West", (2.47, 32.5, SIDE_ROOF_Z - 0.15), (5.30, 53.5, 0.30), col, mats["roof_concrete"], bevel=0.015)
    make_box("Roof_Terraza2_East", (16.75, 29.7, SIDE_ROOF_Z - 0.15), (5.30, 58.6, 0.30), col, mats["roof_concrete"], bevel=0.015)

    cler_h = CENTRAL_ROOF_Z - SIDE_ROOF_Z
    cler_zc = SIDE_ROOF_Z + cler_h * 0.5
    make_box("Clerestory_Wall_West", (AXES_X["B"], 29.45, cler_zc), (WALL_T, 48.0, cler_h), col, mats["exterior_cream"], bevel=0.015)
    make_box("Clerestory_Wall_East", (AXES_X["C"], 29.45, cler_zc), (WALL_T, 48.0, cler_h), col, mats["exterior_cream"], bevel=0.015)
    make_box("Clerestory_IntLining_West", (AXES_X["B"] + 0.23, 29.45, cler_zc), (0.04, 47.6, cler_h - 0.10), col, mats["interior_cream"], bevel=0.0)
    make_box("Clerestory_IntLining_East", (AXES_X["C"] - 0.23, 29.45, cler_zc), (0.04, 47.6, cler_h - 0.10), col, mats["interior_cream"], bevel=0.0)

    cler_win_ys = [10.8, 15.65, 20.55, 25.43, 30.42, 35.30, 40.27, 45.51, 50.73]
    for side_name, wx, norm_ax, x_off in [("West", AXES_X["B"], "-X", -0.24), ("East", AXES_X["C"], "+X", 0.24)]:
        make_box(f"Clerestory_Cornice_{side_name}", (wx + x_off * 1.1, 29.45, CENTRAL_ROOF_Z + 0.08), (0.50, 48.6, 0.30), col, mats["white_concrete"], bevel=0.015)
        make_box(f"Clerestory_SkyTrim_{side_name}", (wx + x_off * 1.1, 29.45, CENTRAL_ROOF_Z + 0.30), (0.36, 48.6, 0.16), col, mats["sky_trim"], bevel=0.01)
        for ax_num in range(2, 12):
            make_box(f"Cler_Pilaster_{side_name}_{ax_num}", (wx + x_off, AXES_Y[ax_num], cler_zc), (0.26, 0.40, cler_h), col, mats["white_concrete"], bevel=0.015)
        for wi, wy in enumerate(cler_win_ys):
            build_stepped_window(f"Cler_Win_{side_name}_{wi}", (wx + x_off, wy, 8.75), 1.65, 2.25, norm_ax, col, mats, glass_mat=mats["stained_clerestory"], frame_mat=mats["white_concrete"])
            int_norm = "+X" if norm_ax == "-X" else "-X"
            build_stepped_window(f"Cler_Win_{side_name}_Int_{wi}", (wx - x_off, wy, 8.75), 1.65, 2.25, int_norm, col, mats, glass_mat=mats["stained_clerestory"], frame_mat=mats["interior_plaster"])

    make_box("Roof_Central_Front", (CHURCH_CENTER_X, 19.0, CENTRAL_ROOF_Z - 0.16), (9.75, 37.0, 0.32), col, mats["roof_concrete"], bevel=0.015)
    make_box("Roof_Central_Rear", (CHURCH_CENTER_X, 51.0, CENTRAL_ROOF_Z - 0.16), (9.75, 16.0, 0.32), col, mats["roof_concrete"], bevel=0.015)
    make_box("Roof_Central_DomeFlankW", (AXES_X["B"] + 1.1, DOME_CY, CENTRAL_ROOF_Z - 0.16), (2.2, 5.6, 0.32), col, mats["roof_concrete"], bevel=0.01)
    make_box("Roof_Central_DomeFlankE", (AXES_X["C"] - 1.1, DOME_CY, CENTRAL_ROOF_Z - 0.16), (2.2, 5.6, 0.32), col, mats["roof_concrete"], bevel=0.01)
    make_xz_prism("Roof_Front_GableVolume", [(AXES_X["B"] - 0.1, CENTRAL_ROOF_Z - 0.2), (AXES_X["C"] + 0.1, CENTRAL_ROOF_Z - 0.2), (CHURCH_CENTER_X, 13.55)], 0.55, 9.20, col, mats["roof_concrete"], bevel=0.015)


# ---------------------------------------------------------------------------
# 5. OCTAGONAL CROSSING DOME WITH SEALED PENDENTIVES & SKY-BLUE INTERIOR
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
        bm.to_mesh(mesh); bm.free()
        o = bpy.data.objects.new(name, mesh)
        link_obj(o, col); set_mat(o, mat)
        return o

    make_hollow_octagon("Dome_Base_Plinth", 11.20, 11.60, DOME_R + 0.22, DOME_R - 0.30, mats["white_concrete"])

    # Sealed Pendentives around octagonal dome opening
    mesh_p = bpy.data.meshes.new("Dome_Ceiling_Pendentives")
    bm_p = bmesh.new()
    z_pb, z_pt, r_cut = 10.75, 11.35, DOME_R - 0.15
    in_b, in_t, out_b, out_t = [], [], [], []
    xmin, xmax, ymin, ymax = AXES_X["B"] + 0.12, AXES_X["C"] - 0.12, 37.45, 43.10
    for k in range(8):
        ang = math.radians(k * 45 + 22.5)
        ca, sa = math.cos(ang), math.sin(ang)
        ix, iy = cx + ca * r_cut, cy + sa * r_cut
        tx = ((xmax - cx) / ca) if ca > 0 else ((xmin - cx) / ca)
        ty = ((ymax - cy) / sa) if sa > 0 else ((ymin - cy) / sa)
        t_hit = min(tx, ty)
        ox, oy = cx + ca * t_hit, cy + sa * t_hit
        in_b.append(bm_p.verts.new((ix, iy, z_pb))); in_t.append(bm_p.verts.new((ix, iy, z_pt)))
        out_b.append(bm_p.verts.new((ox, oy, z_pb))); out_t.append(bm_p.verts.new((ox, oy, z_pt)))
    for k in range(8):
        kn = (k + 1) % 8
        bm_p.faces.new([in_b[k], out_b[k], out_b[kn], in_b[kn]])
        bm_p.faces.new([in_t[kn], out_t[kn], out_t[k], in_t[k]])
        bm_p.faces.new([in_b[k], in_b[kn], in_t[kn], in_t[k]])
    for ci, (cx_c, cy_c) in enumerate([(xmax, ymax), (xmin, ymax), (xmin, ymin), (xmax, ymin)]):
        k0, k1 = ci * 2, (ci * 2 + 1) % 8
        cb, ct = bm_p.verts.new((cx_c, cy_c, z_pb)), bm_p.verts.new((cx_c, cy_c, z_pt))
        bm_p.faces.new([out_b[k0], cb, out_b[k1]])
        bm_p.faces.new([out_t[k1], ct, out_t[k0]])
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    bm_p.to_mesh(mesh_p); bm_p.free()
    pend_obj = bpy.data.objects.new("Dome_Ceiling_Pendentives", mesh_p)
    link_obj(pend_obj, col); set_mat(pend_obj, mats["interior_cream"])

    drum_h = DOME_DRUM_Z1 - 11.58
    make_hollow_octagon("Dome_Drum_Core", 11.58, DOME_DRUM_Z1, DOME_R, DOME_R - 0.28, mats["white_concrete"])
    make_hollow_octagon("Dome_Interior_PeachRing", 15.00, 15.55, DOME_R - 0.22, DOME_R - 0.42, mats["interior_cream"])

    for k in range(8):
        ang_corner = math.radians(k * 45 + 22.5)
        make_box(f"Dome_Drum_Pilaster_{k}", (cx + math.cos(ang_corner) * (DOME_R + 0.04), cy + math.sin(ang_corner) * (DOME_R + 0.04), 11.58 + drum_h * 0.5),
                 (0.30, 0.30, drum_h + 0.08), col, mats["white_concrete"], bevel=0.015, rot=(0, 0, ang_corner))
        ang_face = math.radians(k * 45)
        ap_o, ap_i = DOME_R * math.cos(math.pi / 8), (DOME_R - 0.29) * math.cos(math.pi / 8)
        wx_o, wy_o = cx + math.cos(ang_face) * (ap_o + 0.03), cy + math.sin(ang_face) * (ap_o + 0.03)
        wx_i, wy_i = cx + math.cos(ang_face) * (ap_i - 0.02), cy + math.sin(ang_face) * (ap_i - 0.02)
        make_box(f"Dome_Win_Frame_{k}", (wx_o, wy_o, 13.45), (0.14, 1.32, 2.25), col, mats["sky_trim"], bevel=0.01, rot=(0, 0, ang_face))
        for tag, (gx, gy), sgn in [("Ext", (wx_o + math.cos(ang_face) * 0.08, wy_o + math.sin(ang_face) * 0.08), 1), ("Int", (wx_i, wy_i), -1)]:
            tan_v = Vector((-math.sin(ang_face), math.cos(ang_face), 0)) * (0.52 * sgn)
            c_v = Vector((gx, gy, 13.45))
            make_uv_quad(f"Dome_Win_Glass_{tag}_{k}", c_v - tan_v + Vector((0, 0, -0.95)), c_v + tan_v + Vector((0, 0, -0.95)),
                         c_v + tan_v + Vector((0, 0, 0.95)), c_v - tan_v + Vector((0, 0, 0.95)), col, mats["stained_clerestory"])

    make_hollow_octagon("Dome_Drum_Cornice", 15.16, 15.44, DOME_R + 0.30, DOME_R - 0.28, mats["white_concrete"])

    n_seg = 14
    for is_inner, r_scale in [(False, 1.0), (True, 0.90)]:
        mesh = bpy.data.meshes.new("Dome_Shell_Interior" if is_inner else "Dome_Shell_Turquoise")
        bm = bmesh.new(); rings = []
        for s in range(n_seg + 1):
            t = s / n_seg
            r = DOME_R * r_scale * (0.20 + 0.80 * math.cos(t * math.pi * 0.5) ** 0.72)
            z = (15.48 if is_inner else 15.40) + ((DOME_TOP_Z - 0.25 if is_inner else DOME_TOP_Z) - 15.40) * math.sin(t * math.pi * 0.5)
            rings.append([bm.verts.new((cx + math.cos(math.radians(k * 45 + 22.5)) * r, cy + math.sin(math.radians(k * 45 + 22.5)) * r, z)) for k in range(8)])
        for s in range(n_seg):
            for k in range(8):
                kn = (k + 1) % 8
                bm.faces.new([rings[s][kn], rings[s][k], rings[s + 1][k], rings[s + 1][kn]] if is_inner else [rings[s][k], rings[s][kn], rings[s + 1][kn], rings[s + 1][k]])
        if not is_inner:
            bm.faces.new(rings[-1])
        bm.to_mesh(mesh); bm.free()
        dome_obj = bpy.data.objects.new(mesh.name, mesh)
        link_obj(dome_obj, col); set_mat(dome_obj, mats["dome_turquoise"])

    make_cylinder("Dome_Interior_Oculus_Ring", (cx, cy, DOME_TOP_Z - 0.35), 0.62, 0.16, 20, col, mats["white_concrete"])
    make_cylinder("Dome_Interior_Oculus_Glow", (cx, cy, DOME_TOP_Z - 0.30), 0.52, 0.08, 20, col, mats["skylight"])

    for k in range(8):
        ang = math.radians(k * 45 + 22.5)
        mesh_r = bpy.data.meshes.new(f"Dome_Rib_{k}")
        bm = bmesh.new(); rib_rings = []
        for s in range(n_seg + 1):
            t = s / n_seg
            r_base = DOME_R * (0.22 + 0.78 * math.cos(t * math.pi * 0.5) ** 0.72)
            z = 15.40 + (DOME_TOP_Z - 15.40) * math.sin(t * math.pi * 0.5)
            rad_dir, tan_dir = Vector((math.cos(ang), math.sin(ang), 0)), Vector((-math.sin(ang), math.cos(ang), 0))
            p_in, p_out = Vector((cx, cy, z)) + rad_dir * (r_base - 0.04), Vector((cx, cy, z)) + rad_dir * (r_base + 0.16)
            hw = 0.095 * (1.0 - 0.25 * t)
            rib_rings.append([bm.verts.new(p_in - tan_dir * hw), bm.verts.new(p_out - tan_dir * hw), bm.verts.new(p_out + tan_dir * hw), bm.verts.new(p_in + tan_dir * hw)])
        for s in range(n_seg):
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new([rib_rings[s][i], rib_rings[s][j], rib_rings[s + 1][j], rib_rings[s + 1][i]])
        bm.faces.new(rib_rings[0][::-1]); bm.faces.new(rib_rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh_r); bm.free()
        robj = bpy.data.objects.new(mesh_r.name, mesh_r)
        link_obj(robj, col); set_mat(robj, mats["white_concrete"])

    make_cylinder("Dome_Lantern_Base", (cx, cy, 21.62), 0.72, 0.30, 8, col, mats["white_concrete"], smooth=False)
    make_cylinder("Dome_Lantern_Drum", (cx, cy, 22.15), 0.56, 0.80, 8, col, mats["dark_glass"], smooth=False)
    for k in range(8):
        ang = math.radians(k * 45)
        make_box(f"Dome_Lantern_Mullion_{k}", (cx + math.cos(ang) * 0.58, cy + math.sin(ang) * 0.58, 22.15), (0.10, 0.10, 0.85), col, mats["white_concrete"], bevel=0.005)
    make_cone("Dome_Lantern_Cap", (cx, cy, 22.88), 0.68, 0.10, 0.65, 8, col, mats["dome_turquoise"])
    make_box("Dome_Finial_V", (cx, cy, 23.60), (0.09, 0.09, 0.85), col, mats["white_concrete"], bevel=0.005)
    make_box("Dome_Finial_H", (cx, cy, 23.75), (0.48, 0.09, 0.09), col, mats["white_concrete"], bevel=0.005)


# ---------------------------------------------------------------------------
# 6. EAST SIDE CHAPEL ("ÁREA DE BÓVEDAS" — PROCEDURAL CARVED WOOD RETABLO I19!) & REAR
# ---------------------------------------------------------------------------
def build_east_and_rear(mats):
    col = "06_Capilla_Este_y_Posterior"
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

    # East Side Chapel ("Área de Bóvedas")
    make_box("East_Chapel_Wall_S", (23.50, 33.25, 3.20), (8.45, 0.40, 6.40), col, mats["interior_cream"], bevel=0.02)
    make_box("East_Chapel_Wall_N", (23.50, 47.75, 3.20), (8.45, 0.40, 6.40), col, mats["interior_cream"], bevel=0.02)
    make_box("East_Chapel_Wall_E1", (27.55, 35.3, 3.20), (0.55, 5.2, 6.40), col, mats["interior_cream"], bevel=0.02)
    make_box("East_Chapel_Wall_E2", (27.55, 45.3, 3.20), (0.55, 5.4, 6.40), col, mats["interior_cream"], bevel=0.02)
    make_box("East_Chapel_Roof",   (23.50, 40.30, 6.25), (8.45, 14.85, 0.30), col, mats["roof_concrete"], bevel=0.02)
    fl_ec = make_box("East_Chapel_Floor", (23.50, 40.30, -0.06), (8.60, 14.85, 0.16), col, mats["marble"], bevel=0.0)
    fl_ec.cycles.is_caustics_receiver = True

    make_box("East_Chapel_IntCeiling", (23.50, 40.30, 5.95), (8.00, 14.2, 0.12), col, mats["chapel_vault"], bevel=0.0)
    for ry in (36.8, 43.8):
        make_box(f"East_Chapel_GoldRib_{ry}", (23.50, ry, 5.82), (7.80, 0.22, 0.24), col, mats["gold"], bevel=0.01)
    make_cylinder("East_Chapel_SkylightRing", (22.03, 40.27, 5.88), 0.72, 0.14, 24, col, mats["gold"])
    make_cylinder("East_Chapel_SkylightGlow", (22.03, 40.27, 5.86), 0.60, 0.08, 24, col, mats["skylight"])

    # Semicircular East Apse
    mesh_ap = bpy.data.meshes.new("East_Chapel_Apse")
    bm_ap = bmesh.new()
    n_ap, r_o, r_i = 20, 2.97, 2.62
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
    bm_ap.to_mesh(mesh_ap); bm_ap.free()
    ap_obj = bpy.data.objects.new("East_Chapel_Apse", mesh_ap)
    link_obj(ap_obj, col); set_mat(ap_obj, mats["exterior_cream"])
    make_cylinder("East_Chapel_ApseCap", (27.72, 40.27, 6.50), 3.12, 0.26, 24, col, mats["white_concrete"])
    make_cylinder("East_Chapel_ApseSkyRim", (27.72, 40.27, 6.66), 3.14, 0.12, 24, col, mats["sky_trim"])

    # PROCEDURAL CARVED DARK MAHOGANY GOTHIC RETABLO INSIDE EAST CHAPEL (Exact curves & details of I19!)
    rx, ry = 27.60, 40.27
    # Base plinth & stepped carved predella cornice
    make_box("EastChapel_Retablo_Base", (rx + 0.08, ry, 0.90), (0.58, 3.30, 1.80), col, mats["wood"], bevel=0.02)
    make_box("EastChapel_Retablo_CorniceMid", (rx - 0.14, ry, 1.84), (0.82, 3.50, 0.14), col, mats["wood"], bevel=0.015)
    make_box("EastChapel_Retablo_AltarTop", (rx - 0.42, ry, 1.15), (0.86, 2.40, 0.12), col, mats["wood"], bevel=0.015)

    # 4-Arch Pointed Gothic Cusped Altar Arcade on lathe-turned mahogany columns (I19!)
    for idx_a, ay_a in enumerate([ry - 0.82, ry - 0.27, ry + 0.27, ry + 0.82]):
        pg.make_cusped_gothic_arch(
            f"EastChapel_AltarArch_{idx_a}", (rx - 0.72, 0.62), ay_a,
            span_w=0.46, spring_h=0.08, arch_h=0.38, depth=0.09, rim_w=0.045, n_cusps=3,
            col_name=col, mat=mats["wood"], rot_z=math.radians(-90)
        )
    bal_prof = [(0.065, 0.0), (0.072, 0.10), (0.045, 0.24), (0.055, 0.52), (0.042, 0.85), (0.065, 1.05)]
    for ai, ay_c in enumerate([ry - 1.08, ry - 0.55, ry, ry + 0.55, ry + 1.08]):
        pg.make_lathe_mesh(f"EastChapel_AltarTurnedCol_{ai}", bal_prof, segs=14, col_name=col, loc=(rx - 0.72, ay_c, 0.05), mat=mats["wood"])

    # Signature Carved Geometric Diamond Frieze ("friso de rombos" clearly visible above the mensa in I19!)
    for di in range(11):
        dy = ry - 1.05 + di * 0.21
        make_box(f"EastChapel_Diamond_{di}", (rx - 0.28, dy, 1.44), (0.07, 0.13, 0.13), col, mats["wood"], bevel=0.006, rot=(math.radians(45), 0, 0))

    # Fluted pilasters flanking the gilded Virgin icon + Curved Baroque Scroll Wings with Carved Rosettes!
    make_box("EastChapel_Retablo_Mid", (rx + 0.12, ry, 2.95), (0.40, 1.66, 2.25), col, mats["wood"], bevel=0.02)
    for sgn in (-1, 1):
        pg.make_fluted_column(f"EastChapel_Pilaster_{sgn}", (rx - 0.10, ry + sgn * 0.82, 1.88), 0.075, 2.25, flutes=10, col_name=col, shaft_mat=mats["wood"])
        pg.make_baroque_scroll_wing(f"EastChapel_ScrollWing_{sgn}", (rx - 0.02, ry + sgn * 0.88, 1.90), sgn, width_y=0.78, height_z=1.55, thick_x=0.18, col_name=col, wood_mat=mats["wood"])
        pg.make_gothic_needle_pinnacle(f"EastChapel_PinOut_{sgn}", (rx - 0.04, ry + sgn * 1.62, 1.92), total_h=1.45, base_r=0.095, col_name=col, white_mat=mats["wood"], gold_mat=mats["wood"])
        pg.make_gothic_needle_pinnacle(f"EastChapel_PinIn_{sgn}",  (rx - 0.10, ry + sgn * 0.82, 4.05), total_h=1.55, base_r=0.105, col_name=col, white_mat=mats["wood"], gold_mat=mats["wood"])

    # Carved Pointed-Trefoil Canopy Hood + Pierced Gothic Crocketed Spire (I19!)
    pg.make_cusped_gothic_arch(
        "EastChapel_CanopyArch", (rx - 0.28, 3.65), ry,
        span_w=1.40, spring_h=0.10, arch_h=0.58, depth=0.38, rim_w=0.09, n_cusps=5,
        col_name=col, mat=mats["wood"], rot_z=math.radians(-90)
    )
    pg.make_openwork_gothic_gable(
        "EastChapel_CanopySpire", (rx - 0.20, ry, 4.12),
        span_w=1.52, height=1.55, depth=0.22, col_name=col, gold_mat=mats["wood"], crockets_per_side=6, rot_z=math.radians(-90)
    )

    # REAL Gilded Framed Virgin Icon (from I19!)
    make_box("EastChapel_Icon_GoldFrame", (rx - 0.12, ry, 2.82), (0.09, 1.28, 1.56), col, mats["gold"], bevel=0.012)
    make_uv_quad("EastChapel_Icon_Art", (rx - 0.18, ry + 0.56, 2.12), (rx - 0.18, ry - 0.56, 2.12), (rx - 0.18, ry - 0.56, 3.52), (rx - 0.18, ry + 0.56, 3.52), col, mats["icon_capilla_este"])

    for pi, px_p in enumerate([24.8, 23.6]):
        make_box(f"EastChapel_PewSeat_{pi}", (px_p, ry, 0.46), (0.42, 3.20, 0.06), col, mats["wood"], bevel=0.01)
        make_box(f"EastChapel_PewBack_{pi}", (px_p - 0.18, ry, 0.78), (0.06, 3.20, 0.54), col, mats["wood"], bevel=0.01)
        # Solid grounded side & center pew legs resting on East_Chapel_Floor (Z=0.02)
        for ly_o in (-1.52, 0.0, 1.52):
            make_box(f"EastChapel_PewLeg_{pi}_{ly_o:.1f}", (px_p - 0.02, ry + ly_o, 0.44), (0.44, 0.07, 0.86), col, mats["wood"], bevel=0.008)

    for vi, vy in enumerate([35.20, 40.27, 45.60]):
        make_cylinder(f"East_BarrelVault_{vi}", (23.25, vy, 6.35), 1.75, 6.9, 20, col, mats["roof_concrete"], rot=(0, math.radians(90), 0))
    make_cylinder("East_Cupolin_Drum", (22.03, 40.27, 7.65), 0.78, 1.45, 12, col, mats["white_concrete"])
    make_cylinder("East_Cupolin_Cap", (22.03, 40.27, 8.65), 0.85, 0.65, 12, col, mats["dome_turquoise"])

    make_box("East_Casa_Annex", (22.04, 19.50, 2.45), (5.54, 17.0, 7.90), col, mats["exterior_cream"], bevel=0.02)
    make_box("East_Casa_RoofRim", (22.04, 19.50, 6.48), (5.75, 17.2, 0.24), col, mats["white_concrete"], bevel=0.015)


# ---------------------------------------------------------------------------
# 7. PROCEDURAL HERITAGE INTERIOR: NEO-GOTHIC RETABLO MAYOR, ALTAR, AMBÓN,
#    CALVARIO TRIPTYCH, BAPTISMAL FONT WITH CAUSTICS & GOTHIC WOOD ARCADES
# ---------------------------------------------------------------------------
def build_pointed_arch_spandrel(name, p0_xy, p1_xy, thick, z_spring, z_apex, z_top, col_name,
                                wall_mat, wood_mat, segs=12):
    v0 = Vector((p0_xy[0], p0_xy[1], 0.0))
    v1 = Vector((p1_xy[0], p1_xy[1], 0.0))
    span_vec = v1 - v0
    span = span_vec.length
    if span < 0.4:
        return
    u_dir = span_vec.normalized()
    n_dir = Vector((-u_dir.y, u_dir.x, 0.0))
    ht = thick * 0.5

    arch_pts = []
    half_s, rise = span * 0.5, z_apex - z_spring
    for i in range(segs + 1):
        t = i / float(segs)
        arch_pts.append((half_s * (1.0 - math.cos(t * math.pi * 0.5)), z_spring + rise * math.sin(t * math.pi * 0.5) ** 0.82))
    for i in range(segs - 1, -1, -1):
        arch_pts.append((span - arch_pts[i][0], arch_pts[i][1]))

    bm = bmesh.new(); mesh = bpy.data.meshes.new(name + "_Spandrel")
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
    bm.faces.new([b_bot[0], f_bot[0], f_top[0], b_top[0]])
    bm.faces.new([f_bot[-1], b_bot[-1], b_top[-1], f_top[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(mesh.name, mesh)
    link_obj(obj, col_name); set_mat(obj, wall_mat)

    bm_w = bmesh.new(); mesh_w = bpy.data.meshes.new(name + "_WoodArch")
    wt_ht, r_out = ht + 0.025, 0.14
    rings = []
    for i, (u, z) in enumerate(arch_pts):
        ip, in_ = max(0, i - 1), min(n_pts - 1, i + 1)
        du, dz = arch_pts[in_][0] - arch_pts[ip][0], arch_pts[in_][1] - arch_pts[ip][1]
        L = math.hypot(du, dz) or 1.0
        nu, nz = -dz / L, du / L
        base_in = v0 + u_dir * (u - nu * 0.01) + Vector((0, 0, z - nz * 0.01))
        base_out = v0 + u_dir * (u + nu * r_out) + Vector((0, 0, min(z_top - 0.02, z + nz * r_out)))
        rings.append([bm_w.verts.new(base_in + n_dir * wt_ht), bm_w.verts.new(base_out + n_dir * wt_ht),
                      bm_w.verts.new(base_out - n_dir * wt_ht), bm_w.verts.new(base_in - n_dir * wt_ht)])
    for i in range(n_pts - 1):
        for k in range(4):
            kn = (k + 1) % 4
            bm_w.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
    bm_w.faces.new(rings[0][::-1]); bm_w.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    bm_w.to_mesh(mesh_w); bm_w.free()
    for p in mesh_w.polygons:
        p.use_smooth = True
    wobj = bpy.data.objects.new(mesh_w.name, mesh_w)
    link_obj(wobj, col_name); set_mat(wobj, wood_mat)
    es = wobj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(40)


def build_retablo_mayor_and_chapels(mats):
    """Build the HYPERREALISTIC Procedural Neo-Gothic Retablo Mayor, Altar, Ambón, Baptismal Font & Side Chapels!"""
    col = "07_Interior_Retablo_Capillas"
    cx = CHURCH_CENTER_X

    # 1. FULL CELESTIAL SKY & FLANKING ANGELS MURAL BACKDROP
    make_uv_quad("Sanctuary_Angel_Mural", (AXES_X["B"] + 0.28, 53.12, 0.90), (AXES_X["C"] - 0.28, 53.12, 0.90),
                 (AXES_X["C"] - 0.28, 53.12, 10.95), (AXES_X["B"] + 0.28, 53.12, 10.95), col, mats["mural_retablo"])

    # 2. FULL-WIDTH DARK HARDWOOD PRESBYTERY PLATFORM, 5 STEPS & STAINLESS HANDRAILS (I05, I08, I09!)
    make_box("Interior_Sanctuary_Platform", (cx, 48.20, 0.45), (14.4, 10.0, 0.90), col, mats["wood"], bevel=0.015)
    for s in range(5):
        st_y = 43.20 - (4 - s) * 0.34
        st_h = (s + 1) * 0.18
        make_box(f"Interior_Sanctuary_Step_{s}", (cx, st_y, st_h * 0.5), (12.8, 0.36, st_h), col, mats["wood"], bevel=0.01)
        make_box(f"Interior_Sanctuary_CarpetStep_{s}", (cx, st_y - 0.01, st_h + 0.008), (1.45, 0.37, 0.018), col, mats["crimson"], bevel=0.0)
    make_box("Interior_Sanctuary_CarpetTop", (cx, 45.2, 0.912), (2.05, 4.2, 0.018), col, mats["crimson"], bevel=0.0)
    # Brushed stainless-steel handrails on far left & right of presbytery steps (clearly visible in I05!)
    for sgn in (-1, 1):
        hx = cx + sgn * 4.70
        make_cylinder(f"Sanctuary_RailPostLo_{sgn}", (hx, 41.8, 0.48), 0.022, 0.96, 10, col, mats["steel_railing"])
        make_cylinder(f"Sanctuary_RailPostHi_{sgn}", (hx, 43.3, 1.38), 0.022, 0.96, 10, col, mats["steel_railing"])
        make_box(f"Sanctuary_RailBar_{sgn}", (hx, 42.55, 1.38), (0.04, 1.75, 0.04), col, mats["steel_railing"], bevel=0.005, rot=(math.radians(31), 0, 0))

    # 3. AUTHENTIC ALTAR TABLE (Glazed Green Tile, Fluted Columns, Gold Crown & AM Monogram, Linen, 6 Candlesticks — I06, I30!)
    ay = 46.80
    make_box("Interior_Altar_Base", (cx, ay, 1.40), (2.55, 0.92, 1.00), col, mats["altar_green"], bevel=0.012)
    for sx in (-1.18, 1.18):
        for sy in (-0.42, 0.42):
            pg.make_fluted_column(f"Interior_Altar_Col_{sx:.1f}_{sy:.1f}", (cx + sx, ay + sy, 0.90), 0.088, 1.00, flutes=12, col_name=col, shaft_mat=mats["marble"], cap_mat=mats["gold"])
    # Sculpted 3D Golden Crown & Marian "AM" Monogram on front of Altar Table (visible in I06!)
    make_box("Altar_Frontal_GoldFrame", (cx, ay - 0.47, 1.40), (1.80, 0.03, 0.72), col, mats["gold"], bevel=0.006)
    make_box("Altar_Frontal_InnerTile", (cx, ay - 0.48, 1.40), (1.68, 0.02, 0.60), col, mats["altar_green"], bevel=0.004)
    make_cone("Altar_Frontal_GoldCrown", (cx, ay - 0.50, 1.56), 0.14, 0.20, 0.14, 8, col, mats["gold"])
    make_box("Altar_Frontal_MonogramV1", (cx - 0.12, ay - 0.50, 1.28), (0.04, 0.03, 0.28), col, mats["gold"], bevel=0.004, rot=(0, math.radians(-16), 0))
    make_box("Altar_Frontal_MonogramV2", (cx + 0.12, ay - 0.50, 1.28), (0.04, 0.03, 0.28), col, mats["gold"], bevel=0.004, rot=(0, math.radians(16), 0))
    make_box("Altar_Frontal_MonogramH",  (cx, ay - 0.50, 1.26), (0.28, 0.03, 0.04), col, mats["gold"], bevel=0.004)

    # White draped linen altar cloth + 6 lathe-turned candlesticks & central altar cross
    make_box("Interior_Altar_TopCloth", (cx, ay, 1.97), (2.92, 1.24, 0.14), col, mats["altar_linen"], bevel=0.018)
    make_box("Interior_Altar_ClothDrapeF", (cx, ay - 0.62, 1.80), (2.92, 0.04, 0.30), col, mats["altar_linen"], bevel=0.01)
    make_box("Interior_Altar_ClothDrapeL", (cx - 1.46, ay, 1.72), (0.04, 1.24, 0.46), col, mats["altar_linen"], bevel=0.01)
    make_box("Interior_Altar_ClothDrapeR", (cx + 1.46, ay, 1.72), (0.04, 1.24, 0.46), col, mats["altar_linen"], bevel=0.01)
    candle_prof = [(0.065, 0.0), (0.058, 0.03), (0.022, 0.08), (0.034, 0.14), (0.020, 0.20), (0.052, 0.24)]
    for ci, ox in enumerate([-1.20, -0.95, -0.70, 0.70, 0.95, 1.20]):
        pg.make_lathe_mesh(f"Altar_Candlestick_{ci}", candle_prof, segs=12, col_name=col, loc=(cx + ox, ay + 0.22, 2.04), mat=mats["gold"])
        make_cylinder(f"Altar_CandleWax_{ci}", (cx + ox, ay + 0.22, 2.42), 0.026, 0.28, 10, col, mats["altar_linen"])
    # Central Altar Gold Crucifix
    pg.make_lathe_mesh("Altar_CrossBase", [(0.09, 0.0), (0.04, 0.08), (0.025, 0.16)], segs=12, col_name=col, loc=(cx, ay + 0.25, 2.04), mat=mats["gold"])
    make_box("Altar_CrossV", (cx, ay + 0.25, 2.42), (0.038, 0.028, 0.52), col, mats["gold"], bevel=0.004)
    make_box("Altar_CrossH", (cx, ay + 0.25, 2.52), (0.28, 0.028, 0.038), col, mats["gold"], bevel=0.004)

    # 4. LITURGICAL AMBÓN / PULPIT (Right Front of Presbytery — clearly visible in I05, I08, I09!)
    amx, amy = cx + 2.85, 44.30
    make_box("Ambon_Base", (amx, amy, 1.00), (0.95, 0.90, 0.20), col, mats["wood"], bevel=0.012)
    make_box("Ambon_Body", (amx, amy, 1.62), (0.82, 0.68, 1.15), col, mats["wood"], bevel=0.015)
    make_box("Ambon_GoldTrim", (amx, amy - 0.35, 1.62), (0.64, 0.03, 0.90), col, mats["gold"], bevel=0.005)
    make_box("Ambon_PanelIn", (amx, amy - 0.365, 1.62), (0.54, 0.02, 0.80), col, mats["wood"], bevel=0.004)
    make_box("Ambon_CrossV", (amx, amy - 0.38, 1.66), (0.05, 0.025, 0.36), col, mats["gold"], bevel=0.003)
    make_box("Ambon_CrossH", (amx, amy - 0.38, 1.72), (0.22, 0.025, 0.05), col, mats["gold"], bevel=0.003)
    make_box("Ambon_LecternTop", (amx, amy, 2.26), (0.92, 0.72, 0.07), col, mats["wood"], bevel=0.01, rot=(math.radians(16), 0, 0))

    # =========================================================================
    # 5. PROCEDURAL NEO-GOTHIC RETABLO MAYOR (Exact Curves & Details of I26, I25, I06!)
    # =========================================================================
    ry = 52.35

    # 5A. PREDELLA / LOWER BASE (Z=0.90..3.65): 7 Curved Cusped Blind Gothic Arches + GN Dentil Cornice!
    make_box("Retablo_Predella_Core", (cx, ry + 0.18, 2.28), (5.84, 0.72, 2.75), col, mats["interior_plaster"], bevel=0.02)
    make_box("Retablo_Predella_Cornice", (cx, ry - 0.16, 3.68), (6.36, 0.94, 0.18), col, mats["gold"], bevel=0.015)
    make_box("Retablo_Predella_MidBelt", (cx, ry - 0.16, 2.15), (6.08, 0.82, 0.12), col, mats["gold"], bevel=0.01)
    # Procedural Geometry Nodes Acanthus Dentil Frieze beneath Predella Cornice!
    pg.make_dentil_cornice_row("Retablo_Predella_GN_Dentils", (cx - 3.05, ry - 0.56, 3.55), (cx + 3.05, ry - 0.56, 3.55), 34, col, mats["gold"], scale=0.95)

    # 7 Sculpted Golden Cusped Blind Gothic Arches across the upper Predella (exact match to I25 & I26!)
    for bi, bx_off in enumerate([-2.46, -1.96, -0.96, -0.32, 0.32, 0.96, 1.96, 2.46]):
        span_b = 0.44 if abs(bx_off) > 1.5 else 0.54
        pg.make_cusped_gothic_arch(
            f"Retablo_Predella_BlindArch_{bi}", (cx + bx_off, 2.22), ry - 0.21,
            span_w=span_b, spring_h=0.82, arch_h=0.46, depth=0.08, rim_w=0.042, n_cusps=3,
            col_name=col, mat=mats["gold"]
        )
    # Crimson lancet blind panels on predella piers + gilded medallions
    for pi, px_in in enumerate([-2.82, -1.46, 1.46, 2.82]):
        make_box(f"Retablo_Predella_PierCrimson_{pi}", (cx + px_in, ry - 0.20, 2.86), (0.14, 0.05, 1.10), col, mats["crimson"], bevel=0.004)
        pg.make_cusped_gothic_arch(f"Retablo_Predella_PierArch_{pi}", (cx + px_in, 2.24), ry - 0.22, 0.18, 0.82, 0.22, 0.06, 0.03, 1, col, mats["gold"])
    # Twin central golden cherub relief medallions (clearly visible in I25!)
    for sgn in (-0.30, 0.30):
        make_cylinder(f"Retablo_CherubMedallion_{sgn:.1f}", (cx + sgn, ry - 0.22, 2.75), 0.16, 0.05, 16, col, mats["gold"], rot=(math.radians(90), 0, 0))

    # Flanking Sacristy Doors with Pierced Openwork Gothic Gables & Needle Pinnacles (I25!)
    for sgn in (-1, 1):
        dx = cx + sgn * 3.48
        make_box(f"Retablo_SideDoor_{sgn}", (dx, ry + 0.30, 2.00), (1.10, 0.22, 2.20), col, mats["wood"], bevel=0.012)
        make_box(f"Retablo_SideDoorFrame_{sgn}", (dx, ry + 0.22, 2.05), (1.28, 0.16, 2.32), col, mats["interior_plaster"], bevel=0.01)
        pg.make_openwork_gothic_gable(f"Retablo_SideDoorGable_{sgn}", (dx, ry + 0.14, 3.22), span_w=1.24, height=1.32, depth=0.14,
                                      col_name=col, gold_mat=mats["gold"], white_mat=mats["interior_plaster"], crockets_per_side=5)
        pg.make_gothic_needle_pinnacle(f"Retablo_SideDoorPin_{sgn}", (dx + sgn * 0.66, ry + 0.14, 3.22), total_h=1.25, base_r=0.075,
                                       col_name=col, white_mat=mats["interior_plaster"], gold_mat=mats["gold"])

    # Ornate Carved Gold & Crimson Presidential Throne (Sede) + 4 Clergy Chairs (I25!)
    for ci, (ox, is_center) in enumerate([(-1.95, False), (-1.30, False), (0.0, True), (1.30, False), (1.95, False)]):
        ch_w, ch_h = (0.76, 1.56) if is_center else (0.52, 1.14)
        make_box(f"Sede_Seat_{ci}", (cx + ox, ry - 0.56, 1.32), (ch_w, 0.54, 0.14), col, mats["crimson"], bevel=0.015)
        make_box(f"Sede_Back_{ci}", (cx + ox, ry - 0.30, 1.32 + ch_h * 0.42), (ch_w * 0.88, 0.10, ch_h * 0.78), col, mats["crimson"], bevel=0.012)
        pg.make_cusped_gothic_arch(f"Sede_GoldCrest_{ci}", (cx + ox, 1.34), ry - 0.29, ch_w * 0.92, ch_h * 0.58, ch_h * 0.34, 0.08, 0.055, 3, col, mats["gold"])
        for lx_c in (-ch_w * 0.42, ch_w * 0.42):
            for ly_c in (-0.22, 0.22):
                make_cylinder(f"Sede_Leg_{ci}_{lx_c:.2f}_{ly_c:.2f}", (cx + ox + lx_c, ry - 0.56 + ly_c, 1.12), 0.025, 0.42, 8, col, mats["gold"])

    # 5B. MAIN TIER — 3 CURVED CUSPED GOTHIC NICHES, FLUTED COLONNETTES, OPENWORK GABLES & SCULPTED STATUES (I26!)
    make_box("Retablo_MainTier_Body", (cx, ry + 0.24, 5.25), (5.68, 0.60, 3.05), col, mats["interior_plaster"], bevel=0.02)
    make_box("Retablo_MainTier_Cornice", (cx, ry - 0.14, 6.84), (4.65, 0.84, 0.20), col, mats["gold"], bevel=0.015)
    pg.make_dentil_cornice_row("Retablo_MainTier_GN_Dentils", (cx - 2.25, ry - 0.52, 6.70), (cx + 2.25, ry - 0.52, 6.70), 26, col, mats["gold"], scale=0.88)

    # GRAND CENTRAL NICHE: Tufted Ruby Brocade + Scalloped 7-Foil Cusped Gothic Arch + Crocketed Gable + Winged Archangel!
    make_box("Retablo_CenterNiche_Brocade", (cx, ry - 0.08, 5.05), (1.58, 0.14, 2.50), col, mats["crimson_brocade"], bevel=0.01)
    pg.make_cusped_gothic_arch("Retablo_CenterNiche_OuterArch", (cx, 3.78), ry - 0.28, span_w=1.68, spring_h=1.45, arch_h=1.18, depth=0.22, rim_w=0.11, n_cusps=7, col_name=col, mat=mats["gold"])
    pg.make_cusped_gothic_arch("Retablo_CenterNiche_InnerArch", (cx, 3.78), ry - 0.22, span_w=1.44, spring_h=1.42, arch_h=1.02, depth=0.16, rim_w=0.065, n_cusps=7, col_name=col, mat=mats["interior_plaster"])
    # Fluted golden colonnettes framing center arch
    for sgn in (-0.96, 0.96):
        pg.make_fluted_column(f"Retablo_CenterCol_{sgn:.1f}", (cx + sgn, ry - 0.34, 3.78), 0.075, 2.55, flutes=12, col_name=col, shaft_mat=mats["gold"], cap_mat=mats["gold"])
    # Pierced crocketed Gothic gable crowning central niche (I26!)
    pg.make_openwork_gothic_gable("Retablo_CenterGable", (cx, ry - 0.34, 5.65), span_w=1.88, height=1.22, depth=0.14, col_name=col, gold_mat=mats["gold"], crockets_per_side=6)

    # Narrow flanking crimson-inlaid pointed Gothic lancet pier panels between center and side niches (I26!)
    for sgn in (-1, 1):
        px_p = cx + sgn * 1.24
        make_box(f"Retablo_FlankCrimson_{sgn}", (px_p, ry - 0.20, 4.95), (0.34, 0.06, 1.75), col, mats["crimson"], bevel=0.005)
        pg.make_cusped_gothic_arch(f"Retablo_FlankArch_{sgn}", (px_p, 3.85), ry - 0.24, 0.36, 1.35, 0.45, 0.08, 0.04, 3, col, mats["gold"])

    # Sculpted 3D WINGED ARCHANGEL inside Central Ruby Niche (exact iconic figure in I26!)
    pg.make_sculpted_statue(
        "Retablo_CenterArchangel", (cx, ry - 0.34, 3.86), height=1.68, col_name=col,
        robe_mat=mats["crimson"], cloak_mat=mats["gold"], skin_mat=mats["statue_skin"], gold_mat=mats["gold"],
        has_wings=True, has_crown=False, facing_y=-1.0
    )

    # LEFT & RIGHT WING NICHES: True Cusped Pointed Arches + Openwork Crocketed Gables + Sculpted Statues (I26!)
    for sgn, sname, robe_m, cloak_m in [
        (-1, "VirgenDolorosa", mats["dark_marble"], mats["gold"]),
        ( 1, "SanJose",        mats["marble"],      mats["gold"]),
    ]:
        nx = cx + sgn * 2.12
        make_box(f"Retablo_SideNiche_Glow_{sgn}", (nx, ry - 0.10, 5.15), (1.08, 0.14, 2.45), col, mats["niche_glow"], bevel=0.0)
        # Side piers + fluted golden colonnettes
        for sub_s in (-0.58, 0.58):
            make_box(f"Retablo_SidePier_{sgn}_{sub_s:.1f}", (nx + sub_s, ry - 0.24, 5.25), (0.18, 0.32, 2.85), col, mats["interior_plaster"], bevel=0.01)
            pg.make_fluted_column(f"Retablo_SideCol_{sgn}_{sub_s:.1f}", (nx + sub_s, ry - 0.38, 3.78), 0.055, 2.70, flutes=10, col_name=col, shaft_mat=mats["gold"])
        # True Curved Cusped Pointed Gothic Arch over each side niche!
        pg.make_cusped_gothic_arch(f"Retablo_SideNiche_Arch_{sgn}", (nx, 3.78), ry - 0.30, span_w=1.06, spring_h=1.85, arch_h=0.82, depth=0.18, rim_w=0.08, n_cusps=5, col_name=col, mat=mats["gold"])
        # SOARING PIERCED OPENWORK GOTHIC GABLE WITH GN CROCKETS (replacing fat pyramids of v4!)
        pg.make_openwork_gothic_gable(
            f"Retablo_SideNiche_Gable_{sgn}", (nx, ry - 0.30, 6.45),
            span_w=1.28, height=1.85, depth=0.14, col_name=col, gold_mat=mats["gold"],
            white_mat=mats["interior_plaster"], crockets_per_side=7
        )
        # Sculpted 3D Classical Draped Statue inside side niche!
        pg.make_sculpted_statue(
            f"Retablo_Statue_{sname}", (nx, ry - 0.28, 3.86), height=1.62, col_name=col,
            robe_mat=robe_m, cloak_mat=cloak_m, skin_mat=mats["statue_skin"], gold_mat=mats["gold"],
            has_wings=False, has_crown=False, facing_y=-1.0
        )

    # 8 Ultra-Slender Octagonal Crocketed Gothic Needle Pinnacles flanking all tiers (exact silhouette of I26!)
    pinnacle_specs = [
        (cx - 2.76, ry - 0.26, 6.48, 1.85, 0.085),
        (cx - 1.50, ry - 0.26, 6.48, 1.95, 0.085),
        (cx - 1.06, ry - 0.24, 6.88, 1.75, 0.080),
        (cx + 1.06, ry - 0.24, 6.88, 1.75, 0.080),
        (cx + 1.50, ry - 0.26, 6.48, 1.95, 0.085),
        (cx + 2.76, ry - 0.26, 6.48, 1.85, 0.085),
    ]
    for pi, (px_p, py_p, pz_p, ph_p, pr_p) in enumerate(pinnacle_specs):
        pg.make_gothic_needle_pinnacle(f"Retablo_NeedlePinnacle_{pi}", (px_p, py_p, pz_p), total_h=ph_p, base_r=pr_p,
                                       col_name=col, white_mat=mats["interior_plaster"], gold_mat=mats["gold"])

    # 5C. OPEN OCTAGONAL GOTHIC CROWN BALDAQUÍN PAVILION — VIRGEN DE LA MERCED (Exact match to I26!)
    make_box("Retablo_Crown_Base", (cx, ry - 0.05, 7.04), (1.96, 0.96, 0.26), col, mats["gold"], bevel=0.015)
    make_box("Retablo_Crown_GlowBack", (cx, ry + 0.16, 7.95), (1.30, 0.12, 1.65), col, mats["niche_glow"], bevel=0.0)
    for sgn in (-0.56, 0.56):
        make_box(f"Retablo_Crown_Curtain_{sgn:.1f}", (cx + sgn, ry - 0.04, 7.95), (0.20, 0.22, 1.55), col, mats["crimson"], bevel=0.01)
    # 4 Slender Fluted Golden Baldaquín Columns
    for sx in (-0.72, 0.72):
        for sy in (-0.36, 0.24):
            pg.make_fluted_column(f"Retablo_CrownCol_{sx:.1f}_{sy:.1f}", (cx + sx, ry + sy, 7.16), 0.055, 1.68, flutes=10, col_name=col, shaft_mat=mats["gold"])
    # Open Pointed Cusped Front Arch + Angled Side Arches of the Baldaquín!
    pg.make_cusped_gothic_arch("Retablo_Crown_FrontArch", (cx, 7.16), ry - 0.36, span_w=1.34, spring_h=1.12, arch_h=0.68, depth=0.12, rim_w=0.075, n_cusps=5, col_name=col, mat=mats["gold"])
    for sgn in (-1, 1):
        pg.make_cusped_gothic_arch(f"Retablo_Crown_SideArch_{sgn}", (cx + sgn * 0.74, 7.16), ry - 0.06, span_w=0.62, spring_h=1.12, arch_h=0.52, depth=0.10, rim_w=0.06, n_cusps=3, col_name=col, mat=mats["gold"], rot_z=math.radians(90))
        # Hanging circular golden medallion inside side arch (visible in I26!)
        make_cylinder(f"Retablo_Crown_Medallion_{sgn}", (cx + sgn * 0.74, ry - 0.06, 8.35), 0.11, 0.03, 14, col, mats["gold"], rot=(0, math.radians(90), 0))
        # Corner crown needle pinnacles
        pg.make_gothic_needle_pinnacle(f"Retablo_CrownPin_{sgn}", (cx + sgn * 0.76, ry - 0.36, 8.78), total_h=1.15, base_r=0.062, col_name=col, white_mat=mats["interior_plaster"], gold_mat=mats["gold"])
    # Pierced Openwork Gothic Crown Spire & Apex Floriated Cross!
    pg.make_openwork_gothic_gable("Retablo_Crown_FrontGable", (cx, ry - 0.34, 8.75), span_w=1.48, height=1.55, depth=0.14, col_name=col, gold_mat=mats["gold"], white_mat=mats["interior_plaster"], crockets_per_side=6)
    # Sculpted Crowned VIRGEN DE LA MERCED inside the Baldaquín!
    pg.make_sculpted_statue(
        "Retablo_VirgenDeLaMerced", (cx, ry - 0.08, 7.18), height=1.35, col_name=col,
        robe_mat=mats["altar_linen"], cloak_mat=mats["gold"], skin_mat=mats["statue_skin"], gold_mat=mats["gold"],
        has_wings=False, has_crown=True, facing_y=-1.0
    )

    # 6. LEFT (WEST) PRESBYTERY APSE CHAPEL — Lathe-Turned Balustrade + Tabernacle + Votive Stand + Mosaic Mural (I27!)
    lx = 2.48
    make_box("LeftChapel_Steps", (lx, 50.6, 0.28), (4.30, 4.80, 0.56), col, mats["wood"], bevel=0.015)
    make_box("LeftChapel_RailTop", (lx, 49.40, 1.55), (4.20, 0.15, 0.08), col, mats["wood"], bevel=0.008)
    make_box("LeftChapel_RailBot", (lx, 49.40, 0.68), (4.20, 0.15, 0.08), col, mats["wood"], bevel=0.008)
    bal_p = [(0.036, 0.0), (0.042, 0.12), (0.022, 0.30), (0.038, 0.48), (0.020, 0.66), (0.036, 0.84)]
    for bi in range(15):
        pg.make_lathe_mesh(f"LeftChapel_Baluster_{bi}", bal_p, segs=10, col_name=col, loc=(0.55 + bi * (3.85 / 14.0), 49.40, 0.70), mat=mats["wood"])
    # Votive candle rack (velario in front of balustrade — I27!)
    make_box("LeftChapel_VelarioStand", (lx, 48.65, 0.55), (0.95, 0.45, 0.85), col, mats["wood"], bevel=0.01)
    make_box("LeftChapel_VelarioGlow",  (lx, 48.65, 1.02), (0.85, 0.35, 0.08), col, mats["niche_glow"], bevel=0.0)
    make_box("LeftChapel_Altar", (lx, 52.20, 1.05), (2.20, 0.85, 0.98), col, mats["altar_linen"], bevel=0.015)
    make_box("LeftChapel_Tabernacle", (lx, 52.40, 1.82), (0.58, 0.45, 0.56), col, mats["gold"], bevel=0.01)
    pg.make_lathe_mesh("LeftChapel_TabernacleDome", [(0.30, 0.0), (0.28, 0.12), (0.18, 0.26), (0.04, 0.36), (0.015, 0.48)], segs=16, col_name=col, loc=(lx, 52.40, 2.10), mat=mats["marble"])
    make_uv_quad("LeftChapel_Mosaic_Mural", (0.45, 53.10, 1.55), (4.50, 53.10, 1.55), (4.50, 53.10, 5.25), (0.45, 53.10, 5.25), col, mats["mural_capilla_izq"])

    # 7. RIGHT (EAST) PRESBYTERY APSE CHAPEL — PROCEDURAL POINTED GOTHIC CALVARIO TRIPTYCH & PASCHAL CANDLE (I07, I28!)
    ex = 16.75
    make_box("RightChapel_Steps", (ex, 50.6, 0.28), (4.30, 4.80, 0.56), col, mats["wood"], bevel=0.015)
    make_box("RightChapel_AltarBase", (ex, 52.20, 1.04), (2.65, 0.85, 0.96), col, mats["interior_plaster"], bevel=0.015)
    # 5-Arch Gilded Gothic Blind Arcade across the Calvario Altar Frontal (clearly visible in I28!)
    for fi in range(5):
        fx = ex - 0.96 + fi * 0.48
        pg.make_cusped_gothic_arch(f"RightChapel_FrontalArch_{fi}", (fx, 0.58), 51.76, 0.40, 0.44, 0.36, 0.06, 0.038, 3, col, mats["gold"])
    make_box("RightChapel_AltarTop", (ex, 52.20, 1.58), (2.82, 1.02, 0.14), col, mats["interior_plaster"], bevel=0.015)

    # Grand Pointed Gothic Triptych Surround + 3 Curved Pointed Arches (exact match to I28!)
    make_box("RightChapel_TriptychBack", (ex, 52.72, 3.05), (2.65, 0.22, 2.85), col, mats["interior_plaster"], bevel=0.015)
    pg.make_cusped_gothic_arch("RightChapel_OuterArch", (ex, 1.65), 52.54, span_w=2.68, spring_h=1.70, arch_h=1.55, depth=0.22, rim_w=0.14, n_cusps=7, col_name=col, mat=mats["gold"])
    pg.make_cusped_gothic_arch("RightChapel_CenterNiche", (ex, 1.65), 52.50, span_w=1.02, spring_h=1.45, arch_h=0.95, depth=0.14, rim_w=0.07, n_cusps=3, col_name=col, mat=mats["gold"])
    for sgn in (-1, 1):
        pg.make_cusped_gothic_arch(f"RightChapel_SideNiche_{sgn}", (ex + sgn * 0.88, 1.65), 52.50, span_w=0.64, spring_h=1.25, arch_h=0.58, depth=0.14, rim_w=0.06, n_cusps=3, col_name=col, mat=mats["gold"])
        pg.make_fluted_column(f"RightChapel_OuterCol_{sgn}", (ex + sgn * 1.38, 52.48, 1.65), 0.075, 1.75, flutes=10, col_name=col, shaft_mat=mats["gold"])
    # Carved Wooden Crucifix + Sculpted Corpus + INRI + 2 Flanking Draped Statues
    make_box("RightChapel_CrossV", (ex, 52.40, 3.02), (0.12, 0.08, 2.30), col, mats["wood"], bevel=0.008)
    make_box("RightChapel_CrossH", (ex, 52.40, 3.48), (1.18, 0.08, 0.12), col, mats["wood"], bevel=0.008)
    make_box("RightChapel_INRI",   (ex, 52.34, 3.74), (0.28, 0.04, 0.10), col, mats["gold"], bevel=0.004)
    pg.make_sculpted_statue("RightChapel_Corpus", (ex, 52.32, 2.38), height=1.18, col_name=col, robe_mat=mats["statue_skin"], cloak_mat=mats["crimson"], skin_mat=mats["statue_skin"], gold_mat=mats["gold"])
    pg.make_sculpted_statue("RightChapel_Virgin", (ex - 0.88, 52.38, 1.72), height=1.28, col_name=col, robe_mat=mats["pew_cushion"], cloak_mat=mats["marble"], skin_mat=mats["statue_skin"], gold_mat=mats["gold"])
    pg.make_sculpted_statue("RightChapel_StJohn", (ex + 0.88, 52.38, 1.72), height=1.28, col_name=col, robe_mat=mats["wood"], cloak_mat=mats["marble"], skin_mat=mats["statue_skin"], gold_mat=mats["gold"])
    # Detailed Paschal Candle (Cirio Pascual — foreground of I07 & I28!)
    pg.make_lathe_mesh("RightChapel_PaschalStand", [(0.24, 0.0), (0.14, 0.12), (0.08, 0.55), (0.18, 1.05)], segs=16, col_name=col, loc=(ex + 1.45, 47.6, 0.02), mat=mats["wood"])
    make_cylinder("RightChapel_PaschalWax", (ex + 1.45, 47.6, 1.55), 0.085, 0.98, 16, col, mats["altar_linen"])
    make_box("RightChapel_PaschalCrossV", (ex + 1.45, 47.51, 1.58), (0.025, 0.015, 0.34), col, mats["gold"], bevel=0.002)
    make_box("RightChapel_PaschalCrossH", (ex + 1.45, 47.51, 1.65), (0.14, 0.015, 0.025), col, mats["gold"], bevel=0.002)

    # 8. MARBLE BAPTISMAL FONT (Pila Bautismal — right at East Chapel entrance, I09!) WITH REAL WATER & CAUSTICS!
    pg.make_baptismal_font_with_water(
        "Baptismal_Font_East", (18.15, 40.27, 0.012), col_name=col,
        marble_mat=mats["marble"], gold_mat=mats["gold"], water_mat=mats["water"], scale=1.05
    )


def build_interior_base(mats):
    col = "07_Interior_Base"
    cx = CHURCH_CENTER_X

    # 1. HIGHLY POLISHED DIAGONAL CREAM-MARBLE FLOOR (Caustics Receiver!) + CHARCOAL BORDER + RED CARPET
    fl = make_uv_quad("Interior_Nave_Floor", (0.15, 0.45, 0.012), (19.12, 0.45, 0.012), (19.12, 53.30, 0.012), (0.15, 53.30, 0.012), col, mats["floor_nave"], uv_scale=(14.0, 38.0))
    fl.cycles.is_caustics_receiver = True
    make_box("Interior_Nave_SubFloor", (cx, 27.0, -0.12), (19.0, 53.0, 0.18), col, mats["concrete_plinth"], bevel=0.0)
    for bx in (cx - 1.22, cx + 1.22):
        make_box(f"Interior_AisleBorder_{bx:.2f}", (bx, 21.8, 0.018), (0.14, 41.2, 0.008), col, mats["dark_marble"], bevel=0.0)
    make_box("Interior_Central_RedCarpet", (cx, 23.0, 0.024), (1.02, 38.8, 0.012), col, mats["crimson"], bevel=0.0)

    # 2. CURVED VAULTED CENTRAL NAVE CEILING + TRANSVERSE ARCH RIBS
    def make_vaulted_ceiling(name, y0, y1):
        mesh = bpy.data.meshes.new(name); bm = bmesh.new()
        n_arc = 16
        x0, x1 = AXES_X["B"] + 0.20, AXES_X["C"] - 0.20
        half_w, z_edge, z_rise = (x1 - x0) * 0.5, 10.25, 0.72
        r0, r1 = [], []
        for i in range(n_arc + 1):
            ang = math.pi * (1.0 - i / float(n_arc))
            x, z = cx + math.cos(ang) * half_w, z_edge + math.sin(ang) * z_rise
            r0.append(bm.verts.new((x, y0, z))); r1.append(bm.verts.new((x, y1, z)))
        for i in range(n_arc):
            bm.faces.new([r0[i], r1[i], r1[i + 1], r0[i + 1]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh); bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, mesh)
        link_obj(o, col); set_mat(o, mats["interior_plaster"])
        return o

    make_vaulted_ceiling("Interior_Ceiling_Front", 0.65, 37.60)
    make_vaulted_ceiling("Interior_Ceiling_Rear", 42.96, 53.25)

    for ax_num in range(3, 12):
        y_rib = AXES_Y[ax_num]
        bm = bmesh.new(); mesh = bpy.data.meshes.new(f"Interior_VaultRib_Ax{ax_num}")
        n_arc = 16
        half_w = ((AXES_X["C"] - 0.22) - (AXES_X["B"] + 0.22)) * 0.5
        z_spring_rib, z_crown_rib, rw = 9.70, 10.92, 0.26
        rings = []
        for i in range(n_arc + 1):
            ang = math.pi * (1.0 - i / float(n_arc))
            x_in = cx + math.cos(ang) * (half_w - 0.14)
            z_in = z_spring_rib + math.sin(ang) * (z_crown_rib - z_spring_rib) - 0.24
            x_out = cx + math.cos(ang) * (half_w + 0.05)
            z_out = z_spring_rib + math.sin(ang) * (z_crown_rib - z_spring_rib) + 0.12
            rings.append([bm.verts.new((x_in, y_rib - rw * 0.5, z_in)), bm.verts.new((x_out, y_rib - rw * 0.5, z_out)),
                          bm.verts.new((x_out, y_rib + rw * 0.5, z_out)), bm.verts.new((x_in, y_rib + rw * 0.5, z_in))])
        for i in range(n_arc):
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh); bm.free()
        robj = bpy.data.objects.new(mesh.name, mesh)
        link_obj(robj, col); set_mat(robj, mats["interior_cream"])
        for sx_p in (AXES_X["B"] + 0.30, AXES_X["C"] - 0.30):
            make_box(f"Interior_ClerRibPier_{ax_num}_{sx_p:.1f}", (sx_p, y_rib, 8.18), (0.24, 0.28, 3.35), col, mats["interior_cream"], bevel=0.01)

    # 3. POINTED GOTHIC NAVE ARCADES WITH GLOSSY MAHOGANY CLADDING + SKY-BLUE CORNICE + VÍA CRUCIS + SPEAKERS
    arcade_axes = [12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2]
    for side_name, col_x, in_sgn in [("Left", AXES_X["B"], 1.0), ("Right", AXES_X["C"], -1.0)]:
        make_box(f"Interior_NaveCorniceW_{side_name}", (col_x + in_sgn * 0.32, 27.0, 6.26), (0.32, 52.4, 0.24), col, mats["interior_plaster"], bevel=0.01)
        make_box(f"Interior_NaveCorniceBlue_{side_name}", (col_x + in_sgn * 0.42, 27.0, 6.46), (0.26, 52.4, 0.16), col, mats["sky_trim"], bevel=0.008)

        for ax_num in arcade_axes:
            if ax_num == 2:
                continue
            y = AXES_Y[ax_num]
            make_box(f"Interior_ColPlinth_{side_name}_{ax_num}", (col_x, y, 0.14), (0.76, 0.76, 0.28), col, mats["marble"], bevel=0.012)
            make_box(f"Interior_ColWood_{side_name}_{ax_num}", (col_x, y, 2.02), (0.58, 0.62, 3.50), col, mats["wood"], bevel=0.015)
            make_box(f"Interior_ColUpper_{side_name}_{ax_num}", (col_x, y, 5.05), (0.52, 0.56, 2.65), col, mats["interior_cream"], bevel=0.012)
            make_box(f"Interior_ColPilaster_{side_name}_{ax_num}", (col_x + in_sgn * 0.30, y, 3.22), (0.14, 0.42, 5.95), col, mats["interior_plaster"], bevel=0.01)
            make_box(f"Interior_ColCap_{side_name}_{ax_num}", (col_x + in_sgn * 0.34, y, 6.08), (0.24, 0.56, 0.20), col, mats["interior_plaster"], bevel=0.01)

            # Column-mounted PA Speakers near crossing & mid-nave (visible in I02, I05, I09!)
            if ax_num in (5, 8):
                make_box(f"Interior_Speaker_{side_name}_{ax_num}", (col_x + in_sgn * 0.46, y - 0.12, 3.72), (0.32, 0.36, 0.56), col, mats["dark_iron"], bevel=0.015, rot=(math.radians(-10), 0, in_sgn * math.radians(-18)))

        for k in range(len(arcade_axes) - 1):
            ya, yb = AXES_Y[arcade_axes[k]] + 0.28, AXES_Y[arcade_axes[k + 1]] - 0.28
            if yb - ya < 1.2:
                continue
            build_pointed_arch_spandrel(f"NaveArch_{side_name}_{arcade_axes[k]}_{arcade_axes[k+1]}", (col_x, ya), (col_x, yb), 0.50, 3.45, 5.78, 6.32, col, mats["interior_cream"], mats["wood"], segs=12)
            if arcade_axes[k] in (10, 9, 8, 7, 6, 5, 4):
                vy = AXES_Y[arcade_axes[k]]
                make_box(f"ViaCrucis_Frame_{side_name}_{arcade_axes[k]}", (col_x + in_sgn * 0.42, vy, 4.45), (0.08, 0.54, 0.72), col, mats["wood"], bevel=0.01, rot=(0, in_sgn * math.radians(12), 0))
                make_box(f"ViaCrucis_Relief_{side_name}_{arcade_axes[k]}", (col_x + in_sgn * 0.46, vy, 4.45), (0.03, 0.40, 0.56), col, mats["gold"], bevel=0.005, rot=(0, in_sgn * math.radians(12), 0))

    # 4. TRANSVERSE POINTED GOTHIC ARCHES ACROSS BOTH SIDE AISLES + SIDE WALL SHRINES & CONFESSIONALS (I13, I16, I17!)
    for ax_num in [11, 10, 9, 8, 7, 6, 5, 4, 3]:
        y = AXES_Y[ax_num]
        build_pointed_arch_spandrel(f"TransArch_West_{ax_num}", (0.24, y), (AXES_X["B"] - 0.26, y), 0.46, 3.15, 5.45, 6.12, col, mats["interior_cream"], mats["wood"], segs=11)
        make_box(f"WestWall_ArchPierWood_{ax_num}", (0.34, y, 1.72), (0.28, 0.54, 3.44), col, mats["wood"], bevel=0.012)
        build_pointed_arch_spandrel(f"TransArch_East_{ax_num}", (AXES_X["C"] + 0.26, y), (AXES_X["D"] - 0.24, y), 0.46, 3.15, 5.45, 6.12, col, mats["interior_cream"], mats["wood"], segs=11)
        if not (34.0 < y < 46.8):
            make_box(f"EastWall_ArchPierWood_{ax_num}", (AXES_X["D"] - 0.34, y, 1.72), (0.28, 0.54, 3.44), col, mats["wood"], bevel=0.012)

    # East Aisle Carved Wooden Confessionals & Framed Devotional Paintings (closing side-aisle voids seen in I16, I17, I38!)
    for ci, cy_c in enumerate([15.65, 25.43]):
        make_box(f"EastAisle_Confessional_{ci}", (AXES_X["D"] - 0.72, cy_c, 1.25), (0.85, 2.10, 2.45), col, mats["wood"], bevel=0.015)
        pg.make_cusped_gothic_arch(f"EastAisle_ConfArch_{ci}", (AXES_X["D"] - 1.15, 0.15), cy_c, 0.85, 1.45, 0.48, 0.08, 0.05, 3, col, mats["gold"], rot_z=math.radians(-90))
    for pi, py_f in enumerate([10.8, 20.55, 30.42]):
        make_box(f"EastAisle_PaintingFrame_{pi}", (AXES_X["D"] - 0.28, py_f, 2.85), (0.08, 1.25, 1.55), col, mats["gold"], bevel=0.01)
        make_box(f"EastAisle_PaintingCanvas_{pi}", (AXES_X["D"] - 0.32, py_f, 2.85), (0.04, 1.08, 1.38), col, mats["interior_cream"], bevel=0.0)

    # Entrance Holy Water Fonts (Pilas de Agua Bendita — flanking main doorway, I01!) with rippled water!
    for sgn in (-1, 1):
        pg.make_baptismal_font_with_water(
            f"HolyWater_Font_{sgn}", (cx + sgn * 2.25, 2.15, 0.012), col_name=col,
            marble_mat=mats["marble"], gold_mat=mats["gold"], water_mat=mats["water"], scale=0.68
        )

    make_box("Interior_SideCeiling_West", (2.48, 27.0, 6.10), (4.55, 52.6, 0.10), col, mats["interior_plaster"], bevel=0.0)
    make_box("Interior_SideCeiling_East", (16.75, 27.0, 6.10), (4.55, 52.6, 0.10), col, mats["interior_plaster"], bevel=0.0)

    # 5. CHOIR LOFT WITH COFFERED SOFFIT, LATHE-TURNED BALUSTRADE & STAIRCASE
    make_box("Interior_Choir_Slab", (cx, 4.50, 4.45), (9.10, 7.60, 0.26), col, mats["interior_plaster"], bevel=0.015)
    for bx_c in (6.5, 8.5, 10.6, 12.6):
        make_box(f"Choir_SoffitBeam_{bx_c:.1f}", (bx_c, 4.50, 4.24), (0.26, 7.40, 0.24), col, mats["interior_plaster"], bevel=0.01)
    make_box("Interior_Choir_RailBase", (cx, 8.22, 4.72), (9.05, 0.16, 0.28), col, mats["interior_plaster"], bevel=0.01)
    make_box("Interior_Choir_RailTop",  (cx, 8.22, 5.58), (9.05, 0.18, 0.10), col, mats["wood"], bevel=0.01)
    for bi in range(28):
        make_cylinder(f"Choir_Baluster_{bi}", (5.20 + bi * (8.75 / 27.0), 8.22, 5.18), 0.024, 0.72, 8, col, mats["interior_plaster"])
    for st in range(18):
        make_box(f"Choir_StairStep_{st}", (18.45, 2.0 + st * 0.34, 0.24 + st * 0.23), (1.15, 0.34, 0.12), col, mats["wood"], bevel=0.008)
    make_box("Choir_StairHandrail", (17.88, 5.0, 3.05), (0.08, 6.80, 0.08), col, mats["wood"], bevel=0.005, rot=(math.radians(34), 0, 0))

    # 6. DETAILED PEWS + NAVY KNEELERS + FRONT MODESTY SCREENS WITH GOLD CROSSES
    pew_cols = [(2.45, 2.55, False), (7.32, 3.25, True), (11.88, 3.25, True), (16.75, 2.55, False)]
    pew_ys = [10.4 + i * 1.12 for i in range(26)]
    for ci, (px, pw, is_central) in enumerate(pew_cols):
        bm_w, bm_c = bmesh.new(), bmesh.new()
        for py in pew_ys:
            if 22.0 < py < 24.4:
                continue
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((px, py, 0.45)) @ Matrix.Diagonal((pw, 0.40, 0.055, 1.0)))
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((px, py - 0.17, 0.86)) @ Matrix.Diagonal((pw, 0.055, 0.18, 1.0)))
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((px, py - 0.17, 0.62)) @ Matrix.Diagonal((pw, 0.045, 0.10, 1.0)))
            for ex in (-pw * 0.47, 0.0, pw * 0.47):
                bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((px + ex, py - 0.02, 0.44)) @ Matrix.Diagonal((0.065, 0.44, 0.88, 1.0)))
                # Turned finial knob atop each pew post (matching I02 & I40!)
                bmesh.ops.create_icosphere(bm_w, subdivisions=1, radius=0.042, matrix=Matrix.Translation((px + ex, py - 0.17, 0.96)))
            bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((px, py - 0.34, 0.18)) @ Matrix.Diagonal((pw - 0.14, 0.15, 0.05, 1.0)))
        mw = bpy.data.meshes.new(f"Interior_Pews_Wood_{ci}"); bm_w.to_mesh(mw); bm_w.free()
        pw_o = bpy.data.objects.new(mw.name, mw); link_obj(pw_o, col); set_mat(pw_o, mats["wood"])
        mc = bpy.data.meshes.new(f"Interior_Pews_Cushion_{ci}"); bm_c.to_mesh(mc); bm_c.free()
        pc_o = bpy.data.objects.new(mc.name, mc); link_obj(pc_o, col); set_mat(pc_o, mats["pew_cushion"])

        my = pew_ys[-1] + 0.92
        make_box(f"Pew_ModestyScreen_{ci}", (px, my, 0.50), (pw, 0.10, 0.98), col, mats["wood"], bevel=0.012)
        if is_central:
            make_box(f"Pew_ModestyCrossV_{ci}", (px, my + 0.06, 0.54), (0.10, 0.03, 0.48), col, mats["gold"], bevel=0.004)
            make_box(f"Pew_ModestyCrossH_{ci}", (px, my + 0.06, 0.58), (0.36, 0.03, 0.10), col, mats["gold"], bevel=0.004)


# ---------------------------------------------------------------------------
# 8. VOLUMETRIC ATMOSPHERIC SCATTERING, WATER CAUSTICS PROJECTOR, SUNBEAMS & CAMERAS
# ---------------------------------------------------------------------------
def build_atmosphere_and_caustics():
    """Create bounded physical volumetric scattering medium (sunbeams warming Andean air) + water caustic projector."""
    col = "08_Camaras_Iluminacion"

    # 1. Bounded Interior Volumetric Atmospheric Scattering Domain (non-coincident with walls/floor/ceiling!)
    m_vol = bpy.data.materials.new("Mat_Interior_Atmosphere_Volume")
    m_vol.use_nodes = True
    nt = m_vol.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (420, 0)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled"); vol.location = (120, 0)
    vol.inputs["Color"].default_value = (1.0, 0.94, 0.84, 1.0)  # warm sunlit golden Andean air!
    vol.inputs["Density"].default_value = 0.0024               # thin optical depth scaled to 53m nave length!
    vol.inputs["Anisotropy"].default_value = 0.72              # crisp forward Mie scattering sunbeams!
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    vol_box = make_box("Interior_Atmosphere_Volume", (CHURCH_CENTER_X, 27.0, 5.40), (18.4, 51.8, 10.2), col, m_vol, bevel=0.0)
    vol_box.display_type = "WIRE"

    # 2. Directional Warm Golden Sunlight Shafts streaming into the Sanctuary, Crossing Dome & West Clerestory!
    shaft_specs = [
        ("Sunbeam_CrossingDome",  (DOME_CX - 1.5, DOME_CY - 1.8, 17.5), (DOME_CX + 1.4, DOME_CY + 3.0, 1.0), 42000.0, (1.0, 0.90, 0.72), 28.0),
        ("Sunbeam_WestCler_Mid",  (3.2, 23.0, 9.8),  (12.2, 27.0, 0.5), 24000.0, (1.0, 0.88, 0.68), 32.0),
        ("Sunbeam_WestCler_Pres", (3.2, 45.5, 9.8),  (10.2, 50.5, 2.5), 26000.0, (1.0, 0.87, 0.66), 30.0),
    ]
    for sname, loc, tgt, energy, rgb, cone_deg in shaft_specs:
        ldata = bpy.data.lights.new(sname, type="SPOT")
        ldata.energy = energy
        ldata.color = rgb
        ldata.spot_size = math.radians(cone_deg)
        ldata.spot_blend = 0.45
        ldata.shadow_soft_size = 0.45
        lobj = bpy.data.objects.new(sname, ldata)
        lobj.location = Vector(loc)
        lobj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        link_obj(lobj, col)

    # 3. Optical Water Caustics Projector over Marble Baptismal Font (Procedural Voronoi Caustic Light Nodes!)
    c_light = bpy.data.lights.new("Light_Baptismal_Water_Caustics", type="SPOT")
    c_light.energy = 3800.0
    c_light.spot_size = math.radians(52.0)
    c_light.spot_blend = 0.25
    c_light.shadow_soft_size = 0.04
    c_light.use_nodes = True
    ntc = c_light.node_tree; ntc.nodes.clear()
    out_c = ntc.nodes.new("ShaderNodeOutputLight"); out_c.location = (520, 0)
    em_c = ntc.nodes.new("ShaderNodeEmission"); em_c.location = (280, 0)
    em_c.inputs["Strength"].default_value = 2.4
    tc_c = ntc.nodes.new("ShaderNodeTexCoord"); tc_c.location = (-680, 0)
    vor_c = ntc.nodes.new("ShaderNodeTexVoronoi"); vor_c.location = (-420, 0)
    vor_c.feature = "DISTANCE_TO_EDGE"
    vor_c.inputs["Scale"].default_value = 9.5
    ntc.links.new(tc_c.outputs["Normal"], vor_c.inputs["Vector"])
    ramp_c = ntc.nodes.new("ShaderNodeValToRGB"); ramp_c.location = (-120, 0)
    ramp_c.color_ramp.elements[0].position = 0.0
    ramp_c.color_ramp.elements[0].color = (0.72, 0.98, 1.0, 1.0)  # bright aqua-gold caustic filament!
    ramp_c.color_ramp.elements[1].position = 0.22
    ramp_c.color_ramp.elements[1].color = (0.04, 0.14, 0.18, 1.0)
    ntc.links.new(vor_c.outputs["Distance"], ramp_c.inputs["Fac"])
    ntc.links.new(ramp_c.outputs["Color"], em_c.inputs["Color"])
    ntc.links.new(em_c.outputs["Emission"], out_c.inputs["Surface"])

    c_obj = bpy.data.objects.new("Light_Baptismal_Water_Caustics", c_light)
    c_obj.location = Vector((17.85, 39.85, 3.65))
    c_obj.rotation_euler = (Vector((18.15, 40.27, 0.65)) - c_obj.location).to_track_quat("-Z", "Y").to_euler()
    link_obj(c_obj, col)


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

    # Physical Multiple-Scattering Andean Daylight Sky (warm golden afternoon sun!)
    world = bpy.data.worlds.new("World_Andean_Daylight")
    world.use_nodes = True
    nt = world.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.65)
    sky.sun_intensity = 1.15
    sky.sun_elevation = math.radians(28.0)   # warm golden afternoon angle for atmospheric scattering!
    sky.sun_rotation = math.radians(218.0)
    sky.altitude = 2600.0
    sky.air_density = 1.30
    bg.inputs["Strength"].default_value = 0.048
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # Balanced warm liturgical interior practical lights (preserving deep shadow contrast & gold sparkle!)
    lights_spec = [
        (CHURCH_CENTER_X, 16.0, 9.5, 1100.0, (1.0, 0.89, 0.74), 3.4),
        (CHURCH_CENTER_X, 28.0, 9.5, 1100.0, (1.0, 0.89, 0.74), 3.4),
        (CHURCH_CENTER_X, 40.3, 13.5, 1500.0, (0.94, 0.96, 1.0), 3.6),
        (CHURCH_CENTER_X, 47.2, 8.6, 1650.0, (1.0, 0.87, 0.68), 3.0),
        (CHURCH_CENTER_X, 50.5, 5.4, 720.0,  (1.0, 0.85, 0.62), 2.2),
        (2.45, 26.0, 5.4, 750.0,  (1.0, 0.91, 0.78), 2.8),
        (16.75, 26.0, 5.4, 750.0, (1.0, 0.91, 0.78), 2.8),
        (2.48, 50.8, 4.8, 850.0,  (1.0, 0.88, 0.70), 2.0),
        (16.75, 50.8, 4.8, 850.0, (1.0, 0.88, 0.70), 2.0),
        (23.8, 40.3, 5.2, 1650.0, (1.0, 0.89, 0.72), 2.8),
    ]
    for li, (lx, ly, lz, energy, rgb, sz) in enumerate(lights_spec):
        ldata = bpy.data.lights.new(f"Interior_Light_{li}", type="AREA")
        ldata.energy = energy; ldata.color = rgb; ldata.size = sz
        lobj = bpy.data.objects.new(f"Interior_Light_{li}", ldata)
        lobj.location = (lx, ly, lz)
        link_obj(lobj, col)

    cam_specs = [
        ("Cam_Hero_SW",             (-20.5, -28.0,  2.4),  (7.0, 12.0, 15.8), 23.0),
        ("Cam_Front_Elevation",     ( 7.8,  -34.0,  6.5),  (7.8,  2.0, 16.5), 26.0),
        ("Cam_Aerial_NE",           (48.0,   82.0, 28.0),  (12.0, 32.0, 11.0), 28.0),
        ("Cam_Detail_Tower",        (-9.5,  -19.5, 11.0),  (5.5,  2.5, 17.5), 32.0),
        ("Cam_Interior_Nave",       ( 9.6,   11.2,  1.85), (9.6, 52.0,  4.8), 20.0),
        ("Cam_Interior_Retablo",    ( 9.6,   41.2,  2.45), (9.6, 52.4,  5.5), 24.0),
        ("Cam_Retablo_Macro",       ( 9.6,   46.8,  4.80), (9.6, 52.2,  6.1), 32.0),
        ("Cam_Interior_Dome",       ( 9.6,   38.5,  1.80), (9.6, 40.3, 21.0), 17.0),
        ("Cam_Interior_SideAisle",  ( 4.1,   16.5,  1.75), (14.5, 38.0, 3.6), 20.0),
        ("Cam_East_Chapel",         (21.5,   40.27, 1.85), (27.6, 40.27, 2.8), 22.0),
        ("Cam_Baptismal_Caustics",  (15.6,   37.8,  2.15), (18.2, 40.3,  0.95), 32.0),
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
            d.use = True; gpu_enabled = True
        else:
            d.use = False
    if not gpu_enabled:
        prefs.compute_device_type = "CUDA"
        prefs.refresh_devices()
        for d in prefs.devices:
            if d.type == "CUDA":
                d.use = True; gpu_enabled = True
    scene.cycles.device = "GPU" if gpu_enabled else "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.volume_bounces = 2
    scene.cycles.caustics_reflective = True
    scene.cycles.caustics_refractive = True

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.10
    print(f"Configured Cycles v5 on {scene.cycles.device} ({prefs.compute_device_type}), samples={samples}, caustics=ON, volume=ON")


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
    build_atmosphere_and_caustics()
    cameras = setup_world_and_cameras()
    configure_cycles_optix(samples=48, res_x=1280, res_y=960)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("Saved v5 Hyperrealism blend file:", BLEND_OUT)

    if "--render" in sys.argv:
        scene = bpy.context.scene
        for cam in cameras:
            scene.camera = cam
            if cam.name == "Cam_Front_Elevation":
                scene.render.resolution_x, scene.render.resolution_y = 960, 1152
                scene.view_settings.exposure = -0.15
            elif cam.name.startswith(("Cam_Interior", "Cam_Retablo", "Cam_East", "Cam_Baptismal")):
                scene.render.resolution_x, scene.render.resolution_y = 1280, 900
                scene.view_settings.exposure = 0.08
            else:
                scene.render.resolution_x, scene.render.resolution_y = 1280, 960
                scene.view_settings.exposure = -0.15
            out_path = os.path.join(RENDER_DIR, f"{cam.name}.png")
            scene.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            print("Rendered v5:", out_path)
        scene.camera = cameras[0]
        scene.view_settings.exposure = -0.15
        scene.render.resolution_x, scene.render.resolution_y = 1280, 960
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)


if __name__ == "__main__":
    main()
