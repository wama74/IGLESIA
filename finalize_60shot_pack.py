"""
Finalizes the EXHAUSTIVE 60-Shot Web App Capture Pack:
  - 60 RGBA transparent AR Edge Overlays (overlays/<ID>_overlay.png)
  - 60 lightweight binary alignment masks (overlays/<ID>_edgemask_240x180.png)
  - 3 crisp floor-plan maps (Exterior E01-E16, Interior Nave/Altar/Coro, Interior Vitrales/Columnas/Cubiertas)
  - 4 high-res visual contact sheets covering all 60 shots
  - Updated README_INTEGRACION_WEBAPP.md, SPEC_WEBAPP_CAPTURA_IGLESIA.md, CONTRATO_RETORNO_BLENDER.md
  - Verified iglesia_capture_pack.zip (lightweight ~18-24 MB for instant mobile iOS/Android JSZip loading!)
"""
import json
import math
import os
import shutil
import zipfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
PACK_DIR = os.path.join(PROJECT_DIR, "webapp_pack")
ARTIFACT_DIR = r"C:\Users\teami\.gemini\antigravity\brain\3ecebcaf-2016-4d8c-a11c-23502a034c0b"
MANIFEST_PATH = os.path.join(PACK_DIR, "manifest.json")


def sobel_edges(img_rgb: np.ndarray) -> np.ndarray:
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


def generate_overlays(manifest):
    for shot in manifest["shots"]:
        code = shot["id"]
        is_ext = (shot["zone"] == "exterior")
        in_path = os.path.join(PACK_DIR, shot["assets"]["reference_render"])
        im = Image.open(in_path).convert("RGB")
        mag = sobel_edges(np.array(im.filter(ImageFilter.GaussianBlur(radius=0.8))))

        thresh = 0.16 if is_ext else 0.10
        norm = np.clip((mag - thresh) / 0.44, 0.0, 1.0)
        alpha = np.clip((norm ** 0.72) * 255.0, 0, 255).astype(np.uint8)

        h, w = alpha.shape
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        if is_ext:
            rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = 56, 235, 255
        else:
            rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = 255, 200, 60
        rgba[:, :, 3] = alpha

        ov_img = Image.fromarray(rgba, mode="RGBA")
        draw = ImageDraw.Draw(ov_img)
        cx, cy = w // 2, h // 2
        hud_col = (255, 255, 255, 130)
        draw.line([cx - 24, cy, cx - 8, cy], fill=hud_col, width=2)
        draw.line([cx + 8, cy, cx + 24, cy], fill=hud_col, width=2)
        draw.line([cx, cy - 24, cx, cy - 8], fill=hud_col, width=2)
        draw.line([cx, cy + 8, cx, cy + 24], fill=hud_col, width=2)

        for lm in shot["landmarks_2d"]:
            lx, ly = int(lm["u"] * w), int(lm["v"] * h)
            draw.ellipse([lx - 11, ly - 11, lx + 11, ly + 11], outline=(255, 80, 120, 225), width=3)
            draw.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=(255, 255, 255, 240))

        ov_img.save(os.path.join(PACK_DIR, shot["assets"]["transparent_edge_overlay"]), optimize=True)

        mask_rel = f"overlays/{code}_edgemask_240x180.png"
        mask_img = Image.fromarray((alpha > 65).astype(np.uint8) * 255, mode="L").resize((240, 180), Image.Resampling.BILINEAR)
        mask_img.save(os.path.join(PACK_DIR, mask_rel), optimize=True)
        shot["assets"]["alignment_edge_mask_240x180"] = mask_rel


