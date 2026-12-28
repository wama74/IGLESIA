"""
Procedural Gothic & Baroque Heritage Geometry Module for Blender 5.2+
Used by build_iglesia.py (v5 Hyperrealism) to generate true curved architectural forms,
cusped pointed Gothic arches, Geometry Nodes crocket/dentil arrays, fluted colonnettes,
openwork Gothic gables, lathe-turned baptismal/holy-water fonts, Baroque scroll wings,
and sculpted draped sanctuary statues.

Parameter contract:
  - Units: meters (Blender world units, Z-up).
  - Deterministic: all procedural details derive from explicit dimensions & stable seeds.
  - Export-ready: all Geometry Nodes modifiers cleanly realize instances on evaluation/GLB export.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def _link(obj, col_name: str):
    if col_name not in bpy.data.collections:
        col = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(col)
    else:
        col = bpy.data.collections[col_name]
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def _set_mat(obj, mat):
    if mat is None:
        return
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def _edge_split(obj, deg=38.0):
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(deg)
    return mod


# ---------------------------------------------------------------------------
# 1. TRUE GEOMETRY NODES GROUPS (Dentil Cornices & Gothic Crockets)
# ---------------------------------------------------------------------------
def make_gn_linear_array_group(group_name, template_obj, count, scale, mat):
    """Blender 5.2 Geometry Nodes group: Mesh->Curve->Points(Count)->InstanceOnPoints->RealizeInstances->SetMaterial."""
    ng = bpy.data.node_groups.new(group_name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_cnt = ng.interface.new_socket(name="Count", in_out="INPUT", socket_type="NodeSocketInt")
    s_cnt.default_value = int(count)
    s_cnt.min_value = 2
    s_cnt.max_value = 200
    s_scl = ng.interface.new_socket(name="InstanceScale", in_out="INPUT", socket_type="NodeSocketFloat")
    s_scl.default_value = float(scale)
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = ng.nodes
    links = ng.links

    n_in = nodes.new("NodeGroupInput"); n_in.location = (-720, 0)
    n_out = nodes.new("NodeGroupOutput"); n_out.location = (760, 0)

    n_m2c = nodes.new("GeometryNodeMeshToCurve"); n_m2c.location = (-460, 120)
    n_obj = nodes.new("GeometryNodeObjectInfo"); n_obj.transform_space = "RELATIVE"; n_obj.location = (-440, -160)
    n_obj.inputs["Object"].default_value = template_obj

    n_c2p = nodes.new("GeometryNodeCurveToPoints"); n_c2p.location = (-200, 120)
    n_c2p.inputs["Count"].default_value = int(count)

    n_inst = nodes.new("GeometryNodeInstanceOnPoints"); n_inst.location = (80, 60)
    n_comb = nodes.new("ShaderNodeCombineXYZ"); n_comb.location = (-160, -180)
    n_real = nodes.new("GeometryNodeRealizeInstances"); n_real.location = (320, 60)
    n_smat = nodes.new("GeometryNodeSetMaterial"); n_smat.location = (540, 60)
    if mat is not None:
        n_smat.inputs["Material"].default_value = mat

    links.new(n_in.outputs["Geometry"], n_m2c.inputs["Mesh"])
    links.new(n_m2c.outputs["Curve"], n_c2p.inputs["Curve"])
    links.new(n_in.outputs["Count"], n_c2p.inputs["Count"])
    links.new(n_c2p.outputs["Points"], n_inst.inputs["Points"])
    links.new(n_c2p.outputs["Rotation"], n_inst.inputs["Rotation"])
    links.new(n_obj.outputs["Geometry"], n_inst.inputs["Instance"])
    links.new(n_in.outputs["InstanceScale"], n_comb.inputs["X"])
    links.new(n_in.outputs["InstanceScale"], n_comb.inputs["Y"])
    links.new(n_in.outputs["InstanceScale"], n_comb.inputs["Z"])
    links.new(n_comb.outputs["Vector"], n_inst.inputs["Scale"])
    links.new(n_inst.outputs["Instances"], n_real.inputs["Geometry"])
    links.new(n_real.outputs["Geometry"], n_smat.inputs["Geometry"])
    links.new(n_smat.outputs["Geometry"], n_out.inputs["Geometry"])
    return ng


def _get_or_create_template(name, builder_fn, mat):
    """Hidden template object in a dedicated template collection for Geometry Nodes instancing."""
    if name in bpy.data.objects:
        return bpy.data.objects[name]
    mesh = builder_fn(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    _set_mat(obj, mat)
    col_name = "00_Procedural_Templates"
    _link(obj, col_name)
    obj.hide_viewport = True
    obj.hide_render = True
    return obj


def _build_crocket_mesh(name):
    """Sculpted curved Gothic leaf crocket (fronda) for climbing gable edges & spires."""
    bm = bmesh.new()
    # Graceful S-curled gothic foliate bud
    pts = [
        (0.00, 0.00, 0.00, 0.042),
        (0.02, 0.00, 0.045, 0.036),
        (0.055, 0.00, 0.085, 0.028),
        (0.085, 0.00, 0.115, 0.020),
        (0.072, 0.00, 0.145, 0.014),
    ]
    rings = []
    segs = 6
    for (x, y, z, r) in pts:
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new((x + math.cos(a) * r * 0.7, y + math.sin(a) * r, z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _build_dentil_mesh(name):
    """Carved Neo-Gothic cornice acanthus dentil bracket."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.055, 0.085, 0.085, 1.0)))
    bmesh.ops.create_cone(
        bm, cap_ends=True, segments=6, radius1=0.032, radius2=0.010, depth=0.055,
        matrix=Matrix.Translation((0.0, 0.0, -0.065))
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def add_gn_curve_array(name, p0, p1, count, template_obj, col_name, mat, scale=1.0):
    """Create a 2-vertex MESH line driven by a named Blender 5.2 Geometry Nodes modifier."""
    bm = bmesh.new()
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    bm.edges.new((v0, v1))
    mesh = bpy.data.meshes.new(name + "_LineMesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    _set_mat(obj, mat)
    _link(obj, col_name)
    mod = obj.modifiers.new("ProceduralArray", "NODES")
    mod.node_group = make_gn_linear_array_group("GN_" + name, template_obj, count, scale, mat)
    return obj


def make_dentil_cornice_row(name, p0, p1, count, col_name, gold_mat, scale=1.0):
    tmpl = _get_or_create_template("Tmpl_Gothic_Dentil", _build_dentil_mesh, gold_mat)
    return add_gn_curve_array(name, p0, p1, count, tmpl, col_name, gold_mat, scale=scale)


def make_crocket_slope_row(name, p0, p1, count, col_name, gold_mat, scale=1.0):
    tmpl = _get_or_create_template("Tmpl_Gothic_Crocket", _build_crocket_mesh, gold_mat)
    return add_gn_curve_array(name, p0, p1, count, tmpl, col_name, gold_mat, scale=scale)


# ---------------------------------------------------------------------------
# 2. TRUE CURVED POINTED & CUSPED GOTHIC ARCHES + OPENWORK GABLES
# ---------------------------------------------------------------------------
def make_cusped_gothic_arch(name, center_xz, y_front, span_w, spring_h, arch_h,
                            depth=0.14, rim_w=0.09, n_cusps=5, col_name="07_Interior_Retablo_Capillas",
                            mat=None, rot_z=0.0):
    """Build a sculpted 3D pointed Gothic arch frame with decorative scalloped interior cusps (trilobulado/polilobulado)."""
    bm = bmesh.new()
    segs = 22
    hw = span_w * 0.5
    hd = depth * 0.5

    # Generate pointed ogive centerline from left spring -> apex -> right spring
    pts_2d = []
    for i in range(segs + 1):
        t = i / float(segs)
        if t <= 0.5:
            u = t * 2.0
            x = -hw * math.cos(u * math.pi * 0.5)
            z = spring_h + arch_h * (math.sin(u * math.pi * 0.5) ** 0.80)
        else:
            u = (1.0 - t) * 2.0
            x = hw * math.cos(u * math.pi * 0.5)
            z = spring_h + arch_h * (math.sin(u * math.pi * 0.5) ** 0.80)
        pts_2d.append((x, z))

    # Build molded outer arch ring + scalloped inner cusps
    rings = []
    n_p = len(pts_2d)
    for i, (x, z) in enumerate(pts_2d):
        ip = max(0, i - 1)
        in_ = min(n_p - 1, i + 1)
        dx = pts_2d[in_][0] - pts_2d[ip][0]
        dz = pts_2d[in_][1] - pts_2d[ip][1]
        L = math.hypot(dx, dz) or 1.0
        # Outward normal (pointing away from arch interior)
        nx, nz = -dz / L, dx / L
        # Scalloped trefoil/cinquefoil cusp offset along inner rim
        t_frac = i / float(n_p - 1)
        cusp = abs(math.sin(t_frac * math.pi * n_cusps)) * (rim_w * 0.52) if n_cusps > 0 else 0.0
        in_off = -cusp
        out_off = rim_w
        rings.append([
            bm.verts.new((x + nx * in_off,  -hd * 0.75, z + nz * in_off)),
            bm.verts.new((x + nx * out_off, -hd,        z + nz * out_off)),
            bm.verts.new((x + nx * out_off,  hd,        z + nz * out_off)),
            bm.verts.new((x + nx * in_off,   hd * 0.75, z + nz * in_off)),
        ])

    for i in range(n_p - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])

    # Vertical side jamb moldings below spring_h down to z=0
    if spring_h > 0.05:
        for sgn in (-1, 1):
            m_j = Matrix.Translation((sgn * (hw + rim_w * 0.5), 0.0, spring_h * 0.5)) @ Matrix.Diagonal((rim_w, depth, spring_h, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_j)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (center_xz[0], y_front, center_xz[1])
    obj.rotation_euler = (0.0, 0.0, rot_z)
    _link(obj, col_name)
    _set_mat(obj, mat)
    _edge_split(obj, 42.0)
    return obj


def make_openwork_gothic_gable(name, base_center, span_w, height, depth,
                               col_name, gold_mat, white_mat=None,
                               crockets_per_side=7, rot_z=0.0):
    """Build a steep pierced openwork Neo-Gothic gable (gablete) with tracery bars, finial cross & GN crockets!"""
    cx, cy, cz = base_center
    hw = span_w * 0.5
    bm = bmesh.new()

    def add_bar(pa, pb, thick_w, thick_d):
        v = Vector(pb) - Vector(pa)
        L = v.length
        if L < 1e-4:
            return
        mid = (Vector(pa) + Vector(pb)) * 0.5
        ang = math.atan2(v.z, v.x)
        m = Matrix.Translation(mid) @ Matrix.Rotation(-ang, 4, "Y") @ Matrix.Diagonal((L, thick_d, thick_w, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    # Outer triangular gilded gable slopes & horizontal base bar
    apex = (0.0, 0.0, height)
    bl = (-hw, 0.0, 0.0)
    br = (hw, 0.0, 0.0)
    add_bar(bl, apex, 0.085, depth)
    add_bar(br, apex, 0.085, depth)
    add_bar(bl, br, 0.075, depth)

    # Pierced internal Gothic tracery (vertical lancets + central trefoil ring + chevron ribs)
    add_bar((0.0, 0.0, 0.04), (0.0, 0.0, height * 0.90), 0.042, depth * 0.72)
    for frac in (-0.52, -0.26, 0.26, 0.52):
        x = hw * frac
        z_top = height * (1.0 - abs(frac)) - 0.04
        if z_top > 0.12:
            add_bar((x, 0.0, 0.04), (x, 0.0, z_top), 0.032, depth * 0.65)
    # Inner chevron & miniature trefoil circle in upper gable
    add_bar((-hw * 0.55, 0.0, 0.04), (0.0, 0.0, height * 0.58), 0.036, depth * 0.68)
    add_bar((hw * 0.55, 0.0, 0.04),  (0.0, 0.0, height * 0.58), 0.036, depth * 0.68)
    # Circular rosette tracery ring near upper center
    r_ros = min(hw * 0.24, height * 0.14)
    z_ros = height * 0.42
    n_r = 12
    for k in range(n_r):
        a0 = 2 * math.pi * k / n_r
        a1 = 2 * math.pi * (k + 1) / n_r
        add_bar((math.cos(a0) * r_ros, 0.0, z_ros + math.sin(a0) * r_ros),
                (math.cos(a1) * r_ros, 0.0, z_ros + math.sin(a1) * r_ros), 0.028, depth * 0.65)

    # Sculpted Fleur-de-lis / Cross Finial at Apex!
    fin_h = min(0.42, height * 0.26)
    add_bar((0.0, 0.0, height - 0.02), (0.0, 0.0, height + fin_h), 0.048, depth * 0.85)
    add_bar((-fin_h * 0.42, 0.0, height + fin_h * 0.58), (fin_h * 0.42, 0.0, height + fin_h * 0.58), 0.042, depth * 0.80)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx, cy, cz)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    _link(obj, col_name)
    _set_mat(obj, gold_mat)

    # Optional white stepped recessed backing panel slightly behind tracery so gable pops cleanly!
    if white_mat is not None:
        bm_b = bmesh.new()
        v0 = bm_b.verts.new((-hw * 0.90, depth * 0.42, 0.04))
        v1 = bm_b.verts.new((hw * 0.90,  depth * 0.42, 0.04))
        v2 = bm_b.verts.new((0.0,        depth * 0.42, height * 0.90))
        v3 = bm_b.verts.new((-hw * 0.90, depth * 0.65, 0.04))
        v4 = bm_b.verts.new((hw * 0.90,  depth * 0.65, 0.04))
        v5 = bm_b.verts.new((0.0,        depth * 0.65, height * 0.90))
        bm_b.faces.new([v0, v1, v2])
        bm_b.faces.new([v4, v3, v5])
        bm_b.faces.new([v0, v3, v4, v1])
        bm_b.faces.new([v1, v4, v5, v2])
        bm_b.faces.new([v2, v5, v3, v0])
        bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
        mb = bpy.data.meshes.new(name + "_Back")
        bm_b.to_mesh(mb)
        bm_b.free()
        ob = bpy.data.objects.new(name + "_Back", mb)
        ob.location = (cx, cy, cz)
        ob.rotation_euler = (0.0, 0.0, rot_z)
        _link(ob, col_name)
        _set_mat(ob, white_mat)

    # Procedural Geometry Nodes Crockets climbing both gable slopes!
    if crockets_per_side > 1:
        rot_m = Euler((0.0, 0.0, rot_z), "XYZ").to_matrix()
        base_v = Vector((cx, cy, cz))
        p_bl = base_v + rot_m @ Vector((-hw * 0.92, 0.0, height * 0.08))
        p_br = base_v + rot_m @ Vector((hw * 0.92, 0.0, height * 0.08))
        p_ap = base_v + rot_m @ Vector((0.0, 0.0, height * 0.96))
        scl = max(0.55, min(1.15, span_w * 0.55))
        make_crocket_slope_row(name + "_CrocketsL", p_bl, p_ap, crockets_per_side, col_name, gold_mat, scale=scl)
        make_crocket_slope_row(name + "_CrocketsR", p_br, p_ap, crockets_per_side, col_name, gold_mat, scale=scl)

    return obj


def make_gothic_needle_pinnacle(name, base_pos, total_h, base_r, col_name, white_mat, gold_mat):
    """Slender octagonal Neo-Gothic pinnacle with molded shaft, miniature gablets, crocketed spire & finial."""
    cx, cy, cz = base_pos
    shaft_h = total_h * 0.45
    spire_h = total_h * 0.48
    fin_h = total_h * 0.12

    # White paneled shaft
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, segments=8, radius1=base_r * 1.15, radius2=base_r, depth=shaft_h,
        matrix=Matrix.Translation((0, 0, shaft_h * 0.5))
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_sh = bpy.data.meshes.new(name + "_Shaft")
    bm.to_mesh(m_sh)
    bm.free()
    o_sh = bpy.data.objects.new(name + "_Shaft", m_sh)
    o_sh.location = (cx, cy, cz)
    _link(o_sh, col_name)
    _set_mat(o_sh, white_mat)

    # Gilded octagonal spire + molded collar + stacked crocket knobs + finial
    bm_g = bmesh.new()
    # Base & mid collars
    bmesh.ops.create_cone(bm_g, cap_ends=True, segments=8, radius1=base_r * 1.32, radius2=base_r * 1.25, depth=0.07,
                          matrix=Matrix.Translation((0, 0, shaft_h)))
    # Slender spire cone
    bmesh.ops.create_cone(bm_g, cap_ends=True, segments=8, radius1=base_r * 1.05, radius2=base_r * 0.12, depth=spire_h,
                          matrix=Matrix.Translation((0, 0, shaft_h + spire_h * 0.5)))
    # Sculpted crocket buds along 4 corners of spire
    for lvl in range(5):
        f = (lvl + 0.5) / 5.5
        z_c = shaft_h + spire_h * f
        r_c = base_r * (1.05 * (1.0 - f) + 0.15 * f) * 1.12
        for k in range(4):
            a = math.radians(k * 90 + 45)
            m_b = Matrix.Translation((math.cos(a) * r_c, math.sin(a) * r_c, z_c)) @ Matrix.Diagonal((base_r * 0.38, base_r * 0.38, base_r * 0.45, 1.0))
            bmesh.ops.create_icosphere(bm_g, subdivisions=1, radius=1.0, matrix=m_b)
    # Finial bud & miniature cross
    z_top = shaft_h + spire_h
    bmesh.ops.create_icosphere(bm_g, subdivisions=1, radius=base_r * 0.45, matrix=Matrix.Translation((0, 0, z_top + fin_h * 0.3)))
    bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((0, 0, z_top + fin_h * 0.65)) @ Matrix.Diagonal((base_r * 0.28, base_r * 0.28, fin_h * 0.9, 1.0)))
    bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((0, 0, z_top + fin_h * 0.72)) @ Matrix.Diagonal((base_r * 1.15, base_r * 0.26, base_r * 0.28, 1.0)))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    m_g = bpy.data.meshes.new(name + "_Spire")
    bm_g.to_mesh(m_g)
    bm_g.free()
    o_g = bpy.data.objects.new(name + "_Spire", m_g)
    o_g.location = (cx, cy, cz)
    _link(o_g, col_name)
    _set_mat(o_g, gold_mat)
    return o_g


def make_fluted_column(name, base_pos, radius, height, flutes=12, col_name="07_Interior_Retablo_Capillas",
                       shaft_mat=None, cap_mat=None):
    """Classical fluted / spiral-ribbed liturgical column with molded Attic base & Corinthian capital."""
    cx, cy, cz = base_pos
    bm = bmesh.new()
    # Lathe profile with sinusoidal fluting around circumference
    n_z = 14
    n_th = flutes * 2
    rings = []
    for iz in range(n_z + 1):
        t = iz / float(n_z)
        z = t * height
        # Subtle classical entasis (slight swelling at 1/3 height, tapering toward top)
        r_prof = radius * (1.0 - 0.14 * (t ** 1.3) + 0.04 * math.sin(t * math.pi))
        if t < 0.08 or t > 0.92:
            flute_amp = 0.0
            r_prof *= 1.24 if (t < 0.04 or t > 0.96) else 1.12
        else:
            flute_amp = radius * 0.10
        ring = []
        for k in range(n_th):
            ang = 2.0 * math.pi * k / n_th
            r = r_prof + flute_amp * (1.0 if k % 2 == 0 else -1.0)
            ring.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, z)))
        rings.append(ring)
    for iz in range(n_z):
        for k in range(n_th):
            kn = (k + 1) % n_th
            bm.faces.new([rings[iz][k], rings[iz][kn], rings[iz + 1][kn], rings[iz + 1][k]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx, cy, cz)
    _link(obj, col_name)
    _set_mat(obj, shaft_mat)

    if cap_mat is not None:
        bm_c = bmesh.new()
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((0, 0, height + radius * 0.35)) @ Matrix.Diagonal((radius * 2.8, radius * 2.8, radius * 0.75, 1.0)))
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((0, 0, radius * 0.25)) @ Matrix.Diagonal((radius * 2.7, radius * 2.7, radius * 0.55, 1.0)))
        mc = bpy.data.meshes.new(name + "_CapBase")
        bm_c.to_mesh(mc)
        bm_c.free()
        oc = bpy.data.objects.new(name + "_CapBase", mc)
        oc.location = (cx, cy, cz)
        _link(oc, col_name)
        _set_mat(oc, cap_mat)
    return obj


