"""
Generates 3 high-resolution smartphone landscape viewfinder UI mockups showing
exactly what the user sees on their phone while aligning and auto-capturing:
  1. Mockup_Captura_01_Alineando.png  - Real church photo slightly misaligned + E08 AR overlay (62% Amber)
  2. Mockup_Captura_02_Encajado.png   - Real church photo aligned with E08 AR overlay + Ghost Render (89% Green Auto-Capture!)
  3. Mockup_Captura_03_Interior.png   - Interior Nave I02 AR overlay + Ghost Render (84% Green Auto-Capture!)
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageChops

PACK_DIR = r"C:\wama\IGLESIA_FF\webapp_pack"
ART_DIR = r"C:\Users\teami\.gemini\antigravity\brain\3ecebcaf-2016-4d8c-a11c-23502a034c0b"
REAL_PHOTO_SW = os.path.join(ART_DIR, ".user_uploaded", "media_1798235047788_8c027378.jpg")
REAL_PHOTO_FRONT = os.path.join(ART_DIR, ".user_uploaded", "media_1798234960460_8b466d84.jpg")
OUT_DIR = os.path.join(r"C:\wama\IGLESIA_FF", "mockups_app")
os.makedirs(OUT_DIR, exist_ok=True)


def font(size, bold=True):
    paths = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold else
        [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def fit_cover(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    sw, sh = im.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = int(sw * scale), int(sh * scale)
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - target_w) // 2
    y0 = (nh - target_h) // 2
    return r.crop((x0, y0, x0 + target_w, y0 + target_h))


def build_phone_screen(
    out_name: str,
    shot_id: str,
    shot_title: str,
    zone: str,
    lens_label: str,
    camera_bg: Image.Image,
    render_img: Image.Image,
    overlay_img: Image.Image,
    ghost_opacity: float,
    overlay_tint: tuple,
    score_pct: int,
    status_color: tuple,
    top_pill_text: str,
    yaw_hint: str,
    pitch_hint: str,
    roll_deg: float,
    pos_badge: str,
    auto_capturing: bool,
    mode_active: str,
):
    # Full landscape smartphone frame: 1920x920 (approx 20:9 modern Android/iPhone)
    W, H = 1920, 920
    canvas = Image.new("RGBA", (W, H), (8, 12, 20, 255))
    draw = ImageDraw.Draw(canvas)

    # Outer phone bezel
    draw.rounded_rectangle([14, 14, W - 14, H - 14], radius=48, fill=(11, 16, 28, 255), outline=(51, 65, 85, 255), width=5)

    # Centered exact 4:3 viewfinder box: height = 840 -> width = 1120!
    vh = 840
    vw = 1120
    vx0 = (W - vw) // 2
    vy0 = (H - vh) // 2

    # 1. Live Camera Feed (4:3)
    cam = fit_cover(camera_bg.convert("RGBA"), vw, vh)
    # 2. Semi-transparent 3D Ghost Render blended onto live feed
    ghost = render_img.convert("RGBA").resize((vw, vh), Image.Resampling.LANCZOS)
    if ghost_opacity > 0:
        cam = Image.blend(cam, ghost, ghost_opacity)
    # 3. Transparent AR Edge Overlay composited on top (re-tinted if green locked!)
    ov = overlay_img.convert("RGBA").resize((vw, vh), Image.Resampling.LANCZOS)
    if overlay_tint is not None:
        r_c, g_c, b_c = overlay_tint
        px = ov.load()
        for y in range(vh):
            for x in range(vw):
                r, g, b, a = px[x, y]
                if a > 25 and not (r > 220 and g < 120):  # preserve red landmark circles!
                    px[x, y] = (r_c, g_c, b_c, a)
    vf = Image.alpha_composite(cam, ov)
    canvas.paste(vf, (vx0, vy0))

    # Viewfinder border glow (amber when aligning, bright green when locked!)
    border_w = 6 if auto_capturing else 3
    draw.rectangle([vx0, vy0, vx0 + vw, vy0 + vh], outline=status_color + (255,), width=border_w)

    # Corner L-brackets inside viewfinder
    bl = 34
    for cx, cy, dx, dy in [
        (vx0 + 16, vy0 + 16, 1, 1),
        (vx0 + vw - 16, vy0 + 16, -1, 1),
        (vx0 + 16, vy0 + vh - 16, 1, -1),
        (vx0 + vw - 16, vy0 + vh - 16, -1, -1),
    ]:
        draw.line([cx, cy, cx + dx * bl, cy], fill=status_color + (255,), width=5)
        draw.line([cx, cy, cx, cy + dy * bl], fill=status_color + (255,), width=5)

    # Artificial Horizon Level Bar in center of viewfinder
    hcx, hcy = vx0 + vw // 2, vy0 + vh // 2
    rad = math.radians(roll_deg)
    hl = 78
    lx0, ly0 = hcx - math.cos(rad) * hl, hcy - math.sin(rad) * hl
    lx1, ly1 = hcx + math.cos(rad) * hl, hcy + math.sin(rad) * hl
    lvl_col = (34, 197, 94, 240) if abs(roll_deg) <= 3.0 else (250, 204, 21, 230)
    # Fixed reference ticks
    draw.line([hcx - 102, hcy, hcx - 84, hcy], fill=(255, 255, 255, 190), width=3)
    draw.line([hcx + 84, hcy, hcx + 102, hcy], fill=(255, 255, 255, 190), width=3)
    draw.line([lx0, ly0, lx1, ly1], fill=lvl_col, width=4)

    # Top Center HUD Guidance Banner inside viewfinder
    f_md = font(22, True)
    f_sm = font(18, False)
    f_smb = font(18, True)
    f_lg = font(34, True)
    f_xs = font(15, False)

    # Top status bar (Yaw + Status)
    bar_w = 620
    bx0 = vx0 + (vw - bar_w) // 2
    draw.rounded_rectangle([bx0, vy0 + 18, bx0 + bar_w, vy0 + 68], radius=24, fill=(10, 15, 28, 205), outline=status_color + (220,), width=2)
    draw.text((bx0 + 24, vy0 + 30), top_pill_text, fill=(248, 250, 252, 255), font=f_md)

    # Bottom HUD inside viewfinder: Yaw & Pitch live pills + Auto-capture bar
    p1x, p1y = vx0 + 24, vy0 + vh - 68
    draw.rounded_rectangle([p1x, p1y, p1x + 310, p1y + 46], radius=14, fill=(10, 15, 28, 205), outline=(100, 116, 139, 180), width=1)
    draw.text((p1x + 16, p1y + 11), yaw_hint, fill=(226, 232, 240, 255), font=f_smb)

    p2x = vx0 + 350
    draw.rounded_rectangle([p2x, p1y, p2x + 290, p1y + 46], radius=14, fill=(10, 15, 28, 205), outline=(100, 116, 139, 180), width=1)
    draw.text((p2x + 16, p1y + 11), pitch_hint, fill=(226, 232, 240, 255), font=f_smb)

    p3x = vx0 + vw - 290
    draw.rounded_rectangle([p3x, p1y, p3x + 266, p1y + 46], radius=14, fill=(10, 15, 28, 205), outline=lvl_col, width=2)
    draw.text((p3x + 16, p1y + 11), f"Horizonte: {roll_deg:+.1f}°", fill=lvl_col, font=f_smb)

    # ================= LEFT SIDEBAR (Shot Info + Overlay Controls) =================
    lx = 46
    lw = vx0 - 70
    # Shot Badge & Title
    badge_bg = (56, 189, 248, 255) if zone == "exterior" else (245, 158, 11, 255)
    draw.rounded_rectangle([lx, 56, lx + 92, 102], radius=12, fill=badge_bg)
    draw.text((lx + 22, 65), shot_id, fill=(15, 23, 42, 255), font=font(24, True))
    draw.text((lx + 104, 62), zone.upper(), fill=badge_bg, font=font(16, True))
    draw.text((lx + 104, 83), "Proporción 4:3", fill=(148, 163, 184, 255), font=f_xs)

    # Clean word-wrapped title (never split mid-word!)
    words = shot_title.split()
    lines, cur = [], ""
    for w_tok in words:
        if len(cur + " " + w_tok) <= 23:
            cur = (cur + " " + w_tok).strip()
        else:
            lines.append(cur)
            cur = w_tok
    if cur:
        lines.append(cur)
    draw.text((lx, 118), lines[0], fill=(248, 250, 252, 255), font=f_smb)
    if len(lines) > 1:
        draw.text((lx, 144), lines[1], fill=(203, 213, 225, 255), font=f_sm)

    # Reference thumbnail preview card
    thumb = render_img.convert("RGBA").resize((lw, int(lw * 0.75)), Image.Resampling.LANCZOS)
    ty0 = 186
    canvas.paste(thumb, (lx, ty0))
    draw.rectangle([lx, ty0, lx + lw, ty0 + int(lw * 0.75)], outline=(71, 85, 105, 255), width=2)
    draw.rectangle([lx, ty0 + int(lw * 0.75) - 28, lx + lw, ty0 + int(lw * 0.75)], fill=(15, 23, 42, 210))
    draw.text((lx + 10, ty0 + int(lw * 0.75) - 24), "Render Objetivo (3D)", fill=(203, 213, 225, 255), font=f_xs)

    # Overlay Mode Selector Buttons
    my = ty0 + int(lw * 0.75) + 24
    draw.text((lx, my), "MODO OVERLAY", fill=(148, 163, 184, 255), font=font(14, True))
    modes = ["Bordes AR", "Fantasma 3D", "Mixto"]
    for i, m in enumerate(modes):
        by = my + 26 + i * 50
        active = (m == mode_active)
        fill = (30, 58, 138, 255) if active else (24, 34, 52, 255)
        outl = (56, 189, 248, 255) if active else (51, 65, 85, 255)
        draw.rounded_rectangle([lx, by, lx + lw, by + 40], radius=10, fill=fill, outline=outl, width=2 if active else 1)
        draw.text((lx + 16, by + 9), ("● " if active else "○ ") + m, fill=(248, 250, 252, 255), font=f_smb)

    # Opacity slider
    sy = my + 190
    pct_op = int(ghost_opacity * 100)
    draw.text((lx, sy), f"Transparencia Render: {pct_op}%", fill=(203, 213, 225, 255), font=f_xs)
    draw.rounded_rectangle([lx, sy + 28, lx + lw, sy + 38], radius=5, fill=(51, 65, 85, 255))
    knob_x = lx + int(lw * max(0.08, min(0.95, ghost_opacity / 0.8)))
    draw.rounded_rectangle([lx, sy + 28, knob_x, sy + 38], radius=5, fill=(56, 189, 248, 255))
    draw.ellipse([knob_x - 11, sy + 22, knob_x + 11, sy + 44], fill=(248, 250, 252, 255), outline=(56, 189, 248, 255), width=3)

    # Lens pill at bottom-left
    draw.rounded_rectangle([lx, H - 108, lx + lw, H - 56], radius=14, fill=(24, 34, 52, 255), outline=(71, 85, 105, 255), width=2)
    draw.text((lx + 16, H - 93), f"Lente activo: {lens_label}", fill=(248, 250, 252, 255), font=f_smb)

    # ================= RIGHT SIDEBAR (GPS/Pos + Alignment Gauge + Shutter) =================
    rx = vx0 + vw + 26
    rw = W - rx - 46

    # GPS / Floor Plan status pill
    draw.rounded_rectangle([rx, 56, rx + rw, 128], radius=14, fill=(20, 34, 48, 255), outline=(34, 197, 94, 210), width=2)
    draw.text((rx + 16, 68), "UBICACIÓN", fill=(134, 239, 172, 255), font=font(14, True))
    draw.text((rx + 16, 92), pos_badge, fill=(248, 250, 252, 255), font=f_smb)

    # Circular Alignment Score Gauge (% Encaje)
    gcx = rx + rw // 2
    gcy = 278
    gr = 92
    draw.ellipse([gcx - gr, gcy - gr, gcx + gr, gcy + gr], fill=(17, 24, 39, 255), outline=(51, 65, 85, 255), width=12)
    # Progress arc
    start_ang = -90
    end_ang = start_ang + int(360 * score_pct / 100.0)
    draw.arc([gcx - gr, gcy - gr, gcx + gr, gcy + gr], start=start_ang, end=end_ang, fill=status_color + (255,), width=12)
    draw.text((gcx - 42, gcy - 28), f"{score_pct}%", fill=status_color + (255,), font=font(42, True))
    draw.text((gcx - 38, gcy + 24), "ENCAJE", fill=(148, 163, 184, 255), font=font(16, True))

    # Threshold note
    st_lbl = "¡AUTO-CAPTURANDO!" if auto_capturing else "Alinea bordes y nivel"
    draw.rounded_rectangle([rx, 392, rx + rw, 440], radius=12, fill=(status_color[0]//5, status_color[1]//5, status_color[2]//5, 255), outline=status_color + (220,), width=2)
    draw.text((rx + 18, 405), st_lbl, fill=status_color + (255,), font=f_smb)

    # Auto-Capture Switch Pill
    draw.rounded_rectangle([rx, 466, rx + rw, 520], radius=12, fill=(24, 34, 52, 255), outline=(51, 65, 85, 255), width=1)
    draw.text((rx + 16, 482), "Auto-Captura", fill=(226, 232, 240, 255), font=f_smb)
    draw.rounded_rectangle([rx + rw - 72, 478, rx + rw - 16, 508], radius=15, fill=(34, 197, 94, 255))
    draw.ellipse([rx + rw - 42, 481, rx + rw - 20, 505], fill=(255, 255, 255, 255))

    # Big Camera Shutter Button
    scx = rx + rw // 2
    scy = 655
    sr = 58
    draw.ellipse([scx - sr - 10, scy - sr - 10, scx + sr + 10, scy + sr + 10], outline=status_color + (255,), width=6)
    shutter_fill = (34, 197, 94, 255) if auto_capturing else (248, 250, 252, 255)
    draw.ellipse([scx - sr, scy - sr, scx + sr, scy + sr], fill=shutter_fill)
    draw.text((scx - 56, scy + 78), "Disparo Manual", fill=(148, 163, 184, 255), font=f_xs)

    # Bottom progress pill
    draw.rounded_rectangle([rx, H - 108, rx + rw, H - 56], radius=14, fill=(24, 34, 52, 255), outline=(51, 65, 85, 255), width=1)
    draw.text((rx + 22, H - 93), "Progreso: 7 / 36 tomas", fill=(203, 213, 225, 255), font=f_smb)

    out_rgb = canvas.convert("RGB")
    for dest in [os.path.join(OUT_DIR, out_name), os.path.join(ART_DIR, out_name)]:
        out_rgb.save(dest, quality=94)
        print("Saved:", dest)


def main():
    real_sw = Image.open(REAL_PHOTO_SW).convert("RGB")
    real_front = Image.open(REAL_PHOTO_FRONT).convert("RGB")

    e08_ren = Image.open(os.path.join(PACK_DIR, "renders/E08.png"))
    e08_ov = Image.open(os.path.join(PACK_DIR, "overlays/E08_overlay.png"))
    e01_ren = Image.open(os.path.join(PACK_DIR, "renders/E01.png"))
    e01_ov = Image.open(os.path.join(PACK_DIR, "overlays/E01_overlay.png"))
    i02_ren = Image.open(os.path.join(PACK_DIR, "renders/I02.png"))
    i02_ov = Image.open(os.path.join(PACK_DIR, "overlays/I02_overlay.png"))

    # 1. Misaligned state: cleanly zoom/crop/tilt the real SW photo (NO wraparound seam!)
    sw_big = real_sw.resize((1320, 1020), Image.Resampling.LANCZOS).rotate(-3.6, resample=Image.Resampling.BICUBIC)
    # Crop shifted cleanly inside the photo bounds
    shifted = sw_big.crop((45, 75, 45 + 1120, 75 + 840))
    build_phone_screen(
        out_name="Mockup_Captura_01_Alineando.png",
        shot_id="E08",
        shot_title="Esquina Suroeste Completa",
        zone="exterior",
        lens_label="1x (22mm)",
        camera_bg=shifted,
        render_img=e08_ren,
        overlay_img=e08_ov,
        ghost_opacity=0.25,
        overlay_tint=(56, 235, 255),
        score_pct=62,
        status_color=(245, 158, 11),
        top_pill_text="<- Gira un poco a la izquierda y nivela el celular",
        yaw_hint="Brújula: <- Izq 6.4°",
        pitch_hint="Ángulo: Arriba +3.2°",
        roll_deg=-3.6,
        pos_badge="GPS OK · 1.8 m del punto",
        auto_capturing=False,
        mode_active="Mixto",
    )

    # 2. Locked & Auto-Capturing state: Real front photo aligned right inside the green E01 AR wireframe!
    # Sample top-left & top-right sky from real_front for seamless sky extension in 4:3
    aligned_canvas = Image.new("RGB", (1120, 840), (35, 76, 138))
    rf_scaled = real_front.resize((570, 755), Image.Resampling.LANCZOS)
    px_x, px_y = 265, 85
    # Fill smooth vertical sky gradient from real_front edges
    d_bg = ImageDraw.Draw(aligned_canvas)
    for y in range(840):
        sy = max(0, min(754, y - px_y))
        col_l = rf_scaled.getpixel((3, sy))
        col_r = rf_scaled.getpixel((566, sy))
        d_bg.line([(0, y), (px_x + 4, y)], fill=col_l)
        d_bg.line([(px_x + 566, y), (1120, y)], fill=col_r)
    for x in range(px_x, px_x + 570):
        col_t = rf_scaled.getpixel((x - px_x, 2))
        d_bg.line([(x, 0), (x, px_y + 2)], fill=col_t)
    aligned_canvas.paste(rf_scaled, (px_x, px_y))

    build_phone_screen(
        out_name="Mockup_Captura_02_Encajado.png",
        shot_id="E01",
        shot_title="Fachada Principal Completa",
        zone="exterior",
        lens_label="1x (24mm)",
        camera_bg=aligned_canvas,
        render_img=e01_ren,
        overlay_img=e01_ov,
        ghost_opacity=0.20,
        overlay_tint=(74, 222, 128),  # Neon Green when locked!
        score_pct=89,
        status_color=(34, 197, 94),
        top_pill_text="[OK] ¡ENCAJE PERFECTO! Mantén firme — Capturando...",
        yaw_hint="Brújula: [OK] 0.8°",
        pitch_hint="Ángulo: [OK] +26.5°",
        roll_deg=+0.2,
        pos_badge="GPS OK · 0.9 m del punto",
        auto_capturing=True,
        mode_active="Bordes AR",
    )

    # 3. Interior Nave Live Viewfinder Mockup (I02 - Warm Amber AR Lines + Ghost Overlay)
    sim_live_int = ImageEnhance.Contrast(i02_ren.convert("RGB")).enhance(1.12)
    sim_live_int = ImageEnhance.Brightness(sim_live_int).enhance(0.88)
    build_phone_screen(
        out_name="Mockup_Captura_03_Interior.png",
        shot_id="I02",
        shot_title="Nave Central hacia Altar",
        zone="interior",
        lens_label="0.5x (18mm)",
        camera_bg=sim_live_int,
        render_img=i02_ren,
        overlay_img=i02_ov,
        ghost_opacity=0.32,
        overlay_tint=(74, 222, 128),
        score_pct=86,
        status_color=(34, 197, 94),
        top_pill_text="[OK] Columnas y altar alineados — ¡Capturando foto!",
        yaw_hint="Brújula: [OK] Eje Central",
        pitch_hint="Ángulo: [OK] +3.4°",
        roll_deg=-0.3,
        pos_badge="Mapa Interior · Punto I02 OK",
        auto_capturing=True,
        mode_active="Mixto",
    )


if __name__ == "__main__":
    main()
