"""Generate high-resolution architectural textures for Iglesia 3D model."""
import math
import os
from PIL import Image, ImageDraw, ImageFilter

TEX_DIR = r"C:\wama\IGLESIA_FF\textures"
os.makedirs(TEX_DIR, exist_ok=True)


def make_clock_face(path: str, size: int = 1024):
    img = Image.new("RGBA", (size, size), (22, 30, 34, 255))
    d = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Subtle weathered square bezel
    pad = int(size * 0.04)
    d.rectangle([pad, pad, size - pad, size - pad], fill=(196, 212, 214, 255), outline=(45, 55, 60, 255), width=18)
    # Inner face (pale mint/white translucent dial like Photo 1)
    r_outer = int(size * 0.43)
    d.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], fill=(214, 228, 228, 255), outline=(40, 52, 58, 255), width=12)
    r_inner = int(size * 0.38)
    d.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], outline=(70, 86, 92, 255), width=5)

    # Hour markers (bold dark batons + minute ticks)
    for i in range(60):
        ang = math.radians(i * 6 - 90)
        is_hour = (i % 5 == 0)
        is_cardinal = (i % 15 == 0)
        r0 = r_outer * (0.72 if is_cardinal else (0.78 if is_hour else 0.87))
        r1 = r_outer * 0.94
        w = 24 if is_cardinal else (14 if is_hour else 5)
        x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
        x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
        d.line([x0, y0, x1, y1], fill=(24, 34, 38, 255), width=w)

    # Subtle radial weathering lines
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        x1, y1 = cx + math.cos(ang) * (r_outer * 0.65), cy + math.sin(ang) * (r_outer * 0.65)
        d.line([cx, cy, x1, y1], fill=(180, 196, 198, 120), width=4)

    # Hands (matching ~10:20 in Photo 1)
    # Hour hand
    ang_h = math.radians((10 + 20 / 60.0) * 30 - 90)
    d.line([cx - math.cos(ang_h) * 45, cy - math.sin(ang_h) * 45,
            cx + math.cos(ang_h) * (r_outer * 0.56), cy + math.sin(ang_h) * (r_outer * 0.56)],
           fill=(16, 22, 26, 255), width=32)
    # Minute hand
    ang_m = math.radians(20 * 6 - 90)
    d.line([cx - math.cos(ang_m) * 60, cy - math.sin(ang_m) * 60,
            cx + math.cos(ang_m) * (r_outer * 0.82), cy + math.sin(ang_m) * (r_outer * 0.82)],
           fill=(16, 22, 26, 255), width=22)

    # Center cap
    d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=(30, 38, 42, 255), outline=(140, 155, 160, 255), width=4)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(path)


def make_stained_glass_front(path: str, size: int = 1024):
    """Triangular front gable stained glass inspired by Photo 1:
    Deep cobalt/navy, violet, warm gold/amber central figure/cross motif, dark lead mullions."""
    img = Image.new("RGBA", (size, size), (18, 22, 32, 255))
    d = ImageDraw.Draw(img)

    # Background rich mosaic grid of jewel-toned stained glass
    palette_outer = [
        (26, 46, 112), (34, 62, 138), (44, 48, 118), (62, 42, 108),
        (28, 76, 132), (52, 68, 144), (24, 38, 88), (74, 52, 118),
    ]
    palette_center = [
        (178, 128, 62), (206, 156, 78), (156, 94, 54), (192, 140, 82),
        (134, 72, 68), (168, 112, 64), (218, 178, 106),
    ]

    cx = size * 0.5
    cy = size * 0.52
    step = 48
    for gy in range(0, size, step):
        for gx in range(0, size, step):
            dx = (gx + step / 2 - cx) / (size * 0.5)
            dy = (gy + step / 2 - cy) / (size * 0.5)
            idx = ((gx // step) * 7 + (gy // step) * 13)
            # Central vertical figure / medallion zone
            if abs(dx) < 0.16 and -0.45 < dy < 0.42:
                col = palette_center[idx % len(palette_center)]
            elif abs(dx) < 0.30 and -0.20 < dy < 0.28 and ((gx // step + gy // step) % 2 == 0):
                col = (94, 64, 134)
            else:
                col = palette_outer[idx % len(palette_outer)]
            # Darken slightly toward edges like real dusty stained glass seen from outside
            vign = max(0.55, 1.0 - 0.35 * (dx * dx + dy * dy))
            col = tuple(int(c * vign) for c in col) + (255,)
            d.rectangle([gx + 3, gy + 3, gx + step - 3, gy + step - 3], fill=col)

    # Radiating stained-glass rays & gothic/modernist triangular lead tracery
    apex = (size * 0.5, size * 0.06)
    bl = (size * 0.04, size * 0.94)
    br = (size * 0.96, size * 0.94)

    # Radial rays from center halo
    for i in range(16):
        ang = math.radians(i * 22.5)
        x1 = cx + math.cos(ang) * size * 0.65
        y1 = cy + math.sin(ang) * size * 0.65
        d.line([cx, cy, x1, y1], fill=(16, 18, 22, 255), width=8)

    # Concentric arcs around central motif
    for rad in (90, 175, 270, 380):
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(16, 18, 22, 255), width=10)

    # Central sacred emblem (golden cross / halo)
    d.rectangle([cx - 26, cy - 170, cx + 26, cy + 170], fill=(212, 162, 82, 255), outline=(14, 16, 20, 255), width=8)
    d.rectangle([cx - 105, cy - 80, cx + 105, cy - 28], fill=(212, 162, 82, 255), outline=(14, 16, 20, 255), width=8)

    # Heavy horizontal and vertical structural steel mullions
    for frac in (0.35, 0.65, 0.85):
        y = int(size * frac)
        d.line([0, y, size, y], fill=(14, 16, 20, 255), width=14)
    for frac in (0.33, 0.50, 0.67):
        x = int(size * frac)
        d.line([x, 0, x, size], fill=(14, 16, 20, 255), width=12)

    # Outer triangular steel border
    d.polygon([apex, bl, br], outline=(18, 20, 24, 255), width=20)
    img.save(path)


def make_stained_glass_window(path: str, size: int = 512):
    """Arched nave stained-glass window texture (deep blue/amber/burgundy lead mosaic)."""
    img = Image.new("RGBA", (size, size), (16, 20, 28, 255))
    d = ImageDraw.Draw(img)
    cols = [(28, 52, 118), (42, 74, 142), (168, 116, 48), (118, 42, 58), (36, 92, 126), (72, 54, 126)]
    step = 32
    for gy in range(0, size, step):
        for gx in range(0, size, step):
            # Diamond/mosaic variation
            c = cols[((gx // step) * 5 + (gy // step) * 3) % len(cols)]
            # Border panes warm gold
            if gx < step * 2 or gx >= size - step * 2:
                c = (158, 112, 52) if ((gy // step) % 2 == 0) else (36, 56, 118)
            d.rectangle([gx + 2, gy + 2, gx + step - 2, gy + step - 2], fill=c + (255,))
    # Iron mullions
    for f in (0.25, 0.5, 0.75):
        d.line([0, int(size * f), size, int(size * f)], fill=(14, 16, 18, 255), width=8)
    d.line([size // 2, 0, size // 2, size], fill=(14, 16, 18, 255), width=10)
    img.save(path)


if __name__ == "__main__":
    make_clock_face(os.path.join(TEX_DIR, "clock_face.png"))
    make_stained_glass_front(os.path.join(TEX_DIR, "stained_glass_front.png"))
    make_stained_glass_window(os.path.join(TEX_DIR, "stained_glass_window.png"))
    print("Generated textures in", TEX_DIR)