# ---------------------------------------------------------------------------
# 3. LATHE-TURNED LITURGICAL OBJECTS (Baptismal Font, Balusters, Candlesticks)
# ---------------------------------------------------------------------------
def make_lathe_mesh(name, profile_rz, segs=24, col_name="07_Interior_Base", loc=(0, 0, 0), mat=None, smooth=True):
    """Revolve a list of (radius, z) profile points around local Z axis."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile_rz:
        rr = max(0.002, r)
        ring = [bm.verts.new((math.cos(2 * math.pi * k / segs) * rr, math.sin(2 * math.pi * k / segs) * rr, z)) for k in range(segs)]
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    _link(obj, col_name)
    _set_mat(obj, mat)
    return obj


def make_baptismal_font_with_water(name, loc, col_name, marble_mat, gold_mat, water_mat, scale=1.0):
    """Build a sculpted marble Baptismal / Holy Water Font with rippled procedural water surface (caustics caster!)."""
    s = scale
    # Sculpted Classical Marble Basin Profile (hollow bowl at top for real water!)
    profile = [
        (0.42 * s, 0.00 * s),
        (0.42 * s, 0.08 * s),
        (0.32 * s, 0.14 * s),
        (0.18 * s, 0.22 * s),
        (0.14 * s, 0.42 * s),
        (0.22 * s, 0.56 * s),
        (0.15 * s, 0.68 * s),
        (0.36 * s, 0.78 * s),
        (0.56 * s, 0.92 * s),
        (0.60 * s, 1.04 * s),
        (0.54 * s, 1.06 * s),
        (0.48 * s, 1.02 * s),
        (0.44 * s, 0.86 * s),
        (0.22 * s, 0.78 * s),
        (0.02 * s, 0.77 * s),
    ]
    basin = make_lathe_mesh(name + "_MarbleBasin", profile, segs=28, col_name=col_name, loc=loc, mat=marble_mat, smooth=True)
    # Cycles shadow caustics receiver on marble basin!
    basin.cycles.is_caustics_receiver = True

    # Gilded collar ring
    collar_prof = [
        (0.22 * s, 0.53 * s), (0.25 * s, 0.56 * s), (0.22 * s, 0.59 * s), (0.18 * s, 0.56 * s)
    ]
    make_lathe_mesh(name + "_GoldCollar", collar_prof, segs=24, col_name=col_name, loc=loc, mat=gold_mat, smooth=True)

    # Procedural Rippled Water Surface inside the basin (concentric capillary waves -> optical water caustics!)
    bm_w = bmesh.new()
    r_max = 0.485 * s
    n_rad = 14
    n_ang = 32
    z_water = 0.965 * s
    rings = []
    center_v = bm_w.verts.new((0.0, 0.0, z_water + 0.006 * s))
    for ir in range(1, n_rad + 1):
        rf = ir / float(n_rad)
        r = r_max * rf
        ring = []
        for ia in range(n_ang):
            ang = 2.0 * math.pi * ia / n_ang
            # Concentric + slight asymmetric capillary water ripple
            ripple = (
                math.sin(rf * 18.0) * 0.0045 * (1.0 - rf * 0.4)
                + math.sin(ang * 3.0 + rf * 9.0) * 0.0018
            ) * s
            ring.append(bm_w.verts.new((math.cos(ang) * r, math.sin(ang) * r, z_water + ripple)))
        rings.append(ring)
    # Center fan
    for ia in range(n_ang):
        ian = (ia + 1) % n_ang
        bm_w.faces.new([center_v, rings[0][ia], rings[0][ian]])
    for ir in range(len(rings) - 1):
        for ia in range(n_ang):
            ian = (ia + 1) % n_ang
            bm_w.faces.new([rings[ir][ia], rings[ir + 1][ia], rings[ir + 1][ian], rings[ir][ian]])
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    mw = bpy.data.meshes.new(name + "_WaterMesh")
    bm_w.to_mesh(mw)
    bm_w.free()
    for p in mw.polygons:
        p.use_smooth = True
    w_obj = bpy.data.objects.new(name + "_Water", mw)
    w_obj.location = loc
    _link(w_obj, col_name)
    _set_mat(w_obj, water_mat)
    # Enable physical Cycles refractive caustics casting on water!
    w_obj.cycles.is_caustics_caster = True
    return basin, w_obj


# ---------------------------------------------------------------------------
# 4. SCULPTED DRAPED SACRED STATUES (Archangel with Wings, Virgen, Saints)
# ---------------------------------------------------------------------------
def make_sculpted_statue(name, base_pos, height, col_name, robe_mat, cloak_mat, skin_mat, gold_mat,
                         has_wings=False, has_crown=False, facing_y=-1.0):
    """Sculpt a graceful classical draped sacred statue (robe folds, torso, arms, head, halo/crown, optional wings)."""
    cx, cy, cz = base_pos
    s = height / 1.65  # normalized to ~1.65m adult sacred figure

    # 1. Sculpted fluted-drapery flowing robe (lathe with sinusoidal vertical cloth folds!)
    bm = bmesh.new()
    n_z, n_th = 16, 20
    rings = []
    # Classical standing figure silhouette (base flare -> waist -> shoulders)
    prof = [
        (0.00, 0.25), (0.08, 0.24), (0.22, 0.22), (0.38, 0.19), (0.52, 0.16),
        (0.62, 0.135), (0.72, 0.17), (0.80, 0.21), (0.86, 0.16), (0.90, 0.08),
    ]
    for iz in range(n_z + 1):
        t = iz / float(n_z)
        # Interpolate radius from profile
        r_base = prof[-1][1]
        for j in range(len(prof) - 1):
            if prof[j][0] <= t <= prof[j + 1][0]:
                lt = (t - prof[j][0]) / max(1e-5, prof[j + 1][0] - prof[j][0])
                r_base = prof[j][1] * (1.0 - lt) + prof[j + 1][1] * lt
                break
        z = t * height * 0.84
        fold_amp = (0.018 * (1.0 - t * 0.6)) * s
        ring = []
        for k in range(n_th):
            ang = 2.0 * math.pi * k / n_th
            r = (r_base * s) + fold_amp * math.sin(ang * 7.0 + t * 3.0)
            # Slightly narrower front-to-back like a real human torso
            rx = r * 1.08
            ry = r * 0.78
            ring.append(bm.verts.new((math.cos(ang) * rx, math.sin(ang) * ry, z)))
        rings.append(ring)
    for iz in range(n_z):
        for k in range(n_th):
            kn = (k + 1) % n_th
            bm.faces.new([rings[iz][k], rings[iz][kn], rings[iz + 1][kn], rings[iz + 1][k]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_robe = bpy.data.meshes.new(name + "_Robe")
    bm.to_mesh(m_robe)
    bm.free()
    for p in m_robe.polygons:
        p.use_smooth = True
    o_robe = bpy.data.objects.new(name + "_Robe", m_robe)
    o_robe.location = (cx, cy, cz)
    _link(o_robe, col_name)
    _set_mat(o_robe, robe_mat)

    # 2. Diagonal flowing Baroque cloak/sash & draped sleeves
    bm_c = bmesh.new()
    for sgn in (-1, 1):
        m_arm = (
            Matrix.Translation((sgn * 0.16 * s, facing_y * 0.08 * s, height * 0.66))
            @ Matrix.Rotation(math.radians(sgn * -24), 4, "Y")
            @ Matrix.Rotation(math.radians(facing_y * 28), 4, "X")
            @ Matrix.Diagonal((0.065 * s, 0.075 * s, 0.28 * s, 1.0))
        )
        bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=1.0, matrix=m_arm)
    # Sculpted cloud pedestal base
    for ox, oy, rad in [(-0.18, 0.02, 0.13), (0.0, -0.05, 0.15), (0.18, 0.02, 0.13), (0.0, 0.08, 0.12)]:
        bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=rad * s, matrix=Matrix.Translation((ox * s, oy * s, 0.06 * s)) @ Matrix.Diagonal((1.0, 0.85, 0.55, 1.0)))
    m_cl = bpy.data.meshes.new(name + "_Cloak")
    bm_c.to_mesh(m_cl)
    bm_c.free()
    for p in m_cl.polygons:
        p.use_smooth = True
    o_cl = bpy.data.objects.new(name + "_Cloak", m_cl)
    o_cl.location = (cx, cy, cz)
    _link(o_cl, col_name)
    _set_mat(o_cl, cloak_mat)

    # 3. Sculpted Head & Neck
    bm_h = bmesh.new()
    bmesh.ops.create_icosphere(bm_h, subdivisions=2, radius=0.095 * s,
                               matrix=Matrix.Translation((0, 0, height * 0.90)) @ Matrix.Diagonal((0.88, 0.95, 1.12, 1.0)))
    mh = bpy.data.meshes.new(name + "_Head")
    bm_h.to_mesh(mh)
    bm_h.free()
    for p in mh.polygons:
        p.use_smooth = True
    oh = bpy.data.objects.new(name + "_Head", mh)
    oh.location = (cx, cy, cz)
    _link(oh, col_name)
    _set_mat(oh, skin_mat)

    # 4. Golden Halo / Radiant Crown
    bm_g = bmesh.new()
    if has_crown:
        bmesh.ops.create_cone(bm_g, cap_ends=True, segments=12, radius1=0.09 * s, radius2=0.125 * s, depth=0.11 * s,
                              matrix=Matrix.Translation((0, 0, height * 0.99)))
    # Radiant thin halo disc behind head
    bmesh.ops.create_cone(bm_g, cap_ends=True, segments=20, radius1=0.19 * s, radius2=0.19 * s, depth=0.015 * s,
                          matrix=Matrix.Translation((0, -facing_y * 0.08 * s, height * 0.92)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    mg = bpy.data.meshes.new(name + "_HaloCrown")
    bm_g.to_mesh(mg)
    bm_g.free()
    og = bpy.data.objects.new(name + "_HaloCrown", mg)
    og.location = (cx, cy, cz)
    _link(og, col_name)
    _set_mat(og, gold_mat)

    # 5. Optional Sculpted Feathered Angel Wings (for the Central Archangel in I26!)
    if has_wings:
        bm_w = bmesh.new()
        for sgn in (-1, 1):
            # Layered graceful sweeping wing blades
            for layer in range(5):
                f = layer / 4.0
                wx = sgn * (0.16 + f * 0.24) * s
                wz = height * (0.76 + 0.10 * math.sin(f * math.pi) - f * 0.14)
                wy = -facing_y * (0.12 + f * 0.05) * s
                ang_y = sgn * math.radians(18 + f * 34)
                ang_z = -sgn * math.radians(20)
                m_f = (
                    Matrix.Translation((wx, wy, wz))
                    @ Matrix.Rotation(ang_z, 4, "Z")
                    @ Matrix.Rotation(ang_y, 4, "Y")
                    @ Matrix.Diagonal((0.09 * s, 0.025 * s, (0.42 - f * 0.10) * s, 1.0))
                )
                bmesh.ops.create_icosphere(bm_w, subdivisions=2, radius=1.0, matrix=m_f)
        mw = bpy.data.meshes.new(name + "_Wings")
        bm_w.to_mesh(mw)
        bm_w.free()
        for p in mw.polygons:
            p.use_smooth = True
        ow = bpy.data.objects.new(name + "_Wings", mw)
        ow.location = (cx, cy, cz)
        _link(ow, col_name)
        _set_mat(ow, skin_mat)


# ---------------------------------------------------------------------------
# 5. BAROQUE SCROLL WING & DIAMOND FRIEZE FOR CARVED WOOD EAST RETABLO (I19)
# ---------------------------------------------------------------------------
def make_baroque_scroll_wing(name, origin, side_y_sgn, width_y, height_z, thick_x, col_name, wood_mat):
    """Curved Baroque volute scroll wing with central carved rosette (exact silhouette of I19 East Chapel retablo!)."""
    ox, oy, oz = origin
    bm = bmesh.new()
    segs = 14
    # Sweeping curved scroll outer silhouette from bottom-out -> top-in
    f_pts = []
    b_pts = []
    # Inner vertical edge (y=0) + bottom edge + curved S-scroll outer edge
    outline = [(0.0, 0.0), (side_y_sgn * width_y, 0.0)]
    for i in range(segs + 1):
        t = i / float(segs)
        # S-scroll curve narrowing gracefully as it rises
        y = side_y_sgn * width_y * ((1.0 - t) ** 0.85 + 0.12 * math.sin(t * math.pi * 2.0) * (1.0 - t * 0.5))
        z = height_z * t
        outline.append((y, z))
    outline.append((0.0, height_z))

    hx = thick_x * 0.5
    for (y, z) in outline:
        f_pts.append(bm.verts.new((-hx, y, z)))
        b_pts.append(bm.verts.new(( hx, y, z)))
    bm.faces.new(f_pts if side_y_sgn > 0 else f_pts[::-1])
    bm.faces.new(b_pts[::-1] if side_y_sgn > 0 else b_pts)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        if side_y_sgn > 0:
            bm.faces.new([f_pts[i], b_pts[i], b_pts[j], f_pts[j]])
        else:
            bm.faces.new([f_pts[j], b_pts[j], b_pts[i], f_pts[i]])

    # Sculpted circular carved wood rosette medallion in lower wing (clearly visible in I19!)
    m_ros = (
        Matrix.Translation((-hx - 0.025, side_y_sgn * width_y * 0.44, height_z * 0.28))
        @ Matrix.Rotation(math.radians(90), 4, "Y")
    )
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=min(width_y, height_z) * 0.24, radius2=min(width_y, height_z) * 0.14, depth=0.06, matrix=m_ros)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (ox, oy, oz)
    _link(obj, col_name)
    _set_mat(obj, wood_mat)
    return obj
