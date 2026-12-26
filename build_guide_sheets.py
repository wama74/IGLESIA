"""
Builds:
  1. Mapa_Ubicacion_Tomas.png  - Clean 2D architectural floor-plan map (from ACAD-IGLESIA.dxf)
     with exact standing points & directional viewing cones for E1..E8 (Exterior) and I1..I8 (Interior).
  2. Guia_Exterior_E1_E8.png   - 4x2 mobile/print contact sheet of exterior shots with badges & labels.
  3. Guia_Interior_I1_I8.png   - 4x2 mobile/print contact sheet of interior shots with badges & labels.
"""
import math
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image, ImageDraw, ImageFont
import ezdxf
from ezdxf import bbox

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
GUIDE_DIR = os.path.join(PROJECT_DIR, "guia_fotos")
ARTIFACT_DIR = r"C:\Users\teami\.gemini\antigravity\brain\3ecebcaf-2016-4d8c-a11c-23502a034c0b"

SHOT_META = [
    # Exterior
    ("E1", "Fachada Principal Frontal",         (9.6, -27.0), (8.2, 1.0),   "1x (24mm)", "EXT"),
    ("E2", "Portales, Puertas y Gradas",        (9.6, -12.5), (9.6, 0.2),   "1x (24mm)", "EXT"),
    ("E3", "Esquina SW (Torre + Nave Oeste)",   (-18.0,-22.0),(6.0, 14.0),  "1x / 0.5x", "EXT"),
    ("E4", "Lateral Oeste (Ventanas + Rampa)",  (-14.5, 29.0),(0.0, 29.0),  "1x (24mm)", "EXT"),
    ("E5", "Fachada Posterior (Norte)",         (9.6, 75.0),  (9.6, 59.0),  "1x (24mm)", "EXT"),
    ("E6", "Lateral Este (Bovedas + Abside)",   (41.0, 40.3), (22.0, 40.3), "1x (24mm)", "EXT"),
    ("E7", "Esquina SE (Gradas Este + Alero)",  (27.5, -14.0),(13.0, 4.0),  "1x (24mm)", "EXT"),
    ("E8", "Contrapicado Vitral y Reloj",       (4.8, -15.5), (6.5, 1.5),   "1x / 2x",   "EXT"),
    # Interior
    ("I1", "Nave Central hacia Altar",          (9.6, 11.2),  (9.6, 48.0),  "0.5x (18mm)", "INT"),
    ("I2", "Contraplano Coro y Vitral",         (9.6, 26.0),  (9.6, 0.5),   "0.5x (18mm)", "INT"),
    ("I3", "Presbiterio, Altar y Retablo",      (9.6, 36.5),  (9.6, 52.5),  "1x (24mm)",   "INT"),
    ("I4", "Cupula del Crucero (Hacia Arriba)", (9.6, 34.0),  (9.6, 40.5),  "0.5x Arriba", "INT"),
    ("I5", "Nave Lateral Oeste y Ventanas",     (2.5, 11.5),  (3.2, 42.0),  "0.5x / 1x",   "INT"),
    ("I6", "Capilla Lateral Este (Bovedas)",    (12.5, 40.3), (26.0, 40.3), "0.5x / 1x",   "INT"),
    ("I7", "Nave Lateral Este, Bancas y Piso",  (16.8, 35.0), (14.5, 10.0), "1x (24mm)",   "INT"),
    ("I8", "Panoramica desde el Coro (+6.4m)",  (9.6, 5.2),   (9.6, 44.0),  "0.5x (Coro)", "INT"),
]


