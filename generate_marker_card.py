"""Generate Printable & Screen-Testable AR Marker Card (QR + Official HIRO Marker)."""
import os
import qrcode
from PIL import Image, ImageDraw, ImageFont

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
ART_DIR = r"C:\Users\teami\.gemini\antigravity\brain\3ecebcaf-2016-4d8c-a11c-23502a034c0b"
MARKER_URL = "https://wama74.github.io/IGLESIA/ar-marcador.html"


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


def main():
    # Generate QR pointing to ar-marcador.html
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=12, border=3)
    qr.add_data(MARKER_URL)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#0b1220", back_color="#ffffff").convert("RGB")
    qr_img.save(os.path.join(PROJECT_DIR, "assets", "QR_Iglesia_AR_Marcador.png"))

    hiro = Image.open(os.path.join(PROJECT_DIR, "assets", "hiro_marker.png")).convert("RGB")

    # Landscape Dual Card (1600x960) — super easy to display on a computer screen OR print on A4!
    W, H = 1600, 960
    card = Image.new("RGB", (W, H), (248, 250, 252))
    draw = ImageDraw.Draw(card)

    # Top dark header bar
    draw.rectangle([0, 0, W, 118], fill=(11, 18, 32))
    draw.text((48, 22), "IGLESIA 3D — REALIDAD AUMENTADA EN VIVO SOBRE TARJETA", fill=(248, 250, 252), font=font(36, True))
    draw.text((48, 72), "Funciona en iPhone (Safari) y Android (Chrome) · Sin instalar aplicaciones", fill=(56, 189, 248), font=font(22, True))

    # Left panel: Step 1 QR Code (380x380)
    lx, ly = 56, 175
    lw = 460
    draw.rounded_rectangle([lx, ly, lx + lw, H - 56], radius=26, fill=(15, 23, 42))
    draw.rounded_rectangle([lx + 24, ly + 24, lx + 170, ly + 62], radius=18, fill=(56, 189, 248))
    draw.text((lx + 42, ly + 31), "PASO 1", fill=(11, 18, 32), font=font(22, True))
    draw.text((lx + 24, ly + 82), "Escanea este QR", fill=(248, 250, 252), font=font(34, True))
    draw.text((lx + 24, ly + 126), "Abre el enlace en Safari / Chrome", fill=(148, 163, 184), font=font(20, False))
    draw.text((lx + 24, ly + 154), "y pulsa «Permitir cámara».", fill=(148, 163, 184), font=font(20, False))

    qsz = 340
    q_res = qr_img.resize((qsz, qsz), Image.Resampling.NEAREST)
    qx = lx + (lw - qsz) // 2
    qy = ly + 210
    draw.rounded_rectangle([qx - 16, qy - 16, qx + qsz + 16, qy + qsz + 16], radius=22, fill=(255, 255, 255))
    card.paste(q_res, (qx, qy))
    draw.text((lx + 26, qy + qsz + 36), "wama74.github.io/IGLESIA/ar-marcador.html", fill=(148, 163, 184), font=font(18, False))

    # Right panel: Step 2 Official HIRO Marker with generous pure-white quiet border (CRITICAL for AR.js!)
    rx = lx + lw + 48
    rw = W - rx - 56
    draw.rounded_rectangle([rx, ly, rx + rw, H - 56], radius=26, fill=(255, 255, 255), outline=(203, 213, 225), width=4)
    draw.rounded_rectangle([rx + 28, ly + 22, rx + 185, ly + 60], radius=18, fill=(16, 185, 129))
    draw.text((rx + 46, ly + 29), "PASO 2", fill=(5, 46, 22), font=font(22, True))
    draw.text((rx + 205, ly + 27), "Apunta tu cámara al cuadro HIRO — la iglesia saldrá aquí en 3D", fill=(15, 23, 42), font=font(24, True))

    # Crisp 560x560 official HIRO marker surrounded by pure white quiet zone
    hsz = 560
    h_res = hiro.resize((hsz, hsz), Image.Resampling.NEAREST)
    hx = rx + (rw - hsz) // 2
    hy = ly + 96
    card.paste(h_res, (hx, hy))

    draw.text((rx + 185, hy + hsz + 24), "Mueve el celular alrededor o gira la hoja para ver todos los ángulos", fill=(71, 85, 105), font=font(20, True))

    out_p = os.path.join(PROJECT_DIR, "Tarjeta_AR_Marcador.png")
    card.save(out_p, quality=95)
    card.save(os.path.join(ART_DIR, "Tarjeta_AR_Marcador.png"), quality=95)
    print("Saved AR Marker Card:", out_p)


if __name__ == "__main__":
    main()
