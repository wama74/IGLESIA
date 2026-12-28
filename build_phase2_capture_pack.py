"""
Generates the targeted Phase-2 Hyperrealism Detail Capture Pack ZIP
(`iglesia_capture_pack_fase2_hiperrealismo.zip`) 100% compatible with the
companion guided AR capture Web App (`schema_version 1.2.0`).

Based on our quantitative + visual audit of the 59 captures in `capturas_iglesia_retorno`:
  - Recovers missing shot I22 (Choir Loft / rear stained glass) and failed exterior shots
    (E01 pointed at sidewalk, E12 pointed at Hotel Ciudad de Piñas, E13 obstructed by fence/tree).
  - Captures clean, unobstructed macro heritage geometry around the Altar, Retablo Mayor,
    Ambón, Presbytery Side Chapels (blocked by seasonal Christmas trees & Nativity in Phase 1).
  - Captures missing interior architectural elements: Baptismal Font (water caustics),
    2 East Presbytery stained glass windows, East Chapel curved apse mural & carved diamond/volute
    woodwork, East aisle confessionals/shrines, remaining 2 Sacraments stained glass windows,
    and orthogonal PBR material swatches (Vía Crucis relief, mahogany grain, diagonal marble).

Run via Blender 5.2:
  blender --background --factory-startup --python C:\wama\IGLESIA_FF\build_phase2_capture_pack.py
"""
import json
import math
import os
import shutil
import sys
import zipfile

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
BLEND_PATH = os.path.join(PROJECT_DIR, "iglesia_3d.blend")
PACK_DIR = os.path.join(PROJECT_DIR, "webapp_pack_fase2")
ZIP_OUT = os.path.join(PROJECT_DIR, "iglesia_capture_pack_fase2_hiperrealismo.zip")
RAW_MANIFEST = os.path.join(PACK_DIR, "_manifest_raw.json")

for sub in ("renders", "overlays"):
    os.makedirs(os.path.join(PACK_DIR, sub), exist_ok=True)