def build_floorplan_map():
    fig, ax = plt.subplots(figsize=(11, 14), dpi=160)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")

    # Draw simplified clean architectural footprint matching exact CAD coordinates
    # Main church outline (Axes A..D, 14..1)
    ax.add_patch(patches.Rectangle((0, 0), 19.27, 59.04, facecolor="#1e293b", edgecolor="#94a3b8", lw=2.0, zorder=1))
    # Central Nave (Axes B..C)
    ax.add_patch(patches.Rectangle((4.95, 0), 9.29, 53.40, facecolor="#273549", edgecolor="#64748b", lw=1.2, ls="--", zorder=2))
    # Bell Tower footprint (SW corner)
    ax.add_patch(patches.Rectangle((0, 0), 5.30, 5.30, facecolor="#334155", edgecolor="#f8fafc", lw=2.2, zorder=3))
    ax.text(2.65, 2.65, "TORRE", color="#f8fafc", ha="center", va="center", fontsize=8, fontweight="bold", zorder=4)
    # Choir Loft
    ax.add_patch(patches.Rectangle((4.95, 0.5), 9.29, 7.8, facecolor="#1e3a5f", edgecolor="#38bdf8", lw=1.2, alpha=0.65, zorder=3))
    ax.text(9.6, 4.4, "CORO\n(N=+6.42)", color="#bae6fd", ha="center", va="center", fontsize=7.5, fontweight="bold", zorder=4)
    # Crossing Dome octagon
    dome_circle = patches.RegularPolygon((9.59, 40.27), numVertices=8, radius=3.0, facecolor="#0e7490", edgecolor="#67e8f9", lw=1.8, alpha=0.75, zorder=3)
    ax.add_patch(dome_circle)
    ax.text(9.59, 40.27, "CÚPULA", color="#ecfeff", ha="center", va="center", fontsize=7, fontweight="bold", zorder=4)
    # Sanctuary / Altar
    ax.add_patch(patches.Rectangle((4.95, 43.0), 9.29, 10.4, facecolor="#3b2f2f", edgecolor="#fbbf24", lw=1.4, alpha=0.7, zorder=3))
    ax.text(9.6, 48.2, "ALTAR\n(N=+0.90)", color="#fde68a", ha="center", va="center", fontsize=8, fontweight="bold", zorder=4)
    # Rear sacristy
    ax.add_patch(patches.Rectangle((0, 53.4), 19.27, 5.64, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.4, zorder=3))
    ax.text(9.6, 56.2, "SACRISTÍA / REUNIONES", color="#cbd5e1", ha="center", va="center", fontsize=7.5, zorder=4)
    # East Side Chapel (Área de Bóvedas) + Semicircular Apse
    ax.add_patch(patches.Rectangle((19.27, 33.1), 8.45, 14.85, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.8, zorder=2))
    apse = patches.Wedge((27.72, 40.27), 2.97, -90, 90, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.8, zorder=2)
    ax.add_patch(apse)
    ax.text(23.8, 40.27, "CAPILLA\nBÓVEDAS", color="#cbd5e1", ha="center", va="center", fontsize=7.5, zorder=4)
    # East Casa annex
    ax.add_patch(patches.Rectangle((19.27, 11.0), 5.54, 17.0, facecolor="#172033", edgecolor="#64748b", lw=1.4, zorder=2))
    ax.text(22.0, 19.5, "TRAMO\nCASA", color="#94a3b8", ha="center", va="center", fontsize=7.5, zorder=4)
    # Front Stairs & West Sidewalk
    ax.add_patch(patches.Rectangle((-2.5, -1.2), 2.5, 60.5, facecolor="#334155", edgecolor="#64748b", lw=1.0, alpha=0.5, zorder=1))
    ax.add_patch(patches.Rectangle((4.5, -9.5), 6.5, 9.5, facecolor="#475569", edgecolor="#94a3b8", lw=1.0, alpha=0.6, zorder=1))
    ax.text(7.7, -5.0, "GRADAS", color="#e2e8f0", ha="center", va="center", fontsize=7, zorder=4)

    # Street labels
    ax.text(-16.0, 30.0, "CALLE LATERAL OESTE (EN PENDIENTE)", color="#64748b", rotation=90, ha="center", va="center", fontsize=9, fontweight="bold")
    ax.text(10.0, -32.0, "FRENTE / ACCESO PRINCIPAL (SUR)", color="#94a3b8", ha="center", va="center", fontsize=10, fontweight="bold")
    ax.text(10.0, 81.0, "FACHADA POSTERIOR (NORTE)", color="#94a3b8", ha="center", va="center", fontsize=9, fontweight="bold")

    # Plot each camera position + viewing cone + badge
    for code, title, (cx, cy), (tx, ty), mode, kind in SHOT_META:
        dx, dy = tx - cx, ty - cy
        ang = math.degrees(math.atan2(dy, dx))
        is_ext = (kind == "EXT")
        color = "#38bdf8" if is_ext else "#f59e0b"
        cone_r = 10.5 if is_ext else 7.5
        fov = 26 if is_ext else 32
        cone = patches.Wedge((cx, cy), cone_r, ang - fov, ang + fov, facecolor=color, alpha=0.22, edgecolor=color, lw=1.0, zorder=5)
        ax.add_patch(cone)
        # Arrow direction
        rad = math.radians(ang)
        ax.annotate(
            "", xy=(cx + math.cos(rad) * (cone_r * 0.72), cy + math.sin(rad) * (cone_r * 0.72)),
            xytext=(cx, cy), arrowprops=dict(arrowstyle="->", color=color, lw=1.8), zorder=6
        )
        # Badge circle
        ax.scatter([cx], [cy], s=420, color=color, edgecolors="#0f172a", linewidths=2.0, zorder=7)
        ax.text(cx, cy, code, color="#0f172a", ha="center", va="center", fontsize=8.5, fontweight="bold", zorder=8)

    # Legend & Title
    ax.set_title("MAPA DE UBICACIÓN DE TOMAS FOTOGRÁFICAS — IGLESIA\nAzul (E1–E8): Tomas Exteriores  |  Ámbar (I1–I8): Tomas Interiores",
                 color="#f8fafc", fontsize=13, fontweight="bold", pad=16)
    ax.set_xlim(-25, 48)
    ax.set_ylim(-35, 84)
    ax.set_aspect("equal")
    ax.tick_params(colors="#64748b", labelsize=8)
    ax.set_xlabel("X (metros desde Eje A)", color="#94a3b8", fontsize=9)
    ax.set_ylabel("Y (metros desde Eje 14 — Fachada Frontal)", color="#94a3b8", fontsize=9)
    ax.grid(True, color="#1e293b", linestyle=":", linewidth=0.8)

    for dest in [os.path.join(GUIDE_DIR, "Mapa_Ubicacion_Tomas.png"), os.path.join(ARTIFACT_DIR, "Mapa_Ubicacion_Tomas.png")]:
        fig.savefig(dest, dpi=160, facecolor="#0f172a", bbox_inches="tight")
        print("Saved:", dest)
    plt.close(fig)


