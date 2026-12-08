"""Draws the shop pictures and the alert clip used in the training video (no real footage).

    python scripts/training_video/render_shop.py OUT_DIR

Writes cam1.jpg (whole shop), cam2.jpg (shelves close-up), cam3.jpg (storeroom), signal.jpg and
signal.mp4 (a customer takes an item and walks out past the checkout, with the system's boxes).
"""
from __future__ import annotations

import math
import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, SS = 1280, 720, 2            # output size, supersampling factor
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

# zones in output pixels (also used by the video's AI-zone mock, see scenes.js)
ZONES = {
    "shelf": [(290, 306), (890, 306), (900, 368), (280, 368)],
    "checkout": [(345, 410), (480, 410), (500, 560), (350, 560)],
    "staff": [(110, 410), (225, 410), (225, 540), (95, 540)],
    "exit": [(1065, 306), (1225, 306), (1240, 372), (1058, 372)],
}
COLORS = {"shelf": (255, 159, 10), "checkout": (48, 176, 80), "staff": (176, 106, 208), "exit": (255, 59, 48)}
LABELS = {"shelf": "JAVON", "checkout": "KASSA", "staff": "XODIM", "exit": "CHIQISH"}


def S(v):
    return [(x * SS, y * SS) for x, y in v] if isinstance(v, list) else v * SS


def font(size, mono=False):
    return ImageFont.truetype(MONO if mono else FONT, int(size * SS))


def person_h(feet_y: float) -> float:
    return 150 * (feet_y - 40) / 260


def draw_person(d: ImageDraw.ImageDraw, x: float, fy: float, shirt, pants=(45, 55, 80), step=0.0,
                item=None, lower_hidden=False):
    """Simple shopper figure, feet at (x, fy)."""
    h = person_h(fy)
    hw = h * 0.13
    leg = h * 0.45
    sw = math.sin(step) * h * 0.06
    if not lower_hidden:
        for dx in (-hw * 0.45 + sw, hw * 0.45 - sw):
            d.rounded_rectangle(S([(x + dx - h * 0.05, fy - leg), (x + dx + h * 0.05, fy)]), radius=S(h * 0.03), fill=pants)
            d.ellipse(S([(x + dx - h * 0.06, fy - h * 0.03), (x + dx + h * 0.07, fy + h * 0.01)]), fill=(30, 30, 30))
    top = fy - h * 0.86
    d.rounded_rectangle(S([(x - hw, top), (x + hw, fy - leg + h * 0.04)]), radius=S(h * 0.06), fill=shirt)
    arm = (max(shirt[0] - 25, 0), max(shirt[1] - 25, 0), max(shirt[2] - 25, 0))
    d.rounded_rectangle(S([(x - hw - h * 0.06, top + h * 0.03), (x - hw + h * 0.01, top + h * 0.36)]), radius=S(h * 0.03), fill=arm)
    if item:   # arm reaching forward, holding a product
        d.rounded_rectangle(S([(x + hw - h * 0.01, top + h * 0.05), (x + hw + h * 0.07, top + h * 0.3)]), radius=S(h * 0.03), fill=arm)
        d.rectangle(S([(x + hw - h * 0.01, top + h * 0.22), (x + hw + h * 0.12, top + h * 0.33)]), fill=item)
    else:
        d.rounded_rectangle(S([(x + hw - h * 0.01, top + h * 0.03), (x + hw + h * 0.06, top + h * 0.36)]), radius=S(h * 0.03), fill=arm)
    r = h * 0.075
    d.ellipse(S([(x - r, top - 2 * r - h * 0.01), (x + r, top - h * 0.01)]), fill=(222, 184, 150))
    d.chord(S([(x - r, top - 2 * r - h * 0.012), (x + r, top - h * 0.04)]), 180, 360, fill=(50, 35, 25))


PRODUCTS = [(220, 60, 60), (240, 190, 40), (60, 140, 220), (90, 180, 90), (240, 120, 40), (180, 80, 160),
            (250, 250, 250), (40, 160, 160)]


def draw_shelf(d, x1, x2, top, bottom, rng):
    d.rectangle(S([(x1, top), (x2, bottom)]), fill=(120, 85, 55))
    d.rectangle(S([(x1 + 6, top + 6), (x2 - 6, bottom)]), fill=(235, 228, 215))
    rows = 4
    rh = (bottom - top - 6) / rows
    for i in range(rows):
        y0 = top + 6 + i * rh
        d.rectangle(S([(x1 + 6, y0 + rh - 5), (x2 - 6, y0 + rh)]), fill=(140, 100, 65))
        x = x1 + 10
        while x < x2 - 18:
            w = rng.randint(10, 18)
            ph = rng.randint(int(rh * 0.45), int(rh * 0.8))
            d.rectangle(S([(x, y0 + rh - 5 - ph), (x + w, y0 + rh - 5)]), fill=rng.choice(PRODUCTS))
            x += w + 2


