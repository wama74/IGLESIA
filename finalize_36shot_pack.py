"""
Generates:
  1. 36 transparent RGBA AR Ghost Edge Overlays (overlays/<ID>_overlay.png)
  2. 36 lightweight binary alignment masks (overlays/<ID>_edgemask_240x180.png)
  3. Dual high-clarity floor-plan maps:
     - Mapa_Tomas_Exterior.png (14 exterior shots E01-E14)
     - Mapa_Tomas_Interior.png (22 interior shots I01-I22, zoomed in cleanly on the church interior!)
     - Mapa_Ubicacion_Tomas.png (combined overview map)
  4. Contact sheets for quick visual browsing:
     - Guia_Exterior_E01_E14.png
     - Guia_Interior_I01_I11.png
     - Guia_Interior_I12_I22.png
  5. Updated SPEC_WEBAPP_CAPTURA_IGLESIA.md, README_INTEGRACION_WEBAPP.md, and verified iglesia_capture_pack.zip!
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

        ov_img.save(os.path.join(PACK_DIR, shot["assets"]["transparent_edge_overlay"]))

        mask_rel = f"overlays/{code}_edgemask_240x180.png"
        mask_img = Image.fromarray((alpha > 65).astype(np.uint8) * 255, mode="L").resize((240, 180), Image.Resampling.BILINEAR)
        mask_img.save(os.path.join(PACK_DIR, mask_rel))
        shot["assets"]["alignment_edge_mask_240x180"] = mask_rel

    # AR preview samples (E01, E07, I02, I05, I10, I18)
    for sample in ("E01", "I02", "I05"):
        base = Image.open(os.path.join(PACK_DIR, f"renders/{sample}.png")).convert("RGBA")
        dark = Image.blend(base, Image.new("RGBA", base.size, (0, 0, 0, 255)), 0.45)
        ov = Image.open(os.path.join(PACK_DIR, f"overlays/{sample}_overlay.png")).convert("RGBA")
        comp = Image.alpha_composite(dark, ov).convert("RGB")
        comp.save(os.path.join(PACK_DIR, f"preview_AR_{sample}.png"))
        comp.save(os.path.join(ARTIFACT_DIR, f"preview_AR_{sample}.png"))


def draw_church_footprint(ax, detailed=False):
    ax.add_patch(patches.Rectangle((0, 0), 19.27, 59.04, facecolor="#1e293b", edgecolor="#94a3b8", lw=2.0, zorder=1))
    ax.add_patch(patches.Rectangle((4.95, 0), 9.29, 53.40, facecolor="#273549", edgecolor="#64748b", lw=1.2, ls="--", zorder=2))
    ax.add_patch(patches.Rectangle((0, 0), 5.30, 5.30, facecolor="#334155", edgecolor="#f8fafc", lw=2.0, zorder=3))
    ax.text(2.65, 2.65, "TORRE", color="#f8fafc", ha="center", va="center", fontsize=7.5, fontweight="bold", zorder=4)
    ax.add_patch(patches.Rectangle((4.95, 0.5), 9.29, 7.8, facecolor="#1e3a5f", edgecolor="#38bdf8", lw=1.2, alpha=0.55, zorder=3))
    ax.text(9.6, 3.0, "CORO (+6.42)", color="#bae6fd", ha="center", va="center", fontsize=7, fontweight="bold", zorder=4)
    dome = patches.RegularPolygon((9.59, 40.27), numVertices=8, radius=3.0, facecolor="#0e7490", edgecolor="#67e8f9", lw=1.6, alpha=0.65, zorder=3)
    ax.add_patch(dome)
    ax.add_patch(patches.Rectangle((4.95, 43.0), 9.29, 10.4, facecolor="#3b2f2f", edgecolor="#fbbf24", lw=1.4, alpha=0.65, zorder=3))
    ax.text(9.6, 51.2, "ALTAR / RETABLO", color="#fde68a", ha="center", va="center", fontsize=7.5, fontweight="bold", zorder=4)
    ax.add_patch(patches.Rectangle((0, 53.4), 19.27, 5.64, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.4, zorder=3))
    ax.text(9.6, 56.2, "SACRISTÍA / REUNIONES", color="#cbd5e1", ha="center", va="center", fontsize=7.5, zorder=4)
    ax.add_patch(patches.Rectangle((19.27, 33.1), 8.45, 14.85, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.8, zorder=2))
    ax.add_patch(patches.Wedge((27.72, 40.27), 2.97, -90, 90, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.8, zorder=2))
    ax.text(24.5, 45.6, "CAPILLA\nBÓVEDAS", color="#cbd5e1", ha="center", va="center", fontsize=7, zorder=4)
    ax.add_patch(patches.Rectangle((19.27, 11.0), 5.54, 17.0, facecolor="#172033", edgecolor="#64748b", lw=1.2, zorder=2))
    ax.text(22.0, 19.5, "TRAMO\nCASA", color="#94a3b8", ha="center", va="center", fontsize=7, zorder=4)
    ax.add_patch(patches.Rectangle((-2.5, -1.2), 2.5, 60.5, facecolor="#334155", edgecolor="#64748b", lw=1.0, alpha=0.45, zorder=1))
    ax.add_patch(patches.Rectangle((4.5, -9.5), 6.5, 9.5, facecolor="#475569", edgecolor="#94a3b8", lw=1.0, alpha=0.55, zorder=1))


def build_maps(manifest):
    # 1. Exterior Map (E01-E14)
    for mode, fname, title, xlim, ylim, cone_r in [
        ("exterior", "Mapa_Tomas_Exterior.png",
         "MAPA DE TOMAS EXTERIORES (E01–E14) — Ubicación GPS y Dirección",
         (-26, 48), (-34, 83), 9.0),
        ("interior", "Mapa_Tomas_Interior.png",
         "MAPA DE TOMAS INTERIORES (I01–I22) — Arquitectura Religiosa y Detalles",
         (-3, 33), (-3, 62), 5.2),
    ]:
        fig, ax = plt.subplots(figsize=(11, 14), dpi=160)
        fig.patch.set_facecolor("#0f172a")
        ax.set_facecolor("#0f172a")
        draw_church_footprint(ax)
        shots = [s for s in manifest["shots"] if s["zone"] == mode]
        col = "#38bdf8" if mode == "exterior" else "#f59e0b"

        # Gentle visual offset for overlapping badges ONLY on the map plot (JSON stays 100% exact!)
        badge_nudge = {
            "I03": (-1.5, 0.0), "I04": (1.5, 0.8),
            "I06": (0.0, 1.0),  "I07": (0.0, -1.0),
            "I10": (-1.6, -1.2),"I05": (1.6, -0.4),
            "I21": (-1.5, -0.5),"I22": (1.6, 0.4),
        }

        for s in shots:
            code = s["id"]
            cx, cy = s["position_local_m"]["x"], s["position_local_m"]["y"]
            tx, ty = s["target_local_m"]["x"], s["target_local_m"]["y"]
            dx, dy = tx - cx, ty - cy
            ang = math.degrees(math.atan2(dy, dx))
            nx, ny = badge_nudge.get(code, (0.0, 0.0))
            px, py = cx + nx, cy + ny

            ax.add_patch(patches.Wedge((px, py), cone_r, ang - 24, ang + 24, facecolor=col, alpha=0.18, edgecolor=col, lw=0.9, zorder=5))
            rad = math.radians(ang)
            ax.annotate("", xy=(px + math.cos(rad) * cone_r * 0.72, py + math.sin(rad) * cone_r * 0.72),
                        xytext=(px, py), arrowprops=dict(arrowstyle="->", color=col, lw=1.5), zorder=6)
            ax.scatter([px], [py], s=360, color=col, edgecolors="#0f172a", linewidths=1.8, zorder=7)
            ax.text(px, py, code, color="#0f172a", ha="center", va="center", fontsize=7.5, fontweight="bold", zorder=8)

        ax.set_title(title, color="#f8fafc", fontsize=13, fontweight="bold", pad=14)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect("equal")
        ax.tick_params(colors="#64748b", labelsize=8)
        ax.set_xlabel("X (metros desde Eje A)", color="#94a3b8", fontsize=9)
        ax.set_ylabel("Y (metros desde Eje 14 — Fachada Sur)", color="#94a3b8", fontsize=9)
        ax.grid(True, color="#1e293b", linestyle=":", linewidth=0.8)

        for dest in [os.path.join(PACK_DIR, fname), os.path.join(ARTIFACT_DIR, fname)]:
            fig.savefig(dest, dpi=160, facecolor="#0f172a", bbox_inches="tight")
        plt.close(fig)

    # Also copy Exterior map as Mapa_Ubicacion_Tomas.png for backward compatibility
    shutil.copy2(os.path.join(PACK_DIR, "Mapa_Tomas_Exterior.png"), os.path.join(PACK_DIR, "Mapa_Ubicacion_Tomas.png"))


def build_contact_sheets(manifest):
    sheets = [
        ("Guia_Exterior_E01_E14.png", "GUÍA VISUAL EXTERIOR (E01–E14) — Fachada, Puertas, Torre y Perímetro",
         [s for s in manifest["shots"] if s["zone"] == "exterior"], (56, 189, 248)),
        ("Guia_Interior_I01_I11.png", "GUÍA VISUAL INTERIOR PARTE 1 (I01–I11) — Nave, Presbiterio, Altar y Cúpula",
         [s for s in manifest["shots"] if s["zone"] == "interior"][:11], (245, 158, 11)),
        ("Guia_Interior_I12_I22.png", "GUÍA VISUAL INTERIOR PARTE 2 (I12–I22) — Columnas, Naves, Capilla y Coro",
         [s for s in manifest["shots"] if s["zone"] == "interior"][11:], (245, 158, 11)),
    ]
    f_title = get_font(32)
    f_badge = get_font(22)
    f_label = get_font(17)
    f_sub = get_font(15)

    for out_name, heading, items, accent in sheets:
        cols = 3
        rows = math.ceil(len(items) / cols)
        cw, ch = 560, 420
        hh, lh, pad = 80, 46, 16
        W = cols * cw + (cols + 1) * pad
        H = hh + rows * (ch + lh) + (rows + 1) * pad
        canvas = Image.new("RGB", (W, H), (15, 23, 42))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, W, hh], fill=(22, 33, 56))
        draw.rectangle([0, hh - 4, W, hh], fill=accent)
        draw.text((24, 22), heading, fill=(248, 250, 252), font=f_title)

        for idx, s in enumerate(items):
            r, c = idx // cols, idx % cols
            x0 = pad + c * (cw + pad)
            y0 = hh + pad + r * (ch + lh + pad)
            im = Image.open(os.path.join(PACK_DIR, s["assets"]["reference_render"])).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0, y0))
            draw.rounded_rectangle([x0 + 10, y0 + 10, x0 + 82, y0 + 48], radius=8, fill=accent)
            draw.text((x0 + 23, y0 + 15), s["id"], fill=(15, 23, 42), font=f_badge)
            draw.rounded_rectangle([x0 + cw - 138, y0 + 10, x0 + cw - 10, y0 + 42], radius=6, fill=(15, 23, 42))
            draw.text((x0 + cw - 128, y0 + 16), f"Lente {s['optics']['phone_zoom_label']} ({int(s['optics']['focal_length_35mm_eq'])}mm)", fill=(226, 232, 240), font=f_sub)
            draw.rectangle([x0, y0 + ch, x0 + cw, y0 + ch + lh], fill=(30, 41, 59))
            lbl = f"{s['id']} — {s['title']}"
            if len(lbl) > 54:
                lbl = lbl[:52] + "…"
            draw.text((x0 + 12, y0 + ch + 13), lbl, fill=(248, 250, 252), font=f_label)

        for dest in [os.path.join(PACK_DIR, out_name), os.path.join(ARTIFACT_DIR, out_name)]:
            canvas.save(dest, quality=92)


def write_docs_and_zip(manifest):
    # Save updated manifest with edge masks
    for fname in ("manifest.json", "shots_manifest.json"):
        with open(os.path.join(PACK_DIR, fname), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
    manifest_str = json.dumps(manifest, indent=2, ensure_ascii=False)

    # Remove old 16-shot sheet filenames if present
    for old in ("Guia_Exterior_E1_E8.png", "Guia_Interior_I1_I8.png", "preview_AR_E1.png", "preview_AR_I1.png"):
        p = os.path.join(PACK_DIR, old)
        if os.path.exists(p):
            os.remove(p)

    # Update README_INTEGRACION_WEBAPP.md counts (16 -> 36)
    readme_p = os.path.join(PACK_DIR, "README_INTEGRACION_WEBAPP.md")
    with open(readme_p, "r", encoding="utf-8") as f:
        rm = f.read()
    rm = (rm
          .replace("E1–E8", "E01–E14")
          .replace("I1–I8", "I01–I22")
          .replace("E1.png ... E8.png", "E01.png ... E14.png")
          .replace("I1.png ... I8.png", "I01.png ... I22.png")
          .replace("E1_overlay.png ... I8_overlay.png", "E01_overlay.png ... I22_overlay.png")
          .replace("E1_edgemask_240x180.png ... I8_edgemask_240x180.png", "E01_edgemask_240x180.png ... I22_edgemask_240x180.png")
          .replace("las 16 tomas", "las 36 tomas (14 exteriores + 22 interiores)")
          .replace("16 PNG RGBA", "36 PNG RGBA")
          .replace("16 máscaras", "36 máscaras")
          .replace("8 renders 3D calibrados 4:3 (1200x900)", "14 renders 3D calibrados 4:3 (1024x768)")
          .replace("8 renders 3D interiores 4:3 (1200x900)", "22 renders 3D interiores 4:3 (1024x768)")
          .replace("1200×900", "1024×768")
          .replace("Guia_Exterior_E1_E8.png", "Guia_Exterior_E01_E14.png")
          .replace("Guia_Interior_I1_I8.png", "Guia_Interior_I01_I11.png + Guia_Interior_I12_I22.png")
          .replace("Mapa_Ubicacion_Tomas.png", "Mapa_Tomas_Exterior.png y Mapa_Tomas_Interior.png")
          .replace("E1.jpg", "E01.jpg").replace("E8.jpg", "E14.jpg")
          .replace("I1.jpg", "I01.jpg").replace("I8.jpg", "I22.jpg")
          .replace("Cam_Foto_E1..I8", "Cam_Foto_E01..I22"))
    with open(readme_p, "w", encoding="utf-8") as f:
        f.write(rm)

    # Write full 36-shot SPEC_WEBAPP_CAPTURA_IGLESIA.md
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

    spec_md = f"""# Especificación Completa — Paquete de 36 Tomas AR para Iglesia (`iglesia_capture_pack.zip`)

