"""
Exports the EXHAUSTIVE 60-Shot Web App Photo-Capture Pack from iglesia_3d.blend:
  - 16 Exterior shots (E01-E16), including macro carved-door & ironwork close-ups
  - 44 Interior shots (I01-I44), covering doors from inside, retablo/altar/sagrario macros,
    all major stained-glass bays + upper clerestory, between-column diagonals, rear-to-front
    views from altar & crossings, all ceiling/vault/dome decks, pews, floor & choir!
  - Native 4:3 smartphone resolution (1024x768), JPEG q=92 for renders (ultra-fast mobile ZIP!)
  - All 60 cameras saved permanently in iglesia_3d.blend -> 09_Camaras_Guia_Fotos
"""
import json
import math
import os
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
BLEND_PATH = os.path.join(PROJECT_DIR, "iglesia_3d.blend")
PACK_DIR = os.path.join(PROJECT_DIR, "webapp_pack")
RENDERS_DIR = os.path.join(PACK_DIR, "renders")
OVERLAYS_DIR = os.path.join(PACK_DIR, "overlays")
os.makedirs(RENDERS_DIR, exist_ok=True)
os.makedirs(OVERLAYS_DIR, exist_ok=True)

for d in (RENDERS_DIR, OVERLAYS_DIR):
    for fn in os.listdir(d):
        os.remove(os.path.join(d, fn))

EXT_LANDMARKS_3D = {
    "cruz_torre":       Vector((2.65, 2.65, 36.14)),
    "reloj_centro":     Vector((2.65, 1.05, 27.12)),
    "pico_fronton":     Vector((9.59, 0.00, 13.78)),
    "vitral_centro":    Vector((9.59, 0.00, 10.10)),
    "puerta_central":   Vector((9.595, 0.00, 2.35)),
    "puerta_izq":       Vector((2.725, 0.00, 1.85)),
    "puerta_der":       Vector((16.735, 0.00, 1.85)),
    "cupula_linterna":  Vector((9.59, 40.27, 23.60)),
    "ventana_oeste_m":  Vector((0.00, 25.85, 3.55)),
    "abside_este":      Vector((30.69, 40.27, 3.20)),
    "fachada_norte":    Vector((9.60, 59.04, 7.65)),
}

INT_LANDMARKS_3D = {
    "puerta_central_int": Vector((9.595, 0.40, 2.35)),
    "puerta_izq_int":     Vector((2.725, 0.40, 1.85)),
    "puerta_der_int":     Vector((16.735, 0.40, 1.85)),
    "coro_baranda":       Vector((9.595, 8.20, 5.10)),
    "vitral_int":         Vector((9.59, 0.68, 10.10)),
    "col_izq_del":        Vector((4.95, 13.24, 3.20)),
    "col_der_del":        Vector((14.24, 13.24, 3.20)),
    "col_izq_media":      Vector((4.95, 23.00, 3.20)),
    "col_der_media":      Vector((14.24, 23.00, 3.20)),
    "col_izq_crucero":    Vector((4.95, 37.60, 3.20)),
    "col_der_crucero":    Vector((14.24, 37.60, 3.20)),
    "cupula_interior":    Vector((9.59, 40.27, 15.20)),
    "altar_mayor":        Vector((9.595, 47.80, 1.92)),
    "cruz_retablo":       Vector((9.595, 52.55, 6.20)),
    "retablo_centro":     Vector((9.595, 52.60, 3.60)),
    "abside_capilla":     Vector((27.80, 40.27, 1.20)),
    "vitral_oeste_1":     Vector((0.23, 11.21, 3.55)),
    "vitral_oeste_3":     Vector((0.23, 25.85, 3.55)),
    "vitral_oeste_4":     Vector((0.23, 30.84, 3.55)),
    "vitral_oeste_6":     Vector((0.23, 45.93, 3.55)),
}