def get_font(size):
    for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def build_contact_sheet(kind, title_text, out_name):
    items = [m for m in SHOT_META if m[5] == kind]
    cols, rows = 2, 4
    cell_w, cell_h = 800, 533
    header_h = 88
    label_h = 54
    pad = 20

    W = cols * cell_w + (cols + 1) * pad
    H = header_h + rows * (cell_h + label_h) + (rows + 1) * pad
    canvas = Image.new("RGB", (W, H), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)

    f_title = get_font(34)
    f_badge = get_font(28)
    f_label = get_font(22)
    f_sub = get_font(18)

    accent = (56, 189, 248) if kind == "EXT" else (245, 158, 11)
    draw.rectangle([0, 0, W, header_h], fill=(22, 33, 56))
    draw.rectangle([0, header_h - 4, W, header_h], fill=accent)
    draw.text((28, 22), title_text, fill=(248, 250, 252), font=f_title)

    for idx, (code, stitle, loc, tgt, mode, _) in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell_w + pad)
        y0 = header_h + pad + r * (cell_h + label_h + pad)

        img_path = os.path.join(GUIDE_DIR, f"{code}.png")
        if os.path.exists(img_path):
            im = Image.open(img_path).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0, y0))

        # Top-left shot badge
        draw.rounded_rectangle([x0 + 14, y0 + 14, x0 + 96, y0 + 62], radius=10, fill=accent)
        draw.text((x0 + 34, y0 + 20), code, fill=(15, 23, 42), font=f_badge)

        # Top-right lens pill
        pill_w = 185
        draw.rounded_rectangle([x0 + cell_w - pill_w - 14, y0 + 14, x0 + cell_w - 14, y0 + 54], radius=8, fill=(15, 23, 42))
        draw.text((x0 + cell_w - pill_w, y0 + 22), f"Lente: {mode}", fill=(226, 232, 240), font=f_sub)

        # Bottom label strip
        draw.rectangle([x0, y0 + cell_h, x0 + cell_w, y0 + cell_h + label_h], fill=(30, 41, 59))
        draw.text((x0 + 16, y0 + cell_h + 13), f"{code} — {stitle}", fill=(248, 250, 252), font=f_label)

    for dest in [os.path.join(GUIDE_DIR, out_name), os.path.join(ARTIFACT_DIR, out_name)]:
        canvas.save(dest, quality=94)
        print("Saved:", dest)


if __name__ == "__main__":
    build_floorplan_map()
    build_contact_sheet("EXT", "GUÍA DE TOMAS EXTERIORES (E1–E8) — Mismo Ángulo en Sitio", "Guia_Exterior_E1_E8.png")
    build_contact_sheet("INT", "GUÍA DE TOMAS INTERIORES (I1–I8) — Mismo Ángulo en Sitio", "Guia_Interior_I1_I8.png")