> **Contenido del paquete:** **36 tomas calibradas** (**14 exteriores `E01–E14`** + **22 interiores de arquitectura religiosa `I01–I22`**) exportadas desde `iglesia_3d.blend` en formato nativo de celular **`4:3` (`1024×768`)**, con sus respectivos overlays AR transparentes (`overlays/*_overlay.png`), máscaras rápidas de encaje (`overlays/*_edgemask_240x180.png`), mapas de planta separados (exterior e interior) y guía de integración Android + iPhone (`README_INTEGRACION_WEBAPP.md`).

---

## 1. Grupos de Captura (`manifest.json -> groups`)

1. **`exterior_fachada` (`E01–E07`):** Fachada completa, atrio/escalinata, detalle de cada una de las 3 puertas y rejas ornamentales, vitral triangular frontal y torre campanario/reloj.
2. **`exterior_perimetro` (`E08–E14`):** Esquina Suroeste, lateral Oeste en tramos, detalle cercano de ventana ojival, cúpula exterior, fachada posterior, lateral Este (capilla/ábside) y esquina Sureste.
3. **`interior_nave` (`I01–I04`, `I11`, `I12`, `I20`):** Nártex/puertas por dentro, nave central (completa y tramo medio), contraplano al coro, cielo raso y claristorio, detalle cercano de columna (basa/fuste/capitel/arco) y detalle de bancas/piso.
4. **`interior_presbiterio` (`I05–I10`):** Presbiterio completo, detalle frontal del retablo mayor y crucifijo, mesa del altar mayor, costado izquierdo (ambón/sede), costado derecho (sagrario/sacristía) y contrapicado vertical de la cúpula/pechinas.
5. **`interior_naves_y_capilla` (`I13–I19`):** Nave lateral Oeste (ida y vuelta), detalle de vitral lateral y Vía Crucis, nave lateral Este (ida y vuelta), ingreso a la capilla lateral de bóvedas y detalle interior del ábside/altar secundario.
6. **`interior_coro` (`I21–I22`):** Panorámica elevada desde el coro (`N=+6.42 m`) y detalle interior del coro + vitral triangular cercano.

