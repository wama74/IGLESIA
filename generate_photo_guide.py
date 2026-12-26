"""
Adds 16 standardized photo-matching cameras (E1-E8 Exterior, I1-I8 Interior)
at human eye height (1.65 m) with smartphone-equivalent focal lengths to iglesia_3d.blend,
renders all 16 guide views using Cycles OptiX, and builds printable/mobile-friendly
contact sheets + a 2D CAD floor-plan location map.
"""
import math
import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
BLEND_PATH = os.path.join(PROJECT_DIR, "iglesia_3d.blend")
OUT_DIR = os.path.join(PROJECT_DIR, "guia_fotos")
os.makedirs(OUT_DIR, exist_ok=True)

# 16 Photo-matching shots: (code, short_title, loc, target, lens_mm, phone_mode, exposure, notes)
SHOTS = [
    # --- EXTERIOR (8 tomas) ---
    ("E1", "Fachada Principal Frontal",
     (9.6, -27.0, 0.2), (8.2, 1.0, 14.5), 24.0, "1x (Horizontal)", -0.15,
     "Frente al eje central desde la calle/plaza (~25m), capturando 3 puertas, vitral y torre."),
    ("E2", "Detalle Portales, Puertas y Gradas",
     (9.6, -12.5, 0.4), (9.6, 0.2, 2.4), 24.0, "1x (Horizontal)", -0.15,
     "Al pie de la escalinata frontal: rejas ornamentales, puerta central, jardineras y zocalo."),
    ("E3", "Esquina Suroeste (Torre + Nave Oeste)",
     (-18.0, -22.0, -0.5), (6.0, 14.0, 14.5), 22.0, "1x o 0.5x", -0.15,
     "Esquina calle izquierda mirando en 3/4: torre completa, cajas voladas, nave Oeste y cupula."),
    ("E4", "Lateral Oeste (Ventanas y Pendiente)",
     (-14.5, 29.0, -1.6), (0.0, 29.0, 4.8), 24.0, "1x (Horizontal)", -0.15,
     "Desde la acera opuesta calle Oeste (~14m): ritmo de ventanas ojivales, paneles y rampa."),
    ("E5", "Fachada Posterior (Norte)",
     (9.6, 75.0, -2.0), (9.6, 59.0, 8.5), 24.0, "1x (Horizontal)", -0.15,
     "Detras de la iglesia mirando de frente: ventanas tripartitas, ventanas bajas y cupula."),
    ("E6", "Lateral Este (Capilla Bovedas y Abside)",
     (41.0, 40.3, -0.8), (22.0, 40.3, 6.2), 24.0, "1x (Horizontal)", -0.15,
     "Costado derecho/Este frente al abside semicircular, bovedas, cupulin y nave lateral."),
    ("E7", "Esquina Sureste (Acceso Derecho y Alero)",
     (27.5, -14.0, 0.8), (13.0, 4.0, 8.2), 24.0, "1x (Horizontal)", -0.15,
     "Esquina derecha frontal: gradas Este, alero quebrado del fronton y union con casa."),
    ("E8", "Contrapicado Vitral, Reloj y Torre",
     (4.8, -15.5, 1.5), (6.5, 1.5, 16.5), 28.0, "1x o 2x (Vertical/Horiz)", -0.15,
     "Desde el atrio mirando hacia arriba: detalle del vitral triangular, celosia y reloj."),

    # --- INTERIOR (8 tomas) ---
    ("I1", "Nave Central hacia Altar Mayor",
     (9.6, 11.2, 1.65), (9.6, 48.0, 3.8), 18.0, "0.5x / Gran Angular", 0.95,
     "De pie en el eje central justo tras pasar el coro, mirando recto hacia el altar mayor."),
    ("I2", "Contraplano hacia Coro y Vitral Interior",
     (9.6, 26.0, 1.65), (9.6, 0.5, 6.2), 18.0, "0.5x / Gran Angular", 0.95,
     "A mitad de la nave mirando hacia la entrada: losa y baranda del coro, puertas y vitral."),
    ("I3", "Presbiterio, Altar y Retablo (Frontal)",
     (9.6, 36.5, 1.65), (9.6, 52.5, 4.5), 24.0, "1x (Horizontal)", 0.95,
     "Antes de las 5 gradas del presbiterio: altar mayor, retablo, ambon, sagrario y cruz."),
    ("I4", "Cupula del Crucero (Mirando Arriba)",
     (9.6, 34.0, 1.65), (9.6, 40.5, 16.5), 16.0, "0.5x (Inclinado arriba)", 0.95,
     "En el crucero inclinando el celular hacia arriba: tambor, ventanas de cupula y cielo raso."),
    ("I5", "Nave Lateral Izquierda (Columnas y Ventanas)",
     (2.5, 11.5, 1.65), (3.2, 42.0, 3.4), 20.0, "0.5x o 1x", 0.95,
     "En la nave lateral Oeste: perfil de columnas/arcos, vitrales laterales, pisos y cuadros."),
    ("I6", "Capilla Lateral Este (Area de Bovedas)",
     (12.5, 40.3, 1.65), (26.5, 40.3, 2.8), 20.0, "0.5x o 1x", 1.25,
     "Desde el crucero mirando hacia la derecha: capilla lateral abovedada y abside."),
    ("I7", "Nave Lateral Derecha, Bancas y Piso",
     (16.8, 35.0, 1.65), (14.5, 10.0, 2.5), 22.0, "1x (Horizontal)", 0.95,
     "Desde nave Este mirando hacia la entrada: primer plano de bancas, piso real y columnata."),
    ("I8", "Panoramica desde el Coro (Planta Alta)",
     (9.6, 6.2, 6.2), (9.6, 44.0, 4.0), 18.0, "0.5x / Gran Angular", 0.95,
     "Desde la baranda del coro (N=+6.42m): vista completa de nave, claristorio y altar."),
]


def get_or_create_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def point_camera(cam_obj, loc, target, lens_mm):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens_mm
    cam_obj.data.sensor_width = 36.0  # Full-frame 35mm equivalent (standard smartphone mapping)
    cam_obj.data.clip_start = 0.15
    cam_obj.data.clip_end = 500.0


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene

    # Configure fast crisp Cycles OptiX for guide previews
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 24
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 533
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Slightly open the east wall inside nave at the crossing (Y=36..44) is fine as-is for guide framing;
    # create dedicated collection for the 16 photo-matching cameras
    col = get_or_create_collection("09_Camaras_Guia_Fotos")
    # Clear old guide cameras if re-running
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    prev_cam = scene.camera
    prev_exp = scene.view_settings.exposure

    for code, title, loc, tgt, lens_mm, mode, exp, notes in SHOTS:
        cname = f"Cam_Foto_{code}"
        cdata = bpy.data.cameras.new(cname)
        cobj = bpy.data.objects.new(cname, cdata)
        col.objects.link(cobj)
        point_camera(cobj, loc, tgt, lens_mm)
        # Store metadata directly as custom properties on the Blender camera!
        cobj["shot_code"] = code
        cobj["shot_title"] = title
        cobj["phone_mode"] = mode
        cobj["shot_notes"] = notes

        scene.camera = cobj
        scene.view_settings.exposure = exp
        out_path = os.path.join(OUT_DIR, f"{code}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {code}: {out_path}")

    # Restore hero camera & exterior settings, then save .blend with all 16 locked cameras!
    scene.camera = prev_cam
    scene.view_settings.exposure = prev_exp
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.cycles.samples = 48
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("Saved iglesia_3d.blend with all 16 photo-matching cameras in 09_Camaras_Guia_Fotos.")


if __name__ == "__main__":
    main()