def shop(people=(), rng_seed=3, clock="2026-12-08 14:32:05", cam="CAM 01  Zal"):
    rng = random.Random(rng_seed)
    im = Image.new("RGB", (W * SS, H * SS), (200, 200, 200))
    d = ImageDraw.Draw(im)
    d.rectangle(S([(200, 40), (W, 300)]), fill=(232, 226, 210))                       # back wall
    d.polygon(S([(0, 0), (200, 40), (200, 300), (0, 520)]), fill=(214, 207, 190))     # left wall
    d.polygon(S([(0, 0), (W, 0), (W, 40), (200, 40)]), fill=(245, 245, 240))           # ceiling
    d.polygon(S([(200, 300), (W, 300), (W, H), (0, H), (0, 520)]), fill=(178, 176, 170))  # floor
    for i in range(1, 14):                                                             # floor tiles
        y = 300 + (H - 300) * (i / 14) ** 1.5
        d.line(S([(0 if y > 520 else 200 - 200 * (y - 300) / 220, y), (W, y)]), fill=(160, 158, 152), width=S(1))
    for i in range(-6, 16):
        d.line(S([(200 + i * 80, 300), (i * 160 - 300, H)]), fill=(160, 158, 152), width=S(1))
    for x in (380, 700, 1020):                                                         # ceiling lamps
        d.rectangle(S([(x - 60, 12), (x + 60, 22)]), fill=(255, 255, 235))
    for x1, x2 in ((300, 480), (500, 680), (700, 880)):
        draw_shelf(d, x1, x2, 110, 300, rng)
    d.rectangle(S([(920, 95), (1040, 300)]), fill=(70, 80, 95))                         # fridge
    d.rectangle(S([(928, 103), (1032, 292)]), fill=(185, 215, 235))
    for r in range(4):
        for c in range(7):
            d.rounded_rectangle(S([(934 + c * 14, 115 + r * 45), (944 + c * 14, 150 + r * 45)]), radius=S(3),
                                fill=rng.choice(PRODUCTS))
    d.rectangle(S([(1085, 100), (1205, 300)]), fill=(90, 90, 95))                       # door
    d.rectangle(S([(1093, 108), (1197, 300)]), fill=(225, 240, 250))
    d.line(S([(1145, 108), (1145, 300)]), fill=(90, 90, 95), width=S(4))
    d.rectangle(S([(1100, 70), (1190, 92)]), fill=(20, 150, 70))
    d.text(S([(1145, 81)])[0], "CHIQISH", font=font(14), fill="white", anchor="mm")
    d.polygon(S([(1070, 306), (1220, 306), (1232, 350), (1062, 350)]), fill=(70, 70, 75))  # door mat
    for fy, x, kw in sorted(people, key=lambda p: p[0]):                               # far people first
        if kw.get("lower_hidden"):
            draw_person(d, x, fy, **kw)
    d.polygon(S([(230, 380), (330, 380), (345, 560), (235, 560)]), fill=(150, 110, 70))  # counter top
    d.polygon(S([(235, 560), (345, 560), (345, 640), (235, 640)]), fill=(115, 80, 50))   # front face
    d.polygon(S([(330, 380), (345, 560), (345, 640), (330, 460)]), fill=(100, 70, 45))   # side face
    d.rectangle(S([(255, 410), (305, 450)]), fill=(40, 40, 45))                         # cash register
    d.rectangle(S([(262, 395), (298, 415)]), fill=(80, 200, 120))
    for fy, x, kw in sorted(people, key=lambda p: p[0]):
        if not kw.get("lower_hidden"):
            draw_person(d, x, fy, **kw)
    im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    noise = Image.effect_noise((W, H), 10).convert("RGB")
    im = Image.blend(im, noise, 0.04)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(MONO, 22)
    for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
        d.text((20 + dx, 16 + dy), f"{cam}   {clock}", font=f, fill="black")
    d.text((20, 16), f"{cam}   {clock}", font=f, fill="white")
    return im


CASHIER = (470, 170, {"shirt": (176, 106, 208)})


