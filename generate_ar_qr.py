"""Generate clean scannable QR code + printable/shareable AR Poster for Iglesia 3D AR."""
import os
import qrcode
from PIL import Image, ImageDraw, ImageFont

PROJECT_DIR = r"C:\wama\IGLESIA_FF"
ART_DIR = r"C:\Users\teami\.gemini\antigravity\brain\3ecebcaf-2016-4d8c-a11c-23502a034c0b"
AR_URL = "https://wama74.github.io/IGLESIA/ar.html"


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
    # 1. Pure high-contrast QR PNG (high error correction, generous quiet zone for instant phone scan!)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=16,
        border=4,
    )
    qr.add_data(AR_URL)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#0b1220", back_color="#ffffff").convert("RGB")
    qr_raw_path = os.path.join(PROJECT_DIR, "assets", "QR_Iglesia_AR.png")
    qr_img.save(qr_raw_path)
    qr_img.save(os.path.join(ART_DIR, "QR_Iglesia_AR.png"))
    print("Saved raw QR:", qr_raw_path, qr_img.size)

    # 2. Gorgeous Printable / WhatsApp-Shareable AR Poster Card (1080x1480)
    W, H = 1080, 1480
    poster = Image.new("RGB", (W, H), (11, 18, 32))
    draw = ImageDraw.Draw(poster)

    # Top Hero 3D Render Banner
    hero = Image.open(os.path.join(PROJECT_DIR, "assets", "poster.jpg")).convert("RGB")
    hero_h = 540
    scale = max(W / hero.width, hero_h / hero.height)
    hr = hero.resize((int(hero.width * scale), int(hero.height * scale)), Image.Resampling.LANCZOS)
    x0 = (hr.width - W) // 2
    y0 = max(0, (hr.height - hero_h) // 2 - 40)
    banner = hr.crop((x0, y0, x0 + W, y0 + hero_h))
    poster.paste(banner, (0, 0))

    # Subtle bottom gradient fade from banner into dark navy card
    for y in range(hero_h - 150, hero_h):
        alpha = (y - (hero_h - 150)) / 150.0
        for x in range(W):
            r, g, b = poster.getpixel((x, y))
            nr = int(r * (1 - alpha) + 11 * alpha)
            ng = int(g * (1 - alpha) + 18 * alpha)
            nb = int(b * (1 - alpha) + 32 * alpha)
            poster.putpixel((x, y), (nr, ng, nb))

    # Top pill badge
    draw.rounded_rectangle([310, 32, 770, 82], radius=25, fill=(11, 18, 32), outline=(56, 189, 248), width=3)
    draw.text((352, 43), "REALIDAD AUMENTADA · 3D AR", fill=(56, 189, 248), font=font(23, True))

    # Title
    draw.text((135, 535), "PROYECTA LA IGLESIA EN 3D", fill=(248, 250, 252), font=font(56, True))
    draw.text((178, 608), "Escanea el código QR con la cámara de tu celular", fill=(148, 163, 184), font=font(30, False))

    # Crisp white rounded card holding the scannable QR code
    qr_size = 470
    qr_resized = qr_img.resize((qr_size, qr_size), Image.Resampling.NEAREST)
    card_pad = 30
    cx0 = (W - (qr_size + card_pad * 2)) // 2
    cy0 = 672
    draw.rounded_rectangle(
        [cx0, cy0, cx0 + qr_size + card_pad * 2, cy0 + qr_size + card_pad * 2],
        radius=34, fill=(255, 255, 255), outline=(56, 189, 248), width=6
    )
    poster.paste(qr_resized, (cx0 + card_pad, cy0 + card_pad))

    # 3 Simple Steps Strip
    sy = cy0 + qr_size + card_pad * 2 + 38
    steps = [
        ("1. Escanea", "Abre tu cámara y apunta al QR"),
        ("2. Toca AR", "Pulsa 'Ver Iglesia en mi Espacio'"),
        ("3. Ubícala", "Apunta a una mesa o al piso"),
    ]
    sw = 310
    gap = 28
    sx0 = (W - (3 * sw + 2 * gap)) // 2
    for i, (st, desc) in enumerate(steps):
        bx = sx0 + i * (sw + gap)
        draw.rounded_rectangle([bx, sy, bx + sw, sy + 112], radius=18, fill=(20, 31, 52), outline=(51, 65, 85), width=2)
        draw.text((bx + 20, sy + 18), st, fill=(56, 189, 248), font=font(26, True))
        draw.text((bx + 20, sy + 60), desc, fill=(203, 213, 225), font=font(18, False))

    # Bottom Compatibility & Direct URL Footer
    draw.text((195, sy + 142), "Compatible con iPhone (ARKit) y Android (ARCore) · Sin instalar apps", fill=(134, 239, 172), font=font(22, True))
    draw.text((262, sy + 182), AR_URL, fill=(148, 163, 184), font=font(24, False))

    out_poster = os.path.join(PROJECT_DIR, "QR_Iglesia_AR_Poster.png")
    poster.save(out_poster, quality=95)
    poster.save(os.path.join(ART_DIR, "QR_Iglesia_AR_Poster.png"), quality=95)
    print("Saved AR Poster:", out_poster)


if __name__ == "__main__":
    main()