# 60 Exhaustive Shots:
# (id, zone, group, priority, title, loc, tgt, lens_mm, zoom, exp, gps_rad, min_score, instructions_es)
SHOT_CONFIGS = [
    # ================= 1. EXTERIOR: FACHADA, PUERTAS CON ARTE Y TORRE (E01-E07, E15-E16) =================
    ("E01", "exterior", "exterior_fachada", "alta", "Fachada Principal Completa",
     (9.6, -27.5, 0.2), (8.2, 1.0, 14.5), 24.0, "1x", -0.15, 5.0, 75,
     "Frente al eje central (~27 m atrás en la plaza/calle). Alinea la torre a la izquierda y el frontón triangular al centro."),
    ("E02", "exterior", "exterior_fachada", "alta", "Atrio, Escalinata y Tres Portales",
     (9.6, -12.5, 0.4), (9.6, 0.2, 2.6), 24.0, "1x", -0.15, 3.5, 76,
     "Al pie de las gradas centrales mirando recto al ingreso. Encaja escalinatas, jardineras, barandas y los 3 portales."),
    ("E03", "exterior", "exterior_fachada", "alta", "Portal Central Completo (Molduras y Dintel)",
     (9.6, -5.8, 1.65), (9.6, 0.2, 2.55), 32.0, "1x", -0.15, 2.5, 78,
     "Recto frente a la puerta principal (~5.8 m). Alinea las 3 molduras escalonadas, hojas de madera y travesaño superior."),
    ("E04", "exterior", "exterior_fachada", "alta", "Portal Izquierdo, Reja Ornamental y Zócalo",
     (2.73, -5.2, 1.55), (2.73, 0.2, 2.05), 32.0, "1x", -0.15, 2.5, 78,
     "Frente a la puerta izquierda bajo la torre (~5.2 m). Captura el hierro forjado ornamental, marco escalonado y zócalo terracota."),
    ("E05", "exterior", "exterior_fachada", "media", "Portal Derecho y Encuentro Gradas Este",
     (16.74, -5.5, 1.55), (16.74, 0.2, 2.05), 32.0, "1x", -0.15, 2.5, 76,
     "Frente a la puerta lateral derecha (~5.5 m). Encaja la puerta ornamental derecha, pilastras y encuentro con las gradas."),
    ("E06", "exterior", "exterior_fachada", "alta", "Contrapicado Frontal — Vitral Triangular y Alero",
     (9.6, -14.0, 1.65), (9.6, 0.0, 10.6), 34.0, "1x", -0.15, 3.0, 78,
     "En el atrio mirando recto hacia arriba al vitral triangular. Captura la textura exacta del vitral y el alero quebrado."),
    ("E07", "exterior", "exterior_fachada", "alta", "Detalle Torre Campanario, Celosías y Reloj",
     (-9.5, -18.5, 2.0), (4.5, 2.0, 19.5), 32.0, "1x", -0.15, 4.0, 75,
     "En diagonal Suroeste apuntando a la torre. Alinea cajas cúbicas voladas, celosías, escalera interna, reloj y cruz."),
    ("E15", "exterior", "exterior_fachada", "alta", "Macro Arte Puerta Principal (Tallas, Paneles y Herrajes)",
     (9.6, -2.9, 1.65), (9.6, 0.25, 1.85), 40.0, "1x", -0.15, 2.0, 78,
     "Acercamiento a ~2.9 m recto a las hojas de la puerta central: captura relieves, tallado artístico en madera, cerraduras y herrajes."),
    ("E16", "exterior", "exterior_fachada", "alta", "Macro Arte Reja Forjada Puerta Lateral (Medallones)",
     (2.73, -2.5, 1.55), (2.73, 0.20, 1.65), 42.0, "1x", -0.15, 2.0, 78,
     "Acercamiento a ~2.5 m recto a la reja ornamental de la puerta lateral: captura filigrana metálica, volutas y textura del vidrio."),

    # ================= 2. EXTERIOR: PERÍMETRO, VENTANAS, CÚPULA Y ÁBSIDE (E08-E14) =================
    ("E08", "exterior", "exterior_perimetro", "alta", "Esquina Suroeste Completa (Torre + Nave + Cúpula)",
     (-19.5, -25.0, -0.5), (6.5, 13.0, 14.8), 22.0, "1x", -0.15, 5.0, 72,
     "Esquina diagonal calle izquierda (Suroeste). Vista panorámica 3/4 de toda la iglesia en su pendiente urbana."),
    ("E09", "exterior", "exterior_perimetro", "media", "Lateral Oeste — Tramo Delantero y Rampa",
     (-14.5, 15.0, -1.2), (0.0, 15.0, 4.8), 24.0, "1x", -0.15, 4.0, 74,
     "Acera opuesta calle lateral izquierda (tramo frontal). Alinea encuentro torre-nave, primeras ventanas y baranda."),
    ("E10", "exterior", "exterior_perimetro", "alta", "Lateral Oeste — Crucero, Claristorio y Cúpula",
     (-16.5, 38.0, -1.8), (2.0, 38.0, 9.2), 24.0, "1x", -0.15, 4.5, 74,
     "Acera opuesta Oeste frente al crucero. Encaja ventanas bajas, claristorio y cúpula octogonal turquesa con nervaduras blancas."),
    ("E11", "exterior", "exterior_perimetro", "alta", "Detalle Cercano Ventana Ojival Exterior, Pilastra y Panel",
     (-7.6, 25.85, 0.4), (0.0, 25.85, 3.2), 34.0, "1x", -0.15, 2.5, 78,
     "Acercamiento perpendicular a una ventana lateral Oeste (~7.5 m). Perfil exacto del arco ojival, vitral exterior y panel inferior."),
    ("E12", "exterior", "exterior_perimetro", "media", "Fachada Posterior Completa (Norte)",
     (9.6, 75.5, -2.0), (9.6, 59.0, 8.5), 24.0, "1x", -0.15, 5.0, 72,
     "Detrás de la iglesia mirando recto al muro Norte. Alinea las 3 ventanas tripartitas superiores, 2 ventanas bajas y cornisa."),
    ("E13", "exterior", "exterior_perimetro", "alta", "Lateral Este — Capilla de Bóvedas, Ábside y Cupulín",
     (41.5, 40.3, -0.8), (22.0, 40.3, 6.2), 24.0, "1x", -0.15, 5.0, 70,
     "Costado derecho (Este) frente al ábside semicircular. Encaja el ábside curvo, las 3 bóvedas de cañón y el cupulín."),
    ("E14", "exterior", "exterior_perimetro", "media", "Esquina Sureste — Gradas Este, Alero y Casa",
     (27.5, -14.0, 0.8), (13.0, 4.0, 8.2), 24.0, "1x", -0.15, 4.5, 72,
     "Esquina frontal derecha (Sureste). Alinea puerta derecha, gradas Este, alero del frontón y unión con el tramo de casa."),

    # ================= 3. INTERIOR: PUERTAS INTERIORES, NÁRTEX Y NAVE CENTRAL (I01-I04, I23, I24, I30) =================
    ("I01", "interior", "interior_ingreso_nave", "alta", "Nártex / Pórtico Interior (Diagonal Puertas y Coro)",
     (7.8, 7.2, 1.65), (3.5, 0.4, 2.3), 18.0, "0.5x", 0.95, 2.0, 70,
     "Recién ingresado mirando en diagonal hacia puertas interiores, cancel/mampara, pilas de agua bendita y arranque del coro."),
    ("I23", "interior", "interior_ingreso_nave", "alta", "Detalle Puerta Principal desde el Interior (Arte y Cancel)",
     (9.6, 5.2, 1.65), (9.6, 0.35, 2.35), 26.0, "1x", 0.95, 1.5, 76,
     "Recto frente a la cara interior de la puerta principal (~4.8 m). Captura tallas interiores, cancel de madera/vidrio y travesaño."),
    ("I24", "interior", "interior_ingreso_nave", "media", "Puerta Lateral Derecha y Vestíbulo Interior",
     (16.2, 5.2, 1.65), (16.74, 0.35, 2.0), 24.0, "1x", 0.95, 1.5, 74,
     "Frente a la cara interior de la puerta lateral derecha (~4.8 m). Captura reja vista en contraluz, marco interior y muros del nártex."),
    ("I02", "interior", "interior_ingreso_nave", "alta", "Nave Central Completa hacia Altar Mayor (Desde Ingreso)",
     (9.6, 11.2, 1.65), (9.6, 48.0, 3.8), 18.0, "0.5x", 0.95, 2.0, 76,
     "Centrado en el pasillo principal tras pasar el coro. Alinea ambas filas de columnas en fuga simétrica hacia el altar mayor."),
    ("I03", "interior", "interior_ingreso_nave", "alta", "Nave Central — Tramo Medio hacia Crucero y Presbiterio",
     (9.6, 25.0, 1.65), (9.6, 48.5, 3.8), 24.0, "1x", 0.95, 2.0, 76,
     "A mitad del pasillo central con lente 1x. Encaja columnatas, lámparas colgantes, crucero y presbiterio sin distorsión angular."),
    ("I04", "interior", "interior_ingreso_nave", "alta", "Contraplano desde Mitad de Nave hacia Coro y Vitral",
     (9.6, 26.5, 1.65), (9.6, 0.5, 6.4), 18.0, "0.5x", 0.95, 2.0, 74,
     "Desde mitad de la nave mirando hacia la salida (Sur). Alinea el balcón del coro, columnas frontales, puertas y vitral triangular."),
    ("I30", "interior", "interior_ingreso_nave", "alta", "Vista Maestra desde el Altar Mayor hacia Toda la Nave y Coro",
     (9.6, 49.0, 2.55), (9.6, 6.0, 4.2), 18.0, "0.5x", 0.95, 2.0, 74,
     "Parado detrás del altar mirando hacia la salida (Sur). Captura la cara posterior de todas las columnas, bancas, coro y vitral frontal."),

    # ================= 4. INTERIOR: PRESBITERIO, ALTAR Y RETABLO EXHAUSTIVO (I05-I09, I25-I29) =================
    ("I05", "interior", "interior_presbiterio", "alta", "Presbiterio Completo — Gradas, Altar y Retablo",
     (9.6, 36.5, 1.65), (9.6, 52.5, 4.5), 24.0, "1x", 0.95, 2.0, 78,
     "Antes de las 5 gradas del presbiterio, centrado. Encaja gradas de mármol, altar mayor, ambón, sagrario y retablo completo."),
    ("I06", "interior", "interior_presbiterio", "alta", "Retablo Mayor Frontal Completo (Crucifijo y Hornacinas)",
     (9.6, 44.5, 2.55), (9.6, 52.6, 5.4), 30.0, "1x", 0.95, 1.5, 78,
     "Sobre el presbiterio mirando de frente al retablo completo. Captura composición total, columnas del retablo, imágenes y dorados."),
    ("I25", "interior", "interior_presbiterio", "alta", "Macro Centro del Retablo — Sagrario / Hornacina Principal",
     (9.6, 48.6, 2.55), (9.6, 52.6, 3.3), 42.0, "1x", 0.95, 1.2, 76,
     "Acercamiento a ~4 m al centro bajo del retablo: captura sagrario, nicho central, tallas en relieve y acabados dorados/madera."),
    ("I26", "interior", "interior_presbiterio", "alta", "Macro Remate Superior del Retablo — Crucifijo y Corona",
     (9.6, 46.8, 2.55), (9.6, 52.6, 6.9), 40.0, "1x", 0.95, 1.2, 76,
     "Mirando hacia arriba al remate superior del retablo mayor: captura el crucifijo/imagen superior, arco de remate y luminarias altas."),
    ("I27", "interior", "interior_presbiterio", "alta", "Macro Ala Izquierda del Retablo (Nichos e Imágenes)",
     (7.6, 48.2, 2.55), (7.6, 52.6, 4.2), 38.0, "1x", 0.95, 1.2, 74,
     "Frente al costado izquierdo del retablo mayor: captura estatuas, hornacinas laterales, columnillas y molduras."),
    ("I28", "interior", "interior_presbiterio", "alta", "Macro Ala Derecha del Retablo (Nichos e Imágenes)",
     (11.6, 48.2, 2.55), (11.6, 52.6, 4.2), 38.0, "1x", 0.95, 1.2, 74,
     "Frente al costado derecho del retablo mayor: captura imágenes derechas, tallas simétricas y detalles ornamentales."),
    ("I07", "interior", "interior_presbiterio", "alta", "Mesa del Altar Mayor y Gradas del Presbiterio",
     (9.6, 42.2, 1.85), (9.6, 47.8, 1.45), 32.0, "1x", 0.95, 1.5, 76,
     "Al inicio de las gradas mirando a la mesa del altar: captura el conjunto de escalones, alfombra/mármol y mesa litúrgica."),
    ("I29", "interior", "interior_presbiterio", "alta", "Macro Frontal de la Mesa del Altar (Relieve y Mármol)",
     (9.6, 44.8, 2.10), (9.6, 47.8, 1.48), 38.0, "1x", 0.95, 1.0, 78,
     "Acercamiento a ~2.8 m recto al frente de la mesa del altar: captura tallado frontal, relieves, mantel, candelabros y textura del mármol."),
    ("I08", "interior", "interior_presbiterio", "alta", "Presbiterio — Costado Izquierdo (Ambón, Sede e Imágenes)",
     (12.8, 41.2, 1.85), (5.5, 49.5, 3.2), 26.0, "1x", 0.95, 2.0, 72,
     "Diagonal desde derecha del crucero hacia lado izquierdo del presbiterio: ambón, sede, estatuas y acceso izquierdo a sacristía."),
    ("I09", "interior", "interior_presbiterio", "alta", "Presbiterio — Costado Derecho (Sagrario, Sacristía e Imágenes)",
     (6.4, 41.2, 1.85), (13.8, 49.5, 3.2), 26.0, "1x", 0.95, 2.0, 72,
     "Diagonal desde izquierda del crucero hacia lado derecho del presbiterio: sagrario, mobiliario litúrgico y puerta derecha."),

    # ================= 5. INTERIOR: VITRALES (NAVE BAJA + CLARISTORIO ALTO) (I15, I31-I35) =================
    ("I31", "interior", "interior_vitrales", "alta", "Vitral Lateral Oeste — Ventana 1 (Tramo Delantero)",
     (4.8, 11.21, 1.65), (0.23, 11.21, 3.55), 32.0, "1x", 0.95, 1.5, 76,
     "Recto frente al primer vitral lateral izquierdo (~4.5 m). Extrae diseño exacto de este vitral, marco interior y pintura del muro."),
    ("I15", "interior", "interior_vitrales", "alta", "Vitral Lateral Oeste — Ventana 3 (Tramo Medio + Vía Crucis)",
     (4.8, 25.85, 1.65), (0.23, 25.85, 3.55), 32.0, "1x", 0.95, 1.5, 76,
     "Recto frente al vitral central izquierdo (~4.5 m). Captura el vitral retroiluminado, alféizar y estación del Vía Crucis."),
    ("I32", "interior", "interior_vitrales", "media", "Vitral Lateral Oeste — Ventana 4 (Crujía Media-Fondo)",
     (4.8, 30.84, 1.65), (0.23, 30.84, 3.55), 32.0, "1x", 0.95, 1.5, 76,
     "Recto frente al cuarto vitral lateral izquierdo (~4.5 m) para documentar variaciones iconográficas entre vitrales."),
    ("I33", "interior", "interior_vitrales", "alta", "Vitral Lateral Oeste — Ventana 6 (Junto al Presbiterio)",
     (4.8, 45.93, 1.65), (0.23, 45.93, 3.55), 32.0, "1x", 0.95, 1.5, 76,
     "Recto frente al vitral cercano al presbiterio (~4.5 m). Captura iluminación lateral del altar y acabado de muros del fondo."),
    ("I34", "interior", "interior_vitrales", "alta", "Vitrales Altos del Claristorio — Muro Superior Izquierdo (Oeste)",
     (12.6, 25.43, 1.65), (4.95, 25.43, 8.85), 28.0, "1x", 0.95, 2.0, 74,
     "Desde el borde derecho del pasillo central apuntando arriba a los vitrales altos del lado izquierdo: captura arcos y color del claristorio."),
    ("I35", "interior", "interior_vitrales", "alta", "Vitrales Altos del Claristorio — Muro Superior Derecho (Este)",
     (6.6, 25.43, 1.65), (14.24, 25.43, 8.85), 28.0, "1x", 0.95, 2.0, 74,
     "Desde el borde izquierdo del pasillo central apuntando arriba a los vitrales altos del lado derecho (claristorio Este)."),

    # ================= 6. INTERIOR: ENTRE COLUMNAS Y DIAGONALES FONDO -> INGRESO (I12, I36-I40) =================
    ("I12", "interior", "interior_columnas_diagonales", "alta", "Detalle Columna Central (Fuste, Capitel y Arranque de Arcos)",
     (8.5, 19.8, 1.65), (4.95, 23.0, 3.6), 28.0, "1x", 0.95, 1.5, 75,
     "Acercamiento en diagonal a una columna del eje B: captura fuste, moldura del capitel, viga/arco longitudinal y acabado."),
    ("I40", "interior", "interior_columnas_diagonales", "alta", "Detalle Base de Columna, Zócalo, Piso y Arranque de Bancas",
     (7.5, 25.2, 1.35), (4.95, 27.86, 0.65), 32.0, "1x", 0.95, 1.5, 75,
     "Acercamiento hacia abajo a la basa de columna y piso: captura pedestal, zócalo de mármol/granito, encuentro con piso y bancas."),
    ("I36", "interior", "interior_columnas_diagonales", "alta", "Entre Columnas Izquierdas — Diagonal hacia Nave Derecha",
     (4.0, 15.6, 1.65), (16.5, 32.0, 3.4), 20.0, "0.5x", 0.95, 2.0, 72,
     "Asomándote entre las columnas del eje B (tramo delantero) mirando en diagonal hacia el centro y la nave derecha."),
    ("I37", "interior", "interior_columnas_diagonales", "alta", "Entre Columnas Derechas — Diagonal hacia Vitrales Oeste",
     (15.2, 25.4, 1.65), (1.2, 14.0, 3.4), 20.0, "0.5x", 0.95, 2.0, 72,
     "Entre las columnas del eje C (tramo medio) mirando en diagonal hacia atrás-izquierda: captura columnata y vitrales Oeste a través de los arcos."),
    ("I38", "interior", "interior_columnas_diagonales", "alta", "Desde Crucero Izquierdo — Diagonal Entre Columnas hacia Ingreso",
     (3.2, 40.3, 1.65), (14.5, 10.0, 3.4), 18.0, "0.5x", 0.95, 2.0, 72,
     "Desde el fondo izquierdo (crucero Oeste) mirando en diagonal entre columnas hacia la entrada y el coro — revela toda la espacialidad interior."),
    ("I39", "interior", "interior_columnas_diagonales", "alta", "Desde Crucero Derecho — Diagonal Entre Columnas hacia Ingreso",
     (16.0, 40.3, 1.65), (2.5, 10.0, 3.4), 18.0, "0.5x", 0.95, 2.0, 72,
     "Desde el fondo derecho (crucero Este) mirando en diagonal entre columnas hacia el ingreso y el muro de vitrales Oeste."),

    # ================= 7. INTERIOR: CUBIERTA, CIELO RASO, CÚPULA Y BÓVEDAS (I10, I11, I41-I44) =================
    ("I10", "interior", "interior_cubiertas_cupula", "alta", "Cúpula del Crucero — Contrapicado Vertical (Tambor y Pechinas)",
     (9.6, 36.2, 1.65), (9.6, 40.3, 16.8), 16.0, "0.5x", 0.95, 2.0, 70,
     "En el crucero inclinando el celular ~75° hacia arriba. Alinea octágono de la cúpula, 8 ventanas del tambor, pechinas y molduras."),
    ("I11", "interior", "interior_cubiertas_cupula", "alta", "Cubierta Nave Central — Del Ingreso hacia la Cúpula",
     (9.6, 19.5, 1.65), (9.6, 34.0, 10.6), 18.0, "0.5x", 0.95, 2.0, 72,
     "En el pasillo central mirando +32° hacia arriba-adelante: artesonado/vigas del cielo raso, claristorio y lámparas colgantes."),
    ("I41", "interior", "interior_cubiertas_cupula", "alta", "Cubierta Nave Central — Desde el Crucero hacia el Coro",
     (9.6, 37.5, 1.65), (9.6, 12.0, 10.6), 18.0, "0.5x", 0.95, 2.0, 72,
     "Desde el crucero mirando hacia arriba-atrás (Sur): captura la cubierta completa, vigas transversales, claristorio y unión con el coro."),
    ("I42", "interior", "interior_cubiertas_cupula", "media", "Cubierta Nave Lateral Izquierda (Losa, Vigas y Ventanas)",
     (2.5, 15.5, 1.65), (2.8, 34.0, 6.2), 18.0, "0.5x", 0.95, 2.0, 70,
     "En la nave lateral Oeste inclinando arriba: captura losa/cielo raso lateral, vigas sobre columnas, molduras y parte alta de vitrales."),
    ("I43", "interior", "interior_cubiertas_cupula", "media", "Cubierta Nave Lateral Derecha (Losa, Vigas y Arco Capilla)",
     (16.8, 15.5, 1.65), (16.5, 36.0, 6.2), 18.0, "0.5x", 0.95, 2.0, 70,
     "En la nave lateral Este inclinando arriba: captura losa lateral derecha, vigas, iluminación y transición hacia la capilla de bóvedas."),
    ("I44", "interior", "interior_cubiertas_cupula", "alta", "Cubierta Capilla Lateral Este — Contrapicado Bóvedas y Cupulín",
     (21.2, 40.3, 1.65), (24.5, 40.3, 7.2), 16.0, "0.5x", 1.35, 1.5, 70,
     "Dentro de la capilla lateral apuntando hacia arriba: captura las 3 bóvedas de cañón, arcos fajones y el cupulín central."),

    # ================= 8. INTERIOR: NAVES LATERALES, CAPILLA, MOBILIARIO Y CORO (I13-I14, I16-I22) =================
    ("I13", "interior", "interior_naves_capilla_coro", "alta", "Nave Lateral Izquierda (Oeste) — Hacia el Presbiterio",
     (2.5, 11.0, 1.65), (3.0, 42.0, 3.4), 18.0, "0.5x", 0.95, 2.0, 74,
     "En la nave lateral izquierda mirando hacia el altar: fila de columnas, confesionarios, Vía Crucis y vitrales en fuga."),
    ("I14", "interior", "interior_naves_capilla_coro", "media", "Nave Lateral Izquierda — Contraplano hacia la Entrada",
     (2.5, 38.0, 1.65), (3.0, 5.0, 3.0), 20.0, "0.5x", 0.95, 2.0, 72,
     "Desde el fondo de la nave izquierda mirando hacia la puerta frontal izquierda y el volumen interior de la torre."),
    ("I16", "interior", "interior_naves_capilla_coro", "alta", "Nave Lateral Derecha (Este) — Hacia Capilla y Presbiterio",
     (16.8, 11.0, 1.65), (16.5, 42.0, 3.4), 18.0, "0.5x", 0.95, 2.0, 74,
     "Desde el inicio de la nave derecha mirando al fondo: captura muro Este, cuadros, bancas y encuentro con la capilla lateral."),
    ("I17", "interior", "interior_naves_capilla_coro", "media", "Nave Lateral Derecha — Contraplano hacia la Entrada",
     (16.8, 35.0, 1.65), (14.8, 10.0, 2.6), 22.0, "1x", 0.95, 2.0, 72,
     "Desde el crucero derecho mirando hacia el ingreso: muro derecho, bancas laterales y columnata derecha."),
    ("I18", "interior", "interior_naves_capilla_coro", "alta", "Capilla Lateral Este (Área de Bóvedas) — Desde el Crucero",
     (12.5, 40.3, 1.65), (26.5, 40.3, 2.8), 18.0, "0.5x", 1.25, 2.0, 72,
     "Desde el crucero mirando recto hacia la derecha (Este): arco de ingreso a la capilla lateral, bóvedas y ábside."),
    ("I19", "interior", "interior_naves_capilla_coro", "alta", "Capilla Lateral Este — Ábside Interior y Altar Secundario",
     (20.8, 40.3, 1.65), (28.5, 40.3, 2.6), 18.0, "0.5x", 1.35, 1.5, 72,
     "Dentro de la capilla lateral mirando al ábside semicircular, su altar/imagen secundaria, revestimientos y luminarias."),
    ("I20", "interior", "interior_naves_capilla_coro", "alta", "Detalle Bancas de Madera, Reclinatorios y Patrón de Piso",
     (9.6, 18.5, 1.65), (7.2, 22.2, 0.35), 28.0, "1x", 0.95, 1.5, 74,
     "Inclinando la cámara hacia abajo sobre las bancas y el pasillo: madera, tallado lateral, reclinatorios y baldosas reales."),
    ("I21", "interior", "interior_naves_capilla_coro", "alta", "Panorámica Elevada desde el Coro (N=+6.42 m) hacia la Nave",
     (9.6, 6.2, 6.2), (9.6, 44.0, 4.0), 18.0, "0.5x", 0.95, 2.0, 74,
     "Subiendo al coro (N=+6.42 m) centrado en la baranda mirando al altar: proporciones generales, claristorio y bancas."),
    ("I22", "interior", "interior_naves_capilla_coro", "alta", "Interior del Coro — Vitral Triangular de Cerca y Techo Frontal",
     (9.6, 7.6, 6.2), (9.6, 0.2, 9.6), 18.0, "0.5x", 0.95, 2.0, 72,
     "Parado en el coro mirando atrás/arriba (Sur): vitral triangular iluminado de cerca, órgano/mobiliario del coro y techo frontal."),
]


