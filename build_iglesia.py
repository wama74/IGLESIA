"""
Modular, reproducible Blender 5.2+ architectural generator for the Church (IGLESIA)
built directly from exact CAD dimensions in ACAD-IGLESIA.dxf + exterior reference photos.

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
  blender --background --factory-startup --python C:\wama\IGLESIA_FF\build_iglesia.py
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
RENDER_DIR = os.path.join(PROJECT_DIR, "renders", "v3")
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
NAVE_W = AXES_X["D"]  # 19.27 m axis-to-axis (~20.1 m outer width)
NAVE_LEN = AXES_Y[1]  # 59.04 m
SIDE_ROOF_Z = 6.42
CENTRAL_ROOF_Z = 11.27
CHURCH_CENTER_X = (AXES_X["B"] + AXES_X["C"]) * 0.5  # 9.595 m

# Crossing Dome (from View 0, View 2, View 7)
DOME_CX = 9.59
DOME_CY = 40.27
DOME_DRUM_Z0 = 11.27
DOME_DRUM_Z1 = 15.17
DOME_CORNICE_Z1 = 15.35
DOME_TOP_Z = 21.48
DOME_R = 2.82

# Bell Tower (from View 3, View 4, View 0)
TOWER_CX = 2.65
TOWER_CY = 2.65
TOWER_BASE_Z = 6.52
TOWER_TOP_Z = 31.48
TOWER_CROSS_TOP_Z = 36.14
TOWER_W_BASE = 5.45
TOWER_W_CLOCK = 3.25
TOWER_W_TOP = 2.45

# Street slope along West facade (View 0)
def street_z_west(y: float) -> float:
    """Sloped sidewalk/street height along West facade (Z=0 is nave floor)."""
    # Front-left (y=0) is around Z=-2.45, gently sloping down to Z=-4.03 at y=59
    return -2.45 - (max(0.0, y) / 59.04) * 1.58


# ---------------------------------------------------------------------------
# SCENE & COLLECTION HELPERS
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


def add_bevel(obj, width=0.025, segments=2):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32)
    return mod


def make_box(name, center, size, col_name, mat=None, bevel=0.02, rot=(0, 0, 0)):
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


def make_prism(name, pts_2d, z0, z1, col_name, mat=None, bevel=0.02):
    """Extrude a 2D XY polygon from z0 to z1."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for (x, y) in pts_2d]
    top = [bm.verts.new((x, y, z1)) for (x, y) in pts_2d]
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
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


def make_xz_prism(name, pts_xz, y0, y1, col_name, mat=None, bevel=0.02):
    """Extrude a 2D XZ polygon along Y from y0 to y1."""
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


