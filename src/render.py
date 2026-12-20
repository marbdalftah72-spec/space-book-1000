# -*- coding: utf-8 -*-
"""محرك تصيير كتاب علوم الفضاء 1000 صفحة — صفحات مرسومة بـ Pillow، صور برمجية."""
import os, math, random, glob, importlib.util, sys, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES_DIR = os.path.join(ROOT, "pages")
PDF_DIR = os.path.join(ROOT, "pdf")
os.makedirs(PAGES_DIR, exist_ok=True); os.makedirs(PDF_DIR, exist_ok=True)

FD = "/usr/share/fonts/truetype/noto/"
_KUFI_IDS = set()
def KUFI(sz, bold=True):
    f = ImageFont.truetype(FD + ("NotoKufiArabic-Bold.ttf" if bold else "NotoKufiArabic-Regular.ttf"), sz)
    _KUFI_IDS.add(id(f)); return f
def NASKH(sz, bold=False): return ImageFont.truetype(FD + ("NotoNaskhArabic-Bold.ttf" if bold else "NotoNaskhArabic-Regular.ttf"), sz)

def clean(s, kufi=False):
    """تنقية النص بحسب حروف الخطوط المتاحة فعليًا (فحص cmap): بلا % ° × • — ( ) في الكوفي، وبلا % ° × • في النسخ."""
    s = str(s)
    s = s.replace("%", "٪").replace("°", "").replace("•", "").replace("×", "x")
    s = s.replace("—", "، ").replace("–", "، ").replace("~", "نحو ").replace("+", "")
    if kufi:
        s = s.replace(":", "، ").replace(".", "٫").replace("(", "").replace(")", "")
        s = s.replace("-", " ").replace("/", " ").replace("«", "").replace("»", "")
    else:
        s = s.replace("(", "«").replace(")", "»").replace("-", " ")
    return s

W, H = 1240, 1754
NAVY = (11, 29, 58); NAVY2 = (16, 42, 82); GOLD = (212, 164, 55); GOLD_L = (240, 200, 100)
TEAL = (18, 130, 140); INK = (28, 32, 44); PAPER = (248, 246, 239); MUT = (96, 104, 120)
BOX = (238, 242, 240); BOXLINE = (196, 205, 200)

def T(d, x, y, s, font, fill, anchor="ra"):
    s = clean(s, kufi=id(font) in _KUFI_IDS)
    d.text((x, y), s, font=font, fill=fill, anchor=anchor, direction="rtl", language="ar")

def wrap(d, s, font, maxw):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=font, direction="rtl", language="ar") <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def fit_font(d, s, path_bold, sz, maxw, minsz=20):
    while sz > minsz:
        f = ImageFont.truetype(path_bold, sz); _KUFI_IDS.add(id(f))
        if d.textlength(s, font=f, direction="rtl", language="ar") <= maxw: return f
        sz -= 2
    f = ImageFont.truetype(path_bold, minsz); _KUFI_IDS.add(id(f)); return f

# ---------------- خلفيات ورسوم ----------------
def space_bg(w, h, seed=7, top=(7, 12, 34), bot=(16, 30, 66)):
    img = Image.new("RGB", (w, h), top); d = ImageDraw.Draw(img, "RGBA")
    for i in range(h):
        t = i / max(h - 1, 1)
        d.line([(0, i), (w, i)], fill=tuple(int(top[c] + (bot[c] - top[c]) * t) for c in range(3)) + (255,))
    rnd = random.Random(seed)
    for _ in range(int(w * h / 2600)):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.choice([1, 1, 1, 2, 2, 3])
        a = rnd.randint(90, 255); col = rnd.choice([(255, 255, 255), (255, 244, 200), (190, 215, 255), (255, 210, 180)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,))
    return img

def glow(img, cx, cy, r, color, steps=26):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i in range(steps, 0, -1):
        rr = r * (1 + 0.16 * i); a = int(7 * (steps - i + 1))
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=color + (min(a, 60),))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