def draw_church_footprint(ax):
    ax.add_patch(patches.Rectangle((0, 0), 19.27, 59.04, facecolor="#1e293b", edgecolor="#94a3b8", lw=2.0, zorder=1))
    ax.add_patch(patches.Rectangle((4.95, 0), 9.29, 53.40, facecolor="#273549", edgecolor="#64748b", lw=1.2, ls="--", zorder=2))
    ax.add_patch(patches.Rectangle((0, 0), 5.30, 5.30, facecolor="#334155", edgecolor="#f8fafc", lw=2.0, zorder=3))
    ax.text(2.65, 2.65, "TORRE", color="#f8fafc", ha="center", va="center", fontsize=7.5, fontweight="bold", zorder=4)
    ax.add_patch(patches.Rectangle((4.95, 0.5), 9.29, 7.8, facecolor="#1e3a5f", edgecolor="#38bdf8", lw=1.2, alpha=0.55, zorder=3))
    ax.text(9.6, 2.2, "CORO (+6.42)", color="#bae6fd", ha="center", va="center", fontsize=7, fontweight="bold", zorder=4)
    ax.add_patch(patches.RegularPolygon((9.59, 40.27), numVertices=8, radius=3.0, facecolor="#0e7490", edgecolor="#67e8f9", lw=1.6, alpha=0.65, zorder=3))
    ax.add_patch(patches.Rectangle((4.95, 43.0), 9.29, 10.4, facecolor="#3b2f2f", edgecolor="#fbbf24", lw=1.4, alpha=0.65, zorder=3))
    ax.text(9.6, 51.8, "ALTAR / RETABLO", color="#fde68a", ha="center", va="center", fontsize=7.5, fontweight="bold", zorder=4)
    ax.add_patch(patches.Rectangle((0, 53.4), 19.27, 5.64, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.4, zorder=3))
    ax.text(9.6, 56.2, "SACRISTÍA / REUNIONES", color="#cbd5e1", ha="center", va="center", fontsize=7.5, zorder=4)
    ax.add_patch(patches.Rectangle((19.27, 33.1), 8.45, 14.85, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.8, zorder=2))
    ax.add_patch(patches.Wedge((27.72, 40.27), 2.97, -90, 90, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.8, zorder=2))
    ax.text(24.5, 45.8, "CAPILLA\nBÓVEDAS", color="#cbd5e1", ha="center", va="center", fontsize=7, zorder=4)
    ax.add_patch(patches.Rectangle((19.27, 11.0), 5.54, 17.0, facecolor="#172033", edgecolor="#64748b", lw=1.2, zorder=2))
    ax.text(22.0, 19.5, "TRAMO\nCASA", color="#94a3b8", ha="center", va="center", fontsize=7, zorder=4)
    ax.add_patch(patches.Rectangle((-2.5, -1.2), 2.5, 60.5, facecolor="#334155", edgecolor="#64748b", lw=1.0, alpha=0.45, zorder=1))
    ax.add_patch(patches.Rectangle((4.5, -9.5), 6.5, 9.5, facecolor="#475569", edgecolor="#94a3b8", lw=1.0, alpha=0.55, zorder=1))