# Exact 24 Phase-2 Hyperrealism Detail Shots
# (id, zone, group, priority, title, instructions_es, pos_xyz, tgt_xyz, lens_mm, zoom_label, landmarks_3d)
SHOTS_PHASE2 = [
    # --- GRUPO 1: ALTAR Y RETABLO MAYOR (SIN OBSTRUCCIÓN NAVIDEÑA) ---
    ("H01", "interior", "fase2_altar_retablo_macros", "critica",
     "Altar Mayor Frontal Limpio (Sin Belén — Escudo AM y Baldosa)",
     "Recto frente a la mesa del altar a ~2.8 m (sin decoración navideña). Encaja las 4 columnas acanaladas, baldosa verde celadón, corona y monograma dorado AM.",
     (9.60, 44.10, 1.85), (9.60, 46.80, 1.50), 36.0, "1x",
     [("altar_izq", (8.4, 46.4, 1.4)), ("altar_centro_am", (9.6, 46.3, 1.45)), ("altar_der", (10.8, 46.4, 1.4)), ("mensa", (9.6, 46.3, 1.98))]),

    ("H02", "interior", "fase2_altar_retablo_macros", "critica",
     "Predela del Retablo Mayor, Arcos Lobulados y Sede Presidencial",
     "Sobre el presbiterio a ~3.8 m recto a la base del retablo: captura la arquería gótica lobulada dorada, los 2 querubines centrales, cornisas con dentículos y la sede carmesí.",
     (9.60, 48.50, 2.35), (9.60, 52.35, 2.55), 34.0, "1x",
     [("sede_centro", (9.6, 51.8, 1.85)), ("querubines", (9.6, 52.1, 2.75)), ("cornisa_predela", (9.6, 52.0, 3.68)), ("puerta_sac_izq", (6.1, 52.4, 2.0))]),

    ("H03", "interior", "fase2_altar_retablo_macros", "critica",
     "Macro Hornacina Central — Arcángel, Arco Lobulado y Brocado",
     "Acercamiento en contrapicado ligero al nicho central del retablo: captura el arco gótico con 7 lóbulos dorados, frondas del gablete, columnas acanaladas, alas del Arcángel y brocado rojo.",
     (9.60, 48.30, 3.30), (9.60, 52.30, 5.25), 42.0, "1.5x",
     [("arcangel", (9.6, 52.0, 4.9)), ("arco_central", (9.6, 52.05, 6.2)), ("col_izq", (8.64, 52.0, 5.0)), ("col_der", (10.56, 52.0, 5.0))]),

    ("H04", "interior", "fase2_altar_retablo_macros", "critica",
     "Macro Baldaquín Superior — Virgen de la Merced, Aguja y Ángeles",
     "Mirando hacia el remate superior del retablo: captura el baldaquín abierto con columnas, medallones laterales, Virgen de la Merced coronada, gablete calado con frondas y cruz superior.",
     (9.60, 46.80, 3.20), (9.60, 52.30, 8.55), 42.0, "1.5x",
     [("virgen_merced", (9.6, 52.2, 7.9)), ("gablete_corona", (9.6, 52.0, 9.6)), ("cruz_remate", (9.6, 52.0, 10.5)), ("angel_izq", (7.2, 53.1, 8.6))]),

    ("H05", "interior", "fase2_altar_retablo_macros", "alta",
     "Macro Ala Izquierda del Retablo y Puerta Sacristía Oeste",
     "Frente al costado izquierdo del retablo: captura hornacina de la Dolorosa, gablete calado, agujas octogonales y puerta de madera de sacristía izquierda sin árboles.",
     (7.40, 48.00, 2.55), (7.30, 52.35, 4.95), 34.0, "1x",
     [("estatua_izq", (7.48, 52.0, 4.8)), ("gablete_izq", (7.48, 52.0, 7.4)), ("puerta_izq", (6.12, 52.5, 2.2))]),

    ("H06", "interior", "fase2_altar_retablo_macros", "alta",
     "Macro Ambón (Púlpito) y Ala Derecha del Retablo",
     "Desde el borde derecho de las gradas: captura el ambón tallado completo (sin telas) en primer plano y detrás el ala derecha del retablo con San José y puerta derecha.",
     (12.30, 41.80, 1.85), (12.10, 47.50, 2.65), 32.0, "1x",
     [("ambon", (12.45, 44.3, 1.75)), ("estatua_der", (11.72, 52.0, 4.8)), ("puerta_der", (13.08, 52.5, 2.2))]),

    ("H07", "interior", "fase2_altar_retablo_macros", "alta",
     "Capilla Presbiterio Izquierda Limpia (Comulgatorio, Sagrario y Mural)",
     "Centrado frente al arco de la capilla izquierda (sin árboles): captura los balaustres torneados, velario, sagrario dorado con cúpula y el mural mosaico completo.",
     (2.48, 45.20, 1.75), (2.48, 52.80, 2.65), 26.0, "1x",
     [("comulgatorio", (2.48, 49.4, 1.35)), ("sagrario", (2.48, 52.4, 1.95)), ("mural_izq", (2.48, 53.1, 3.6))]),

    ("H08", "interior", "fase2_altar_retablo_macros", "critica",
     "Capilla Presbiterio Derecha Limpia — Tríptico Calvario y Frontal",
     "Frente a la capilla derecha (sin árboles ni escaleras): captura el tríptico gótico dorado del Calvario, los 5 arcos dorados del frontal del altar y el Cirio Pascual.",
     (16.75, 45.20, 1.75), (16.75, 52.60, 2.55), 26.0, "1x",
     [("crucifijo", (16.75, 52.4, 3.2)), ("frontal_arcos", (16.75, 51.8, 1.05)), ("cirio_pascual", (18.2, 47.6, 1.5))]),

    # --- GRUPO 2: ZONAS ALEDAÑAS FALTANTES, CAPILLA ESTE Y AGUA/CÁUSTICAS ---
    ("H09", "interior", "fase2_capillas_entorno_agua", "critica",
     "Macro Pila Bautismal de Mármol (Perfil Torneado y Agua)",
     "Acercamiento en picado medio (~2.2 m) a la pila bautismal junto a la Capilla Este: captura molduras del mármol, pila interior con agua, reflejos y piso circundante.",
     (16.20, 38.40, 1.75), (18.15, 40.27, 0.88), 36.0, "1x",
     [("pila_borde", (18.15, 40.27, 1.05)), ("pila_agua", (18.15, 40.27, 0.96)), ("pila_base", (18.15, 40.27, 0.10))]),

    ("H10", "interior", "fase2_capillas_entorno_agua", "alta",
     "Ábside y Bóveda Capilla Lateral Este (Mural Celeste y Cupulín)",
     "Dentro de la Capilla Este mirando ligeramente hacia arriba al ábside curvo: captura el mural celeste de la media cúpula del ábside, nervios dorados y cupulín central.",
     (21.50, 40.27, 1.75), (27.60, 40.27, 4.40), 20.0, "0.5x",
     [("cupulin", (22.03, 40.27, 5.86)), ("abside_cielo", (27.8, 40.27, 4.9)), ("retablo_cima", (27.4, 40.27, 4.7))]),

    ("H11", "interior", "fase2_capillas_entorno_agua", "critica",
     "Macro Tallado Madera Capilla Este (Rombos, Volutas y Virgen)",
     "Acercamiento recto a ~2.6 m al retablo tallado de madera caoba en la Capilla Este: captura la arquería gótica inferior, el friso de rombos, las volutas laterales con rosetas y el marco dorado.",
     (24.60, 40.27, 2.05), (27.55, 40.27, 2.55), 34.0, "1x",
     [("arcos_madera", (26.9, 40.27, 0.9)), ("friso_rombos", (27.3, 40.27, 1.44)), ("icono_virgen", (27.4, 40.27, 2.82)), ("voluta_izq", (27.5, 41.5, 2.6))]),

    ("H12", "interior", "fase2_capillas_entorno_agua", "alta",
     "Vitrales del Costado Este (Transepto y Presbiterio Derecho)",
     "Frente a los vitrales escalonados del muro Este junto al Calvario (~4.2 m): extrae la iconografía real y el derrame celeste de las ventanas del lado derecho.",
     (15.10, 48.20, 1.75), (19.05, 48.40, 3.65), 24.0, "1x",
     [("vitral_este_1", (19.0, 45.93, 3.65)), ("vitral_este_2", (19.0, 51.05, 3.65))]),

    ("H13", "interior", "fase2_capillas_entorno_agua", "media",
     "Nave Lateral Este — Confesionarios, Cuadros y Muro Derecho",
     "Diagonal a lo largo del muro Este (tramo medio): captura confesionarios tallados de madera, cuadros religiosos enmarcados, pilastras y mobiliario lateral.",
     (15.00, 14.50, 1.70), (19.00, 25.40, 2.25), 24.0, "1x",
     [("confesionario", (18.5, 15.65, 1.4)), ("cuadro_este", (19.0, 20.55, 2.85)), ("confesionario_2", (18.5, 25.43, 1.4))]),

    ("H14", "interior", "fase2_capillas_entorno_agua", "critica",
     "Coro Alto (Retoma I22 Faltante) — Balaustrada y Vitral Interior",
     "Subiendo al coro (N=+4.6 m), desde el borde norte mirando hacia la fachada Sur: captura piso del coro, balaustrada, cara interior del vitral triangular de la rosa y cubierta.",
     (9.60, 7.60, 6.10), (9.60, 0.50, 9.50), 20.0, "0.5x",
     [("vitral_tri_int", (9.6, 0.68, 10.4)), ("pico_vitral", (9.6, 0.68, 12.5)), ("baranda_coro", (9.6, 8.2, 5.5))]),

    # --- GRUPO 3: MACROS ORTOGONALES PBR (NORMAL / ROUGHNESS / ALBEDO) ---
    ("H15", "interior", "fase2_texturas_pbr_macros", "alta",
     "Macro PBR Estación del Vía Crucis (Talla en Relieve)",
     "Acercamiento recto (~1.8 m) a una estación del Vía Crucis en una columna: captura el marco tallado, relieve escultórico y grano de la madera para textura/normal map.",
     (7.10, 23.00, 3.65), (5.38, 23.00, 4.45), 50.0, "2x",
     [("viacrucis_centro", (5.40, 23.00, 4.45))]),

    ("H16", "interior", "fase2_texturas_pbr_macros", "alta",
     "Macro PBR Madera Caoba Barnizada y Zócalo de Columna",
     "Perpendicular a ~2.0 m de una columna del eje B: captura la veta natural, brillo especular del barniz, encuentro con el zócalo de mármol y pintura crema del arco.",
     (7.20, 18.08, 1.55), (5.25, 18.08, 1.55), 40.0, "1.5x",
     [("veta_caoba", (5.25, 18.08, 1.9)), ("zocalo_marmol", (5.25, 18.08, 0.18))]),

    ("H17", "interior", "fase2_texturas_pbr_macros", "alta",
     "Macro PBR Piso de Mármol Diagonal y Cenefa Oscura",
     "Desde el pasillo mirando en picado (~45°) a un tramo sin alfombra: captura textura real de las vetas del mármol diagonal, juntas y franja oscura lateral.",
     (9.60, 12.00, 1.70), (9.60, 13.80, 0.02), 36.0, "1x",
     [("cenefa_izq", (8.38, 13.6, 0.02)), ("marmol_centro", (9.60, 13.6, 0.02)), ("cenefa_der", (10.82, 13.6, 0.02))]),

    ("H18", "interior", "fase2_texturas_pbr_macros", "media",
     "Macro Pilas de Agua Bendita y Vestíbulo de Ingreso (Nártex)",
     "Recién ingresado al templo mirando hacia las pilas de agua bendita junto al portón principal y el cielo raso artesonado bajo el coro.",
     (9.60, 5.40, 1.65), (7.35, 2.15, 1.05), 28.0, "1x",
     [("pila_agua_bendita", (7.35, 2.15, 0.72)), ("vigas_coro", (8.5, 4.5, 4.24))]),

    ("H19", "exterior", "fase2_texturas_pbr_macros", "alta",
     "Macro Puerta Principal Forjada Cerrada (Arte Completo)",
     "Exterior recto a ~3.6 m de la puerta central (idealmente con hojas cerradas): captura el diseño completo del hierro forjado, medallones plateados y travesaño de la paloma.",
     (9.60, -3.60, 2.10), (9.60, 0.20, 2.35), 32.0, "1x",
     [("travesano_paloma", (9.6, 0.18, 4.25)), ("hoja_izq", (8.75, 0.25, 2.0)), ("hoja_der", (10.45, 0.25, 2.0))]),

    ("H20", "interior", "fase2_texturas_pbr_macros", "alta",
     "Vitrales Oeste Faltantes (Ventanas 2 y 5 — Completar 7 Sacramentos)",
     "Recto frente al segundo vitral lateral izquierdo (Y=20.96 m) y quinto vitral (Y=35.71 m) para completar la colección real de todos los Sacramentos.",
     (4.80, 20.96, 1.65), (0.25, 20.96, 3.65), 32.0, "1x",
     [("vitral_v2_centro", (0.25, 20.96, 3.65)), ("vitral_v2_cima", (0.25, 20.96, 5.20))]),

    # --- GRUPO 4: RETOMAS EXTERIORES QUE FALLARON EN FASE 1 ---
    ("H21", "exterior", "fase2_exterior_correcciones", "critica",
     "Retoma E01 — Fachada Principal Completa (Encuadre Limpio)",
     "En Fase 1 E01 salió apuntando al piso. Desde la plaza frente al eje central (~26 m), encuadra en horizontal la torre con cruz a la izquierda, el frontón con vitral al centro y las 3 puertas.",
     (9.60, -27.50, 1.40), (8.20, 1.00, 14.50), 24.0, "1x",
     [("cruz_torre", (2.65, 2.65, 34.8)), ("reloj", (2.65, 1.2, 27.1)), ("vitral_fronton", (9.6, 0.0, 10.5)), ("puerta_central", (9.6, 0.0, 2.3))]),

    ("H22", "exterior", "fase2_exterior_correcciones", "critica",
     "Retoma E12 — Fachada Posterior Real del Templo (Muro Norte)",
     "En Fase 1 E12 apuntó al Hotel Ciudad de Piñas. Ubícate detrás de la iglesia mirando HACIA el muro Norte del templo: encuadra los 3 grupos de ventanas superiores y 2 ventanas inferiores.",
     (9.60, 75.50, -1.60), (9.60, 59.04, 5.50), 24.0, "1x",
     [("ventanas_post_centro", (9.6, 59.1, 7.65)), ("cornisa_post", (9.6, 59.15, 11.35))]),

    ("H23", "exterior", "fase2_exterior_correcciones", "alta",
     "Retoma E13 — Capilla Este y Ábside Semicircular sin Obstrucción",
     "En el costado Este más cerca de la reja/calle (~16 m) elevando la cámara para evitar obstrucción del árbol y la verja: captura el ábside curvo, remate turquesa y bóvedas.",
     (39.00, 40.27, 1.20), (26.50, 40.27, 5.20), 24.0, "1x",
     [("abside_este", (30.5, 40.27, 4.0)), ("cupulin_este", (22.03, 40.27, 8.5)), ("cupula_mayor", (9.59, 40.27, 18.5))]),

    ("H24", "exterior", "fase2_exterior_correcciones", "alta",
     "Detalle Cúpula Principal, Tambor y Mosaico Turquesa (Sin Cables)",
     "Desde el lado Oeste/Suroeste con zoom 2x apuntando limpio por encima de los cables eléctricos hacia la cúpula octogonal, nervios blancos, tambor y linterna.",
     (-14.50, 32.00, 1.60), (9.59, 40.27, 16.80), 48.0, "2x",
     [("linterna_cruz", (9.59, 40.27, 23.6)), ("cupula_centro", (9.59, 40.27, 18.0)), ("tambor_ventana", (7.0, 40.27, 13.5))]),
]