def planet_disc(d, cx, cy, r, base, dark, bands=None, spot=None, ring=None, craters=0, seed=3):
    rnd = random.Random(seed)
    for i in range(r, 0, -2):
        t = i / r
        col = tuple(int(dark[c] + (base[c] - dark[c]) * (1 - t * 0.55)) for c in range(3))
        d.ellipse([cx - i, cy - i * 0 + -0, cx + i, cy + i], fill=col) if False else None
    # قرص بتدرج بسيط: دوائر متحدة المركز من الحافة الداكنة للمركز الفاتح
    for i in range(r, 0, -3):
        t = i / r
        col = tuple(int(base[c] * (1 - 0.45 * t * t) + dark[c] * (0.45 * t * t)) for c in range(3))
        d.ellipse([cx - i, cy - i, cx + i, cy + i], fill=col)
    if bands:
        for (yy, hh, col, aa) in bands:
            d.chord([cx - r, cy - r, cx + r, cy + r], start=0, end=360, fill=None)
            y0 = cy + yy
            d.rectangle([cx - r, y0, cx + r, y0 + hh], fill=col + (aa,) if len(col) == 3 else col)
        # إعادة قصّ الشريط داخل القرص
        mask = Image.new("L", d._image.size, 0) if hasattr(d, "_image") else None
    if spot:
        sx, sy, sr, scol = spot
        d.ellipse([cx + sx - sr, cy + sy - sr * 0.6, cx + sx + sr, cy + sy + sr * 0.6], fill=scol)
    if craters:
        for _ in range(craters):
            a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, r * 0.8)
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.9
            cr = rnd.uniform(4, r * 0.12)
            d.ellipse([x - cr, y - cr, x + cr, y + cr], outline=(0, 0, 0, 60), width=3)
    if ring:
        rw, col = ring
        for k in range(3):
            rr = r * rw + k * 7
            d.ellipse([cx - rr, cy - rr * 0.30, cx + rr, cy + rr * 0.30], outline=col + (170 - k * 40,), width=6)
    # ظل ليلي على الطرف
    for xx in range(int(cx + r * 0.30), int(cx + r), 5):
        dx = (xx - cx) / r
        if abs(dx) < 1:
            hh = r * math.sqrt(1 - dx * dx)
            a = int(52 * (dx - 0.30) / 0.70)
            d.line([xx, cy - hh, xx, cy + hh], fill=(0, 0, 14, max(0, a)), width=5)

def clip_to_disc(img, cx, cy, r):
    """قصّ أي رسم لاحق داخل قرص الكوكب يتم عبر قناع — تُستخدم قبل رسم الأشرطة."""
    mask = Image.new("L", img.size, 0); md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    return mask

# ---------------- اللوحات ----------------
def art_planet(p, seed):
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    cx, cy, r = 556, 295, 205
    base = tuple(p.get("base", (200, 160, 110))); dark = tuple(p.get("dark", (90, 60, 30)))
    img = glow(img, cx, cy, r, tuple(p.get("glow", (255, 200, 120))), 18); d = ImageDraw.Draw(img, "RGBA")
    planet_disc(d, cx, cy, r, base, dark, craters=p.get("craters", 0), seed=seed,
                spot=tuple(p["spot"]) if p.get("spot") else None,
                ring=(p["ring"], tuple(p.get("ring_col", (220, 200, 160)))) if p.get("ring") else None)
    if p.get("bands"):
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for (yy, hh, col, aa) in p["bands"]:
            od.rectangle([cx - r, cy + yy, cx + r, cy + yy + hh], fill=tuple(col) + (aa,))
        m = clip_to_disc(img, cx, cy, r)
        img = Image.composite(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"), img, m)
        d = ImageDraw.Draw(img, "RGBA")
    if p.get("moon"):
        planet_disc(d, cx + 330, cy - 150, 52, (200, 200, 205), (110, 110, 120), craters=6, seed=seed + 1)
        T(d, cx + 330, cy - 60, p["moon"], KUFI(24), (230, 235, 245), "ma")
    T(d, 556, 476, p.get("label", ""), KUFI(30), GOLD_L, "ma")
    return img

def art_solar(p, seed):
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    cx, cy = 130, 305
    img = glow(img, cx, cy, 62, (255, 190, 60), 22); d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - 58, cy - 58, cx + 58, cy + 58], fill=(255, 176, 32))
    d.ellipse([cx - 58, cy - 58, cx + 58, cy + 58], outline=(255, 220, 120), width=4)
    cols = [(170, 170, 175), (230, 180, 90), (90, 150, 235), (220, 110, 70), (216, 164, 110), (235, 205, 160), (150, 220, 225), (110, 140, 240)]
    names = ["عطارد", "الزهرة", "الأرض", "المريخ", "المشتري", "زحل", "أورانوس", "نبتون"]
    rads = [10, 16, 17, 13, 40, 34, 24, 23]
    for i in range(8):
        rx = 95 + i * 118
        d.ellipse([cx - rx, cy - rx * 0.36, cx + rx, cy + rx * 0.36], outline=(140, 165, 210, 110), width=2)
        a = -0.7 + i * 0.85
        x, y = cx + rx * math.cos(a), cy + rx * 0.36 * math.sin(a)
        planet_disc(d, int(x), int(y), rads[i], cols[i], tuple(int(c * 0.45) for c in cols[i]), seed=seed + i,
                    ring=(1.7, (225, 205, 165)) if i == 5 else None)
    for i, nm in enumerate(names):
        T(d, 78 + i * 138, 505, nm, KUFI(21), (225, 232, 245), "ma")
    return img