def build_maps(manifest):
    map_specs = [
        ("Mapa_Tomas_Exterior.png",
         "MAPA EXTERIOR (16 Tomas: E01–E16) — Fachada, Puertas con Arte, Torre y Perímetro",
         [s for s in manifest["shots"] if s["zone"] == "exterior"],
         "#38bdf8", (-26, 48), (-34, 83), 8.8),
        ("Mapa_Tomas_Interior_A.png",
         "MAPA INTERIOR A (23 Tomas) — Puertas, Nave Central, Presbiterio, Altar y Retablo",
         [s for s in manifest["shots"] if s["group"] in ("interior_ingreso_nave", "interior_presbiterio", "interior_naves_capilla_coro") and s["id"] not in ("I13","I14","I16","I17")],
         "#f59e0b", (-3, 33), (-3, 62), 4.8),
        ("Mapa_Tomas_Interior_B.png",
         "MAPA INTERIOR B (21 Tomas) — Vitrales, Entre Columnas, Diagonales y Cubiertas",
         [s for s in manifest["shots"] if s["group"] in ("interior_vitrales", "interior_columnas_diagonales", "interior_cubiertas_cupula") or s["id"] in ("I13","I14","I16","I17")],
         "#34d399", (-3, 33), (-3, 62), 5.0),
    ]

    nudge = {
        "E02": (-1.8, -0.4), "E06": (1.8, -1.2), "E15": (1.6, 0.2), "E03": (-1.4, -0.4),
        "E16": (-1.5, 0.4),  "E04": (1.4, -0.4),
        "I03": (-1.6, 0.0),  "I04": (1.6, 0.8),
        "I06": (-1.6, 0.2),  "I29": (1.6, 0.0),  "I25": (-1.6, 1.4), "I26": (1.6, 0.5),
        "I30": (0.0, 2.0),   "I21": (-1.6, -0.4),"I22": (1.6, 0.6),  "I23": (1.6, -0.8),
        "I34": (1.0, 0.5),   "I35": (-1.0, 0.5), "I11": (-1.4, -0.6),"I12": (1.4, 0.6),
        "I41": (1.4, -0.5),  "I10": (-1.4, -1.0),"I42": (-1.0, 0.8), "I43": (1.0, 0.8),
    }

    for fname, title, shots, col, xlim, ylim, cone_r in map_specs:
        fig, ax = plt.subplots(figsize=(11, 14), dpi=150)
        fig.patch.set_facecolor("#0f172a")
        ax.set_facecolor("#0f172a")
        draw_church_footprint(ax)
        for s in shots:
            code = s["id"]
            cx, cy = s["position_local_m"]["x"], s["position_local_m"]["y"]
            tx, ty = s["target_local_m"]["x"], s["target_local_m"]["y"]
            ang = math.degrees(math.atan2(ty - cy, tx - cx))
            nx, ny = nudge.get(code, (0.0, 0.0))
            px, py = cx + nx, cy + ny
            ax.add_patch(patches.Wedge((px, py), cone_r, ang - 22, ang + 22, facecolor=col, alpha=0.16, edgecolor=col, lw=0.85, zorder=5))
            rad = math.radians(ang)
            ax.annotate("", xy=(px + math.cos(rad) * cone_r * 0.70, py + math.sin(rad) * cone_r * 0.70),
                        xytext=(px, py), arrowprops=dict(arrowstyle="->", color=col, lw=1.4), zorder=6)
            ax.scatter([px], [py], s=320, color=col, edgecolors="#0f172a", linewidths=1.6, zorder=7)
            ax.text(px, py, code, color="#0f172a", ha="center", va="center", fontsize=7.0, fontweight="bold", zorder=8)

        ax.set_title(title, color="#f8fafc", fontsize=12.5, fontweight="bold", pad=14)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal")
        ax.tick_params(colors="#64748b", labelsize=8)
        ax.set_xlabel("X (metros desde Eje A)", color="#94a3b8", fontsize=9)
        ax.set_ylabel("Y (metros desde Eje 14 — Fachada Sur)", color="#94a3b8", fontsize=9)
        ax.grid(True, color="#1e293b", linestyle=":", linewidth=0.8)

        for dest in [os.path.join(PACK_DIR, fname), os.path.join(ARTIFACT_DIR, fname)]:
            fig.savefig(dest, dpi=150, facecolor="#0f172a", bbox_inches="tight")
        plt.close(fig)

    # Keep canonical names updated
    shutil.copy2(os.path.join(PACK_DIR, "Mapa_Tomas_Exterior.png"), os.path.join(PACK_DIR, "Mapa_Ubicacion_Tomas.png"))
    shutil.copy2(os.path.join(PACK_DIR, "Mapa_Tomas_Interior_A.png"), os.path.join(PACK_DIR, "Mapa_Tomas_Interior.png"))