def point_camera(cam_obj, loc, target, lens_mm):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens_mm
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.sensor_fit = "HORIZONTAL"
    cam_obj.data.clip_start = 0.15
    cam_obj.data.clip_end = 500.0


def compute_yaw_pitch_roll(loc: Vector, target: Vector):
    d = target - loc
    horiz = math.hypot(d.x, d.y)
    yaw_deg = (math.degrees(math.atan2(d.x, d.y)) + 360.0) % 360.0
    pitch_deg = math.degrees(math.atan2(d.z, max(horiz, 1e-6)))
    return round(yaw_deg, 2), round(pitch_deg, 2), 0.0


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene

    RES_X, RES_Y = 1024, 768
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
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    # JPEG q=92 for reference renders keeps the 60-shot mobile ZIP lightweight (~18-22 MB!)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92

    col = bpy.data.collections.get("09_Camaras_Guia_Fotos")
    if not col:
        col = bpy.data.collections.new("09_Camaras_Guia_Fotos")
        scene.collection.children.link(col)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    manifest = {
        "schema_version": "1.2.0",
        "project": "IGLESIA_FF_PhotoMatching_60Shots",
        "total_shots": len(SHOT_CONFIGS),
        "counts": {
            "exterior": sum(1 for s in SHOT_CONFIGS if s[1] == "exterior"),
            "interior": sum(1 for s in SHOT_CONFIGS if s[1] == "interior"),
        },
        "groups": [
            {"id": "exterior_fachada",             "label": "Exterior — Fachada, Puertas con Arte y Torre"},
            {"id": "exterior_perimetro",           "label": "Exterior — Laterales, Ventanas, Cúpula y Ábside"},
            {"id": "interior_ingreso_nave",        "label": "Interior — Puertas Interiores, Nártex y Nave Central"},
            {"id": "interior_presbiterio",         "label": "Interior — Presbiterio, Altar y Macros del Retablo"},
            {"id": "interior_vitrales",            "label": "Interior — Vitrales Laterales y Claristorio Alto"},
            {"id": "interior_columnas_diagonales", "label": "Interior — Entre Columnas y Diagonales Fondo → Ingreso"},
            {"id": "interior_cubiertas_cupula",    "label": "Interior — Cubiertas, Cielo Raso, Cúpula y Bóvedas"},
            {"id": "interior_naves_capilla_coro",  "label": "Interior — Naves Laterales, Capilla, Bancas y Coro"},
        ],
        "render_resolution": {"width": RES_X, "height": RES_Y, "aspect_ratio": "4:3"},
        "coordinate_system": {
            "units": "meters",
            "origin_description": "Intersección Eje A (muro Oeste) y Eje 14 (fachada frontal Sur), Z=0 en piso nave (N=+-0.00)",
            "axes": "+X = Este (derecha mirando al altar), +Y = Norte iglesia (hacia el altar), +Z = Arriba",
            "church_dimensions_m": {"width_x": 19.27, "length_y": 59.04, "tower_height_z": 36.14},
            "gps_calibration_required": {
                "origin_lat": None,
                "origin_lng": None,
                "church_north_bearing_deg": None,
                "note": "Configurar lat/lng de (x=0, y=0) esquina frontal izquierda de la torre y el rumbo magnético en grados (0-360°) del eje central hacia el altar."
            }
        },
        "global_capture_rules": {
            "orientation_lock": "landscape",
            "default_overlay_opacity": 0.45,
            "default_overlay_mode": "wireframe_edges",
            "steady_hold_ms": 650,
            "heading_tolerance_deg": 9.0,
            "pitch_tolerance_deg": 7.0,
            "roll_tolerance_deg": 4.0,
            "edge_matching_method": "sobel_dilated_iou_with_orientation_gate"
        },
        "shots": []
    }

    prev_cam = scene.camera
    prev_exp = scene.view_settings.exposure

    for (code, zone, grp, priority, title, loc, tgt, lens_mm, phone_zoom, exp, gps_rad, min_score, instr) in SHOT_CONFIGS:
        cname = f"Cam_Foto_{code}"
        cdata = bpy.data.cameras.new(cname)
        cobj = bpy.data.objects.new(cname, cdata)
        col.objects.link(cobj)
        loc_v = Vector(loc)
        tgt_v = Vector(tgt)
        point_camera(cobj, loc_v, tgt_v, lens_mm)
        bpy.context.view_layer.update()

        hfov_deg = round(math.degrees(2.0 * math.atan(36.0 / (2.0 * lens_mm))), 2)
        vfov_deg = round(math.degrees(2.0 * math.atan((36.0 * RES_Y / RES_X) / (2.0 * lens_mm))), 2)
        yaw_deg, pitch_deg, roll_deg = compute_yaw_pitch_roll(loc_v, tgt_v)
        dist_m = round((tgt_v - loc_v).length, 2)

        lm_pool = EXT_LANDMARKS_3D if zone == "exterior" else INT_LANDMARKS_3D
        visible_landmarks = []
        for lm_name, lm_pos in lm_pool.items():
            if zone == "interior":
                if lm_name == "cupula_interior" and pitch_deg < 20:
                    continue
                if lm_name == "abside_capilla" and code not in ("I18", "I19", "I44"):
                    continue
                if lm_name.startswith("vitral_oeste_") and code not in ("I15", "I31", "I32", "I33", "I13", "I14", "I37", "I39"):
                    continue
            co_ndc = world_to_camera_view(scene, cobj, lm_pos)
            if co_ndc.z > 0.6 and 0.05 <= co_ndc.x <= 0.95 and 0.05 <= co_ndc.y <= 0.95:
                visible_landmarks.append({
                    "id": lm_name,
                    "u": round(float(co_ndc.x), 4),
                    "v": round(float(1.0 - co_ndc.y), 4),
                    "world_m": [round(lm_pos.x, 2), round(lm_pos.y, 2), round(lm_pos.z, 2)],
                    "distance_m": round(float(co_ndc.z), 2)
                })
        visible_landmarks.sort(key=lambda item: item["distance_m"])
        visible_landmarks = visible_landmarks[:5]

        scene.camera = cobj
        scene.view_settings.exposure = exp
        render_file = f"renders/{code}.jpg"
        overlay_file = f"overlays/{code}_overlay.png"
        scene.render.filepath = os.path.join(PACK_DIR, render_file)
        bpy.ops.render.render(write_still=True)

        manifest["shots"].append({
            "id": code,
            "blender_camera_name": cname,
            "zone": zone,
            "group": grp,
            "priority": priority,
            "title": title,
            "instructions_es": instr,
            "assets": {
                "reference_render": render_file,
                "transparent_edge_overlay": overlay_file
            },
            "position_local_m": {"x": loc[0], "y": loc[1], "z": loc[2]},
            "target_local_m": {"x": tgt[0], "y": tgt[1], "z": tgt[2]},
            "distance_to_target_m": dist_m,
            "orientation_local_deg": {
                "yaw_from_church_north": yaw_deg,
                "pitch": pitch_deg,
                "roll": roll_deg
            },
            "optics": {
                "focal_length_35mm_eq": lens_mm,
                "hfov_deg": hfov_deg,
                "vfov_deg": vfov_deg,
                "phone_zoom_label": phone_zoom,
                "aspect_ratio": "4:3"
            },
            "guidance": {
                "use_gps": (zone == "exterior"),
                "gps_acceptance_radius_m": gps_rad,
                "min_alignment_score_pct": min_score
            },
            "landmarks_2d": visible_landmarks
        })
        print(f"Exported {code} ({grp}): yaw={yaw_deg}°, pitch={pitch_deg}°, lms={len(visible_landmarks)}")

    for fname in ("manifest.json", "shots_manifest.json"):
        with open(os.path.join(PACK_DIR, fname), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
    print("Saved 60-shot manifest.json and shots_manifest.json.")

    scene.camera = prev_cam
    scene.view_settings.exposure = prev_exp
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.cycles.samples = 48
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)


if __name__ == "__main__":
    main()