def art_galaxy(p, seed):
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    cx, cy = 556, 300; rnd = random.Random(seed)
    for arm in range(2):
        for t in [i / 130 for i in range(130)]:
            ang = arm * math.pi + t * 4.4; rr = 22 + t * 250
            x, y = cx + rr * math.cos(ang), cy + rr * 0.42 * math.sin(ang)
            s = rnd.uniform(1.5, 5.5) * (1 - t * 0.4)
            col = rnd.choice([(255, 240, 210), (190, 210, 255), (255, 205, 170)])
            d.ellipse([x - s, y - s, x + s, y + s], fill=col + (200,))
    img = glow(img, cx, cy, 44, (255, 225, 160), 20); d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - 30, cy - 16, cx + 30, cy + 16], fill=(255, 240, 200))
    T(d, 556, 476, p.get("label", "مجرة حلزونية"), KUFI(28), GOLD_L, "ma")
    return img

def art_nebula(p, seed):
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(seed); cols = p.get("cols", [(150, 90, 200), (60, 140, 220), (230, 120, 90)])
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for _ in range(46):
        x, y = rnd.uniform(150, 960), rnd.uniform(90, 500); r = rnd.uniform(30, 120)
        od.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=rnd.choice(cols) + (26,))
    ov = ov.filter(ImageFilter.GaussianBlur(28))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"); d = ImageDraw.Draw(img, "RGBA")
    for _ in range(26):
        x, y = rnd.uniform(200, 900), rnd.uniform(120, 480)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255))
    T(d, 556, 476, p.get("label", "سديم: حاضنة نجوم"), KUFI(28), GOLD_L, "ma")
    return img

def art_rocket(p, seed):
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    cx = 556
    d.polygon([(cx, 90), (cx - 62, 250), (cx + 62, 250)], fill=(235, 238, 242))
    d.rectangle([cx - 62, 250, cx + 62, 470], fill=(225, 228, 233))
    d.rectangle([cx - 62, 330, cx + 62, 356], fill=(200, 60, 50))
    d.ellipse([cx - 26, 190, cx + 26, 242], fill=(90, 160, 230), outline=(255, 255, 255), width=3)
    d.polygon([(cx - 62, 400), (cx - 130, 500), (cx - 62, 500)], fill=(200, 60, 50))
    d.polygon([(cx + 62, 400), (cx + 130, 500), (cx + 62, 500)], fill=(200, 60, 50))
    for i, fx in enumerate(range(-30, 31, 12)):
        ln = 60 + (i % 3) * 26
        d.polygon([(cx + fx - 9, 500), (cx + fx + 9, 500), (cx + fx, 500 + ln)], fill=(255, 170, 40, 220))
    d.ellipse([cx - 22, 500, cx + 22, 520], fill=(255, 220, 120))
    for x, lab in [(300, "المرحلة الأولى"), (812, "المرحلة الثانية"), (812, "الحمولة")]:
        pass
    T(d, 250, 300, "دفع", KUFI(26), (255, 205, 130), "ma"); T(d, 862, 180, "حمولة", KUFI(26), (255, 205, 130), "ma")
    T(d, 862, 420, "وقود", KUFI(26), (255, 205, 130), "ma")
    d.line([300, 315, 480, 470], fill=(255, 205, 130), width=3); d.line([850, 195, 630, 170], fill=(255, 205, 130), width=3); d.line([850, 435, 630, 420], fill=(255, 205, 130), width=3)
    return img

