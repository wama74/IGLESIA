"""Generate and extract high-resolution photo-matched architectural textures for Iglesia Matriz de Piñas 3D model."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
TEX_DIR = os.path.join(PROJECT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# Optional source captures folder (copied to scratch or Downloads)
CAPTURE_ROOTS = [
    r"C:\Users\teami\.gemini\antigravity\brain\06ab0445-0252-49a1-accd-b4cd6d341263\scratch\capturas_iglesia_retorno\photos",
    r"C:\Users\teami\Downloads\capturas_iglesia_retorno\photos",
]


def find_capture(rel_path: str):
    for root in CAPTURE_ROOTS:
        p = os.path.join(root, rel_path)
        if os.path.exists(p):
            return p
    return None


def find_perspective_coeffs(dst_pts, src_pts):
    """Compute PIL Image.Transform.PERSPECTIVE 8-tuple mapping dst -> src."""
    matrix = []
    for p_dst, p_src in zip(dst_pts, src_pts):
        matrix.append([p_dst[0], p_dst[1], 1, 0, 0, 0, -p_src[0] * p_dst[0], -p_src[0] * p_dst[1]])
        matrix.append([0, 0, 0, p_dst[0], p_dst[1], 1, -p_src[1] * p_dst[0], -p_src[1] * p_dst[1]])
    A = np.array(matrix, dtype=np.float64)
    B = np.array(src_pts, dtype=np.float64).reshape(8)
    res = np.linalg.solve(A, B)
    return tuple(res.tolist())


def rectify_quad(img: Image.Image, src_quad, out_w: int, out_h: int) -> Image.Image:
    """Warp a quadrilateral (TL, TR, BR, BL) in img into a clean (out_w x out_h) rectangle."""
    dst_quad = [(0, 0), (out_w, 0), (out_w, out_h), (0, out_h)]
    coeffs = find_perspective_coeffs(dst_quad, src_quad)
    return img.transform((out_w, out_h), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)


def make_clock_face(path: str, size: int = 1024):
    """Photo-matched tower clock face (from E08): pale ice-white dial, crisp numerals 12/3/6/9, dark slate frame."""
    img = Image.new("RGBA", (size, size), (28, 44, 62, 255))
    d = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    pad = int(size * 0.045)
    d.rectangle([pad, pad, size - pad, size - pad], fill=(214, 226, 232, 255), outline=(26, 48, 70, 255), width=22)

    # Outer and inner dial rings
    r_outer = int(size * 0.42)
    d.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
              fill=(232, 238, 240, 255), outline=(34, 52, 68, 255), width=10)
    r_inner = int(size * 0.36)
    d.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner],
              outline=(90, 108, 120, 255), width=4)

    # Hour & minute ticks
    for i in range(60):
        ang = math.radians(i * 6 - 90)
        is_hour = (i % 5 == 0)
        is_card = (i % 15 == 0)
        r0 = r_outer * (0.76 if is_card else (0.80 if is_hour else 0.89))
        r1 = r_outer * 0.95
        w = 24 if is_card else (14 if is_hour else 5)
        d.line([cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                cx + math.cos(ang) * r1, cy + math.sin(ang) * r1],
               fill=(20, 28, 36, 255), width=w)

    # Bold cardinal numbers (12, 3, 6, 9) matching E08
    try:
        font = ImageFont.truetype("arialbd.ttf", int(size * 0.115))
    except Exception:
        font = ImageFont.load_default()
    for txt, ang_deg in [("12", -90), ("3", 0), ("6", 90), ("9", 180)]:
        ang = math.radians(ang_deg)
        rn = r_outer * 0.62
        tx, ty = cx + math.cos(ang) * rn, cy + math.sin(ang) * rn
        bbox = d.textbbox((0, 0), txt, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text((tx - tw * 0.5, ty - th * 0.62), txt, fill=(18, 24, 30, 255), font=font)

    # Hands (~10:12 matching E08)
    ang_h = math.radians((10 + 12 / 60.0) * 30 - 90)
    d.line([cx - math.cos(ang_h) * 40, cy - math.sin(ang_h) * 40,
            cx + math.cos(ang_h) * (r_outer * 0.52), cy + math.sin(ang_h) * (r_outer * 0.52)],
           fill=(14, 18, 24, 255), width=30)
    ang_m = math.radians(12 * 6 - 90)
    d.line([cx - math.cos(ang_m) * 55, cy - math.sin(ang_m) * 55,
            cx + math.cos(ang_m) * (r_outer * 0.80), cy + math.sin(ang_m) * (r_outer * 0.80)],
           fill=(14, 18, 24, 255), width=20)
    d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(22, 28, 34, 255), outline=(150, 165, 175, 255), width=4)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    img.save(path)


def make_stained_glass_front(path: str, size: int = 1024):
    """Photo-matched front triangular stained glass (from E02):
    Deep cobalt/royal blue leaded mosaic, central white/silver rose on stem,
    Ichthys fish on left, red/gold flames on right, radiating & radial lead cames."""
    img = Image.new("RGBA", (size, size), (22, 42, 108, 255))
    d = ImageDraw.Draw(img)

    cx, cy = size * 0.5, size * 0.58
    # Rich cobalt & sapphire blue stained-glass mosaic cells
    blue_palette = [
        (36, 72, 164), (48, 92, 186), (30, 58, 144), (58, 108, 198),
        (42, 84, 176), (26, 52, 134), (66, 118, 204), (52, 82, 168),
    ]
    step = 44
    for gy in range(0, size, step):
        for gx in range(0, size, step):
            idx = ((gx // step) * 7 + (gy // step) * 11) % len(blue_palette)
            col = blue_palette[idx]
            # Slight light blue glow near lower center
            dist = math.hypot((gx - cx) / size, (gy - cy) / size)
            boost = max(0.75, 1.18 - dist * 0.55)
            c = tuple(min(255, int(v * boost)) for v in col) + (255,)
            d.rectangle([gx + 2, gy + 2, gx + step - 2, gy + step - 2], fill=c)

    # Radial rays & concentric lead rings matching E02
    for i in range(24):
        ang = math.radians(i * 15)
        d.line([cx, cy, cx + math.cos(ang) * size * 0.8, cy + math.sin(ang) * size * 0.8],
               fill=(20, 26, 38, 255), width=5)
    for r in (95, 185, 290, 410, 540):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(20, 26, 38, 255), width=6)

    # Central White/Silver Rose & Stem with leaves (exact motif from E02!)
    stem_x = cx
    d.line([stem_x, size * 0.94, stem_x, size * 0.44], fill=(160, 195, 225, 255), width=18)
    d.line([stem_x, size * 0.94, stem_x, size * 0.44], fill=(22, 30, 42, 255), width=4)
    # Rose leaves (silver-white/pale teal)
    for sgn, ly in [(-1, 0.72), (1, 0.76), (-1, 0.58), (1, 0.62)]:
        pts = [
            (stem_x, size * ly),
            (stem_x + sgn * 82, size * (ly - 0.05)),
            (stem_x + sgn * 110, size * (ly - 0.01)),
            (stem_x + sgn * 55, size * (ly + 0.04)),
        ]
        d.polygon(pts, fill=(176, 206, 228, 255), outline=(22, 28, 38, 255), width=5)
    # Stylized White Rose bloom centered around (cx, 0.38*size)
    ry = size * 0.39
    for rad, col in [(92, (195, 212, 232, 255)), (66, (220, 230, 244, 255)), (40, (238, 244, 252, 255))]:
        for k in range(6):
            ang = math.radians(k * 60 + rad)
            px = cx + math.cos(ang) * rad * 0.45
            py = ry + math.sin(ang) * rad * 0.40
            d.ellipse([px - rad * 0.55, py - rad * 0.55, px + rad * 0.55, py + rad * 0.55],
                      fill=col, outline=(24, 30, 42, 255), width=5)

    # Left symbol: Silver/Gold Ichthys Fish (clearly visible in E02 lower left!)
    fx, fy = size * 0.27, size * 0.78
    d.ellipse([fx - 72, fy - 28, fx + 62, fy + 28], fill=(196, 214, 228, 255), outline=(20, 26, 36, 255), width=6)
    d.polygon([(fx + 52, fy), (fx + 104, fy - 30), (fx + 94, fy), (fx + 104, fy + 30)],
              fill=(218, 186, 118, 255), outline=(20, 26, 36, 255), width=5)
    d.ellipse([fx - 46, fy - 8, fx - 32, fy + 6], fill=(24, 32, 48, 255))

    # Right symbol: Crimson/Gold Flames / Teardrops (clearly visible in E02 lower right!)
    for off_x, off_y, h_f, col in [
        (0.70, 0.74, 86, (186, 52, 58, 255)),
        (0.76, 0.78, 72, (212, 92, 62, 255)),
        (0.82, 0.80, 62, (226, 152, 64, 255)),
    ]:
        px, py = size * off_x, size * off_y
        pts = [(px, py - h_f), (px + h_f * 0.34, py + h_f * 0.25), (px, py + h_f * 0.55), (px - h_f * 0.34, py + h_f * 0.25)]
        d.polygon(pts, fill=col, outline=(20, 24, 34, 255), width=5)

    # Structural steel triangular mullions (matching E02 horizontal & outer steel bar!)
    for frac in (0.45, 0.72):
        y = int(size * frac)
        d.line([0, y, size, y], fill=(18, 22, 28, 255), width=12)
    apex = (size * 0.5, size * 0.05)
    bl = (size * 0.04, size * 0.94)
    br = (size * 0.96, size * 0.94)
    d.polygon([apex, bl, br], outline=(18, 22, 28, 255), width=18)
    img.save(path)


def make_stained_glass_clerestory(path: str, size: int = 512):
    """Photo-matched stepped clerestory & dome drum window (from I10, I34, I35):
    Bright translucent white/pale-ice leaded grid with iconic emerald-teal central cross!"""
    img = Image.new("RGBA", (size, size), (225, 236, 240, 255))
    d = ImageDraw.Draw(img)

    cols = 6
    rows = 7
    cw = size / cols
    ch = size / rows
    for r in range(rows):
        for c in range(cols):
            # Central teal/emerald cross (columns 2..3 vertical, row 3 horizontal)
            is_cross = (c in (2, 3) and r >= 1 and r <= 5) or (r == 3 and c >= 1 and c <= 4)
            if is_cross:
                fill = (94, 198, 162, 255) if (r + c) % 2 == 0 else (72, 182, 148, 255)
            else:
                fill = (232, 242, 246, 255) if (r + c) % 2 == 0 else (218, 232, 240, 255)
            x0, y0 = int(c * cw), int(r * ch)
            x1, y1 = int((c + 1) * cw), int((r + 1) * ch)
            d.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=fill)

    # Dark steel grid lines
    for c in range(cols + 1):
        x = int(c * cw)
        d.line([x, 0, x, size], fill=(38, 46, 52, 255), width=8)
    for r in range(rows + 1):
        y = int(r * ch)
        d.line([0, y, size, y], fill=(38, 46, 52, 255), width=8)
    img.save(path)


def make_floor_nave_tile(path: str, size: int = 512):
    """Seamless diagonal cream/ivory marble floor tiles (matching I02, I20, I38)."""
    img = Image.new("RGB", (size, size), (218, 210, 194))
    arr = np.array(img, dtype=np.float32)
    yy, xx = np.mgrid[0:size, 0:size]
    # Soft marble cloud veining
    vein = (
        np.sin(xx * 0.045 + yy * 0.032) * 5.0
        + np.sin(xx * 0.018 - yy * 0.055 + 1.2) * 4.5
        + np.cos((xx + yy) * 0.09) * 2.5
    )
    # 45-degree diagonal tile grid (period = 256 px so seamless!)
    u = (xx + yy) % 256
    v = (xx - yy) % 256
    # Subtle per-tile warm tone variation
    tile_id = (((xx + yy) // 256) * 7 + ((xx - yy) // 256) * 13) % 4
    tone_shift = np.choose(tile_id, [-4.0, 2.0, -1.5, 4.5])
    for ch, base in enumerate([218.0, 210.0, 194.0]):
        arr[:, :, ch] = np.clip(base + vein + tone_shift, 0, 255)
    # Crisp fine grout joints
    grout = (u < 3) | (u > 253) | (v < 3) | (v > 253)
    arr[grout] = [168.0, 160.0, 146.0]
    Image.fromarray(arr.astype(np.uint8)).save(path)


def remove_dark_wires(img: Image.Image, dark_thresh: int = 88) -> Image.Image:
    """Clean horizontal overhead electrical cable bundles from exterior photo crops via column-wise vertical interpolation."""
    arr = np.array(img, dtype=np.float32)
    h, w, _ = arr.shape
    # Detect dark cable pixels: low luminance AND low saturation (black/dark grey wires)
    lum = arr.mean(axis=2)
    sat = arr.max(axis=2) - arr.min(axis=2)
    wire_mask = (lum < dark_thresh) & (sat < 42)
    # Dilate mask vertically by 2px to catch dark anti-aliased fringes
    dilated = wire_mask.copy()
    for dy in (-2, -1, 1, 2):
        dilated |= np.roll(wire_mask, dy, axis=0)
    # Don't touch bottom caption strip or very dark outer border
    dilated[:18, :] = False
    dilated[h - 46:, :] = False
    dilated[:, :14] = False
    dilated[:, w - 14:] = False

    out = arr.copy()
    for x in range(w):
        col_mask = dilated[:, x]
        if not np.any(col_mask):
            continue
        # Find contiguous vertical runs of masked pixels up to 48px tall and linearly interpolate
        y = 0
        while y < h:
            if col_mask[y]:
                y0 = y
                while y < h and col_mask[y]:
                    y += 1
                y1 = y
                if (y1 - y0) <= 54 and y0 >= 2 and y1 < h - 2:
                    c_top = arr[y0 - 2:y0, x].mean(axis=0)
                    c_bot = arr[y1:y1 + 2, x].mean(axis=0)
                    for yy in range(y0, y1):
                        t = (yy - y0 + 1) / float(y1 - y0 + 1)
                        out[yy, x] = c_top * (1.0 - t) + c_bot * t
            else:
                y += 1
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def extract_real_photo_textures():
    """Extract & perspective-rectify real church stained glass, murals & icons from capturas_iglesia_retorno."""
    # 1. Four REAL Sacraments Stained Glass Windows (I31, I15, I32, I33)
    # Tightly straightened 4-corner quads aligned to the true vertical mullions of each window!
    vitral_specs = [
        ("vitral_bautismo.png",       "interior/I31__Cam_Foto_I31__89pct.jpg", [(526, 260), (836, 260), (874, 814), (496, 814)]),
        ("vitral_confirmacion.png",   "interior/I15__Cam_Foto_I15__89pct.jpg", [(474, 182), (812, 166), (856, 718), (460, 730)]),
        ("vitral_matrimonio.png",     "interior/I32__Cam_Foto_I32__97pct.jpg", [(496, 238), (836, 236), (888, 822), (476, 824)]),
        ("vitral_reconciliacion.png", "interior/I33__Cam_Foto_I33__95pct.jpg", [(484, 206), (832, 202), (876, 774), (472, 778)]),
    ]
    for out_name, rel, quad in vitral_specs:
        src = find_capture(rel)
        if src:
            im = Image.open(src).convert("RGB")
            rect = rectify_quad(im, quad, 512, 768)
            rect = ImageEnhance.Color(rect).enhance(1.12)
            rect = ImageEnhance.Contrast(rect).enhance(1.06)
            rect.save(os.path.join(TEX_DIR, out_name))
            print(f"Extracted real stained glass: {out_name}")

    # Also save vitral_confirmacion as stained_glass_window.png for backwards compatibility
    v_def = os.path.join(TEX_DIR, "vitral_confirmacion.png")
    if os.path.exists(v_def):
        Image.open(v_def).resize((512, 512), Image.Resampling.LANCZOS).save(os.path.join(TEX_DIR, "stained_glass_window.png"))

    # 2. Celestial Angels Sanctuary Mural (from I06 - 1280x960)
    # Keep the REAL painted flanking angels + heavenly sky clouds on left & right, while cleanly filling
    # the central stepped retablo footprint with luminous sky-blue & soft clouds so the 3D Retablo sits cleanly in front!
    src_i06 = find_capture("interior/I06__Cam_Foto_I06__28pct.jpg")
    if src_i06:
        im = Image.open(src_i06).convert("RGB")
        # Tightly inside the blue mural wall (no side ceiling wedges!)
        mural = rectify_quad(im, [(352, 136), (892, 142), (918, 728), (304, 728)], 1024, 1024)
        arr = np.array(mural, dtype=np.float32)
        yy, xx = np.mgrid[0:1024, 0:1024]

        # Synthesize matching sky-blue & soft cumulus cloud texture
        cloud = (
            np.sin(xx * 0.014 + yy * 0.008) * 14.0
            + np.cos(xx * 0.026 - yy * 0.019 + 0.8) * 10.0
            + np.sin((xx - yy) * 0.042) * 5.0
        )
        # Radiant burst centered behind the crown of the retablo (x=512, y=260)
        rad = np.hypot((xx - 512.0) / 310.0, (yy - 260.0) / 310.0)
        glow = np.exp(-rad * rad * 1.15)
        sky_r = np.clip(116.0 + glow * 124.0 + cloud * 0.85, 0, 255)
        sky_g = np.clip(174.0 + glow * 72.0 + cloud * 0.70, 0, 255)
        sky_b = np.clip(218.0 + glow * 34.0 + cloud * 0.45, 0, 255)
        sky_col = np.stack([sky_r, sky_g, sky_b], axis=-1)

        # Stepped mask covering the photographed retablo silhouette (narrow spire on top, wider wings below y=360)
        half_w = np.where(yy < 330, 155.0, np.where(yy < 460, 340.0, 410.0))
        dx = np.abs(xx - 512.0)
        ret_mask = np.clip((half_w - dx) / 42.0, 0.0, 1.0)
        bot_mask = np.clip((yy - 630.0) / 70.0, 0.0, 1.0)
        blend = np.maximum(ret_mask, bot_mask)
        blend_img = Image.fromarray((blend * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=14))
        blend = np.array(blend_img, dtype=np.float32) / 255.0

        out_arr = arr * (1.0 - blend[:, :, None]) + sky_col * blend[:, :, None]
        mural_clean = Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8))
        mural_clean = ImageEnhance.Color(mural_clean).enhance(1.10)
        mural_clean.save(os.path.join(TEX_DIR, "mural_retablo_angels.png"))
        print("Extracted & cleaned real mural: mural_retablo_angels.png")

    # 3. Exterior Virgen de la Merced Ceramic Mural (clean wire-free graphic faithful to E10)
    w_m, h_m = 512, 640
    vm = Image.new("RGB", (w_m, h_m), (204, 224, 238))
    dm = ImageDraw.Draw(vm)
    for y in range(h_m):
        t = y / float(h_m)
        c = (int(196 + 26 * (1 - t)), int(222 + 16 * (1 - t)), int(238 + 10 * (1 - t)))
        dm.line([0, y, w_m, y], fill=c)
    dm.ellipse([90, 515, 422, 605], fill=(226, 212, 182))
    dm.rectangle([0, 588, w_m, h_m], fill=(76, 152, 206))
    cx_m = w_m // 2
    dm.ellipse([cx_m - 62, 56, cx_m + 62, 180], outline=(232, 208, 134), width=5)
    dm.polygon([(cx_m - 92, 205), (cx_m + 92, 205), (cx_m + 128, 540), (cx_m - 128, 540)], fill=(224, 196, 134), outline=(176, 142, 82))
    for ox in (-70, -35, 0, 35, 70):
        dm.line([cx_m + ox * 0.65, 225, cx_m + ox * 1.25, 535], fill=(186, 152, 92), width=6)
    dm.polygon([(cx_m - 175, 165), (cx_m - 42, 158), (cx_m - 68, 255), (cx_m - 148, 215)], fill=(234, 212, 158), outline=(176, 142, 82))
    dm.polygon([(cx_m + 175, 165), (cx_m + 42, 158), (cx_m + 68, 255), (cx_m + 148, 215)], fill=(234, 212, 158), outline=(176, 142, 82))
    dm.polygon([(cx_m - 46, 102), (cx_m + 46, 102), (cx_m + 58, 195), (cx_m - 58, 195)], fill=(238, 220, 174), outline=(176, 142, 82))
    dm.ellipse([cx_m - 26, 94, cx_m + 26, 156], fill=(236, 194, 162), outline=(156, 110, 80), width=3)
    dm.ellipse([cx_m - 16, 188, cx_m + 16, 224], fill=(172, 96, 58), outline=(230, 196, 112), width=3)
    dm.rectangle([4, 4, w_m - 5, h_m - 5], outline=(42, 54, 68), width=8)
    vm = vm.filter(ImageFilter.GaussianBlur(radius=0.6))
    vm.save(os.path.join(TEX_DIR, "mural_virgen_exterior.png"))
    print("Generated clean exterior mural: mural_virgen_exterior.png")

    # 4. Left Presbytery Chapel Mosaic Mural (from I27 - 1280x960)
    src_i27 = find_capture("interior/I27__Cam_Foto_I27__27pct.jpg")
    if src_i27:
        im = Image.open(src_i27).convert("RGB")
        # Tiled mosaic wall inside left chapel (x ~ 530..802, y ~ 438..665)
        chap_l = rectify_quad(im, [(534, 442), (796, 442), (802, 668), (528, 668)], 512, 512)
        chap_l.save(os.path.join(TEX_DIR, "mural_capilla_izq.png"))
        print("Extracted real left chapel mural: mural_capilla_izq.png")

    # 5. East Side Chapel Gilded Virgin Icon (from I19 - 1280x960)
    src_i19 = find_capture("interior/I19__Cam_Foto_I19__67pct.jpg")
    if src_i19:
        im = Image.open(src_i19).convert("RGB")
        icon = rectify_quad(im, [(522, 236), (702, 236), (704, 474), (522, 474)], 512, 640)
        icon.save(os.path.join(TEX_DIR, "icon_capilla_este.png"))
        print("Extracted real East chapel icon: icon_capilla_este.png")


def make_door_transoms():
    """Generate ornamental wrought-iron transom textures matching E02, E15, E16."""
    # Center door transom: Holy Spirit Dove + Sunburst lines (from E02 & E15)
    w, h = 1024, 320
    img = Image.new("RGBA", (w, h), (220, 224, 228, 255))
    d = ImageDraw.Draw(img)
    cx, cy = w // 2, h // 2
    # Outer iron lattice border
    d.rectangle([10, 10, w - 10, h - 10], outline=(24, 24, 26, 255), width=16)
    d.rectangle([42, 42, w - 42, h - 42], outline=(24, 24, 26, 255), width=8)
    # Radiating sunburst wavy ribs (matching E02 center transom!)
    for i in range(-10, 11):
        y_end = cy + i * 28
        d.line([cx, cy, 46, max(44, min(h - 44, y_end))], fill=(32, 32, 36, 255), width=6)
        d.line([cx, cy, w - 46, max(44, min(h - 44, y_end))], fill=(32, 32, 36, 255), width=6)
    # Central Holy Spirit Dove silhouette
    d.ellipse([cx - 58, cy - 38, cx + 58, cy + 38], fill=(242, 244, 246, 255), outline=(24, 24, 26, 255), width=8)
    d.polygon([(cx - 110, cy - 12), (cx - 18, cy - 52), (cx, cy), (cx + 18, cy - 52), (cx + 110, cy - 12),
               (cx + 32, cy + 16), (cx, cy + 54), (cx - 32, cy + 16)],
              fill=(244, 246, 248, 255), outline=(22, 22, 24, 255), width=7)
    img.save(os.path.join(TEX_DIR, "door_transom_center.png"))

    # Side door transom: Ornamental ironwork basilica cupola & scrollwork (from E02 & E16)
    img2 = Image.new("RGBA", (w, h), (222, 226, 230, 255))
    d2 = ImageDraw.Draw(img2)
    d2.rectangle([10, 10, w - 10, h - 10], outline=(24, 24, 26, 255), width=16)
    d2.rectangle([42, 42, w - 42, h - 42], outline=(24, 24, 26, 255), width=8)
    # Flowing scrolls
    for sx in range(90, w - 90, 110):
        d2.arc([sx - 45, 65, sx + 45, h - 65], 0, 270, fill=(28, 28, 32, 255), width=9)
        d2.ellipse([sx - 18, cy - 18, sx + 18, cy + 18], outline=(28, 28, 32, 255), width=6)
    # Central cupola silhouette
    d2.pieslice([cx - 95, 58, cx + 95, 235], 180, 360, outline=(20, 20, 24, 255), width=10)
    d2.rectangle([cx - 110, 150, cx + 110, h - 46], outline=(20, 20, 24, 255), width=10)
    d2.line([cx, 44, cx, 72], fill=(20, 20, 24, 255), width=8)
    d2.line([cx - 18, 56, cx + 18, 56], fill=(20, 20, 24, 255), width=7)
    img2.save(os.path.join(TEX_DIR, "door_transom_side.png"))


if __name__ == "__main__":
    make_clock_face(os.path.join(TEX_DIR, "clock_face.png"))
    make_stained_glass_front(os.path.join(TEX_DIR, "stained_glass_front.png"))
    make_stained_glass_clerestory(os.path.join(TEX_DIR, "stained_glass_clerestory.png"))
    make_floor_nave_tile(os.path.join(TEX_DIR, "floor_nave_tile.png"))
    make_door_transoms()
    extract_real_photo_textures()
    print("All v4 photo-matched textures generated in", TEX_DIR)
