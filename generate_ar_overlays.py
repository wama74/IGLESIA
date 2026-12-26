"""
Generates crisp, transparent-background AR Ghost Edge Overlays (RGBA PNGs)
from the 16 smartphone-calibrated 4:3 renders + projected 2D landmark reticles.
Output:
  - webapp_pack/overlays/E1_overlay.png .. I8_overlay.png (transparent AR cyan HUD lines)
  - webapp_pack/overlays/E1_edgemask.png .. I8_edgemask.png (clean binary edge mask for fast JS alignment scoring!)
"""
import json
import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PACK_DIR = r"C:\wama\IGLESIA_FF\webapp_pack"
MANIFEST_PATH = os.path.join(PACK_DIR, "shots_manifest.json")
OVERLAYS_DIR = os.path.join(PACK_DIR, "overlays")
ARTIFACT_DIR = r"C:\Users\teami\.gemini\antigravity\brain\3ecebcaf-2016-4d8c-a11c-23502a034c0b"


def sobel_edges(img_rgb: np.ndarray) -> np.ndarray:
    """Compute multi-channel Sobel edge magnitude (captures color + luminance architectural borders)."""
    arr = img_rgb.astype(np.float32) / 255.0
    # Max gradient across R, G, B channels catches turquoise-vs-blue-sky AND stucco-vs-pilaster edges!
    mag_max = np.zeros(arr.shape[:2], dtype=np.float32)
    for c in range(3):
        ch = arr[:, :, c]
        # Pad 1 pixel
        p = np.pad(ch, 1, mode="edge")
        gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
        gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
        mag = np.hypot(gx, gy)
        mag_max = np.maximum(mag_max, mag)
    return mag_max


def generate_overlays():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    for shot in manifest["shots"]:
        code = shot["id"]
        is_ext = (shot["zone"] == "exterior")
        in_path = os.path.join(PACK_DIR, shot["assets"]["reference_render"])
        im = Image.open(in_path).convert("RGB")
        # Slight denoise blur before Sobel so only crisp architectural lines trigger
        im_smooth = im.filter(ImageFilter.GaussianBlur(radius=0.8))
        mag = sobel_edges(np.array(im_smooth))

        # Adaptive threshold: keep crisp architectural edges, ignore smooth sky/wall gradients
        thresh = 0.16 if is_ext else 0.11
        norm = np.clip((mag - thresh) / 0.45, 0.0, 1.0)
        # Boost readability of thin lines
        alpha = np.clip((norm ** 0.72) * 255.0, 0, 255).astype(np.uint8)

        # Glowing cyan for exterior, warm amber-cyan for interior
        h, w = alpha.shape
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        if is_ext:
            rgba[:, :, 0] = 56
            rgba[:, :, 1] = 235
            rgba[:, :, 2] = 255
        else:
            rgba[:, :, 0] = 255
            rgba[:, :, 1] = 200
            rgba[:, :, 2] = 60
        rgba[:, :, 3] = alpha

        ov_img = Image.fromarray(rgba, mode="RGBA")
        draw = ImageDraw.Draw(ov_img)

        # Draw subtle center level crosshair & rule-of-thirds corner brackets
        cx, cy = w // 2, h // 2
        hud_col = (255, 255, 255, 130)
        draw.line([cx - 28, cy, cx - 10, cy], fill=hud_col, width=2)
        draw.line([cx + 10, cy, cx + 28, cy], fill=hud_col, width=2)
        draw.line([cx, cy - 28, cx, cy - 10], fill=hud_col, width=2)
        draw.line([cx, cy + 10, cx, cy + 28], fill=hud_col, width=2)

        # Draw exact projected 2D landmark target circles
        for lm in shot["landmarks_2d"]:
            lx = int(lm["u"] * w)
            ly = int(lm["v"] * h)
            r = 12
            draw.ellipse([lx - r, ly - r, lx + r, ly + r], outline=(255, 80, 120, 220), width=3)
            draw.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=(255, 255, 255, 240))

        ov_path = os.path.join(PACK_DIR, shot["assets"]["transparent_edge_overlay"])
        ov_img.save(ov_path)

        # Also save a compact 240x180 binary edge mask (super fast for browser real-time Sobel matching!)
        mask_img = Image.fromarray((alpha > 65).astype(np.uint8) * 255, mode="L").resize((240, 180), Image.Resampling.BILINEAR)
        mask_rel = f"overlays/{code}_edgemask_240x180.png"
        mask_img.save(os.path.join(PACK_DIR, mask_rel))
        shot["assets"]["alignment_edge_mask_240x180"] = mask_rel

    # Update manifest with edge mask paths
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    # Copy floor plan map into webapp_pack too!
    src_map = r"C:\wama\IGLESIA_FF\guia_fotos\Mapa_Ubicacion_Tomas.png"
    if os.path.exists(src_map):
        shutil.copy2(src_map, os.path.join(PACK_DIR, "Mapa_Ubicacion_Tomas.png"))

    # Copy sample preview composite (render + overlay side by side for E1 and I1) to artifact dir for quick inspection
    for sample in ("E1", "I1"):
        base = Image.open(os.path.join(PACK_DIR, f"renders/{sample}.png")).convert("RGBA")
        # Darken base slightly to simulate live camera feed with AR overlay on top
        dark = Image.blend(base, Image.new("RGBA", base.size, (0, 0, 0, 255)), 0.45)
        ov = Image.open(os.path.join(PACK_DIR, f"overlays/{sample}_overlay.png")).convert("RGBA")
        comp = Image.alpha_composite(dark, ov).convert("RGB")
        comp.save(os.path.join(PACK_DIR, f"preview_AR_{sample}.png"))
        comp.save(os.path.join(ARTIFACT_DIR, f"preview_AR_{sample}.png"))
    print("Generated all 16 AR overlays, 240x180 alignment masks, and AR previews.")


if __name__ == "__main__":
    generate_overlays()