def art_telescope(p, seed):
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    # قبة مرصد + تلسكوب
    d.pieslice([180, 180, 560, 560], start=180, end=360, fill=(200, 205, 215))
    d.rectangle([180, 370, 560, 560], fill=(170, 176, 188))
    d.rectangle([330, 190, 386, 330], fill=(30, 40, 70))
    d.polygon([(520, 120), (580, 90), (700, 260), (640, 290)], fill=(225, 228, 233), outline=(255, 255, 255))
    # طبق راديوي
    d.pieslice([660, 240, 1010, 520], start=200, end=340, fill=(215, 220, 228))
    d.line([835, 380, 835, 540], fill=(200, 205, 215), width=10)
    d.line([835, 320, 900, 240], fill=(255, 220, 130), width=3); d.ellipse([892, 232, 908, 248], fill=(255, 220, 130))
    d.rectangle([60, 540, 1052, 560], fill=(40, 55, 45))
    T(d, 370, 498, "مرصد بصري", KUFI(25), (24, 34, 60), "ma"); T(d, 835, 498, "تلسكوب راديوي", KUFI(25), (225, 232, 245), "ma")
    return img

def art_space_telescope(p, seed):
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    cx, cy = 556, 280
    if p.get("webb"):
        for k in range(7):
            x = cx - 150 + (k % 4) * 100; y = cy - 60 + (k // 4) * 100
            d.polygon([(x, y - 52), (x + 45, y - 26), (x + 45, y + 26), (x, y + 52), (x - 45, y + 26), (x - 45, y - 26)], fill=(240, 190, 60), outline=(255, 230, 150), width=3)
        d.polygon([(cx - 240, cy + 190), (cx + 240, cy + 190), (cx + 120, cy + 90), (cx - 120, cy + 90)], fill=(200, 200, 220, 200))
        
    else:
        d.rectangle([cx - 190, cy - 60, cx + 190, cy + 60], fill=(200, 205, 215))
        d.rectangle([cx - 260, cy - 26, cx - 190, cy + 26], fill=(70, 110, 200)); d.rectangle([cx + 190, cy - 26, cx + 260, cy + 26], fill=(70, 110, 200))
        d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(240, 200, 90), outline=(255, 255, 255), width=3)
        
    planet_disc(d, 130, 520, 95, (90, 150, 235), (30, 60, 120), seed=seed)
    return img

def art_sun(p, seed):
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    cx, cy, r = 480, 300, 185
    img = glow(img, cx, cy, r, (255, 170, 50), 30); d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(seed)
    for i in range(r, 0, -3):
        t = i / r; col = (255, int(190 - 60 * t * t), int(70 - 30 * t * t))
        d.ellipse([cx - i, cy - i, cx + i, cy + i], fill=col)
    for _ in range(14):
        a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, r * 0.8)
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        d.ellipse([x - 9, y - 6, x + 9, y + 6], fill=(214, 120, 30))
    if p.get("activity"):
        for a in [0.4, 2.4, 4.2]:
            x0, y0 = cx + r * math.cos(a), cy + r * math.sin(a)
            d.arc([x0 - 90, y0 - 90, x0 + 130, y0 + 90], start=int(math.degrees(a)) - 60, end=int(math.degrees(a)) + 60, fill=(255, 160, 60), width=7)
        planet_disc(d, 950, 300, 46, (90, 150, 235), (30, 60, 120), seed=seed + 2)
        for k in range(3):
            d.arc([950 - 80 - k * 16, 220 + k * 8, 950 + 80 + k * 16, 380 - k * 8], start=250, end=290, fill=(140, 220, 255), width=3)
        T(d, 950, 380, "الأرض", KUFI(24), (200, 225, 255), "ma")
        T(d, 556, 476, "توهجات ورياح شمسية تصل إلى الأرض", KUFI(26), GOLD_L, "ma")
    else:
        # طبقات الشمس
        for rr, col, lab in [(185, (255, 160, 50), ""), (130, (255, 190, 80), "منطقة الحمل"), (80, (255, 215, 120), "منطقة الإشعاع"), (38, (255, 245, 200), "النواة")]:
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)
        T(d, 880, 170, "النواة 15 مليون درجة", KUFI(25), (255, 225, 170), "ma")
        T(d, 880, 260, "منطقة الإشعاع", KUFI(25), (255, 225, 170), "ma")
        T(d, 880, 350, "منطقة الحمل", KUFI(25), (255, 225, 170), "ma")
        T(d, 880, 440, "السطح 5500 درجة", KUFI(25), (255, 225, 170), "ma")
        for yy in [182, 272, 362, 452]: d.line([700, yy - 8, 800, yy - 8], fill=(255, 225, 170), width=2)
    return img