def build_contact_sheets(manifest):
    # Clean old sheet files
    for old in ("Guia_Exterior_E01_E14.png", "Guia_Interior_I01_I11.png", "Guia_Interior_I12_I22.png"):
        p = os.path.join(PACK_DIR, old)
        if os.path.exists(p):
            os.remove(p)

    ext_shots = [s for s in manifest["shots"] if s["zone"] == "exterior"]
    int_p1 = [s for s in manifest["shots"] if s["group"] in ("interior_ingreso_nave", "interior_presbiterio")]
    int_p2 = [s for s in manifest["shots"] if s["group"] in ("interior_vitrales", "interior_columnas_diagonales")]
    int_p3 = [s for s in manifest["shots"] if s["group"] in ("interior_cubiertas_cupula", "interior_naves_capilla_coro")]

    sheets = [
        ("Guia_01_Exterior_E01_E16.jpg",       f"EXTERIOR ({len(ext_shots)} Tomas) — Fachada, Puertas con Arte, Torre y Perímetro", ext_shots, (56, 189, 248)),
        ("Guia_02_Interior_Nave_Presbiterio.jpg", f"INTERIOR 1 ({len(int_p1)} Tomas) — Puertas Interiores, Nave, Altar y Macros del Retablo", int_p1, (245, 158, 11)),
        ("Guia_03_Interior_Vitrales_Columnas.jpg", f"INTERIOR 2 ({len(int_p2)} Tomas) — Vitrales, Claristorio y Diagonales Entre Columnas", int_p2, (52, 211, 153)),
        ("Guia_04_Interior_Cubiertas_Naves_Coro.jpg", f"INTERIOR 3 ({len(int_p3)} Tomas) — Cubiertas, Cúpula, Bóvedas, Naves, Bancas y Coro", int_p3, (167, 139, 250)),
    ]
    f_title = get_font(30)
    f_badge = get_font(20)
    f_label = get_font(15)
    f_sub = get_font(14)

    for out_name, heading, items, accent in sheets:
        cols = 4
        rows = math.ceil(len(items) / cols)
        cw, ch = 440, 330
        hh, lh, pad = 74, 42, 14
        W = cols * cw + (cols + 1) * pad
        H = hh + rows * (ch + lh) + (rows + 1) * pad
        canvas = Image.new("RGB", (W, H), (15, 23, 42))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, W, hh], fill=(22, 33, 56))
        draw.rectangle([0, hh - 4, W, hh], fill=accent)
        draw.text((22, 20), heading, fill=(248, 250, 252), font=f_title)

        for idx, s in enumerate(items):
            r, c = idx // cols, idx % cols
            x0 = pad + c * (cw + pad)
            y0 = hh + pad + r * (ch + lh + pad)
            im = Image.open(os.path.join(PACK_DIR, s["assets"]["reference_render"])).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0, y0))
            draw.rounded_rectangle([x0 + 8, y0 + 8, x0 + 74, y0 + 40], radius=7, fill=accent)
            draw.text((x0 + 18, y0 + 12), s["id"], fill=(15, 23, 42), font=f_badge)
            draw.rounded_rectangle([x0 + cw - 122, y0 + 8, x0 + cw - 8, y0 + 36], radius=6, fill=(15, 23, 42))
            draw.text((x0 + cw - 114, y0 + 13), f"{s['optics']['phone_zoom_label']} ({int(s['optics']['focal_length_35mm_eq'])}mm)", fill=(226, 232, 240), font=f_sub)
            draw.rectangle([x0, y0 + ch, x0 + cw, y0 + ch + lh], fill=(30, 41, 59))
            lbl = f"{s['id']} — {s['title']}"
            if len(lbl) > 48:
                lbl = lbl[:46] + "…"
            draw.text((x0 + 10, y0 + ch + 12), lbl, fill=(248, 250, 252), font=f_label)

        for dest in [os.path.join(PACK_DIR, out_name), os.path.join(ARTIFACT_DIR, out_name)]:
            canvas.save(dest, quality=90)