def render_blender_phase():
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene

    vol_obj = bpy.data.objects.get("Interior_Atmosphere_Volume")
    if vol_obj:
        vol_obj.hide_render = True

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_ridge_factor = 0.85
    scene.display.shading.cavity_valley_factor = 0.85
    scene.display.shading.show_backface_culling = False
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 86

    col_cam = bpy.data.collections.new("09_Camaras_Fase2_Hiperrealismo")
    scene.collection.children.link(col_cam)

    manifest_shots = []
    for (sid, zone, grp, prio, title, instr, pos, tgt, lens_mm, zoom_lbl, lms_3d) in SHOTS_PHASE2:
        cam_name = f"Cam_Foto_{sid}"
        cdata = bpy.data.cameras.new(cam_name)
        cdata.sensor_width = 36.0
        cdata.lens = lens_mm
        cdata.clip_start = 0.15
        cdata.clip_end = 500.0
        cobj = bpy.data.objects.new(cam_name, cdata)
        col_cam.objects.link(cobj)

        p_v, t_v = Vector(pos), Vector(tgt)
        d_v = t_v - p_v
        cobj.location = p_v
        cobj.rotation_euler = d_v.to_track_quat("-Z", "Y").to_euler()
        scene.camera = cobj
        bpy.context.view_layer.update()

        ref_rel = f"renders/{sid}.jpg"
        ref_abs = os.path.join(PACK_DIR, ref_rel)
        scene.render.filepath = ref_abs
        bpy.ops.render.render(write_still=True)

        lms_2d = []
        for lm_id, lm_xyz in lms_3d:
            co_ndc = world_to_camera_view(scene, cobj, Vector(lm_xyz))
            u = float(co_ndc.x)
            v = float(1.0 - co_ndc.y)
            if 0.02 <= u <= 0.98 and 0.02 <= v <= 0.98 and co_ndc.z > 0.1:
                lms_2d.append({"id": lm_id, "u": round(u, 4), "v": round(v, 4), "world_m": {"x": lm_xyz[0], "y": lm_xyz[1], "z": lm_xyz[2]}})

        horiz = math.hypot(d_v.x, d_v.y)
        yaw_deg = (math.degrees(math.atan2(d_v.x, d_v.y)) + 360.0) % 360.0
        pitch_deg = math.degrees(math.atan2(d_v.z, max(1e-5, horiz)))
        hfov = 2.0 * math.degrees(math.atan(18.0 / lens_mm))
        vfov = 2.0 * math.degrees(math.atan(13.5 / lens_mm))

        manifest_shots.append({
            "id": sid,
            "blender_camera_name": cam_name,
            "zone": zone,
            "group": grp,
            "priority": prio,
            "title": title,
            "instructions_es": instr,
            "assets": {
                "reference_render": ref_rel,
                "transparent_edge_overlay": f"overlays/{sid}_overlay.png",
                "alignment_edge_mask_240x180": f"overlays/{sid}_edgemask_240x180.png",
            },
            "position_local_m": {"x": pos[0], "y": pos[1], "z": pos[2]},
            "target_local_m": {"x": tgt[0], "y": tgt[1], "z": tgt[2]},
            "distance_to_target_m": round(d_v.length, 2),
            "orientation_local_deg": {"yaw_from_church_north": round(yaw_deg, 2), "pitch": round(pitch_deg, 2), "roll": 0.0},
            "optics": {
                "focal_length_35mm_eq": lens_mm,
                "hfov_deg": round(hfov, 2),
                "vfov_deg": round(vfov, 2),
                "phone_zoom_label": zoom_lbl,
                "aspect_ratio": "4:3",
            },
            "guidance": {
                "use_gps": (zone == "exterior"),
                "gps_acceptance_radius_m": 5.0 if zone == "exterior" else 0.0,
                "min_alignment_score_pct": 70,
            },
            "landmarks_2d": lms_2d,
        })

    with open(RAW_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest_shots, f, indent=2, ensure_ascii=False)
    print(f"Blender rendered {len(manifest_shots)} Phase-2 guide views.")