def storeroom():
    im = Image.new("RGB", (W, H), (150, 145, 135))
    d = ImageDraw.Draw(im)
    d.rectangle([(0, 0), (W, 330)], fill=(205, 200, 190))
    rng = random.Random(5)
    for i in range(14):
        x, y = rng.randint(40, 1100), rng.randint(250, 520)
        w, h = rng.randint(120, 200), rng.randint(90, 160)
        d.rectangle([(x, y - h), (x + w, y)], fill=(185, 140, 90), outline=(120, 85, 50), width=3)
        d.line([(x, y - h + 20), (x + w, y - h + 20)], fill=(150, 110, 70), width=3)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    d = ImageDraw.Draw(im)
    d.text((20, 16), "CAM 03  Ombor   2026-12-08 14:32:05", font=ImageFont.truetype(MONO, 22), fill="white")
    return im


def overlay(im, boxes, zones=True):
    """The system's view: zones + person boxes with labels."""
    im = im.copy()
    o = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(o)
    f = ImageFont.truetype(FONT, 18)
    if zones:
        for k, pts in ZONES.items():
            d.polygon(pts, fill=COLORS[k] + (70,), outline=COLORS[k] + (255,), width=3)
            d.text((pts[0][0] + 4, pts[0][1] - 22), LABELS[k], font=f, fill=COLORS[k] + (255,))
    for (x1, y1, x2, y2), color, label in boxes:
        d.rectangle([(x1, y1), (x2, y2)], outline=color + (255,), width=4)
        d.text((x1, y1 - 24), label, font=f, fill=color + (255,))
    return Image.alpha_composite(im.convert("RGBA"), o).convert("RGB")


def caption(im, text, color):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 34)
    for dx, dy in ((2, 2), (-2, -2), (2, -2), (-2, 2)):
        d.text((24 + dx, 60 + dy), text, font=f, fill="black")
    d.text((24, 60), text, font=f, fill=color)
    return im


def box_of(x, fy):
    h = person_h(fy)
    return (x - h * 0.22, fy - h * 1.02, x + h * 0.25, fy + 4)


def main(out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cust = (340, 640, {"shirt": (40, 120, 200)})
    shopper2 = (520, 470, {"shirt": (60, 160, 90)})
    shop([CASHIER, cust, shopper2]).save(out / "cam1.jpg", quality=90)
    shop([cust], cam="CAM 02  Javonlar").crop((280, 90, 900, 439)).resize((W, H), Image.LANCZOS).save(
        out / "cam2.jpg", quality=90)
    storeroom().save(out / "cam3.jpg", quality=90)

    # the alert clip: 12 s at 10 fps. Customer stands at the shelf, takes an item, walks out of the door.
    fps, frames = 10, []
    path = []
    for i in range(120):
        t = i / fps
        if t < 5:                                  # at the shelf
            x, fy, step, item = 610, 342, 0.0, (240, 190, 40) if t > 2.5 else None
        elif t < 10.5:                             # walk to the door
            k = (t - 5) / 5.5
            x, fy, step, item = 610 + (1140 - 610) * k, 342 - 10 * k, t * 6, (240, 190, 40)
        else:
            x = None
        path.append((t, x, fy, step, item))
    raw = out / "frames"
    raw.mkdir(exist_ok=True)
    for i, (t, x, fy, step, item) in enumerate(path):
        secs = f"14:32:{5 + int(t):02d}"
        people = [CASHIER] + ([(fy, x, {"shirt": (200, 60, 50), "step": step, "item": item})] if x else [])
        im = shop(people, clock=f"2026-12-08 {secs}")
        boxes = []
        if x:
            shelf_s = min(t, 5.0)
            near_exit = x > 1040
            color = (255, 59, 48) if near_exit else (255, 159, 10)
            boxes.append((box_of(x, fy), color, f"#7 J:{shelf_s:.0f}s K:0s" + (" !" if near_exit else "")))
        boxes.append((box_of(170, 470), (176, 106, 208), "xodim"))
        overlay(im, boxes).save(raw / f"{i:04d}.jpg", quality=88)
        if i == 40:
            left = caption(overlay(im, boxes[:1], zones=False), "1) Javon oldida", (255, 159, 10))
        if i == 98:
            right = caption(overlay(im, boxes), "2) Chiqishda (kassa: 0s)", (255, 59, 48))
    combo = Image.new("RGB", (W * 2, H))
    combo.paste(left, (0, 0))
    combo.paste(right, (W, 0))
    combo.resize((1440, 405), Image.LANCZOS).save(out / "signal.jpg", quality=90)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", str(raw / "%04d.jpg"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-vf", "scale=960:-2",
                    str(out / "signal.mp4")], check=True)
    for p in raw.iterdir():
        p.unlink()
    raw.rmdir()


if __name__ == "__main__":
    main(sys.argv[1])