def update_docs_and_zip(manifest):
    for fname in ("manifest.json", "shots_manifest.json"):
        with open(os.path.join(PACK_DIR, fname), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
    manifest_str = json.dumps(manifest, indent=2, ensure_ascii=False)

    # Update README_INTEGRACION_WEBAPP.md & CONTRATO_RETORNO_BLENDER.md for 60 shots + .jpg renders
    for doc_name in ("README_INTEGRACION_WEBAPP.md", "CONTRATO_RETORNO_BLENDER.md"):
        p = os.path.join(PACK_DIR, doc_name)
        with open(p, "r", encoding="utf-8") as f:
            txt = f.read()
        txt = (txt
               .replace("IGLESIA_FF_PhotoMatching_36Shots", "IGLESIA_FF_PhotoMatching_60Shots")
               .replace("E01–E14", "E01–E16")
               .replace("I01–I22", "I01–I44")
               .replace("E01.png ... E14.png", "E01.jpg ... E16.jpg")
               .replace("I01.png ... I22.png", "I01.jpg ... I44.jpg")
               .replace("E01_overlay.png ... I22_overlay.png", "E01_overlay.png ... I44_overlay.png")
               .replace("E01_edgemask_240x180.png ... I22_edgemask_240x180.png", "E01_edgemask_240x180.png ... I44_edgemask_240x180.png")
               .replace("las 36 tomas (14 exteriores + 22 interiores)", "las 60 tomas (16 exteriores + 44 interiores exhaustivos)")
               .replace("36 PNG RGBA", "60 PNG RGBA")
               .replace("36 máscaras", "60 máscaras")
               .replace("14 renders 3D", "16 renders 3D")
               .replace("22 renders 3D", "44 renders 3D")
               .replace("renders/<ID>.png", "renders/<ID>.jpg")
               .replace("total_manifest_shots: 36", "total_manifest_shots: 60")
               .replace('"total_manifest_shots": 36', '"total_manifest_shots": 60')
               .replace("hasta E14", "hasta E16")
               .replace("hasta I22", "hasta I44")
               .replace("Cam_Foto_E01..I22", "Cam_Foto_E01..I44"))
        with open(p, "w", encoding="utf-8") as f:
            f.write(txt)

    # Write full 60-shot SPEC_WEBAPP_CAPTURA_IGLESIA.md
    rows = []
    for s in manifest["shots"]:
        o = s["orientation_local_deg"]
        p = s["position_local_m"]
        op = s["optics"]
        g = s["guidance"]
        rows.append(
            f"| **{s['id']}** | `{s['group']}` | {s['title']} "
            f"| `({p['x']}, {p['y']}, {p['z']})` | `{o['yaw_from_church_north']}°` "
            f"| `{o['pitch']:+.1f}°` | `{op['phone_zoom_label']}` (`{int(op['focal_length_35mm_eq'])}mm`, HFOV `{op['hfov_deg']}°`) "
            f"| `≥{g['min_alignment_score_pct']}%` |"
        )
    table_md = "\n".join(rows)

    spec_md = f"""# Especificación Completa — Paquete Exhaustivo de 60 Tomas AR para Iglesia (`iglesia_capture_pack.zip`)

> **Contenido del paquete:** **60 tomas calibradas** (**16 exteriores `E01–E16`** + **44 interiores exhaustivos `I01–I44`**) exportadas desde `iglesia_3d.blend` en formato nativo de celular **`4:3` (`1024×768`)**, optimizado para carga ultrarrápida en móviles (`renders/*.jpg` q=92 + `overlays/*_overlay.png` RGBA lossless + `overlays/*_edgemask_240x180.png`), con 3 mapas de planta, 4 hojas visuales de contacto, 3 mockups de referencia del HUD y el contrato estricto de retorno `CONTRATO_RETORNO_BLENDER.md`.

---

## 1. Organización en 8 Grupos de Captura (`manifest.json -> groups`)

1. **`exterior_fachada` (`E01–E07`, `E15`, `E16`):** Fachada completa, atrio/escalinata, los 3 portales + **macros de arte de la puerta principal y reja forjada lateral**, vitral triangular y torre/reloj.
2. **`exterior_perimetro` (`E08–E14`):** Esquina Suroeste, lateral Oeste por tramos, detalle cercano de ventana ojival, cúpula exterior, fachada posterior Norte, lateral Este (capilla/ábside) y esquina Sureste.
3. **`interior_ingreso_nave` (`I01–I04`, `I23`, `I24`, `I30`):** Nártex, **puertas vistas desde el interior**, nave central completa y tramo medio, contraplano al coro y **vista maestra desde detrás del altar hacia toda la nave y el ingreso**.
4. **`interior_presbiterio` (`I05–I09`, `I25–I29`):** Presbiterio completo, retablo frontal, **4 macros específicos del retablo (centro/sagrario, remate/crucifijo, ala izquierda y ala derecha)**, mesa del altar + **macro de relieve/mármol frontal**, y ambos costados litúrgicos (ambón/sagrario/sacristía).
5. **`interior_vitrales` (`I15`, `I31–I35`):** **4 vitrales laterales distintos** a lo largo del muro Oeste + **2 vistas a los vitrales altos del claristorio** (muro izquierdo y derecho).
6. **`interior_columnas_diagonales` (`I12`, `I36–I40`):** Detalle de capitel/arco y base/piso de columna + **4 vistas diagonales entre columnas** (incluyendo **desde el fondo izquierdo y derecho mirando entre columnas hacia el ingreso**).
7. **`interior_cubiertas_cupula` (`I10`, `I11`, `I41–I44`):** Contrapicado vertical a la cúpula/pechinas, **cubierta central (ida y vuelta)**, **cubiertas de ambas naves laterales** y **contrapicado a las 3 bóvedas de cañón + cupulín** de la capilla Este.
8. **`interior_naves_capilla_coro` (`I13–I14`, `I16–I22`):** Ambas naves laterales (ida y vuelta), capilla de bóvedas y ábside interior, detalle de bancas/piso, panorámica elevada desde el coro y vitral triangular cercano desde el coro.

---

## 2. Tabla Completa de las 60 Tomas Calibradas

| ID | Grupo | Título | Posición `(X,Y,Z m)` | Yaw | Pitch | Lente / HFOV | Umbral Auto-Captura |
| --- | --- | --- | --- | --- | --- | --- | --- |
{table_md}

---

## 3. Integración Android/iPhone y Contrato de Retorno ZIP

- **Carga del ZIP + Compatibilidad Android Chrome / iPhone iOS Safari:** ver **`README_INTEGRACION_WEBAPP.md`** (en la raíz del ZIP).
- **Etiquetado estricto + `capture_index.json` + `spatial_vectors.jsonl` (`pose_vector_12d`) + fotos extra:** ver **`CONTRATO_RETORNO_BLENDER.md`** (en la raíz del ZIP).

---

## 4. Dataset Oficial Completo (`manifest.json`)

```json
{manifest_str}
```
"""
    with open(os.path.join(PACK_DIR, "SPEC_WEBAPP_CAPTURA_IGLESIA.md"), "w", encoding="utf-8") as f:
        f.write(spec_md)

    # Remove stale preview_AR files if needed and generate 3 crisp AR previews (E15, I06, I38)
    for old_p in ("preview_AR_E01.png", "preview_AR_I02.png", "preview_AR_I05.png"):
        op = os.path.join(PACK_DIR, old_p)
        if os.path.exists(op):
            os.remove(op)
    for sample in ("E15", "I25", "I38"):
        base = Image.open(os.path.join(PACK_DIR, f"renders/{sample}.jpg")).convert("RGBA")
        dark = Image.blend(base, Image.new("RGBA", base.size, (0, 0, 0, 255)), 0.45)
        ov = Image.open(os.path.join(PACK_DIR, f"overlays/{sample}_overlay.png")).convert("RGBA")
        comp = Image.alpha_composite(dark, ov).convert("RGB")
        comp.save(os.path.join(PACK_DIR, f"preview_AR_{sample}.jpg"), quality=90)
        comp.save(os.path.join(ARTIFACT_DIR, f"preview_AR_{sample}.jpg"), quality=90)

    # Build verified lightweight ZIP!
    zip_path = os.path.join(PROJECT_DIR, "iglesia_capture_pack.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, dirs, files in os.walk(PACK_DIR):
            dirs.sort()
            for fn in sorted(files):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, PACK_DIR).replace("\\", "/")
                zf.write(full, rel)

    with zipfile.ZipFile(zip_path, "r") as zf:
        bad = zf.testzip()
        names = zf.namelist()
        mb = os.path.getsize(zip_path) / (1024 * 1024)
        print(f"ZIP VERIFIED (bad={bad}): {zip_path} | {len(names)} files | {mb:.2f} MB")


if __name__ == "__main__":
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        m = json.load(f)
    generate_overlays(m)
    build_maps(m)
    build_contact_sheets(m)
    update_docs_and_zip(m)