# ---------------------------------------------------------------------------
# PHOTOREALISTIC PBR MATERIALS (Procedural + Image Textures)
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

    def add_world_stucco(nt, bsdf, base_rgb, dark_rgb, roughness=0.78, bump_dist=0.008, grime_z_scale=0.18, weather_strength=0.18):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-900, 0)

        # Fine plaster micro-grain
        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.location = (-600, -220)
        n_fine.inputs["Scale"].default_value = 18.0
        n_fine.inputs["Detail"].default_value = 8.0
        n_fine.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

        # Broad architectural weathering + vertical rain streaks
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.location = (-720, 120)
        mp.inputs["Scale"].default_value = (1.2, 1.2, grime_z_scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        n_streak = nt.nodes.new("ShaderNodeTexNoise")
        n_streak.location = (-500, 120)
        n_streak.inputs["Scale"].default_value = 0.55
        n_streak.inputs["Detail"].default_value = 6.0
        n_streak.inputs["Roughness"].default_value = 0.62
        nt.links.new(mp.outputs["Vector"], n_streak.inputs["Vector"])

        # Ambient Occlusion for crisp architectural crevice darkening (2 samples is noise-free with Cycles + OIDN!)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.location = (-360, 320)
        ao.samples = 2
        ao.inputs["Distance"].default_value = 0.85

        # Mix base color with weathering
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

        # Multiply slight AO
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.location = (40, 200)
        mix_ao.inputs["Factor"].default_value = 0.35
        nt.links.new(mix_w.outputs["Result"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        # Roughness variation
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.location = (-120, -60)
        mr.inputs["From Min"].default_value = 0.2
        mr.inputs["From Max"].default_value = 0.8
        mr.inputs["To Min"].default_value = max(0.35, roughness - 0.12)
        mr.inputs["To Max"].default_value = min(0.96, roughness + 0.10)
        nt.links.new(n_streak.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

        # Subtle stucco bump
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (20, -240)
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # 1. White painted architectural concrete (tower, pilasters, ribs, cross, boxes)
    m, nt, bsdf = new_mat("Mat_White_Concrete")
    add_world_stucco(nt, bsdf, (0.76, 0.77, 0.75), (0.50, 0.49, 0.45), roughness=0.76, bump_dist=0.007, weather_strength=0.24)
    mats["white_concrete"] = m

    # 2. Pale blue-gray painted stucco (main facade, nave walls, dome drum - matches Photos 1-3!)
    m, nt, bsdf = new_mat("Mat_Facade_BlueGray")
    add_world_stucco(nt, bsdf, (0.40, 0.52, 0.58), (0.24, 0.30, 0.31), roughness=0.82, bump_dist=0.010, grime_z_scale=0.12, weather_strength=0.34)
    mats["facade_stucco"] = m

    # 3. Turquoise-blue painted dome shell (matches Photos 2 & 3!)
    m, nt, bsdf = new_mat("Mat_Dome_Turquoise")
    add_world_stucco(nt, bsdf, (0.14, 0.45, 0.58), (0.08, 0.28, 0.38), roughness=0.58, bump_dist=0.006, weather_strength=0.22)
    mats["dome_turquoise"] = m

    # 4. Warm concrete retaining plinth / sidewalk / stairs
    m, nt, bsdf = new_mat("Mat_Concrete_Plinth")
    add_world_stucco(nt, bsdf, (0.48, 0.45, 0.41), (0.28, 0.26, 0.23), roughness=0.88, bump_dist=0.012, weather_strength=0.38)
    mats["concrete_plinth"] = m

    # 5. Warm beige/terracotta stair treads (Photo 2 front stairs)
    m, nt, bsdf = new_mat("Mat_Stairs_Terracotta")
    add_world_stucco(nt, bsdf, (0.52, 0.38, 0.29), (0.32, 0.22, 0.16), roughness=0.84, bump_dist=0.010, weather_strength=0.30)
    mats["stairs"] = m

    # 6. Terracotta/brick base trim at front corners (Photos 2 & 3)
    m, nt, bsdf = new_mat("Mat_Base_Dado")
    add_world_stucco(nt, bsdf, (0.26, 0.10, 0.07), (0.14, 0.05, 0.035), roughness=0.80, bump_dist=0.012, weather_strength=0.30)
    mats["base_dado"] = m

    # 7. Asphalt sloped street
    m, nt, bsdf = new_mat("Mat_Asphalt_Street")
    add_world_stucco(nt, bsdf, (0.085, 0.085, 0.092), (0.042, 0.042, 0.046), roughness=0.90, bump_dist=0.020, grime_z_scale=1.0, weather_strength=0.45)
    mats["asphalt"] = m

    # 8. Dark wrought iron / steel (door frames, grilles, tower interior stairs, railings)
    m, nt, bsdf = new_mat("Mat_Dark_Iron")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.048, 0.052, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.82
    bsdf.inputs["Roughness"].default_value = 0.38
    mats["dark_iron"] = m

    # 9. Galvanized light steel railing (handrails on street ramp & stairs)
    m, nt, bsdf = new_mat("Mat_Steel_Railing")
    bsdf.inputs["Base Color"].default_value = (0.46, 0.48, 0.50, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.78
    bsdf.inputs["Roughness"].default_value = 0.34
    mats["steel_railing"] = m

    # 10. Dark ornamental wood (main sanctuary doors & pews)
    m, nt, bsdf = new_mat("Mat_Warm_Wood")
    add_world_stucco(nt, bsdf, (0.18, 0.09, 0.045), (0.09, 0.045, 0.02), roughness=0.45, bump_dist=0.004, grime_z_scale=2.0, weather_strength=0.35)
    mats["wood"] = m

    # 11. Polished cream marble (interior sanctuary floor & altar)
    m, nt, bsdf = new_mat("Mat_Marble_Cream")
    add_world_stucco(nt, bsdf, (0.78, 0.74, 0.67), (0.62, 0.57, 0.50), roughness=0.18, bump_dist=0.002, grime_z_scale=1.0, weather_strength=0.25)
    mats["marble"] = m

    # 12. Roof waterproofing concrete slab
    m, nt, bsdf = new_mat("Mat_Roof_Concrete")
    add_world_stucco(nt, bsdf, (0.44, 0.45, 0.44), (0.28, 0.29, 0.27), roughness=0.88, bump_dist=0.015, grime_z_scale=1.0, weather_strength=0.40)
    mats["roof_concrete"] = m

    # 13. Planter greenery
    m, nt, bsdf = new_mat("Mat_Foliage_Green")
    add_world_stucco(nt, bsdf, (0.12, 0.28, 0.08), (0.06, 0.16, 0.04), roughness=0.65, bump_dist=0.02, grime_z_scale=1.0, weather_strength=0.40)
    mats["foliage"] = m

    # 14. Clock face textured material (packed PNG)
    m, nt, bsdf = new_mat("Mat_Clock_Face")
    tex_path = os.path.join(TEX_DIR, "clock_face.png")
    if os.path.exists(tex_path):
        img = bpy.data.images.load(tex_path)
        img.pack()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-200, 120)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.85, 0.90, 0.90, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Coat Weight"].default_value = 0.8
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    mats["clock_face"] = m

    # 15. Front triangular stained glass (textured, reflective dark exterior + warm inner hint)
    m, nt, bsdf = new_mat("Mat_StainedGlass_Front")
    tex_path = os.path.join(TEX_DIR, "stained_glass_front.png")
    if os.path.exists(tex_path):
        img = bpy.data.images.load(tex_path)
        img.pack()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-220, 120)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.22
    else:
        bsdf.inputs["Base Color"].default_value = (0.12, 0.18, 0.45, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Transmission Weight"].default_value = 0.35
    bsdf.inputs["Coat Weight"].default_value = 0.9
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    mats["stained_front"] = m

    # 16. Side/Clerestory/Dome stained glass windows
    m, nt, bsdf = new_mat("Mat_StainedGlass_Window")
    tex_path = os.path.join(TEX_DIR, "stained_glass_window.png")
    if os.path.exists(tex_path):
        img = bpy.data.images.load(tex_path)
        img.pack()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-220, 120)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.15
    else:
        bsdf.inputs["Base Color"].default_value = (0.10, 0.16, 0.36, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Transmission Weight"].default_value = 0.40
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    mats["stained_window"] = m

    # 17. Dark glass for door transoms / side windows
    m, nt, bsdf = new_mat("Mat_Dark_Glass")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.06, 0.09, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Transmission Weight"].default_value = 0.55
    bsdf.inputs["IOR"].default_value = 1.52
    mats["dark_glass"] = m

    # 18. Ornamental white ironwork scrollwork (side doors)
    m, nt, bsdf = new_mat("Mat_White_Scrollwork")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.55
    bsdf.inputs["Roughness"].default_value = 0.28
    mats["white_iron"] = m

    # 19. Interior warm plaster wall
    m, nt, bsdf = new_mat("Mat_Interior_Plaster")
    add_world_stucco(nt, bsdf, (0.86, 0.84, 0.79), (0.74, 0.71, 0.66), roughness=0.76, bump_dist=0.005, weather_strength=0.14)
    mats["interior_plaster"] = m

    return mats


# ---------------------------------------------------------------------------
# 1. TERRAIN, SLOPED STREET, PLINTH, STAIRS & RAILINGS
# ---------------------------------------------------------------------------
def build_site_and_access(mats):
    col = "01_Terreno_Accesos"

    # Extended sloped street & surrounding plaza ground (covers horizon cleanly!)
    mesh = bpy.data.meshes.new("Street_Surface")
    bm = bmesh.new()
    xs = [-90.0, -24.0, -4.0, -0.5, 19.8, 35.0, 95.0]
    ys = [-90.0, -24.0, -6.0, 0.0, 15.0, 35.0, 59.04, 120.0]

    def ground_z(x, y):
        # West street slopes gently down along +Y; rises mildly across +X in front (matching Photo 2!)
        y_clamped = max(-10.0, min(65.0, y))
        z_w = street_z_west(max(-6.0, y_clamped))
        if y < 6.0 and x > 0.0:
            slope_e = min(x, 28.0) * 0.11
            return z_w + slope_e * max(0.0, 1.0 - max(0.0, y) / 10.0)
        elif x > 19.5:
            return z_w + 1.8
        return z_w

    grid = []
    for y in ys:
        row = [bm.verts.new((x, y, ground_z(x, y))) for x in xs]
        grid.append(row)
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    street = bpy.data.objects.new("Street_Surface", mesh)
    link_obj(street, col)
    set_mat(street, mats["asphalt"])

    # Raised foundation plinth / retaining wall beneath entire church (from Z=-4.6 to Z=0.0)
    make_box(
        "Church_Plinth_Main",
        (NAVE_W * 0.5, NAVE_LEN * 0.5, -2.30),
        (NAVE_W + 0.9, NAVE_LEN + 0.9, 4.60),
        col, mats["concrete_plinth"], bevel=0.03
    )

    # West pedestrian sidewalk/ramp alongside the church (Photo 2 & 3)
    ramp_pts = [
        (-2.6, -1.2), (-0.4, -1.2), (-0.4, 59.5), (-2.6, 59.5)
    ]
    mesh = bpy.data.meshes.new("West_Sidewalk_Ramp")
    bm = bmesh.new()
    # Top slopes gently from Z=-0.65 at front (Y=0) down to Z=-2.90 at rear (Y=59)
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

    # Metal handrail posts + 2 rails along the West sidewalk ramp (Photos 2 & 3)
    rail_posts = 22
    for k in range(rail_posts + 1):
        y = -0.8 + (59.5 * k / rail_posts)
        zt = ramp_z(y)
        make_cylinder(f"West_Rail_Post_{k}", (-2.42, y, zt + 0.48), 0.025, 0.96, 8, col, mats["steel_railing"])
    for h_off in (0.50, 0.95):
        p0 = Vector((-2.42, -0.8, ramp_z(-0.8) + h_off))
        p1 = Vector((-2.42, 58.7, ramp_z(58.7) + h_off))
        vec = p1 - p0
        mid = (p0 + p1) * 0.5
        ang_x = math.atan2(vec.z, vec.y)
        make_box(f"West_Rail_Bar_{int(h_off*100)}", mid, (0.045, vec.length, 0.045), col, mats["steel_railing"], bevel=0.005, rot=(ang_x, 0, 0))

    # Front Porch / Atrium Landing (Z = -0.15 m, grounded solidly to Z=-4.8m!)
    make_box("Front_Atrium_Landing", (9.65, -1.60, -2.475), (20.8, 3.20, 4.65), col, mats["concrete_plinth"], bevel=0.02)

    # Terracotta / Brick Base Trim ONLY on wall piers flanking the 3 doorways (never blocking doors!)
    for di, (dx0, dx1) in enumerate([(-0.42, 1.15), (4.30, 7.35), (11.85, 15.15), (18.30, 19.70)]):
        make_box(f"Front_Base_Dado_{di}", ((dx0 + dx1) * 0.5, -0.04, 0.25), (dx1 - dx0, 0.14, 0.65), col, mats["base_dado"], bevel=0.01)

    # Wide Front Grand Staircase (2 tiers matching Photo 2, solidly grounded down into street!)
    # Upper flight: 8 steps descending from Y=-3.1 to Y=-5.9, Z=-0.15 down to Z=-1.45
    for s in range(8):
        z_top = -0.15 - (s + 1) * 0.1625
        y_c = -3.20 - s * 0.34
        z_bot = -4.20
        h = z_top - z_bot
        make_box(f"Front_Stair_Upper_{s}", (7.6, y_c, z_bot + h * 0.5), (5.4, 0.38, h), col, mats["stairs"], bevel=0.01)
    # Mid landing grounded solidly
    make_box("Front_Stair_MidLanding", (7.6, -6.9, -2.85), (7.2, 2.3, 2.80), col, mats["stairs"], bevel=0.02)
    # Lower fanned flight: 7 steps down to street level, grounded solidly
    for s in range(7):
        z_top = -1.45 - (s + 1) * 0.155
        y_c = -8.15 - s * 0.35
        w = 7.4 + s * 0.35
        z_bot = -4.20
        h = z_top - z_bot
        make_box(f"Front_Stair_Lower_{s}", (7.4, y_c, z_bot + h * 0.5), (w, 0.40, h), col, mats["stairs"], bevel=0.01)

    # East-side Front Staircase (Photo 2 right side, grounded solidly)
    for s in range(9):
        z_top = -0.15 - (s + 1) * 0.145
        y_c = -3.20 - s * 0.33
        z_bot = -4.20
        h = z_top - z_bot
        make_box(f"Front_Stair_East_{s}", (14.4, y_c, z_bot + h * 0.5), (4.6, 0.36, h), col, mats["concrete_plinth"], bevel=0.01)

    # Decorative Concrete Planters with organic clustered shrubs (Photo 2 - grounded to Z=-4.2!)
    for idx, (px, py, z_top, pw, pd) in enumerate([
        (3.8, -4.4, -0.20, 2.0, 2.4),
        (11.4, -5.2, -0.60, 2.1, 2.6),
    ]):
        z_bot = -4.20
        h = z_top - z_bot
        make_box(f"Front_Planter_Box_{idx}", (px, py, z_bot + h * 0.5), (pw, pd, h), col, mats["white_concrete"], bevel=0.02)
        # Soil bed
        make_box(f"Front_Planter_Soil_{idx}", (px, py, z_top + 0.02), (pw - 0.22, pd - 0.22, 0.08), col, mats["wood"], bevel=0.01)
        # Organic shrub clusters (icospheres with varied sizes)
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

    # Front terrace handrails
    for rx0, rx1 in [(-0.2, 4.7), (10.5, 11.9), (16.8, 19.8)]:
        mid_x = (rx0 + rx1) * 0.5
        length = abs(rx1 - rx0)
        make_box(f"Front_GuardRail_{rx0:.1f}", (mid_x, -3.05, 0.78), (length, 0.045, 0.045), col, mats["steel_railing"], bevel=0.005)
        make_box(f"Front_GuardRailMid_{rx0:.1f}", (mid_x, -3.05, 0.40), (length, 0.035, 0.035), col, mats["steel_railing"], bevel=0.005)
        for p in range(max(2, int(length / 1.4) + 1)):
            px = rx0 + (rx1 - rx0) * (p / max(1, int(length / 1.4)))
            make_cylinder(f"Front_GuardPost_{rx0:.1f}_{p}", (px, -3.05, 0.32), 0.022, 0.96, 8, col, mats["steel_railing"])


# ---------------------------------------------------------------------------
# 2. ICONIC TAPERED LOUVERED BELL TOWER (TORRE CAMPANARIO)
# ---------------------------------------------------------------------------
def tower_half_width(z: float) -> float:
    """Linearly tapered half-width of the bell tower matching CAD View 4 & View 0."""
    # From Z=6.52 (W=5.45 -> hw=2.725) to Z=28.68 (W=3.15 -> hw=1.575), then steeper cap to Z=31.48 (W=2.20 -> hw=1.10)
    if z <= 28.68:
        t = max(0.0, min(1.0, (z - TOWER_BASE_Z) / (28.68 - TOWER_BASE_Z)))
        return 2.725 * (1.0 - t) + 1.575 * t
    else:
        t = max(0.0, min(1.0, (z - 28.68) / (31.48 - 28.68)))
        return 1.575 * (1.0 - t) + 1.05 * t


def build_bell_tower(mats):
    col = "02_Torre_Campanario"
    cx, cy = TOWER_CX, TOWER_CY

    # 1. Four continuous tapered corner columns from Z=6.52 to Z=28.68
    col_t = 0.42
    for sx in (-1, 1):
        for sy in (-1, 1):
            mesh = bpy.data.meshes.new(f"Tower_CornerPier_{sx}_{sy}")
            bm = bmesh.new()
            z_levels = [6.52, 28.68, 31.48]
            rings = []
            for z in z_levels:
                hw = tower_half_width(z)
                ox = cx + sx * hw
                oy = cy + sy * hw
                ix = cx + sx * (hw - col_t)
                iy = cy + sy * (hw - col_t)
                # Ensure consistent CCW quad order
                x0, x1 = min(ox, ix), max(ox, ix)
                y0, y1 = min(oy, iy), max(oy, iy)
                ring = [
                    bm.verts.new((x0, y0, z)),
                    bm.verts.new((x1, y0, z)),
                    bm.verts.new((x1, y1, z)),
                    bm.verts.new((x0, y1, z)),
                ]
                rings.append(ring)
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

    # 2. Horizontal ring beams / floor slabs for Tramos 1..6 (matching CAD exact heights!)
    slab_levels = [
        (6.52, 0.34, 0.14),   # Base cornice
        (11.50, 0.85, 0.00),  # Between Tramo 1 & 2 (flush with corner piers!)
        (16.71, 0.85, 0.00),  # Between Tramo 2 & 3
        (20.90, 0.85, 0.00),  # Between Tramo 3 & 4
        (25.32, 0.36, 0.18),  # Below Clock
        (28.48, 0.26, 0.18),  # Above Clock
        (31.28, 0.26, 0.18),  # Top Cap under Cross
    ]
    for idx, (z_bot, thickness, overhang) in enumerate(slab_levels):
        hw = tower_half_width(z_bot + thickness * 0.5) + overhang
        # Main ring slab
        make_box(
            f"Tower_Slab_{idx}",
            (cx, cy, z_bot + thickness * 0.5),
            (hw * 2.0, hw * 2.0, thickness),
            col, mats["white_concrete"], bevel=0.02
        )
        # Signature slim asymmetric horizontal slab-ear projections visible in Photo 1 at clock & top!
        if idx == 4:  # Below clock: slim ear projecting left (West)
            make_box("Tower_SlabEar_BelowClock", (cx - hw - 0.28, cy, z_bot + thickness * 0.5), (0.70, hw * 1.1, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)
        elif idx == 5:  # Above clock: slim ear projecting right (East)
            make_box("Tower_SlabEar_AboveClock", (cx + hw + 0.26, cy, z_bot + thickness * 0.5), (0.65, hw * 1.1, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)
        elif idx == 6:  # Top cap ear
            make_box("Tower_SlabEar_Top", (cx - hw - 0.16, cy, z_bot + thickness * 0.5), (0.45, hw * 1.0, thickness * 0.78), col, mats["white_concrete"], bevel=0.012)

    # 3. Dense vertical white louvers (celosías) on all 4 faces across Tramos 1..4 & Tramo 6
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
        bm = bmesh.new()
        mesh = bpy.data.meshes.new(f"Tower_Louvers_{tier_name}")
        blade_w = 0.095
        blade_d = 0.20

        # Generate louvers on South (-Y), North (+Y), West (-X), East (+X) faces
        for face_idx in range(4):
            for k in range(n_louvers):
                u = -1.0 + 2.0 * (k + 1) / (n_louvers + 1)
                span0 = hw0 - col_t - 0.05
                span1 = hw1 - col_t - 0.05
                s0 = u * span0
                s1 = u * span1

                # Build slanted rectangular louver prism from z0 to z1
                if face_idx == 0:  # South (-Y)
                    p0 = Vector((cx + s0, cy - hw0 + blade_d * 0.55, z0))
                    p1 = Vector((cx + s1, cy - hw1 + blade_d * 0.55, z1))
                    dx, dy = blade_w * 0.5, blade_d * 0.5
                elif face_idx == 1:  # North (+Y)
                    p0 = Vector((cx + s0, cy + hw0 - blade_d * 0.55, z0))
                    p1 = Vector((cx + s1, cy + hw1 - blade_d * 0.55, z1))
                    dx, dy = blade_w * 0.5, blade_d * 0.5
                elif face_idx == 2:  # West (-X)
                    p0 = Vector((cx - hw0 + blade_d * 0.55, cy + s0, z0))
                    p1 = Vector((cx - hw1 + blade_d * 0.55, cy + s1, z1))
                    dx, dy = blade_d * 0.5, blade_w * 0.5
                else:  # East (+X)
                    p0 = Vector((cx + hw0 - blade_d * 0.55, cy + s0, z0))
                    p1 = Vector((cx + hw1 - blade_d * 0.55, cy + s1, z1))
                    dx, dy = blade_d * 0.5, blade_w * 0.5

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

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Tower_Louvers_{tier_name}", mesh)
        link_obj(obj, col)
        set_mat(obj, mats["white_concrete"])

    # 4. Interior Dark Steel Zig-Zag Staircase (visible through louvers in Photo 1!)
    stair_flights = [
        (6.8, 11.5, -1), (11.5, 16.7, 1), (16.7, 20.9, -1), (20.9, 25.3, 1)
    ]
    for f_idx, (za, zb, direction) in enumerate(stair_flights):
        hw = tower_half_width((za + zb) * 0.5) - 0.75
        p0 = Vector((cx - direction * hw * 0.7, cy - hw * 0.4, za))
        p1 = Vector((cx + direction * hw * 0.7, cy + hw * 0.4, zb))
        vec = p1 - p0
        mid = (p0 + p1) * 0.5
        # Stringer beam + steps
        yaw = math.atan2(vec.y, vec.x)
        pitch = -math.atan2(vec.z, math.hypot(vec.x, vec.y))
        make_box(f"Tower_Stair_Flight_{f_idx}", mid, (vec.length, 0.75, 0.16), col, mats["dark_iron"], bevel=0.0, rot=(0, pitch, yaw))
        # Intermediate landing
        make_box(f"Tower_Stair_Landing_{f_idx}", (cx, cy, zb - 0.15), (hw * 1.4, hw * 1.4, 0.12), col, mats["dark_iron"], bevel=0.0)

    # 5. Signature Staggered Cantilevered Corner Cubes (verified against CAD + Photos 1, 2, 3!)
    # Format: (z_bot, cube_size, list_of_(sx, sy)_corners)
    cantilever_levels = [
        (11.50, 1.87, [(+1, -1), (-1, +1)]),  # Tramo 1/2: Front-Right (SE) & Rear-Left (NW)
        (16.71, 1.76, [(-1, -1), (+1, +1)]),  # Tramo 2/3: Front-Left (SW) & Rear-Right (NE)
        (20.90, 1.65, [(+1, -1), (-1, +1)]),  # Tramo 3/4: Front-Right (SE) & Rear-Left (NW)
    ]
    for lvl_i, (z0, sz, corners) in enumerate(cantilever_levels):
        zc = z0 + sz * 0.5
        hw = tower_half_width(zc)
        for ci, (sx, sy) in enumerate(corners):
            # Cubes project cleanly past the corner pier on both adjacent faces (Photos 1-3!)
            bx = cx + sx * (hw + sz * 0.12)
            by = cy + sy * (hw + sz * 0.12)
            make_box(
                f"Tower_CantileverBox_L{lvl_i}_{ci}",
                (bx, by, zc),
                (sz, sz, sz),
                col, mats["white_concrete"], bevel=0.03
            )

    # 6. Clock Chamber (Tramo 5: Z=25.76..28.48) with 4 crisp UV-mapped clock dials!
    z_clk_c = 27.12
    clk_h = 2.72
    hw_clk = tower_half_width(z_clk_c) - 0.18
    # Dark interior clock housing box
    make_box("Tower_Clock_Housing", (cx, cy, z_clk_c), (hw_clk * 1.85, hw_clk * 1.85, clk_h), col, mats["dark_iron"], bevel=0.01)

    dial_sz = 1.78
    face_specs = [
        ("South", (cx, cy - hw_clk + 0.02, z_clk_c), (math.radians(90), 0, 0)),
        ("North", (cx, cy + hw_clk - 0.02, z_clk_c), (math.radians(90), 0, math.radians(180))),
        ("West",  (cx - hw_clk + 0.02, cy, z_clk_c), (math.radians(90), 0, math.radians(-90))),
        ("East",  (cx + hw_clk - 0.02, cy, z_clk_c), (math.radians(90), 0, math.radians(90))),
    ]
    for fname, pos, rot in face_specs:
        # Frame border
        make_box(f"Tower_ClockFrame_{fname}", pos, (dial_sz + 0.22, 0.10, dial_sz + 0.22), col, mats["dark_iron"], bevel=0.01, rot=(0, 0, rot[2]))
        # UV-mapped quad facing outward
        mesh = bpy.data.meshes.new(f"Tower_ClockDial_{fname}")
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        h = dial_sz * 0.5
        v0 = bm.verts.new((-h, -h, 0))
        v1 = bm.verts.new((h, -h, 0))
        v2 = bm.verts.new((h, h, 0))
        v3 = bm.verts.new((-h, h, 0))
        f = bm.faces.new([v0, v1, v2, v3])
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Tower_ClockDial_{fname}", mesh)
        # Offset slightly proud of frame
        n_dir = Euler(rot, 'XYZ').to_matrix() @ Vector((0, 0, -1))
        obj.location = Vector(pos) - n_dir * 0.06
        obj.rotation_euler = rot
        link_obj(obj, col)
        set_mat(obj, mats["clock_face"])

    # 7. Monumental White Cross on top (Z=31.48..36.14, W=2.84m)
    make_box("Tower_Cross_Pedestal", (cx, cy, 31.68), (1.05, 1.05, 0.42), col, mats["white_concrete"], bevel=0.02)
    make_box("Tower_Cross_Vertical", (cx, cy, 33.81), (0.52, 0.44, 4.66), col, mats["white_concrete"], bevel=0.03)
    make_box("Tower_Cross_Horizontal", (cx, cy, 34.72), (2.84, 0.44, 0.52), col, mats["white_concrete"], bevel=0.03)


# ---------------------------------------------------------------------------
# 3. FRONT FACADE, PORTALS, ASYMMETRIC GABLE & TRIANGULAR STAINED GLASS
# ---------------------------------------------------------------------------
def build_front_facade(mats):
    col = "03_Fachada_Principal"

    # Lower Front Facade Wall (X = -0.45..19.72, Y = 0.0..0.45, Z = 0.0..6.52)
    # Built cleanly around the 3 real door openings!
    # Door openings from CAD View 4:
    #   Left door:   X = 1.65..3.80 (w=2.15), Z = 0.0..3.70
    #   Center door: X = 7.87..11.32 (w=3.45), Z = 0.0..4.70
    #   Right door:  X = 15.65..17.82 (w=2.17), Z = 0.0..3.70
    wall_segments = [
        # Pillars between doors (Z = 0..6.52)
        ("Front_Wall_FarLeft",   (-0.45, 1.65),  (0.0, 6.52)),
        ("Front_Wall_MidLeft",   (3.80,  7.87),  (0.0, 6.52)),
        ("Front_Wall_MidRight",  (11.32, 15.65), (0.0, 6.52)),
        ("Front_Wall_FarRight",  (17.82, 19.72), (0.0, 6.52)),
        # Lintels above doors
        ("Front_Wall_OverLeft",  (1.65,  3.80),  (3.70, 6.52)),
        ("Front_Wall_OverCenter",(7.87,  11.32), (4.70, 6.52)),
        ("Front_Wall_OverRight", (15.65, 17.82), (3.70, 6.52)),
    ]
    for name, (x0, x1), (z0, z1) in wall_segments:
        make_box(name, ((x0 + x1) * 0.5, 0.22, (z0 + z1) * 0.5), (x1 - x0, WALL_T, z1 - z0), col, mats["facade_stucco"], bevel=0.015)

    # Vertical structural pilasters on front facade (Photos 1, 2, 3)
    pilaster_xs = [-0.30, 5.25, 6.60, 12.60, 14.30, 19.55]
    for idx, px in enumerate(pilaster_xs):
        w = 0.58 if idx in (0, 1, 5) else 0.42
        make_box(f"Front_Pilaster_{idx}", (px, -0.10, 3.20), (w, 0.36, 6.42), col, mats["white_concrete"], bevel=0.02)

    # Recessed stepped architectural portal frames & ornamental doors
    portals = [
        ("Left",   2.725, 2.15, 3.70, False),
        ("Center", 9.595, 3.45, 4.70, True),
        ("Right",  16.735, 2.17, 3.70, False),
    ]
    for pname, px, pw, ph, is_main in portals:
        # Outer 3 stepped moldings proud of wall
        for step_i, (pad, depth) in enumerate([(0.55, 0.14), (0.35, 0.22), (0.16, 0.28)]):
            w_o = pw + pad * 2
            h_o = ph + pad
            # Left jamb, right jamb, top header
            t = 0.18
            make_box(f"Portal_{pname}_L{step_i}", (px - w_o * 0.5 + t * 0.5, -depth * 0.5, h_o * 0.5), (t, depth, h_o), col, mats["white_concrete"], bevel=0.01)
            make_box(f"Portal_{pname}_R{step_i}", (px + w_o * 0.5 - t * 0.5, -depth * 0.5, h_o * 0.5), (t, depth, h_o), col, mats["white_concrete"], bevel=0.01)
            make_box(f"Portal_{pname}_T{step_i}", (px, -depth * 0.5, h_o - t * 0.5), (w_o, depth, t), col, mats["white_concrete"], bevel=0.01)

        # Hollow dark iron perimeter door frame (left jamb, right jamb, top lintel - NEVER solid!)
        ft = 0.09
        make_box(f"Portal_{pname}_FrameL", (px - pw * 0.5 + ft * 0.5, 0.14, ph * 0.5), (ft, 0.22, ph), col, mats["dark_iron"], bevel=0.006)
        make_box(f"Portal_{pname}_FrameR", (px + pw * 0.5 - ft * 0.5, 0.14, ph * 0.5), (ft, 0.22, ph), col, mats["dark_iron"], bevel=0.006)
        make_box(f"Portal_{pname}_FrameT", (px, 0.14, ph - ft * 0.5), (pw, 0.22, ft), col, mats["dark_iron"], bevel=0.006)
        if is_main:
            # Grand central recessed wood double doors + carved panel moldings + glazed transom
            door_h = ph - 0.92
            for sgn, lname in [(-1, "L"), (1, "R")]:
                lx = px + sgn * (pw * 0.245)
                lw = pw * 0.46
                make_box(f"Portal_Center_DoorLeaf_{lname}", (lx, 0.30, door_h * 0.5), (lw, 0.09, door_h), col, mats["wood"], bevel=0.01)
                # Decorative wood recessed panel trim
                for pz in (0.95, 2.55):
                    make_box(f"Portal_Center_Panel_{lname}_{pz}", (lx, 0.24, pz), (lw - 0.32, 0.04, 1.15), col, mats["dark_iron"], bevel=0.005)
            make_box("Portal_Center_Transom", (px, 0.24, ph - 0.46), (pw - 0.16, 0.05, 0.78), col, mats["dark_glass"], bevel=0.005)
            make_box("Portal_Center_TransomBar", (px, 0.16, ph - 0.88), (pw, 0.16, 0.11), col, mats["dark_iron"], bevel=0.005)
            # Transom muntins
            for mx in (-0.95, 0.0, 0.95):
                make_box(f"Portal_Center_TransomMuntin_{mx}", (px + mx, 0.18, ph - 0.46), (0.05, 0.08, 0.78), col, mats["dark_iron"], bevel=0.004)
        else:
            # Side doors with dark glass + bright ornamental white wrought-iron scrollwork (Photos 2 & 3!)
            make_box(f"Portal_{pname}_Glass", (px, 0.28, ph * 0.5), (pw - 0.16, 0.05, ph - 0.14), col, mats["dark_glass"], bevel=0.0)
            make_box(f"Portal_{pname}_MidBar", (px, 0.16, ph * 0.5), (0.08, 0.12, ph), col, mats["dark_iron"], bevel=0.005)
            make_box(f"Portal_{pname}_TransomBar", (px, 0.16, ph - 0.75), (pw, 0.12, 0.10), col, mats["dark_iron"], bevel=0.005)
            # Crisp ornamental scrollwork rings & diamonds visible on exterior
            for gx in (-0.48, 0.48):
                for gz in (0.65, 1.45, 2.25):
                    make_cylinder(f"Portal_{pname}_Scroll_{gx}_{gz}", (px + gx, 0.17, gz), 0.30, 0.04, 16, col, mats["white_iron"], rot=(math.radians(90), 0, 0))
                    make_cylinder(f"Portal_{pname}_ScrollIn_{gx}_{gz}", (px + gx, 0.15, gz), 0.21, 0.05, 16, col, mats["dark_iron"], rot=(math.radians(90), 0, 0))
            # Transom decorative bar pattern
            for gx in (-0.6, 0.0, 0.6):
                make_box(f"Portal_{pname}_TransomBarV_{gx}", (px + gx, 0.17, ph - 0.38), (0.045, 0.06, 0.68), col, mats["white_iron"], bevel=0.004)

    # Horizontal projecting concrete canopy / cornice over front facade (Z = 6.32..6.56, projects -1.35m!)
    make_box("Front_Canopy_Main", (12.6, -0.58, 6.46), (14.8, 1.85, 0.24), col, mats["white_concrete"], bevel=0.02)
    make_box("Front_Canopy_TowerBase", (2.65, -0.25, 6.48), (6.0, 1.10, 0.28), col, mats["white_concrete"], bevel=0.02)

    # ------------------------------------------------------------------
    # ASYMMETRIC MODERNIST TRIANGULAR GABLE & VITRAL (Photos 1, 2, 3!)
    # ------------------------------------------------------------------
    # Spans from Tower East edge (X=5.35) to Right Wall (X=19.72) above Z=6.52
    peak_x = 9.59
    peak_z = 13.78
    # Main front gable wall polygon (XZ extruded along Y=0.0..0.55)
    # Matches Photo 1: rises from (5.35, 8.65) to peak (9.59, 13.78), drops to right edge (19.72, 8.35)
    gable_pts = [
        (5.35, 6.52),
        (19.72, 6.52),
        (19.72, 8.35),
        (13.65, 11.75),
        (peak_x, peak_z),
        (5.35, 8.65),
    ]
    make_xz_prism("Front_Gable_Wall", gable_pts, 0.05, 0.65, col, mats["facade_stucco"], bevel=0.02)

    # Signature cantilevered slanted overhanging roof eave on the peak (Photo 1!)
    # Left slope fascia extends PAST the peak to X=12.65!
    l_p0 = Vector((5.15, -0.45, 8.42))
    l_p1 = Vector((peak_x, -0.45, peak_z + 0.25))
    vec_l = l_p1 - l_p0
    ang_l = math.atan2(vec_l.z, vec_l.x)
    make_box("Front_Gable_Eave_Left", (l_p0 + l_p1) * 0.5, (vec_l.length + 0.3, 1.30, 0.22), col, mats["white_concrete"], bevel=0.015, rot=(0, -ang_l, 0))

    # Overhanging upper right broken eave slab (projecting right past the peak like a folded modernist wing in Photo 1!)
    ov_p0 = Vector((peak_x - 0.10, -0.50, peak_z + 0.22))
    ov_p1 = Vector((13.05, -0.50, 12.25))
    vec_ov = ov_p1 - ov_p0
    ang_ov = math.atan2(vec_ov.z, vec_ov.x)
    make_box("Front_Gable_Eave_Overhang", (ov_p0 + ov_p1) * 0.5, (vec_ov.length, 1.45, 0.22), col, mats["white_concrete"], bevel=0.015, rot=(0, -ang_ov, 0))

    # Lower right sloping fascia continuing to right wall edge (X=12.70 -> 20.15)
    r_p0 = Vector((12.75, -0.35, 11.88))
    r_p1 = Vector((20.10, -0.35, 8.20))
    vec_r = r_p1 - r_p0
    ang_r = math.atan2(vec_r.z, vec_r.x)
    make_box("Front_Gable_Eave_Right", (r_p0 + r_p1) * 0.5, (vec_r.length, 1.10, 0.22), col, mats["white_concrete"], bevel=0.015, rot=(0, -ang_r, 0))

    # Stepped triangular molding frame + Triangular Stained Glass Window (Vitral!)
    # Centered at X=9.59, base Z=8.45..12.65, width=6.10m
    vx0, vx1 = peak_x - 3.05, peak_x + 3.05
    vz0, vz1 = 8.50, 12.55

    # Outer stepped white triangular frame border (3 edges around triangle)
    tri_edges = [
        (Vector((vx0 - 0.25, -0.14, vz0 - 0.08)), Vector((vx1 + 0.25, -0.14, vz0 - 0.08))),
        (Vector((vx0 - 0.20, -0.14, vz0 - 0.05)), Vector((peak_x, -0.14, vz1 + 0.22))),
        (Vector((vx1 + 0.20, -0.14, vz0 - 0.05)), Vector((peak_x, -0.14, vz1 + 0.22))),
    ]
    for ei, (ea, eb) in enumerate(tri_edges):
        ev = eb - ea
        eang = math.atan2(ev.z, ev.x)
        make_box(f"Front_Vitral_Frame_{ei}", (ea + eb) * 0.5, (ev.length, 0.42, 0.28), col, mats["white_concrete"], bevel=0.015, rot=(0, -eang, 0))
        # Inner dark steel bezel
        make_box(f"Front_Vitral_InnerFrame_{ei}", (ea + eb) * 0.5 + Vector((0, 0.08, 0)), (ev.length - 0.15, 0.22, 0.12), col, mats["dark_iron"], bevel=0.005, rot=(0, -eang, 0))

    # UV-mapped triangular stained glass mesh
    mesh = bpy.data.meshes.new("Front_Triangular_StainedGlass")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v_bl = bm.verts.new((vx0, -0.02, vz0))
    v_br = bm.verts.new((vx1, -0.02, vz0))
    v_ap = bm.verts.new((peak_x, -0.02, vz1))
    f = bm.faces.new([v_bl, v_br, v_ap])
    for loop, uv in zip(f.loops, [(0.04, 0.06), (0.96, 0.06), (0.50, 0.94)]):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    vitral = bpy.data.objects.new("Front_Triangular_StainedGlass", mesh)
    link_obj(vitral, col)
    set_mat(vitral, mats["stained_front"])

    # Exterior relief mullion bars on the triangular stained glass (for crisp real shadow catch!)
    for mf in (0.35, 0.65):
        zm = vz0 + (vz1 - vz0) * mf
        half_w = (vx1 - vx0) * 0.5 * (1.0 - mf)
        make_box(f"Vitral_Mullion_H_{mf}", (peak_x, -0.06, zm), (half_w * 2.0, 0.07, 0.06), col, mats["dark_iron"], bevel=0.005)
    make_box("Vitral_Mullion_CenterV", (peak_x, -0.06, (vz0 + vz1) * 0.5), (0.07, 0.07, vz1 - vz0 - 0.1), col, mats["dark_iron"], bevel=0.005)

    # Interior face of the Triangular Stained Glass Window (so I04 & I22 see the glowing stained glass + frame from inside!)
    for ei, (ea, eb) in enumerate(tri_edges):
        ea_i = Vector((ea.x, 0.72, ea.z))
        eb_i = Vector((eb.x, 0.72, eb.z))
        ev = eb_i - ea_i
        eang = math.atan2(ev.z, ev.x)
        make_box(f"Front_Vitral_IntFrame_{ei}", (ea_i + eb_i) * 0.5, (ev.length, 0.24, 0.24), col, mats["white_concrete"], bevel=0.012, rot=(0, -eang, 0))
    mesh_vi = bpy.data.meshes.new("Front_Triangular_StainedGlass_Interior")
    bm_vi = bmesh.new()
    uv_vi = bm_vi.loops.layers.uv.new("UVMap")
    v_bl = bm_vi.verts.new((vx0, 0.68, vz0))
    v_br = bm_vi.verts.new((vx1, 0.68, vz0))
    v_ap = bm_vi.verts.new((peak_x, 0.68, vz1))
    f_vi = bm_vi.faces.new([v_br, v_bl, v_ap])
    for loop, uv in zip(f_vi.loops, [(0.96, 0.06), (0.04, 0.06), (0.50, 0.94)]):
        loop[uv_vi].uv = uv
    bm_vi.to_mesh(mesh_vi)
    bm_vi.free()
    vitral_i = bpy.data.objects.new("Front_Triangular_StainedGlass_Interior", mesh_vi)
    link_obj(vitral_i, col)
    set_mat(vitral_i, mats["stained_front"])
    for mf in (0.35, 0.65):
        zm = vz0 + (vz1 - vz0) * mf
        half_w = (vx1 - vx0) * 0.5 * (1.0 - mf)
        make_box(f"Vitral_IntMullion_H_{mf}", (peak_x, 0.71, zm), (half_w * 2.0, 0.06, 0.06), col, mats["dark_iron"], bevel=0.004)
    make_box("Vitral_IntMullion_CenterV", (peak_x, 0.71, (vz0 + vz1) * 0.5), (0.06, 0.06, vz1 - vz0 - 0.1), col, mats["dark_iron"], bevel=0.004)


# ---------------------------------------------------------------------------
# 4. NAVE WALLS, PILASTERS, OGIVAL WINDOWS & CLERESTORY
# ---------------------------------------------------------------------------
def build_arched_window(name, center, width, height, normal_axis, col_name, mats):
    """Create a recessed ogival/arched stained-glass window with molded frame & mullions."""
    # normal_axis: '-X' (West wall), '+X' (East wall), '+Y' (Rear wall)
    rot_z = {"-X": math.radians(-90), "+X": math.radians(90), "+Y": math.radians(180), "-Y": 0.0}[normal_axis]
    parent = bpy.data.objects.new(name + "_Root", None)
    parent.location = center
    parent.rotation_euler = (0, 0, rot_z)
    link_obj(parent, col_name)

    def child_box(cname, loc, sz, mat, bevel=0.01):
        o = make_box(cname, loc, sz, col_name, mat, bevel=bevel)
        o.parent = parent
        return o

    # Molded exterior sill & stepped surround (deep dark recess proud of wall face so stained glass is 100% visible!)
    child_box(f"{name}_Sill", (0, -0.18, -height * 0.5 - 0.07), (width + 0.48, 0.38, 0.15), mats["white_concrete"])
    child_box(f"{name}_JambL", (-width * 0.5 - 0.11, -0.15, -0.15), (0.22, 0.30, height - 0.32), mats["white_concrete"])
    child_box(f"{name}_JambR", (width * 0.5 + 0.11, -0.15, -0.15), (0.22, 0.30, height - 0.32), mats["white_concrete"])

    # Pointed/ogival arch hood at top (2 angled segments)
    arch_y0 = height * 0.5 - width * 0.36
    arch_top = height * 0.5 + 0.14
    for sgn in (-1, 1):
        pa = Vector((sgn * (width * 0.5 + 0.12), -0.16, arch_y0))
        pb = Vector((0.0, -0.16, arch_top))
        v = pb - pa
        ang = math.atan2(v.z, v.x)
        o = make_box(f"{name}_Arch_{sgn}", (pa + pb) * 0.5, (v.length + 0.10, 0.32, 0.20), col_name, mats["white_concrete"], bevel=0.01, rot=(0, -ang, 0))
        o.parent = parent

    # Glass pane positioned cleanly OUTSIDE the wall face (-0.06 local Y) with dark iron backing frame (-0.03)
    mesh = bpy.data.meshes.new(f"{name}_GlassMesh")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw = width * 0.5
    hh = height * 0.5
    pts = [
        (-hw, -hh), (hw, -hh),
        (hw, arch_y0), (hw * 0.65, arch_y0 + (arch_top - arch_y0) * 0.55),
        (0.0, arch_top - 0.06),
        (-hw * 0.65, arch_y0 + (arch_top - arch_y0) * 0.55), (-hw, arch_y0),
    ]
    verts = [bm.verts.new((px, -0.08, pz)) for (px, pz) in pts]
    f = bm.faces.new(verts)
    for loop, (px, pz) in zip(f.loops, pts):
        loop[uv_layer].uv = ((px + hw) / width, (pz + hh) / height)
    bm.to_mesh(mesh)
    bm.free()
    g_obj = bpy.data.objects.new(f"{name}_Glass", mesh)
    g_obj.parent = parent
    link_obj(g_obj, col_name)
    set_mat(g_obj, mats["stained_window"])

    # Iron mullions proud of stained glass (-0.11 local Y)
    child_box(f"{name}_MullionV", (0, -0.11, -0.05), (0.065, 0.08, height - 0.15), mats["dark_iron"], bevel=0.004)
    for mz in (-height * 0.18, height * 0.14):
        child_box(f"{name}_MullionH_{mz:.2f}", (0, -0.11, mz), (width - 0.04, 0.08, 0.055), mats["dark_iron"], bevel=0.004)


def build_nave_and_clerestory(mats):
    col = "04_Nave_y_Clerestorio"

    # West (Left) Lower Nave Wall (X = 0.0, Y = 0.45..59.04, Z = 0.0..6.42)
    make_box("Nave_Wall_West_Lower", (0.0, 29.74, SIDE_ROOF_Z * 0.5), (WALL_T, 58.6, SIDE_ROOF_Z), col, mats["facade_stucco"], bevel=0.015)

    # East (Right) Lower Nave Wall (X = 19.27) — open arch between Y=34.8..45.8 into East Side Chapel ("Área de Bóvedas")!
    make_box("Nave_Wall_East_Lower_Front", (AXES_X["D"], 17.62, SIDE_ROOF_Z * 0.5), (WALL_T, 34.35, SIDE_ROOF_Z), col, mats["facade_stucco"], bevel=0.015)
    make_box("Nave_Wall_East_Lower_Rear",  (AXES_X["D"], 52.42, SIDE_ROOF_Z * 0.5), (WALL_T, 13.25, SIDE_ROOF_Z), col, mats["facade_stucco"], bevel=0.015)
    make_box("Nave_Wall_East_ChapelLintel",(AXES_X["D"], 40.30, 5.75), (WALL_T, 11.2, 1.35), col, mats["facade_stucco"], bevel=0.015)

    # West Side Pilasters along Axes 1..13 (exact CAD bay rhythm visible in Photos 2 & 3!)
    for ax_num, y in AXES_Y.items():
        if ax_num == 14:
            continue
        # Tall white vertical pilaster down into the sloped plinth
        z_bot = street_z_west(y) - 0.2
        h = (SIDE_ROOF_Z + 0.15) - z_bot
        make_box(f"West_Pilaster_Ax{ax_num}", (-0.30, y, z_bot + h * 0.5), (0.32, 0.46, h), col, mats["white_concrete"], bevel=0.015)

    # Horizontal cornice & dado bands along West facade (Photos 2 & 3!)
    make_box("West_Cornice_Lower", (-0.36, 32.8, SIDE_ROOF_Z + 0.05), (0.48, 53.5, 0.34), col, mats["white_concrete"], bevel=0.015)
    make_box("West_Base_Band", (-0.28, 32.8, 0.18), (0.28, 53.5, 0.36), col, mats["white_concrete"], bevel=0.01)

    # West Lower Windows (7 bays matching CAD View 0 exact Y coordinates — BOTH exterior & interior faces!)
    west_win_ys = [11.21, 20.96, 25.85, 30.84, 35.71, 45.93, 51.24]
    for idx, wy in enumerate(west_win_ys):
        build_arched_window(f"West_LowerWin_{idx}", (-0.23, wy, 3.55), 2.05, 3.40, "-X", col, mats)
        # Matching interior stained-glass reveal so I13, I14 & I15 have crisp interior window frames!
        build_arched_window(f"West_LowerWin_Int_{idx}", (0.23, wy, 3.55), 2.05, 3.40, "+X", col, mats)
        # Signature recessed rectangular white decorative panel below each window (Photos 2 & 3!)
        make_box(f"West_UnderPanel_{idx}", (-0.26, wy, 1.00), (0.14, 2.35, 1.05), col, mats["white_concrete"], bevel=0.015)
        make_box(f"West_UnderPanelIn_{idx}", (-0.30, wy, 1.00), (0.08, 2.00, 0.72), col, mats["facade_stucco"], bevel=0.01)

    # Side Aisle Roof Slabs (Terraza 1 West: X=0..4.95, Terraza 2 East: X=14.24..19.27 at Z=6.42)
    make_box("Roof_Terraza1_West", (2.47, 32.5, SIDE_ROOF_Z - 0.15), (5.30, 53.5, 0.30), col, mats["roof_concrete"], bevel=0.015)
    make_box("Roof_Terraza2_East", (16.75, 29.7, SIDE_ROOF_Z - 0.15), (5.30, 58.6, 0.30), col, mats["roof_concrete"], bevel=0.015)

    # Central Nave Clerestory Walls (Axes B & C, Y = 5.5..53.4, Z = 6.42..11.27)
    cler_h = CENTRAL_ROOF_Z - SIDE_ROOF_Z
    cler_zc = SIDE_ROOF_Z + cler_h * 0.5
    make_box("Clerestory_Wall_West", (AXES_X["B"], 29.45, cler_zc), (WALL_T, 48.0, cler_h), col, mats["facade_stucco"], bevel=0.015)
    make_box("Clerestory_Wall_East", (AXES_X["C"], 29.45, cler_zc), (WALL_T, 48.0, cler_h), col, mats["facade_stucco"], bevel=0.015)

    # Clerestory pilasters + roof cornice + 9 upper arched windows per side (matching CAD View 0 & 1!)
    cler_win_ys = [10.8, 15.65, 20.55, 25.43, 30.42, 35.30, 40.27, 45.51, 50.73]
    for side_name, wx, norm_ax, x_off in [("West", AXES_X["B"], "-X", -0.24), ("East", AXES_X["C"], "+X", 0.24)]:
        make_box(f"Clerestory_Cornice_{side_name}", (wx + x_off * 1.1, 29.45, CENTRAL_ROOF_Z + 0.08), (0.50, 48.6, 0.30), col, mats["white_concrete"], bevel=0.015)
        for ax_num in range(2, 12):
            y = AXES_Y[ax_num]
            make_box(f"Cler_Pilaster_{side_name}_{ax_num}", (wx + x_off, y, cler_zc), (0.26, 0.40, cler_h), col, mats["white_concrete"], bevel=0.015)
        for wi, wy in enumerate(cler_win_ys):
            build_arched_window(f"Cler_Win_{side_name}_{wi}", (wx + x_off, wy, 8.85), 1.55, 2.45, norm_ax, col, mats)
            # Matching interior face of clerestory window so interior & ceiling shots show real upper windows!
            int_norm = "+X" if norm_ax == "-X" else "-X"
            build_arched_window(f"Cler_Win_{side_name}_Int_{wi}", (wx - x_off, wy, 8.85), 1.55, 2.45, int_norm, col, mats)

    # Central Nave Roof Slab (Terraza 3 at Z=11.27, split around the crossing dome opening!)
    # Front roof section (Y = 0.5..37.5)
    make_box("Roof_Central_Front", (CHURCH_CENTER_X, 19.0, CENTRAL_ROOF_Z - 0.16), (9.75, 37.0, 0.32), col, mats["roof_concrete"], bevel=0.015)
    # Rear roof section (Y = 43.0..59.0)
    make_box("Roof_Central_Rear", (CHURCH_CENTER_X, 51.0, CENTRAL_ROOF_Z - 0.16), (9.75, 16.0, 0.32), col, mats["roof_concrete"], bevel=0.015)
    # Side roof strips flanking dome opening
    make_box("Roof_Central_DomeFlankW", (AXES_X["B"] + 1.1, DOME_CY, CENTRAL_ROOF_Z - 0.16), (2.2, 5.6, 0.32), col, mats["roof_concrete"], bevel=0.01)
    make_box("Roof_Central_DomeFlankE", (AXES_X["C"] - 1.1, DOME_CY, CENTRAL_ROOF_Z - 0.16), (2.2, 5.6, 0.32), col, mats["roof_concrete"], bevel=0.01)

    # Low pitched gable roof immediately behind front triangular gable (Y = 0.5..9.5)
    ridge_pts = [
        (AXES_X["B"] - 0.1, CENTRAL_ROOF_Z - 0.2),
        (AXES_X["C"] + 0.1, CENTRAL_ROOF_Z - 0.2),
        (CHURCH_CENTER_X, 13.55),
    ]
    make_xz_prism("Roof_Front_GableVolume", ridge_pts, 0.55, 9.20, col, mats["roof_concrete"], bevel=0.015)


# ---------------------------------------------------------------------------
# 5. OCTAGONAL CROSSING DOME (CÚPULA DEL CRUCERO - Photos 2 & 3!)
# ---------------------------------------------------------------------------
def build_crossing_dome(mats):
    col = "05_Cupula_Crucero"
    cx, cy = DOME_CX, DOME_CY

    # 1. Hollow Octagonal base plinth & Drum (open inside so I4 looks straight up into the crossing dome!)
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
            bm.faces.new([bo[k], bo[kn], to[kn], to[k]])   # outer wall
            bm.faces.new([bi[kn], bi[k], ti[k], ti[kn]])   # inner wall
            bm.faces.new([bo[k], bi[k], bi[kn], bo[kn]])   # bottom ring
            bm.faces.new([to[k], to[kn], ti[kn], ti[k]])   # top ring
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        o = bpy.data.objects.new(name, mesh)
        link_obj(o, col)
        set_mat(o, mat)
        return o

    make_hollow_octagon("Dome_Base_Plinth", 11.25, 11.60, DOME_R + 0.22, DOME_R - 0.30, mats["white_concrete"])
    drum_h = DOME_DRUM_Z1 - 11.58
    make_hollow_octagon("Dome_Drum_Core", 11.58, DOME_DRUM_Z1, DOME_R, DOME_R - 0.28, mats["facade_stucco"])

    # 8 corner pilasters + 8 arched drum windows
    for k in range(8):
        ang_corner = math.radians(k * 45 + 22.5)
        px = cx + math.cos(ang_corner) * (DOME_R + 0.04)
        py = cy + math.sin(ang_corner) * (DOME_R + 0.04)
        make_box(f"Dome_Drum_Pilaster_{k}", (px, py, 11.58 + drum_h * 0.5), (0.30, 0.30, drum_h + 0.08), col, mats["white_concrete"], bevel=0.015, rot=(0, 0, ang_corner))

        # Arched window centered on each octagonal face
        ang_face = math.radians(k * 45)
        apothem = DOME_R * math.cos(math.pi / 8)
        wx = cx + math.cos(ang_face) * (apothem + 0.02)
        wy = cy + math.sin(ang_face) * (apothem + 0.02)
        # Window recess + white arch frame
        make_box(f"Dome_Win_Frame_{k}", (wx, wy, 13.55), (0.18, 1.28, 2.35), col, mats["white_concrete"], bevel=0.01, rot=(0, 0, ang_face))
        make_box(f"Dome_Win_Glass_{k}", (wx + math.cos(ang_face) * 0.06, wy + math.sin(ang_face) * 0.06, 13.55), (0.08, 0.96, 2.02), col, mats["stained_window"], bevel=0.0, rot=(0, 0, ang_face))

    # 3. Hollow Octagonal Cornice Ring (Z=15.17..15.42)
    make_hollow_octagon("Dome_Drum_Cornice", 15.16, 15.44, DOME_R + 0.30, DOME_R - 0.28, mats["white_concrete"])

    # 4. Curved Octagonal Turquoise Dome Shell (Z=15.40..21.48, matches Photo 2 & 3!)
    mesh = bpy.data.meshes.new("Dome_Shell_Turquoise")
    bm = bmesh.new()
    n_seg = 14
    rings = []
    for s in range(n_seg + 1):
        t = s / n_seg  # 0 at base -> 1 at top
        # Graceful ogival/parabolic dome profile matching CAD View 0 & Photos 2-3
        r = DOME_R * (0.22 + 0.78 * math.cos(t * math.pi * 0.5) ** 0.72)
        z = 15.40 + (DOME_TOP_Z - 15.40) * math.sin(t * math.pi * 0.5)
        ring = []
        for k in range(8):
            ang = math.radians(k * 45 + 22.5)
            ring.append(bm.verts.new((cx + math.cos(ang) * r, cy + math.sin(ang) * r, z)))
        rings.append(ring)
    for s in range(n_seg):
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new([rings[s][k], rings[s][kn], rings[s + 1][kn], rings[s + 1][k]])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    dome_obj = bpy.data.objects.new("Dome_Shell_Turquoise", mesh)
    link_obj(dome_obj, col)
    set_mat(dome_obj, mats["dome_turquoise"])

    # 5. Eight Raised Crisp White Structural Ribs on the Dome Corners (Photos 2 & 3!)
    for k in range(8):
        ang = math.radians(k * 45 + 22.5)
        mesh_r = bpy.data.meshes.new(f"Dome_Rib_{k}")
        bm = bmesh.new()
        rib_rings = []
        for s in range(n_seg + 1):
            t = s / n_seg
            r_base = DOME_R * (0.22 + 0.78 * math.cos(t * math.pi * 0.5) ** 0.72)
            z = 15.40 + (DOME_TOP_Z - 15.40) * math.sin(t * math.pi * 0.5)
            # Rectangular rib profile sticking outward +0.16m
            rad_dir = Vector((math.cos(ang), math.sin(ang), 0))
            tan_dir = Vector((-math.sin(ang), math.cos(ang), 0))
            p_in = Vector((cx, cy, z)) + rad_dir * (r_base - 0.04)
            p_out = Vector((cx, cy, z)) + rad_dir * (r_base + 0.16)
            hw = 0.095 * (1.0 - 0.25 * t)
            ring = [
                bm.verts.new(p_in - tan_dir * hw),
                bm.verts.new(p_out - tan_dir * hw),
                bm.verts.new(p_out + tan_dir * hw),
                bm.verts.new(p_in + tan_dir * hw),
            ]
            rib_rings.append(ring)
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

    # 6. Lantern Cupola & Finial Cross on top of Dome (Photos 2 & 3!)
    make_cylinder("Dome_Lantern_Base", (cx, cy, 21.62), 0.72, 0.30, 8, col, mats["white_concrete"], smooth=False)
    make_cylinder("Dome_Lantern_Drum", (cx, cy, 22.15), 0.56, 0.80, 8, col, mats["dark_glass"], smooth=False)
    for k in range(8):
        ang = math.radians(k * 45)
        make_box(f"Dome_Lantern_Mullion_{k}", (cx + math.cos(ang) * 0.58, cy + math.sin(ang) * 0.58, 22.15), (0.10, 0.10, 0.85), col, mats["white_concrete"], bevel=0.005)
    # Lantern cap
    mesh_c = bpy.data.meshes.new("Dome_Lantern_Cap")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.68, radius2=0.10, depth=0.65)
    bm.to_mesh(mesh_c)
    bm.free()
    cap = bpy.data.objects.new("Dome_Lantern_Cap", mesh_c)
    cap.location = (cx, cy, 22.88)
    link_obj(cap, col)
    set_mat(cap, mats["dome_turquoise"])
    # Small finial cross
    make_box("Dome_Finial_V", (cx, cy, 23.60), (0.09, 0.09, 0.85), col, mats["white_concrete"], bevel=0.005)
    make_box("Dome_Finial_H", (cx, cy, 23.75), (0.48, 0.09, 0.09), col, mats["white_concrete"], bevel=0.005)


# ---------------------------------------------------------------------------
# 6. EAST SIDE CHAPEL ("ÁREA DE BÓVEDAS"), ANNEX & REAR ELEVATION
# ---------------------------------------------------------------------------
def build_east_and_rear(mats):
    col = "06_Capilla_Este_y_Posterior"

    # Rear Sacristy / Meeting Hall Full-Height Block (X = -0.2..19.5, Y = 53.4..59.04, Z = 0.0..11.27)
    make_box("Rear_Block_Wall", (9.65, 56.22, CENTRAL_ROOF_Z * 0.5), (NAVE_W + 0.45, 5.65, CENTRAL_ROOF_Z), col, mats["facade_stucco"], bevel=0.02)
    make_box("Rear_Cornice", (9.65, 59.15, CENTRAL_ROOF_Z + 0.08), (NAVE_W + 0.90, 0.55, 0.32), col, mats["white_concrete"], bevel=0.015)

    # Rear Elevation Windows (from CAD View 2: 3 grouped arched windows above + 2 square windows below)
    for gi, gx in enumerate([4.4, 9.6, 14.8]):
        for sub_x, h_w in [(-0.85, 2.05), (0.0, 2.45), (0.85, 2.05)]:
            build_arched_window(f"Rear_UpperWin_{gi}_{sub_x:.1f}", (gx + sub_x, 59.08, 7.65), 0.72, h_w, "+Y", col, mats)
    for si, sx in enumerate([6.4, 13.0]):
        make_box(f"Rear_LowerWin_Frame_{si}", (sx, 59.14, 1.85), (2.10, 0.24, 1.95), col, mats["white_concrete"], bevel=0.015)
        make_box(f"Rear_LowerWin_Glass_{si}", (sx, 59.25, 1.85), (1.75, 0.06, 1.60), col, mats["stained_window"], bevel=0.0)
        make_box(f"Rear_LowerWin_MulV_{si}", (sx, 59.28, 1.85), (0.06, 0.06, 1.62), col, mats["dark_iron"], bevel=0.004)
        make_box(f"Rear_LowerWin_MulH_{si}", (sx, 59.28, 1.85), (1.76, 0.06, 0.06), col, mats["dark_iron"], bevel=0.004)

    # East Side Chapel ("Área de Bóvedas", X = 19.27..27.72, Y = 33.1..47.95, Z = 0..6.42) — hollow interior room!
    make_box("East_Chapel_Wall_S", (23.50, 33.25, 3.20), (8.45, 0.40, 6.40), col, mats["facade_stucco"], bevel=0.02)
    make_box("East_Chapel_Wall_N", (23.50, 47.75, 3.20), (8.45, 0.40, 6.40), col, mats["facade_stucco"], bevel=0.02)
    make_box("East_Chapel_Wall_E1", (27.55, 35.4, 3.20), (0.40, 4.4, 6.40), col, mats["facade_stucco"], bevel=0.02)
    make_box("East_Chapel_Wall_E2", (27.55, 45.2, 3.20), (0.40, 4.8, 6.40), col, mats["facade_stucco"], bevel=0.02)
    make_box("East_Chapel_Roof",   (23.50, 40.30, 6.25), (8.45, 14.85, 0.30), col, mats["roof_concrete"], bevel=0.02)
    make_box("East_Chapel_Floor",  (23.50, 40.30, -0.06), (8.60, 14.85, 0.16), col, mats["marble"], bevel=0.0)
    # Semicircular East Apse (hollow curved wall + secondary altar inside!)
    mesh_ap = bpy.data.meshes.new("East_Chapel_Apse")
    bm_ap = bmesh.new()
    n_ap = 16
    r_o, r_i = 2.97, 2.62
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
    set_mat(ap_obj, mats["facade_stucco"])
    make_cylinder("East_Chapel_ApseCap", (27.72, 40.27, 6.50), 3.12, 0.26, 24, col, mats["white_concrete"])
    make_box("East_Chapel_SideAltar", (27.8, 40.27, 0.55), (1.1, 2.2, 1.1), col, mats["marble"], bevel=0.02)

    # Barrel Vaults on top of East Chapel (3 parallel vaults at Y=35.2, 40.27, 45.6 from View 7, clear of interior nave wall!)
    for vi, vy in enumerate([35.20, 40.27, 45.60]):
        make_cylinder(f"East_BarrelVault_{vi}", (23.25, vy, 6.35), 1.75, 6.9, 20, col, mats["roof_concrete"], rot=(0, math.radians(90), 0))

    # Small East Chapel Lantern Cupola (at X=22.03, Y=40.27, R=0.70m from View 7 & View 1!)
    make_cylinder("East_Cupolin_Drum", (22.03, 40.27, 7.65), 0.78, 1.45, 12, col, mats["white_concrete"])
    make_cylinder("East_Cupolin_Cap", (22.03, 40.27, 8.65), 0.85, 0.65, 12, col, mats["dome_turquoise"])

    # Attached East Annex ("Tramo de Casa", X=19.27..24.81, Y=11.0..28.0, Z=-1.5..6.42 from View 1 & View 6)
    make_box("East_Casa_Annex", (22.04, 19.50, 2.45), (5.54, 17.0, 7.90), col, mats["facade_stucco"], bevel=0.02)
    make_box("East_Casa_RoofRim", (22.04, 19.50, 6.48), (5.75, 17.2, 0.24), col, mats["white_concrete"], bevel=0.015)


# ---------------------------------------------------------------------------
# 7. INTERIOR BASE ARCHITECTURE (Columns, Arcades, Choir, Sanctuary, Pews)
# ---------------------------------------------------------------------------
def build_interior_base(mats):
    col = "07_Interior_Base"

    # Interior Nave Floor (Z = 0.00)
    make_box("Interior_Nave_Floor", (CHURCH_CENTER_X, 27.0, -0.08), (19.0, 53.0, 0.16), col, mats["marble"], bevel=0.0)

    # Interior White Plaster Ceiling under Central Nave (Z = 10.90, leaving dome opening!)
    make_box("Interior_Ceiling_Front", (CHURCH_CENTER_X, 19.0, 10.95), (9.0, 36.8, 0.14), col, mats["interior_plaster"], bevel=0.0)
    make_box("Interior_Ceiling_Rear", (CHURCH_CENTER_X, 48.2, 10.95), (9.0, 10.2, 0.14), col, mats["interior_plaster"], bevel=0.0)

    # Interior Colonnade along Axes B (X=4.95) & C (X=14.24)
    for col_side, cx in [("Left", AXES_X["B"]), ("Right", AXES_X["C"])]:
        for ax_num in range(3, 13):
            y = AXES_Y[ax_num]
            make_box(f"Interior_Column_{col_side}_{ax_num}", (cx, y, 3.20), (0.55, 0.55, 6.40), col, mats["interior_plaster"], bevel=0.02)
            make_box(f"Interior_ColBase_{col_side}_{ax_num}", (cx, y, 0.22), (0.72, 0.72, 0.44), col, mats["marble"], bevel=0.015)
            make_box(f"Interior_ColCap_{col_side}_{ax_num}", (cx, y, 6.15), (0.74, 0.74, 0.26), col, mats["white_concrete"], bevel=0.015)
        # Longitudinal tie beam along colonnade
        make_box(f"Interior_ArcadeBeam_{col_side}", (cx, 28.0, 6.20), (0.52, 46.5, 0.65), col, mats["interior_plaster"], bevel=0.015)

    # Raised Choir Loft (Área de Coro, N=+6.42m, Y=0.6..8.35m from View 6!)
    make_box("Interior_Choir_Slab", (CHURCH_CENTER_X, 4.50, 4.45), (9.10, 7.60, 0.26), col, mats["interior_plaster"], bevel=0.015)
    make_box("Interior_Choir_Parapet", (CHURCH_CENTER_X, 8.20, 5.08), (9.10, 0.18, 1.05), col, mats["white_concrete"], bevel=0.015)

    # Raised Sanctuary / Altar Platform (N = +0.90m, 5 steps up from nave, Y=43.0..53.2 from View 5!)
    make_box("Interior_Sanctuary_Platform", (CHURCH_CENTER_X, 48.20, 0.45), (14.5, 10.2, 0.90), col, mats["marble"], bevel=0.02)
    for s in range(5):
        make_box(f"Interior_Sanctuary_Step_{s}", (CHURCH_CENTER_X, 43.0 - (4 - s) * 0.32, (s + 1) * 0.09), (10.5, 0.34, (s + 1) * 0.18), col, mats["marble"], bevel=0.01)

    # Central Marble Altar Table & Retablo Backdrop
    make_box("Interior_Altar_Base", (CHURCH_CENTER_X, 47.80, 1.38), (2.40, 0.95, 0.96), col, mats["marble"], bevel=0.02)
    make_box("Interior_Altar_Top", (CHURCH_CENTER_X, 47.80, 1.92), (2.85, 1.25, 0.14), col, mats["marble"], bevel=0.02)
    make_box("Interior_Retablo_Backdrop", (CHURCH_CENTER_X, 52.85, 5.20), (6.40, 0.45, 8.60), col, mats["wood"], bevel=0.03)
    # Interior altar cross
    make_box("Interior_AltarCross_V", (CHURCH_CENTER_X, 52.55, 6.20), (0.28, 0.16, 3.40), col, mats["white_concrete"], bevel=0.015)
    make_box("Interior_AltarCross_H", (CHURCH_CENTER_X, 52.55, 6.85), (1.95, 0.16, 0.28), col, mats["white_concrete"], bevel=0.015)

    # Wooden Pews (Bancas) matching Planta Baja (View 5: 4 columns of pews along central + side aisles)
    pew_cols = [
        (2.45, 2.60),   # West aisle pews
        (7.35, 3.30),   # Central-left pews
        (11.85, 3.30),  # Central-right pews
        (16.75, 2.60),  # East aisle pews
    ]
    pew_ys = [10.5 + i * 1.15 for i in range(22)]
    for ci, (px, pw) in enumerate(pew_cols):
        bm = bmesh.new()
        mesh = bpy.data.meshes.new(f"Interior_Pews_Block_{ci}")
        for py in pew_ys:
            if 22.0 < py < 24.5:  # Central cross-aisle gap (visible in View 5!)
                continue
            # Seat
            m_seat = Matrix.Translation((px, py, 0.46)) @ Matrix.Diagonal((pw, 0.42, 0.06, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_seat)
            # Backrest
            m_back = Matrix.Translation((px, py - 0.18, 0.78)) @ Matrix.Diagonal((pw, 0.06, 0.56, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_back)
            # 2 end supports
            for ex in (-pw * 0.46, pw * 0.46):
                m_leg = Matrix.Translation((px + ex, py, 0.42)) @ Matrix.Diagonal((0.06, 0.48, 0.84, 1.0))
                bmesh.ops.create_cube(bm, size=1.0, matrix=m_leg)
        bm.to_mesh(mesh)
        bm.free()
        pobj = bpy.data.objects.new(f"Interior_Pews_Block_{ci}", mesh)
        link_obj(pobj, col)
        set_mat(pobj, mats["wood"])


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

    # Physical Multiple-Scattering Sky (Crisp high-altitude Andean blue sky matching Photos 1-3!)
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
    # Crisp raking afternoon light from SW/WSW illuminating Front & West facades just like Photos 2 & 3!
    sky.sun_rotation = math.radians(212.0)
    sky.altitude = 2600.0
    sky.air_density = 1.15
    # Blender 5.2 Multiple-Scattering sky has physical radiance (~40 W/sr/m2); scale strength to 0.045 for balanced AgX daylight!
    bg.inputs["Strength"].default_value = 0.045
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # Subtle warm interior sanctuary & East side chapel practical lights
    for li, (lx, ly, lz, energy) in enumerate([
        (CHURCH_CENTER_X, 16.0, 9.6, 2400.0),
        (CHURCH_CENTER_X, 28.0, 9.6, 2400.0),
        (CHURCH_CENTER_X, 40.3, 9.6, 2400.0),
        (CHURCH_CENTER_X, 48.0, 9.6, 4200.0),
        (24.0, 40.3, 5.4, 2600.0),
    ]):
        ldata = bpy.data.lights.new(f"Interior_Light_{li}", type="AREA")
        ldata.energy = energy
        ldata.color = (1.0, 0.86, 0.68)
        ldata.size = 3.2
        lobj = bpy.data.objects.new(f"Interior_Light_{li}", ldata)
        lobj.location = (lx, ly, lz)
        link_obj(lobj, col)

    # 5 Authored Cameras
    cam_specs = [
        # 1. Hero 3/4 SW (matches Photo 2 & Photo 3 perspective, full cross + stairs framed cleanly!)
        ("Cam_Hero_SW",          (-20.5, -28.0,  2.4),  (7.0, 12.0, 15.8), 23.0),
        # 2. Front Elevation (matches Photo 1!)
        ("Cam_Front_Elevation",  ( 7.8,  -34.0,  6.5),  (7.8,  2.0, 16.5), 26.0),
        # 3. Aerial 3/4 NE (shows East chapel, barrel vaults, dome, rear facade & full site)
        ("Cam_Aerial_NE",        (48.0,   82.0, 28.0),  (12.0, 32.0, 11.0), 28.0),
        # 4. Detail Tower & Triangular Stained Glass Gable
        ("Cam_Detail_Tower",     (-9.5,  -19.5, 11.0),  (5.5,  2.5, 17.5), 32.0),
        # 5. Interior Central Nave looking toward Sanctuary & Crossing Dome
        ("Cam_Interior_Nave",    ( 9.6,   10.5,  2.2),  (9.6, 48.0,  4.2), 22.0),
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


def configure_cycles_optix(samples=64, res_x=1280, res_y=960):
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

    # Color management: AgX photorealistic tone mapping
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
    cameras = setup_world_and_cameras()
    configure_cycles_optix(samples=48, res_x=1280, res_y=960)

    # Save self-contained .blend with packed textures
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("Saved blend file:", BLEND_OUT)

    # Render views if --render flag passed
    if "--render" in sys.argv:
        scene = bpy.context.scene
        for cam in cameras:
            scene.camera = cam
            if cam.name == "Cam_Front_Elevation":
                scene.render.resolution_x = 960
                scene.render.resolution_y = 1152
                scene.view_settings.exposure = -0.15
            elif cam.name == "Cam_Interior_Nave":
                scene.render.resolution_x = 1280
                scene.render.resolution_y = 854
                scene.view_settings.exposure = 0.85
            else:
                scene.render.resolution_x = 1280
                scene.render.resolution_y = 960
                scene.view_settings.exposure = -0.15
            out_path = os.path.join(RENDER_DIR, f"{cam.name}.png")
            scene.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            print("Rendered:", out_path)
        # Restore hero camera & exterior exposure before re-saving
        scene.camera = cameras[0]
        scene.view_settings.exposure = -0.15
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 960
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)


if __name__ == "__main__":
    main()