def art_generic_diagram(p, seed):
    """مخطط عام: عقد وروابط / طبقات / خطوات بحسب النوع."""
    img = space_bg(1112, 610, seed); d = ImageDraw.Draw(img, "RGBA")
    kind = p.get("kind", "nodes")
    items = p.get("items", [])
    if kind == "layers":
        cols = [(255, 200, 90), (255, 160, 70), (220, 110, 60), (150, 90, 160), (80, 130, 220)]
        y = 78
        for i, it in enumerate(items[:5]):
            d.rounded_rectangle([256, y, 856, y + 78], radius=16, fill=cols[i % 5] + (235,))
            T(d, 556, y + 39, it, KUFI(28), (20, 24, 40), "mm"); y += 86
    elif kind == "timeline":
        d.line([80, 305, 1032, 305], fill=GOLD, width=5)
        for i, it in enumerate(items[:6]):
            x = 120 + i * 165
            d.ellipse([x - 13, 292, x + 13, 318], fill=GOLD_L, outline=(255, 255, 255), width=2)
            up = i % 2 == 0
            ly = 150 if up else 400
            d.line([x, 305, x, ly + 60], fill=(160, 180, 220), width=2)
            for j, ln in enumerate(wrap(d, it, KUFI(22), 190)):
                T(d, x, ly + j * 34, ln, KUFI(22), (230, 236, 248), "ma")
    elif kind == "spectrum":
        for i in range(952):
            t = i / 952; col = (int(255 * max(0, 1 - abs(t - 0.85) * 2.2)), int(255 * max(0, 1 - abs(t - 0.5) * 1.9)), int(255 * max(0, 1 - abs(t - 0.12) * 2.2)))
            d.line([80 + i, 240, 80 + i, 330], fill=col)
        rnd = random.Random(seed)
        for _ in range(12):
            x = rnd.uniform(120, 990); d.line([x, 240, x, 330], fill=(5, 5, 15), width=4)
        for x, lab in [(110, "راديو"), (330, "أشعة تحت حمراء"), (556, "ضوء مرئي"), (790, "فوق بنفسجية"), (990, "أشعة سينية وغاما")]:
            T(d, x, 400, lab, KUFI(22), (230, 236, 248), "ma")
        T(d, 556, 150, "الطيف الكهرومغناطيسي كاملًا — والمرئي شريحة رفيعة منه", KUFI(27), GOLD_L, "ma")
    elif kind == "phases":
        names = ["المحاق", "الهلال", "التربيع", "الأحدب", "البدر", "الأحدب", "التربيع", "الهلال"]
        for i in range(8):
            x = 110 + i * 128; y = 260
            d.ellipse([x - 46, y - 46, x + 46, y + 46], fill=(215, 218, 224))
            sh = int(46 * abs(math.cos(i * math.pi / 4)))
            if i not in (0, 4):
                if i > 4:
                    d.pieslice([x - 46, y - 46, x + 46, y + 46], start=270, end=90, fill=(30, 36, 60))
                else:
                    d.pieslice([x - 46, y - 46, x + 46, y + 46], start=90, end=270, fill=(30, 36, 60))
            if i == 0: d.ellipse([x - 46, y - 46, x + 46, y + 46], fill=(30, 36, 60))
            T(d, x, 350, names[i], KUFI(21), (230, 236, 248), "ma")
        planet_disc(d, 556, 440, 38, (90, 150, 235), (30, 60, 120), seed=seed)
        T(d, 556, 490, "الأرض", KUFI(22), (200, 225, 255), "ma")
    elif kind == "orbits":
        planet_disc(d, 556, 305, 60, (90, 150, 235), (30, 60, 120), seed=seed)
        for rx, col, lab in [(150, (255, 210, 120), "مدار منخفض LEO"), (270, (140, 230, 190), "مدار متوسط MEO"), (410, (240, 150, 200), "مدار ثابت GEO")]:
            d.ellipse([556 - rx, 305 - rx * 0.42, 556 + rx, 305 + rx * 0.42], outline=col, width=3)
            T(d, 556 + rx * 0.72, 305 - rx * 0.42 - 16, lab, KUFI(22), col, "ma")
            sx, sy = 556 + rx * math.cos(2.4), 305 + rx * 0.42 * math.sin(2.4)
            d.rectangle([sx - 12, sy - 7, sx + 12, sy + 7], fill=(235, 238, 242)); d.rectangle([sx - 30, sy - 4, sx - 13, sy + 4], fill=(90, 140, 230)); d.rectangle([sx + 13, sy - 4, sx + 30, sy + 4], fill=(90, 140, 230))
    elif kind == "eclipse":
        planet_disc(d, 240, 305, 70, (215, 218, 224), (110, 112, 120), craters=7, seed=seed)
        d.polygon([(300, 250), (880, 120), (880, 490), (300, 360)], fill=(255, 240, 190, 40))
        planet_disc(d, 950, 305, 58, (90, 150, 235), (30, 60, 120), seed=seed + 1)
        d.ellipse([892, 247, 1008, 363], fill=(20, 26, 50, 130))
        T(d, 240, 420, "القمر", KUFI(24), (230, 236, 248), "ma"); T(d, 950, 420, "الأرض", KUFI(24), (230, 236, 248), "ma")
        T(d, 556, 90, "ظل القمر يسقط على الأرض: كسوف الشمس", KUFI(27), GOLD_L, "ma")
    elif kind == "station":
        d.rectangle([356, 270, 756, 330], fill=(215, 219, 226))
        for x0 in [120, 800]:
            for k in range(3):
                d.rectangle([x0 + k * 62, 262, x0 + 52 + k * 62, 338], fill=(60, 100, 200), outline=(140, 180, 255), width=2)
        d.rectangle([530, 200, 580, 270], fill=(200, 204, 212)); d.ellipse([520, 380, 590, 420], fill=(200, 204, 212))
        planet_disc(d, 556, 760, 320, (90, 150, 235), (30, 60, 120), seed=seed)
        T(d, 556, 120, "محطة فضائية في مدار منخفض على ارتفاع ~400 كم", KUFI(27), GOLD_L, "ma")
    elif kind == "blackhole":
        img2 = glow(img, 556, 300, 90, (255, 170, 70), 26); img = img2; d = ImageDraw.Draw(img, "RGBA")
        for rr in range(60, 240, 14):
            d.ellipse([556 - rr * 1.5, 300 - rr * 0.36, 556 + rr * 1.5, 300 + rr * 0.36], outline=(255, 170 - rr // 3, 60, 190), width=5)
        d.ellipse([556 - 62, 238, 556 + 62, 362], fill=(0, 0, 0))
        d.ellipse([556 - 62, 238, 556 + 62, 362], outline=(255, 220, 150), width=3)
        T(d, 556, 520, "قرص تراكم متوهج حول ثقب أسود", KUFI(27), GOLD_L, "ma")
    else:  # nodes
        cx, cy = 556, 300
        d.ellipse([cx - 78, cy - 78, cx + 78, cy + 78], fill=(24, 52, 100), outline=GOLD, width=4)
        for j, ln in enumerate(wrap(d, p.get("center", "علوم الفضاء"), KUFI(26), 140)):
            T(d, cx, cy - 20 + j * 36, ln, KUFI(26), GOLD_L, "ma")
        n = min(len(items), 8)
        for i, it in enumerate(items[:8]):
            a = i * 2 * math.pi / max(n, 1) - math.pi / 2
            x, y = cx + 330 * math.cos(a), cy + 195 * math.sin(a)
            d.line([cx, cy, x, y], fill=(150, 175, 220, 130), width=3)
            d.ellipse([x - 70, y - 48, x + 70, y + 48], fill=(20, 44, 88), outline=(140, 180, 240), width=2)
            _ls = wrap(d, it, KUFI(21), 124)
            for j, ln in enumerate(_ls):
                T(d, x, y - 15 * (len(_ls) - 1) + j * 30 - 10, ln, KUFI(21), (235, 240, 250), "ma")
    return img

ART = {
    "planet": art_planet, "solar": art_solar, "galaxy": art_galaxy, "nebula": art_nebula,
    "rocket": art_rocket, "telescope": art_telescope, "space_telescope": art_space_telescope,
    "sun": art_sun, "diagram": art_generic_diagram,
}

def make_art(spec, seed):
    kind = spec[0]; p = spec[1] if len(spec) > 1 else {}
    return ART[kind](p, seed)

# ---------------- الصفحة ----------------
def rounded_mask(size, rad):
    m = Image.new("L", size, 0); md = ImageDraw.Draw(m); md.rounded_rectangle([0, 0, size[0], size[1]], radius=rad, fill=255); return m

def render_page(pg):
    n = pg["n"]
    if pg.get("cover"):
        img = space_bg(W, H, 42, (5, 9, 26), (13, 26, 58)); d = ImageDraw.Draw(img, "RGBA")
        sol = art_galaxy({"label": ""}, 5).resize((1160, 636))
        img.paste(sol, (40, 110))
        d = ImageDraw.Draw(img, "RGBA")
        T(d, 620, 850, "علوم الفضاء", KUFI(118), GOLD_L, "ma")
        T(d, 620, 1075, "الموسوعة المصوَّرة الشاملة", KUFI(54), (235, 240, 250), "ma")
        for j, ln in enumerate(pg["paras"]):
            T(d, 620, 1200 + j * 64, ln, NASKH(36), (205, 215, 235), "ma")
        d.rounded_rectangle([170, 1420, 1070, 1510], radius=40, outline=GOLD, width=3)
        T(d, 620, 1465, "1000 صفحة، 100 فصل، آلاف الرسوم والخرائط", KUFI(27), GOLD_L, "ma")
        T(d, 620, 1650, "إعداد: موسوعة فضائية تعليمية بالعربية", KUFI(28), MUT, "ma")
        return img
    img = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(img, "RGBA")
    # الترويسة
    d.rectangle([0, 0, W, 118], fill=NAVY)
    d.rectangle([0, 118, W, 126], fill=GOLD)
    T(d, 1176, 59, pg["section"], KUFI(30), (235, 240, 250), "ra")
    d.ellipse([36, 24, 106, 94], fill=GOLD)
    T(d, 71, 57, str(n), NASKH(30, bold=True), NAVY, "ma")
    T(d, 130, 59, "علوم الفضاء", KUFI(24), (170, 190, 225), "la")
    # العنوان
    tf = fit_font(d, pg["title"], FD + "NotoKufiArabic-Bold.ttf", 52, 1112)
    T(d, 1176, 182, pg["title"], tf, NAVY, "ra")
    if pg.get("sub"): T(d, 1176, 264, pg["sub"], KUFI(24), TEAL, "ra")
    # اللوحة
    art = make_art(pg["art"], seed=n * 13 + 5).resize((1112, 540))
    img.paste(art, (64, 306), rounded_mask(art.size, 26))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([64, 306, 1176, 846], radius=26, outline=(190, 195, 205), width=2)
    if pg.get("caption"):
        d.rounded_rectangle([84, 778, 1156, 832], radius=12, fill=(8, 14, 32, 205))
        T(d, 620, 805, pg["caption"], KUFI(23), (240, 226, 180), "mm")
    # النص
    y = 884
    bf = NASKH(32)
    for para in pg["paras"]:
        for ln in wrap(d, para, bf, 1112):
            T(d, 1176, y, ln, bf, INK, "ra"); y += 47
        y += 14
    # صندوق الحقائق
    fy = 1306
    d.rounded_rectangle([64, fy, 1176, fy + 216], radius=18, fill=BOX, outline=BOXLINE, width=2)
    d.rectangle([1096, fy, 1176, fy + 216], fill=GOLD)
    T(d, 1064, fy + 34, "حقائق سريعة", KUFI(26), NAVY, "ra")
    yy = fy + 70
    for f in pg["facts"][:4]:
        for ln in wrap(d, f, NASKH(27), 950):
            d.ellipse([1072, yy + 10, 1084, yy + 22], fill=GOLD)
            T(d, 1052, yy, ln, NASKH(27), (50, 56, 70), "ra"); yy += 35
    # شريط الأرقام
    sy = 1556
    stats = pg.get("stats", [])
    if stats:
        cw = 1112 // max(len(stats), 1)
        for i, (lab, val) in enumerate(stats[:3]):
            x0 = 64 + i * cw
            d.rounded_rectangle([x0 + 6, sy, x0 + cw - 6, sy + 104], radius=14, fill=NAVY2)
            T(d, x0 + cw // 2, sy + 28, val, KUFI(27), GOLD_L, "ma")
            T(d, x0 + cw // 2, sy + 80, lab, KUFI(21), (200, 214, 235), "mm")
    d.line([64, 1692, 1176, 1692], fill=(210, 208, 198), width=2)
    T(d, 1176, 1714, "موسوعة علوم الفضاء المصوَّرة", KUFI(20), MUT, "ra")
    T(d, 64, 1714, f"صفحة {n} من 1000", KUFI(20), MUT, "la")
    return img

def load_pages():
    pages = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "src", "content_*.py"))):
        name = os.path.basename(f)[:-3]
        spec = importlib.util.spec_from_file_location(name, f)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        for pg in mod.PAGES: pages[pg["n"]] = pg
    return pages

def _save_pdf_chunked(paths, out, resize=None, resolution=150, quality=None, optimize=False):
    """حفظ PDF على دفعات من 50 صفحة ثم دمجها بـ pdfunite، حتى لا تمتلئ الذاكرة
    عند مئات الصفحات (الأسلوب القديم كان يحمل كل الصور دفعة واحدة فتوقفت
    عملية بناء نسخة الموبايل عند 525 صفحة)."""
    chunks = []
    for s in range(0, len(paths), 50):
        part = paths[s:s + 50]
        pil = [Image.open(p).convert("RGB") for p in part]
        if resize: pil = [im.resize(resize) for im in pil]
        tmp = os.path.join("/tmp", f"space_chunk_{os.getpid()}_{s // 50}.pdf")
        kw = dict(save_all=True, append_images=pil[1:], resolution=resolution)
        if quality is not None: kw["quality"] = quality
        if optimize: kw["optimize"] = True
        pil[0].save(tmp, **kw)
        chunks.append(tmp)
        del pil
    subprocess.run(["pdfunite"] + chunks + [out], check=True)
    for c in chunks: os.remove(c)

def build(upto=None, force=False):
    pages = load_pages()
    nums = sorted(pages)
    if upto: nums = [n for n in nums if n <= upto]
    imgs = []
    for n in nums:
        path = os.path.join(PAGES_DIR, f"page_{n:04d}.jpg")
        if force or not os.path.exists(path):
            render_page(pages[n]).save(path, quality=90)
        imgs.append(path)
    full = os.path.join(PDF_DIR, "space_book_full.pdf")
    _save_pdf_chunked(imgs, full, resolution=150)
    phone = os.path.join(PDF_DIR, "space_book_phone.pdf")
    _save_pdf_chunked(imgs, phone, resize=(744, 1053), resolution=100, quality=68, optimize=True)
    print(f"pages={len(imgs)} full={os.path.getsize(full)//1024}KB phone={os.path.getsize(phone)//1024}KB")
    return len(imgs)

if __name__ == "__main__":
    upto = int(sys.argv[1]) if len(sys.argv) > 1 else None
    build(upto, force="--force" in sys.argv)