def package_python_phase():
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
    from PIL import Image, ImageDraw, ImageFont, ImageFilter

    def sobel_edges(img_rgb):
        arr = img_rgb.astype(np.float32) / 255.0
        mag_max = np.zeros(arr.shape[:2], dtype=np.float32)
        for c in range(3):
            ch = arr[:, :, c]
            p = np.pad(ch, 1, mode="edge")
            gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
            gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
            mag_max = np.maximum(mag_max, np.hypot(gx, gy))
        return mag_max

    def get_font(size):
        for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"]:
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()

    with open(RAW_MANIFEST, encoding="utf-8") as f:
        manifest_shots = json.load(f)

    for s in manifest_shots:
        sid = s["id"]
        zone = s["zone"]
        ref_abs = os.path.join(PACK_DIR, s["assets"]["reference_render"])
        im = Image.open(ref_abs).convert("RGB")
        mag = sobel_edges(np.array(im.filter(ImageFilter.GaussianBlur(radius=0.7))))
        thresh = 0.12 if zone == "exterior" else 0.09
        norm = np.clip((mag - thresh) / 0.42, 0.0, 1.0)
        alpha = np.clip((norm ** 0.72) * 255.0, 0, 255).astype(np.uint8)
        h, w = alpha.shape
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        if zone == "exterior":
            rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = 56, 235, 255
        else:
            rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = 255, 200, 60
        rgba[:, :, 3] = alpha
        ov_img = Image.fromarray(rgba, mode="RGBA")
        draw = ImageDraw.Draw(ov_img)
        cx_i, cy_i = w // 2, h // 2
        draw.line([cx_i - 24, cy_i, cx_i - 8, cy_i], fill=(255, 255, 255, 140), width=2)
        draw.line([cx_i + 8, cy_i, cx_i + 24, cy_i], fill=(255, 255, 255, 140), width=2)
        draw.line([cx_i, cy_i - 24, cx_i, cy_i - 8], fill=(255, 255, 255, 140), width=2)
        draw.line([cx_i, cy_i + 8, cx_i, cy_i + 24], fill=(255, 255, 255, 140), width=2)
        for lm in s["landmarks_2d"]:
            lx, ly = int(lm["u"] * w), int(lm["v"] * h)
            draw.ellipse([lx - 11, ly - 11, lx + 11, ly + 11], outline=(255, 80, 120, 230), width=3)
            draw.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=(255, 255, 255, 240))
        ov_img.save(os.path.join(PACK_DIR, s["assets"]["transparent_edge_overlay"]), optimize=True)
        Image.fromarray((alpha > 60).astype(np.uint8) * 255, mode="L").resize((240, 180), Image.Resampling.BILINEAR).save(
            os.path.join(PACK_DIR, s["assets"]["alignment_edge_mask_240x180"]), optimize=True
        )

    manifest = {
        "schema_version": "1.2.0",
        "project": "IGLESIA_FF_Fase2_Hiperrealismo_24Shots",
        "total_shots": len(manifest_shots),
        "counts": {
            "exterior": sum(1 for s in manifest_shots if s["zone"] == "exterior"),
            "interior": sum(1 for s in manifest_shots if s["zone"] == "interior"),
        },
        "groups": [
            {"id": "fase2_altar_retablo_macros",  "label": "Altar Mayor, Retablo y Capillas Presbiterio (Sin Obstrucción)"},
            {"id": "fase2_capillas_entorno_agua", "label": "Pila Bautismal, Capilla Este, Vitrales Este y Coro (I22)"},
            {"id": "fase2_texturas_pbr_macros",   "label": "Macros Ortogonales PBR (Vía Crucis, Caoba, Mármol, Puerta)"},
            {"id": "fase2_exterior_correcciones", "label": "Retomas Exteriores Corregidas (E01, E12, E13 y Cúpula)"},
        ],
        "render_resolution": {"width": 1024, "height": 768, "aspect_ratio": "4:3"},
        "coordinate_system": {
            "units": "meters",
            "origin_description": "Intersección Eje A (muro Oeste) y Eje 14 (fachada frontal Sur), Z=0 en piso nave (N=+-0.00)",
            "axes": "+X = Este (derecha mirando al altar), +Y = Norte iglesia (hacia el altar), +Z = Arriba",
            "church_dimensions_m": {"width_x": 19.27, "length_y": 59.04, "tower_height_z": 36.14},
            "gps_calibration_required": {
                "origin_lat": -3.6805090454127605,
                "origin_lng": -79.68290443642651,
                "church_north_bearing_deg": 281.4,
                "note": "Pre-calibrado automáticamente con las coordenadas reales de tu captura Fase 1 (Iglesia Matriz de Piñas)."
            },
        },
        "global_capture_rules": {
            "orientation_lock": "landscape",
            "default_overlay_opacity": 0.45,
            "default_overlay_mode": "wireframe_edges",
            "steady_hold_ms": 650,
            "heading_tolerance_deg": 9.0,
            "pitch_tolerance_deg": 7.0,
            "roll_tolerance_deg": 4.0,
            "edge_matching_method": "sobel_dilated_iou_with_orientation_gate",
        },
        "shots": manifest_shots,
    }

    for mname in ("manifest.json", "shots_manifest.json"):
        with open(os.path.join(PACK_DIR, mname), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)

    cols, rows, tw, th = 4, 6, 420, 340
    canvas = Image.new("RGB", (cols * tw, rows * th + 64), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_hdr, f_lbl, f_sub = get_font(22), get_font(15), get_font(12)
    draw.text((20, 18), "PAQUETE FASE 2 HIPERREALISMO (24 Tomas: H01-H24) — Iglesia Matriz de Piñas", fill=(248, 250, 252), font=f_hdr)
    for idx, s in enumerate(manifest_shots):
        r, c = divmod(idx, cols)
        x0, y0 = c * tw + 8, r * th + 64 + 6
        im = Image.open(os.path.join(PACK_DIR, s["assets"]["reference_render"])).convert("RGB")
        im.thumbnail((tw - 16, th - 48), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0, y0))
        badge_col = (56, 189, 248) if s["zone"] == "exterior" else (251, 191, 36)
        draw.rectangle([x0, y0, x0 + 62, y0 + 24], fill=badge_col)
        draw.text((x0 + 10, y0 + 4), s["id"], fill=(15, 23, 42), font=f_lbl)
        draw.text((x0, y0 + im.height + 4), s["title"][:52], fill=(226, 232, 240), font=f_sub)
    canvas.save(os.path.join(PACK_DIR, "Guia_Fase2_H01_H24.jpg"), quality=90)

    fig, ax = plt.subplots(figsize=(11, 14), dpi=150)
    fig.patch.set_facecolor("#0f172a"); ax.set_facecolor("#0f172a")
    ax.add_patch(patches.Rectangle((0, 0), 19.27, 59.04, facecolor="#1e293b", edgecolor="#94a3b8", lw=2.0, zorder=1))
    ax.add_patch(patches.Rectangle((4.95, 0), 9.29, 53.40, facecolor="#273549", edgecolor="#64748b", lw=1.2, ls="--", zorder=2))
    ax.add_patch(patches.Rectangle((0, 0), 5.30, 5.30, facecolor="#334155", edgecolor="#f8fafc", lw=2.0, zorder=3))
    ax.add_patch(patches.Rectangle((19.27, 33.1), 8.45, 14.85, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.8, zorder=2))
    ax.add_patch(patches.Wedge((27.72, 40.27), 2.97, -90, 90, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.8, zorder=2))
    for s in manifest_shots:
        px, py = s["position_local_m"]["x"], s["position_local_m"]["y"]
        tx, ty = s["target_local_m"]["x"], s["target_local_m"]["y"]
        col = "#38bdf8" if s["zone"] == "exterior" else "#fbbf24"
        rad = math.atan2(ty - py, tx - px)
        ax.annotate("", xy=(px + math.cos(rad) * 3.2, py + math.sin(rad) * 3.2), xytext=(px, py), arrowprops=dict(arrowstyle="->", color=col, lw=1.3), zorder=6)
        ax.scatter([px], [py], s=290, color=col, edgecolors="#0f172a", linewidths=1.5, zorder=7)
        ax.text(px, py, s["id"], color="#0f172a", ha="center", va="center", fontsize=6.8, fontweight="bold", zorder=8)
    ax.set_title("MAPA FASE 2 HIPERREALISMO (24 Tomas: H01–H24)", color="#f8fafc", fontsize=13, fontweight="bold", pad=14)
    ax.set_xlim(-22, 44); ax.set_ylim(-32, 80); ax.set_aspect("equal")
    ax.tick_params(colors="#64748b", labelsize=8); ax.grid(True, color="#1e293b", linestyle=":", linewidth=0.8)
    fig.savefig(os.path.join(PACK_DIR, "Mapa_Tomas_Fase2.png"), dpi=150, facecolor="#0f172a", bbox_inches="tight")
    plt.close(fig)

    src_contract = os.path.join(PROJECT_DIR, "webapp_pack", "CONTRATO_RETORNO_BLENDER.md")
    if os.path.exists(src_contract):
        shutil.copy2(src_contract, os.path.join(PACK_DIR, "CONTRATO_RETORNO_BLENDER.md"))

    diag_md = """# Diagnóstico Fase 1 (59 Tomas) y Plan de Captura Fase 2 Hiperrealismo (24 Tomas: H01–H24)

## 1. Diagnóstico de la Captura Fase 1 (`capturas_iglesia_retorno`)
- **Total recibido:** 59 de 60 tomas (`I22` del coro alto quedó faltante).
- **Puntaje promedio de encaje:** 47.0% (26 tomas por debajo del 35% de encaje geométrico).
- **Tomas exteriores desviadas / obstruidas:**
  - `E01` (45%, pitch -80.7°): fotografió el piso de la acera en lugar de la fachada frontal.
  - `E12` (45%): fotografió el Hotel Ciudad de Piñas frente a la iglesia en vez de la fachada Norte.
  - `E13` (17%): ábside Este obstruido parcialmente por árbol y cerramiento metálico.
- **Obstrucciones estacionales navideñas en presbiterio:**
  - El Nacimiento/Belén cubrió totalmente el frontal del Altar Mayor (`I29`, `I06`).
  - Los árboles de Navidad y guirnaldas taparon los flancos bajos del Retablo Mayor y el ingreso de las capillas laterales (`I05`, `I07`, `I08`, `I25`, `I28`).
- **Vacíos patrimoniales clave para llevar el modelo a hiperrealismo fotogramétrico:**
  - Acercamientos ortogonales PBR para mapas de normales/rugosidad (tallas del Vía Crucis, veta de madera caoba, mármol diagonal sin alfombra, puerta forjada cerrada).
  - Detalles finos del Retablo Mayor (arcos lobulados, frondas, brocado, baldaquín), Ambón (púlpito), Pila Bautismal con agua, mural celeste del ábside de la Capilla Este, los 2 vitrales del costado Este y los 2 vitrales restantes de los 7 Sacramentos en el muro Oeste.

## 2. Cómo usar este Paquete Fase 2 en tu Web App de Captura
1. Carga `iglesia_capture_pack_fase2_hiperrealismo.zip` directamente en tu módulo de captura (mismo `schema_version: 1.2.0` y mismas rutas `manifest.json`, `renders/*.jpg`, `overlays/*_overlay.png`, `overlays/*_edgemask_240x180.png`).
2. La calibración GPS de la Iglesia Matriz de Piñas ya viene pre-cargada en `manifest.json`.
3. Al exportar el ZIP de retorno, compárteme la ruta para inyectar automáticamente las texturas 4K, mapas normales y geometría fina en Blender 5.2.
"""
    with open(os.path.join(PACK_DIR, "DIAGNOSTICO_FASE1_Y_PLAN_FASE2.md"), "w", encoding="utf-8") as f:
        f.write(diag_md)

    if os.path.exists(RAW_MANIFEST):
        os.remove(RAW_MANIFEST)

    with zipfile.ZipFile(ZIP_OUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, _, files in os.walk(PACK_DIR):
            for fn in sorted(files):
                if fn.startswith("_"):
                    continue
                abs_p = os.path.join(root, fn)
                rel_p = os.path.relpath(abs_p, PACK_DIR).replace("\\", "/")
                zf.write(abs_p, rel_p)

    mb = os.path.getsize(ZIP_OUT) / (1024 * 1024)
    print(f"PHASE-2 CAPTURE PACK READY: {ZIP_OUT} ({mb:.2f} MB, {len(manifest_shots)} shots)")


if __name__ == "__main__":
    if "--package-only" in sys.argv:
        package_python_phase()
    else:
        render_blender_phase()
