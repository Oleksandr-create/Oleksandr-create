"""INCON Shorts: announcement of V. Velychko's "Фінішна пряма 2026" (1080x1920, 30 fps, 19 s).

Visual rule: the red finish line. It crosses 2026 and turns it into 2027, floods the screen
for the question, becomes the progress rail of the programme, then rings the lecturer.

Usage: python3 short.py ASSETS_DIR FRAMES_DIR [first_frame last_frame]
"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageChops

W, H, FPS, DUR = 1080, 1920, 30, 19.0
BG, RED, WHITE, GREY = (14, 14, 17), (238, 32, 45), (255, 255, 255), (165, 165, 172)
F = "/usr/share/fonts/opentype/inter/"
_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(F + name, size)
    return _fc[k]

ASSETS, OUT = sys.argv[1], sys.argv[2]

# ---------- easing ----------
def clamp(x): return max(0.0, min(1.0, x))
def prog(t, a, b): return clamp((t - a) / (b - a))
def out3(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout3(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def outback(x, s=1.4): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def lerp(a, b, x): return a + (b - a) * x

# ---------- assets ----------
def load_logo(rows=None):
    og = Image.open(os.path.join(ASSETS, "og.jpg")).convert("RGB")
    a = og.split()[1].point(lambda v: max(0, min(255, int((255 - v) * 255 / 223))))
    if rows: a = a.crop((0, 0, a.width, rows))   # cut above "ІНФОРМ-КОНСАЛТИНГ"
    return a.crop(a.getbbox())
LOGO_A = load_logo()
LOGO_MARK = load_logo(rows=487)   # elephants + INCON, readable at small sizes

def circle_photo(d):
    ph = Image.open(os.path.join(ASSETS, "vel.jpg")).convert("RGB")
    s = min(ph.size); ph = ph.crop(((ph.width - s) // 2, 0, (ph.width + s) // 2, s))
    big = ph.resize((d * 2, d * 2), Image.LANCZOS)
    m = Image.new("L", (d * 4, d * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
    m = m.resize((d * 2, d * 2), Image.LANCZOS)
    big.putalpha(m)
    return big  # 2x resolution, scaled at draw time
PHOTO = circle_photo(560)

# ---------- drawing helpers ----------
def text(layer, s, f, xy, fill, alpha=1.0, anchor="mm"):
    if alpha <= 0: return
    d = ImageDraw.Draw(layer)
    d.text(xy, s, font=f, fill=fill + (int(255 * clamp(alpha)),), anchor=anchor)

def spaced(layer, s, f, cx, y, fill, alpha, track=6, anchor_left=None):
    d = ImageDraw.Draw(layer)
    widths = [d.textlength(ch, font=f) for ch in s]
    total = sum(widths) + track * (len(s) - 1)
    x = anchor_left if anchor_left is not None else cx - total / 2
    for ch, w in zip(s, widths):
        d.text((x, y), ch, font=f, fill=fill + (int(255 * clamp(alpha)),), anchor="lm"); x += w + track

def aa_ellipse(layer, box, fill):
    x0, y0, x1, y1 = box; w, h = int(x1 - x0) + 4, int(y1 - y0) + 4
    if w <= 4 or h <= 4: return
    m = Image.new("L", (w * 3, h * 3), 0)
    ImageDraw.Draw(m).ellipse((6, 6, (x1 - x0) * 3 + 6, (y1 - y0) * 3 + 6), fill=fill[3] if len(fill) == 4 else 255)
    m = m.resize((w, h), Image.LANCZOS)
    c = Image.new("RGBA", (w, h), fill[:3] + (0,)); c.putalpha(m)
    layer.alpha_composite(c, (int(x0) - 2, int(y0) - 2))

def aa_arc(layer, cx, cy, r, width, frac, color, alpha=1.0):
    if frac <= 0: return
    S = 3; size = int((r + width) * 2 * S + 8)
    m = Image.new("L", (size, size), 0); d = ImageDraw.Draw(m)
    c = size / 2; R = r * S
    d.arc((c - R, c - R, c + R, c + R), -90, -90 + 360 * frac, fill=int(255 * alpha), width=int(width * S))
    m = m.resize((size // S, size // S), Image.LANCZOS)
    col = Image.new("RGBA", m.size, color + (0,)); col.putalpha(m)
    layer.alpha_composite(col, (int(cx - m.width / 2), int(cy - m.height / 2)))

def logo(layer, cx, cy, h, color, alpha, mask=None):
    if alpha <= 0: return
    mask = mask or LOGO_A
    w = int(mask.width * h / mask.height)
    a = mask.resize((w, h), Image.LANCZOS).point(lambda v: int(v * clamp(alpha)))
    c = Image.new("RGBA", (w, h), color + (0,)); c.putalpha(a)
    layer.alpha_composite(c, (int(cx - w / 2), int(cy - h / 2)))

def photo(layer, cx, cy, d, alpha=1.0):
    d = int(d)
    if d < 4 or alpha <= 0: return
    p = PHOTO.resize((d, d), Image.LANCZOS)
    if alpha < 1: p.putalpha(p.split()[3].point(lambda v: int(v * alpha)))
    layer.alpha_composite(p, (int(cx - d / 2), int(cy - d / 2)))

# ---------- scenes ----------
def frame(t):
    img = Image.new("RGBA", (W, H), BG + (255,))
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)

    # A. 0.0–2.7  "Фінішна пряма" / 2026 -> 2027, finish line sweeps then floods red
    if t < 2.75:
        up = inout3(prog(t, 2.2, 2.6)) * -140
        k = lerp(1.07, 1.0, out3(prog(t, 0, 0.7)))
        spaced(L, "ФІНІШНА ПРЯМА", font("InterDisplay-SemiBold.otf", 54), W / 2, 600 + up, WHITE,
               out3(prog(t, 0.25, 0.6)), track=10)
        f = font("InterDisplay-Black.otf", int(290 * k))
        base = "202"; bw = d.textlength(base, font=f); dw = d.textlength("6", font=f)
        x0 = W / 2 - (bw + dw) / 2; cy = 860 + up
        d.text((x0, cy), base, font=f, fill=WHITE + (255,), anchor="lm")
        # rolling last digit in a clipped slot
        roll = inout3(prog(t, 1.15, 1.6))
        # slot = the digit's own ink box, so the outgoing/incoming digits are clipped cleanly
        bb = d.textbbox((0, 0), "6", font=f, anchor="lm")      # relative to the anchor point
        top, bot = bb[1] - 4, bb[3] + 4; slot_h = bot - top
        slot = Image.new("RGBA", (int(dw) + 20, slot_h), (0, 0, 0, 0)); sd = ImageDraw.Draw(slot)
        sd.text((10, -top - roll * slot_h), "6", font=f, fill=WHITE + (255,), anchor="lm")
        sd.text((10, -top + (1 - roll) * slot_h), "7", font=f, fill=RED + (255,), anchor="lm")
        L.alpha_composite(slot, (int(x0 + bw - 10), int(cy + top)))
        # finish line: sweep in, then expand to a full red wipe
        sweep = out3(prog(t, 0.15, 0.8))
        wipe = inout3(prog(t, 2.25, 2.7))
        ly = 1035 + up * (1 - wipe)
        half = lerp(5, H, wipe)
        d.rectangle((0, ly - half, W * sweep, ly + half), fill=RED + (255,))

    # B. 2.6–5.6  question on red
    if 2.6 <= t < 5.75:
        collapse = inout3(prog(t, 5.25, 5.7))            # red collapses into the rail at x=112
        x0r = lerp(0, 108, collapse); x1r = lerp(W, 116, collapse)
        y0r = lerp(0, 640, collapse); y1r = lerp(H, 640, collapse)
        d.rectangle((x0r, y0r, x1r, max(y1r, y0r + 1)), fill=RED + (255,))
        fq = font("InterDisplay-Bold.otf", 92)
        lines = [["Як", "закрити", "рік"], ["без", "донарахувань?"]]
        a_out = 1 - prog(t, 5.15, 5.4)
        for li, words in enumerate(lines):
            y = 860 + li * 120
            total = sum(d.textlength(w, font=fq) for w in words) + 26 * (len(words) - 1)
            x = W / 2 - total / 2
            for wi, w in enumerate(words):
                st = 2.75 + (li * 3 + wi) * 0.11
                p = out3(prog(t, st, st + 0.28))
                text(L, w, fq, (x, y + (1 - p) * 40), WHITE, p * a_out, anchor="lm")
                x += d.textlength(w, font=fq) + 26
        sub = out3(prog(t, 3.9, 4.3)) * a_out
        text(L, "і зайти в 2027 з готовими розрахунками", font("Inter-Medium.otf", 44), (W / 2, 1120), WHITE, sub * 0.92)

    # C. 5.6–11.6  programme on the rail
    if 5.55 <= t < 11.5:
        out = inout3(prog(t, 11.0, 11.45)); sh = -140 * out; a = 1 - out
        spaced(L, "НА ВЕБІНАРІ", font("InterDisplay-SemiBold.otf", 42), 0, 560 + sh, GREY, out3(prog(t, 5.7, 6.0)) * a,
               track=8, anchor_left=170)
        items = [(6.0, ["Податкова карта 2027"]), (7.3, ["Річна інвентаризація"]),
                 (8.6, ["Декларація з прибутку", "без переплат"])]
        ys = [720, 900, 1080]
        fill_to = 640
        for (st, lines), y in zip(items, ys):
            if t >= st - 0.25: fill_to = max(fill_to, lerp(fill_to, y, out3(prog(t, st - 0.25, st))))
        fill_to = max(fill_to, lerp(1080, 1290, out3(prog(t, 9.9, 10.3))) if t >= 9.9 else fill_to)
        d.rectangle((108, 640 + sh, 116, fill_to + sh), fill=RED + (int(255 * a),))
        fi = font("InterDisplay-Bold.otf", 64)
        for (st, lines), y in zip(items, ys):
            p = prog(t, st, st + 0.35)
            if p <= 0: continue
            r = 30 * outback(p)
            aa_ellipse(L, (112 - r, y - r + sh, 112 + r, y + r + sh), RED + (int(255 * a),))
            if p > 0.5:   # check mark
                q = out3(prog(t, st + 0.15, st + 0.35))
                pts = [(98, y + sh), (108, y + 11 + sh), (127, y - 11 + sh)]
                seg = [pts[0], (lerp(pts[0][0], pts[1][0], min(1, q * 2)), lerp(pts[0][1], pts[1][1], min(1, q * 2)))]
                if q > .5: seg += [(lerp(pts[1][0], pts[2][0], (q - .5) * 2), lerp(pts[1][1], pts[2][1], (q - .5) * 2))]
                d.line(seg, fill=WHITE + (int(255 * a),), width=7, joint="curve")
            pt = out3(prog(t, st + 0.05, st + 0.45))
            for k2, ln in enumerate(lines):
                text(L, ln, fi, (170 + (1 - pt) * 50, y + k2 * 78 + sh), WHITE, pt * a, anchor="lm")
        pm = out3(prog(t, 10.0, 10.4))
        text(L, "+ ще 9 тем програми", font("Inter-SemiBold.otf", 46), (170 + (1 - pm) * 50, 1290 + sh), GREY, pm * a, anchor="lm")

    # D. 11.4–14.6  lecturer, ring drawn by the line; then hand-off to the final card
    if t >= 11.4:
        hand = inout3(prog(t, 14.2, 14.75))
        pin = outback(prog(t, 11.45, 11.9), 1.2)
        dia = lerp(560, 230, hand) * lerp(0.86, 1.0, pin)
        cy = lerp(780, 430, hand)
        photo(L, W / 2, cy, dia, out3(prog(t, 11.45, 11.65)))
        ring = out3(prog(t, 11.55, 12.35))
        aa_arc(L, W / 2, cy, dia / 2 + lerp(16, 9, hand), lerp(10, 6, hand), ring, RED)
        na = out3(prog(t, 11.95, 12.3)) * (1 - prog(t, 14.1, 14.35))
        text(L, "Вікторія Величко", font("InterDisplay-Bold.otf", 76), (W / 2, 1150 + (1 - na) * 30), WHITE, na)
        sa = out3(prog(t, 12.25, 12.6)) * (1 - prog(t, 14.1, 14.35))
        text(L, "податковий консультант, к.е.н.", font("Inter-Medium.otf", 44), (W / 2, 1235), GREY, sa)

    # E. 14.5–19.0  dates, price, call to action, logo
    if t >= 14.45:
        def ein(st): return out3(prog(t, st, st + 0.4))
        a0 = ein(14.6)
        text(L, "Вікторія Величко", font("InterDisplay-SemiBold.otf", 44), (W / 2, 610), WHITE, a0)
        fd = font("InterDisplay-Bold.otf", 82)
        for k, (dt, city, st) in enumerate([("11 січня", "Львів", 14.85), ("14 січня", "Київ", 15.05)]):
            p = ein(st); y = 770 + k * 108 + (1 - p) * 30
            wd = d.textlength(dt, font=fd); wc = d.textlength("  ·  " + city, font=fd)
            x = W / 2 - (wd + wc) / 2
            text(L, dt, fd, (x, y), RED, p, anchor="lm")
            text(L, "  ·  " + city, fd, (x + wd, y), WHITE, p, anchor="lm")
        p = ein(15.25)
        text(L, "і онлайн — 3 200 грн", font("Inter-SemiBold.otf", 52), (W / 2, 1000 + (1 - p) * 30), GREY, p)
        p = ein(15.55)
        if p > 0:
            pw, ph_ = 800 * lerp(0.9, 1, outback(prog(t, 15.55, 15.95))), 120
            box = Image.new("RGBA", (int(pw) + 4, ph_ + 4), (0, 0, 0, 0))
            ImageDraw.Draw(box).rounded_rectangle((2, 2, pw + 1, ph_ + 1), radius=60, fill=RED + (int(255 * p),))
            L.alpha_composite(box, (int(W / 2 - pw / 2), 1110))
            text(L, "Реєстрація на incon.com.ua", font("InterDisplay-Bold.otf", 50), (W / 2, 1170), WHITE, p)
        logo(L, W / 2, 1390, 160, WHITE, ein(15.9))

    # brand mark at the top for the whole film; hands over to the large sign-off logo at the end
    logo(L, W / 2, 210, 112, WHITE, 1 - out3(prog(t, 15.7, 16.1)), mask=LOGO_MARK)

    img.alpha_composite(L)
    return img.convert("RGB")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    n = int(FPS * DUR)
    a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, n)
    for i in range(a, min(b, n)):
        frame(i / FPS).save(os.path.join(OUT, "f%04d.png" % i), compress_level=1)