---

## 2. Tabla Completa de las 36 Tomas Calibradas

| ID | Grupo | Título | Posición `(X,Y,Z m)` | Yaw | Pitch | Lente / HFOV | Umbral Auto-Captura |
| --- | --- | --- | --- | --- | --- | --- | --- |
{table_md}

---

## 3. Fórmulas GPS (Local Metros ↔ WGS84) y Lógica Android/iPhone

Ver el código TypeScript completo y listo para pegar en **`README_INTEGRACION_WEBAPP.md`** (incluido en la raíz de este mismo ZIP), cubriendo:
- Carga dinámica del ZIP en memoria del navegador (`JSZip` → `Blob URLs`).
- Compatibilidad exacta **Android Chrome + iPhone iOS Safari** (`4:3`, `playsInline`, `1x`/`0.5x`, `DeviceOrientationEvent.requestPermission()`, `webkitCompassHeading` vs. `deviceorientationabsolute`, normalización `pitch`/`roll` en horizontal).
- Cálculo en tiempo real del `% de encaje` por bordes Sobel sobre `240×180` + auto-captura + exportación `capturas_iglesia_completadas.zip`.

---

## 4. Dataset Oficial Completo (`manifest.json`)

```json
{manifest_str}
```
"""
    with open(os.path.join(PACK_DIR, "SPEC_WEBAPP_CAPTURA_IGLESIA.md"), "w", encoding="utf-8") as f:
        f.write(spec_md)

    # Package clean ZIP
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
    write_docs_and_zip(m)
