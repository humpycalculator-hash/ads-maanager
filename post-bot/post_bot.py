"""Humpy Calculator - image post generator (Instagram / Facebook / X-style square posts).

Each run makes ONE post as a 1080x1350 PNG plus caption.txt in output/.
Post types rotate by day: intro, reasons to visit, category spotlight, quick challenge.
All facts come from site_facts.json. Challenge answers are calculated in code, never guessed.
No AI calls are needed, so it costs nothing to run.

Usage:  python post_bot.py              (today's post)
        python post_bot.py --type challenge --index 3   (specific post)
"""
import argparse
import datetime
import json
import math
import os
import re
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
FACTS = json.loads((ROOT / "site_facts.json").read_text(encoding="utf-8"))
W, H = 1080, 1350
NAVY, CYAN, VIOLET, GOLD, WHITE, INK = (11, 16, 38), (34, 211, 238), (167, 139, 250), (255, 214, 64), (255, 255, 255), (21, 26, 58)
LOGO_H = [ROOT / "logo_h.png", ROOT.parent / "logo_h.png"]          # the H badge only (preferred)
LOGO_CANDIDATES = [ROOT / "logo.png", ROOT / "logo.jpg", ROOT / "logo.jpeg",
                   ROOT.parent / "logo.png", ROOT.parent / "logo.jpg"]


def font(size, bold=True):
    names = (["DejaVuSans-Bold.ttf", "arialbd.ttf", "LiberationSans-Bold.ttf"] if bold
             else ["DejaVuSans.ttf", "arial.ttf", "LiberationSans-Regular.ttf"])
    for base in ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation", "C:/Windows/Fonts"]:
        for n in names:
            p = Path(base) / n
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()



INK_RGB = (21, 26, 58)
THEMES = {
    "Math":       {"top": (58, 30, 120), "bot": (28, 18, 70), "accent": (255, 214, 64), "doodle": "chalk", "prop": "pencil"},
    "Physics":    {"top": (10, 40, 110), "bot": (6, 14, 48), "accent": (34, 211, 238), "doodle": "space", "prop": "rocket"},
    "Chemistry":  {"top": (4, 96, 90), "bot": (6, 36, 52), "accent": (74, 222, 128), "doodle": "bubbles", "prop": "flask"},
    "Finance":    {"top": (120, 84, 10), "bot": (50, 32, 8), "accent": (255, 214, 64), "doodle": "stripes", "prop": "piggy"},
    "Health":     {"top": (150, 20, 60), "bot": (60, 8, 28), "accent": (255, 255, 255), "doodle": "dots", "prop": "heart"},
    "Conversion": {"top": (6, 90, 140), "bot": (6, 36, 70), "accent": (125, 211, 252), "doodle": "waves", "prop": "plane"},
}


def _outlined_ellipse(d, box, fill, width=7):
    d.ellipse(box, fill=fill, outline=INK_RGB, width=width)


def cartoon_layer(seed=1, mood="burst"):
    """Cartoon decoration drawn in code: sunburst rays, cloud puffs, floating maths symbols,
    confetti dots and bold outlined shapes. Returns an RGBA layer to paste over the gradient."""
    import random
    rnd = random.Random(seed)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = W // 2, 720
    if mood == "burst":                                   # sunburst rays from the centre
        for k in range(24):
            a0 = k * math.pi / 12
            a1 = a0 + math.pi / 24
            R = 1500
            d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
                       (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=(255, 255, 255, 16))
    # cloud puffs (top-right and bottom-left), outlined like a cartoon
    if mood == "rays":
        return layer                                  # themed posts: no clouds, the mascot object takes that corner
    for (x, y, sc) in [(860, 230, 1.0), (1010, 1135, 0.45)]:
        for dx, dy, r in [(0, 0, 60), (60, -22, 50), (-60, -10, 48), (110, 8, 40), (-110, 10, 38)]:
            _outlined_ellipse(d, (x + (dx - r) * sc, y + (dy - r) * sc, x + (dx + r) * sc, y + (dy + r) * sc),
                              fill=(255, 255, 255, 215), width=5)
    # floating maths symbols from the website hero section
    symbols = ["π", "Σ", "√", "÷", "×", "∞", "%", "+", "="]
    f = font(120)
    for i in range(14):
        sx, sy = rnd.randint(40, W - 120), rnd.randint(40, H - 120)
        if 240 < sy < 1130:                              # the text band stays clear
            sy = rnd.choice([rnd.randint(40, 230), rnd.randint(1140, H - 60)])
        ang = rnd.randint(-24, 24)
        col = [CYAN, VIOLET, GOLD][i % 3] + (95,)
        t = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((100, 100), symbols[i % len(symbols)], font=f, fill=col, anchor="mm")
        t = t.rotate(ang, resample=Image.BICUBIC, expand=False)
        layer.alpha_composite(t, (sx - 100, sy - 100))
    # confetti dots
    for _ in range(60):
        x, y = rnd.randint(0, W), rnd.randint(0, H)
        r = rnd.randint(4, 9)
        if 240 < y < 1130:
            continue
        d.ellipse((x - r, y - r, x + r, y + r), fill=[CYAN, GOLD, VIOLET, (255, 120, 170)][rnd.randint(0, 3)] + (200,))
    return layer


def draw_mascot(img, x, y, scale=1.0):
    """Jolly the cartoon robot, drawn with bold outlines. Sits beside the text."""
    L = Image.new("RGBA", (420, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    S = scale
    # antenna
    d.line((210, 40, 210, 110), fill=INK_RGB, width=10)
    d.ellipse((190, 20, 230, 60), fill=GOLD, outline=INK_RGB, width=7)
    # head
    d.rounded_rectangle((90, 100, 330, 290), radius=60, fill=(230, 238, 255), outline=INK_RGB, width=10)
    d.rounded_rectangle((120, 150, 300, 230), radius=30, fill=INK_RGB)
    d.ellipse((150, 165, 185, 200), fill=CYAN)
    d.ellipse((235, 165, 270, 200), fill=CYAN)
    d.arc((170, 200, 250, 260), start=20, end=160, fill=(255, 255, 255), width=8)
    # body
    d.rounded_rectangle((120, 300, 300, 440), radius=40, fill=VIOLET, outline=INK_RGB, width=10)
    d.ellipse((190, 340, 230, 380), fill=GOLD, outline=INK_RGB, width=6)
    # arms raised in a wave
    d.line((120, 330, 40, 250), fill=INK_RGB, width=24)
    d.line((300, 330, 390, 240), fill=INK_RGB, width=24)
    d.ellipse((20, 215, 70, 265), fill=(230, 238, 255), outline=INK_RGB, width=7)
    d.ellipse((365, 200, 415, 250), fill=(230, 238, 255), outline=INK_RGB, width=7)
    L = L.resize((int(420 * S), int(520 * S)), Image.LANCZOS)
    img.alpha_composite(L, (int(x), int(y)))


def gradient_bg():
    img = Image.new("RGB", (W, H), NAVY)
    px = img.load()
    for y in range(H):
        t = y / H
        r = int(NAVY[0] + (30 - NAVY[0]) * t)
        g = int(NAVY[1] + (58 - NAVY[1]) * t)
        b = int(NAVY[2] + (138 - NAVY[2]) * t)
        for x in range(W):
            px[x, y] = (r, g, b)
    return img


def _builtin_h(size=480):
    """Draws the H badge as a sharp vector shape (supersampled for smooth edges), so it never looks pixelated."""
    S = size * 4                                   # draw at 4x, then shrink for clean anti-aliased edges
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    maroon = (128, 0, 32, 255)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.22), fill=maroon)
    bar, inset = int(S * 0.11), int(S * 0.27)
    top, bot = int(S * 0.25), int(S * 0.75)
    cy0, cy1 = int(S * 0.45), int(S * 0.55)
    d.rounded_rectangle((inset, top, inset + bar, bot), radius=bar // 3, fill=(255, 255, 255, 255))
    d.rounded_rectangle((S - inset - bar, top, S - inset, bot), radius=bar // 3, fill=(255, 255, 255, 255))
    d.rounded_rectangle((inset, cy0, S - inset, cy1), radius=(cy1 - cy0) // 2, fill=(255, 255, 255, 255))
    return im.resize((size, size), Image.LANCZOS)


def logo(max_w=520, max_h=170):
    """The H badge is always the sharp vector drawing. Old pixel images are ignored on purpose."""
    im = _builtin_h()
    im.thumbnail((max_w, max_h), Image.LANCZOS)
    return im
    for p in LOGO_CANDIDATES:
        if p.exists():
            im = Image.open(p).convert("RGBA")
            im.thumbnail((max_w, max_h))
            return im
    return None


def themed_gradient(theme):
    img = Image.new("RGB", (W, H), theme["bot"])
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        c = tuple(int(theme["top"][k] + (theme["bot"][k] - theme["top"][k]) * t) for k in range(3))
        d.line((0, y, W, y), fill=c)
    return img


def theme_doodles(kind, accent, seed=1):
    """Small cartoon doodles that match the category, drawn in code."""
    import random
    rnd = random.Random(seed)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    col = accent + (70,)
    col2 = accent + (120,)
    if kind == "chalk":                                    # chalkboard grid + maths marks
        for x in range(0, W, 120):
            d.line((x, 0, x, H), fill=(255, 255, 255, 18), width=2)
        for y in range(0, H, 120):
            d.line((0, y, W, y), fill=(255, 255, 255, 18), width=2)
        for i, sym in enumerate(["π", "Σ", "√", "∞", "÷", "×"]):
            f = font(90)
            x, y = 60 + (i * 210) % (W - 120), 1300 + (i % 2) * 60
            d.text((x, y), sym, font=f, fill=col2, anchor="mm")
    elif kind == "space":                                  # stars, a planet and an orbit ring
        for _ in range(70):
            x, y = rnd.randint(0, W), rnd.randint(0, H)
            r = rnd.choice([2, 3, 4])
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 170))
        d.ellipse((760, 1020, 1000, 1260), outline=col2, width=6)
        d.ellipse((835, 1085, 925, 1175), fill=col2)
        d.arc((60, 1080, 1020, 1400), start=200, end=340, fill=col2, width=6)
    elif kind == "bubbles":                                # chemistry: rising lab bubbles
        for _ in range(40):
            x, y = rnd.randint(40, W - 40), rnd.randint(40, H - 40)
            r = rnd.randint(8, 40)
            d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, 70), width=4)
    elif kind == "stripes":                                # finance: diagonal money stripes
        for x in range(-H, W + H, 90):
            d.line((x, 0, x + H, H), fill=(255, 214, 64, 34), width=34)
    elif kind == "dots":                                   # health: polka dots
        for y in range(40, H, 110):
            for x in range(40 + (y // 110 % 2) * 55, W, 110):
                d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 255, 255, 40))
    elif kind == "waves":                                  # conversion: soft waves
        for k in range(8):
            pts = [(x, 200 + k * 160 + 26 * math.sin(x / 90 + k)) for x in range(0, W + 10, 12)]
            d.line(pts, fill=(255, 255, 255, 36), width=10)
    return L


def cartoon_prop(kind, colour, scale=1.0):
    """A cartoon object per category, drawn with bold outlines. Returns an RGBA image (about 300px)."""
    P = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(P)
    O = INK_RGB
    if kind == "pencil":                                  # maths: a yellow pencil
        d.polygon([(70, 250), (250, 70), (290, 110), (110, 290)], fill=GOLD, outline=O, width=8)
        d.polygon([(70, 250), (110, 290), (50, 300)], fill=(250, 220, 190), outline=O, width=8)
        d.polygon([(250, 70), (290, 110), (320, 60), (300, 30)], fill=(255, 140, 170), outline=O, width=8)
        d.line((150, 170, 185, 205), fill=O, width=6)
    elif kind == "rocket":                                # physics: a rocket
        d.polygon([(110, 230), (60, 280), (120, 260)], fill=(255, 120, 80), outline=O, width=7)
        d.polygon([(210, 230), (260, 280), (200, 260)], fill=(255, 120, 80), outline=O, width=7)
        d.ellipse((90, 40, 230, 260), fill=(235, 240, 255), outline=O, width=8)
        d.ellipse((130, 210, 190, 270), fill=(255, 190, 60), outline=O, width=7)
        d.ellipse((125, 100, 195, 170), fill=colour, outline=O, width=7)
        d.polygon([(130, 270), (160, 315), (190, 270)], fill=(255, 190, 60), outline=O, width=6)
    elif kind == "flask":                                 # chemistry: a bubbling flask
        d.rectangle((135, 30, 185, 110), fill=(235, 245, 255), outline=O, width=8)
        d.polygon([(135, 110), (185, 110), (265, 270), (55, 270)], fill=(235, 245, 255), outline=O, width=8)
        d.polygon([(90, 200), (230, 200), (265, 270), (55, 270)], fill=(74, 222, 128), outline=O, width=6)
        for bx, by, br in [(120, 150, 14), (175, 130, 10), (150, 230, 16), (195, 235, 9)]:
            d.ellipse((bx - br, by - br, bx + br, by + br), outline=(255, 255, 255), width=5)
    elif kind == "piggy":                                 # finance: a piggy bank
        d.ellipse((50, 90, 270, 250), fill=(255, 170, 190), outline=O, width=8)
        d.ellipse((240, 150, 290, 200), fill=(255, 150, 175), outline=O, width=7)
        d.ellipse((265, 165, 275, 180), fill=O)
        d.polygon([(110, 96), (140, 60), (160, 100)], fill=(255, 150, 175), outline=O, width=7)
        d.rectangle((100, 240, 130, 290), fill=(255, 150, 175), outline=O, width=6)
        d.rectangle((190, 240, 220, 290), fill=(255, 150, 175), outline=O, width=6)
        d.rectangle((120, 118, 170, 126), fill=O)
        d.ellipse((130, 20, 180, 70), fill=GOLD, outline=O, width=7)
        d.text((155, 45), "$", font=font(40), fill=INK_RGB, anchor="mm")
    elif kind == "heart":                                 # health: a heart with a heartbeat
        d.ellipse((30, 60, 170, 200), fill=(255, 77, 109), outline=O, width=8)
        d.ellipse((150, 60, 290, 200), fill=(255, 77, 109), outline=O, width=8)
        d.polygon([(38, 150), (282, 150), (160, 300)], fill=(255, 77, 109), outline=O, width=8)
        d.line((60, 150, 110, 150, 130, 110, 160, 190, 185, 130, 210, 150, 260, 150), fill=(255, 255, 255), width=8)
    elif kind == "plane":                                 # conversion: a cartoon aeroplane
        d.polygon([(40, 150), (250, 150), (290, 118), (262, 176), (40, 176)], fill=(235, 245, 255), outline=O, width=8)
        d.polygon([(120, 150), (170, 40), (210, 40), (180, 150)], fill=colour, outline=O, width=8)
        d.polygon([(120, 176), (170, 280), (210, 280), (180, 176)], fill=colour, outline=O, width=8)
        d.polygon([(40, 150), (20, 110), (60, 150)], fill=colour, outline=O, width=7)
        d.ellipse((190, 136, 214, 160), fill=O)
    else:
        d.ellipse((60, 60, 260, 260), fill=colour, outline=O, width=8)
    if scale != 1.0:
        P = P.resize((int(320 * scale), int(320 * scale)), Image.LANCZOS)
    return P


def cartoon_bg(seed=1, mood="burst", theme=None):
    """Gradient + themed pattern + sunburst; the themed mascot object is added on top by the post."""
    if theme:
        base = themed_gradient(theme).convert("RGBA")
        base.alpha_composite(theme_doodles(theme["doodle"], theme["accent"], seed))
        base.alpha_composite(cartoon_layer(seed=seed, mood="rays"))
    else:
        base = gradient_bg().convert("RGBA")
        base.alpha_composite(cartoon_layer(seed=seed, mood=mood))
    return base


def add_theme_mascot(img, theme):
    """Puts the category's cartoon object in the top-right corner with a hard shadow."""
    if not theme:
        return
    kind = theme.get("prop", "pencil")
    prop = cartoon_prop(kind, theme["accent"], scale=0.82)
    shadow = Image.new("RGBA", prop.size, (0, 0, 0, 0))
    sh = prop.copy()
    sh.putalpha(prop.getchannel("A").point(lambda v: 150 if v > 0 else 0))
    x, y = W - prop.width - 40, 36
    img.alpha_composite(sh, (x + 12, y + 12))
    img.alpha_composite(prop, (x, y))


def draw_header(img, d):
    lg = logo(max_w=150, max_h=150)
    if lg is not None and lg.getchannel("A").getextrema()[1] > 0 and lg.width <= 150:
        # the H badge: transparent corners, so it sits straight on the background
        img.alpha_composite(lg, (60, 56))
        d.text((60 + lg.width + 26, 56 + lg.height // 2), FACTS["site_name"], font=font(44), fill=WHITE, anchor="lm")
    elif lg is not None:
        bg = Image.new("RGBA", (lg.width + 40, lg.height + 30), (255, 255, 255, 255))
        img.paste(bg, (60, 60), bg)
        img.paste(lg, (80, 75), lg)
    else:
        d.rounded_rectangle((60, 60, 300, 150), radius=24, fill=CYAN)
        d.text((180, 105), "HC", font=font(56), fill=INK, anchor="mm")
        d.text((330, 105), FACTS["site_name"], font=font(44), fill=WHITE, anchor="lm")


def draw_footer(d):
    d.rounded_rectangle((60, H - 150, W - 60, H - 70), radius=40, fill=GOLD)
    d.text((W / 2, H - 110), FACTS["url_short"], font=font(56), fill=INK, anchor="mm")


def wrap(text, f, max_w, d):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def block(d, y, text, f, fill=WHITE, max_w=W - 160, gap=1.25, center=True):
    for line in wrap(text, f, max_w, d):
        if center:
            d.text((W / 2, y), line, font=f, fill=fill, anchor="mt")
        else:
            d.text((80, y), line, font=f, fill=fill)
        y += int(f.size * gap)
    return y


def post_intro():
    img = cartoon_bg(seed=1)
    d = ImageDraw.Draw(img)
    draw_header(img, d)
    hf = font(64)
    d.text((W / 2, 330), "COMPUTE ANYTHING.", font=hf, fill=WHITE, anchor="mt")
    d.text((W / 2, 420), "UNDERSTAND EVERYTHING.", font=hf, fill=CYAN, anchor="mt")
    y = block(d, 600, "Free online calculators for math, finance, physics, chemistry, health and converters.", font(46), fill=WHITE)
    y = block(d, y + 40, "Every answer shows the formula and a step-by-step solution.", font(46), fill=GOLD)
    # six category chips
    cats = [c["name"] for c in FACTS["categories"]]
    cx, cy = 90, y + 60
    for c in cats:
        tw = d.textlength(c, font=font(40)) + 60
        if cx + tw > W - 90:
            cx, cy = 90, cy + 110
        d.rounded_rectangle((cx, cy, cx + tw, cy + 80), radius=40, fill=VIOLET)
        d.text((cx + tw / 2, cy + 40), c, font=font(40), fill=INK, anchor="mm")
        cx += tw + 22
    draw_footer(d)
    caption = (f"Meet {FACTS['site_name']}: free calculators with the steps shown.\n\n"
               f"Math, physics, chemistry, finance, health and unit converters, all in one place.\n\n"
               f"Try it now: {FACTS['url_full']}\n\n"
               f"#calculator #math #finance #education #learnonline #{FACTS['site_name'].replace(' ', '').lower()}")
    return img, caption


def post_reasons(i):
    reasons = FACTS["reasons_to_visit"]
    r = reasons[i % len(reasons)]
    img = cartoon_bg(seed=10 + i, mood="burst")
    d = ImageDraw.Draw(img)
    draw_header(img, d)
    d.text((W / 2, 330), "WHY VISIT?", font=font(96), fill=GOLD, anchor="mt")
    d.rounded_rectangle((90, 480, W - 90, 900), radius=56, fill=WHITE)
    d.text((W / 2, 540), r["title"].upper(), font=font(84), fill=INK, anchor="mt")
    block(d, 680, r["line"], font(50), fill=INK, max_w=W - 320)
    draw_footer(d)
    caption = (f"{r['title']}: {r['line']}\n\n"
               f"See it for yourself at {FACTS['url_full']}\n\n"
               f"#calculator #learnwithsteps #{FACTS['site_name'].replace(' ', '').lower()} #education")
    return img, caption


def post_category(i):
    cats = FACTS["categories"]
    c = cats[i % len(cats)]
    key = {"Converters": "Conversion"}.get(c["name"], c["name"])
    img = cartoon_bg(seed=20 + i, mood="clouds", theme=THEMES.get(key))
    add_theme_mascot(img, THEMES.get(key))
    d = ImageDraw.Draw(img)
    draw_header(img, d)
    d.text((W / 2, 330), c["name"].upper(), font=font(120), fill=CYAN, anchor="mt")
    block(d, 500, c["detail"], font(54), fill=WHITE)
    d.text((W / 2, 760), "Free, with step-by-step solutions", font=font(44), fill=GOLD, anchor="mt")
    draw_mascot(img, 330, 880, scale=0.55)
    draw_footer(d)
    link = FACTS["url_full"].rstrip("/") + c["url"]
    caption = (f"{c['name']} calculators on {FACTS['site_name']}: {c['detail'].lower()}.\n\n"
               f"Try them free: {link}\n\n"
               f"#{c['name'].lower()} #calculator #learnonline #education")
    return img, caption


def challenge_problem(i):
    """Each problem's answer is computed here, so the answer is always correct."""
    probs = [
        ("What is 15% of 240?", round(0.15 * 240, 2)),
        ("Solve for x: x + 18 = 42", 42 - 18),
        ("What is the square root of 144?", 12),
        ("Monthly EMI basics: a loan of 100,000 at 0% for 10 months. How much per month?", 100000 / 10),
        ("A car travels 150 km in 2 hours. What is its average speed in km/h?", 150 / 2),
        ("What is 2 to the power of 10?", 2 ** 10),
    ]
    q, a = probs[i % len(probs)]
    return q, a


def post_challenge(i, reveal=False):
    q, a = challenge_problem(i)
    ans = f"{a:,.2f}".rstrip("0").rstrip(".") if isinstance(a, float) else f"{a:,}"
    img = cartoon_bg(seed=30 + i, mood="burst")
    d = ImageDraw.Draw(img)
    draw_header(img, d)
    d.text((W / 2, 330), "QUICK CHALLENGE" if not reveal else "ANSWER", font=font(80), fill=GOLD, anchor="mt")
    d.rounded_rectangle((80, 470, W - 80, 880), radius=56, fill=WHITE)
    block(d, 530, q, font(56), fill=INK, max_w=W - 260)
    if reveal:
        d.text((W / 2, 780), ans, font=font(110), fill=INK, anchor="mt")
    draw_footer(d)
    cta = (f"Check your answer and see the steps at {FACTS['url_full']}" if not reveal
           else f"Answer: {ans}. See every step at {FACTS['url_full']}")
    caption = (f"{'Quick challenge' if not reveal else 'Answer revealed'}: {q if not reveal else 'the answer is ' + ans}\n\n"
               f"{cta}\n\n#mathchallenge #math #calculator #education")
    return img, caption


# ============================================================ CALCULATOR POSTS (from calculators.csv)
import csv as _csv

CALC_CAT_COLOURS = {"Math": VIOLET, "Physics": CYAN, "Chemistry": (45, 212, 191), "Finance": GOLD,
                    "Health": (251, 113, 133), "Conversion": (125, 211, 252)}


def calc_rows():
    path = ROOT / "calculators.csv"
    if not path.exists():
        return []
    return [r for r in _csv.DictReader(open(path, encoding="utf-8-sig")) if r.get("name") and r.get("example_inputs")]


def parse_inputs(text):
    items = []
    for part in text.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            items.append((k.strip(), v.strip()))
    return items[:4]


def parse_result(text):
    if "=" in text:
        k, v = text.split("=", 1)
        return k.strip(), v.strip()
    return "Result", text.strip()


def calc_page_url(row):
    u = (row.get("url") or "").strip()
    return u if u.startswith("http") else FACTS["url_full"].rstrip("/") + "/" + u.lstrip("/")


def _outlined_text(d, xy, text, f, fill, stroke=INK_RGB, sw=6, anchor="la"):
    d.text(xy, text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)


def _sticker(img, cx, cy, r, text_top, text_bottom, fill):
    """Rotated circular 'FREE' style sticker, like a cartoon badge."""
    S = Image.new("RGBA", (r * 2 + 40, r * 2 + 40), (0, 0, 0, 0))
    sd = ImageDraw.Draw(S)
    sd.ellipse((20, 20, 20 + r * 2, 20 + r * 2), fill=fill, outline=INK_RGB, width=8)
    sd.text((20 + r, 20 + r), text_top, font=font(42), fill=INK_RGB, anchor="mm")
    S = S.rotate(12, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(S, (int(cx - S.width / 2), int(cy - S.height / 2)))


def post_calc(i, reveal=True):
    rows = calc_rows()
    if not rows:
        raise SystemExit("calculators.csv not found next to post_bot.py")
    row = rows[i % len(rows)]
    cat_name = row.get("category", "")
    theme = THEMES.get(cat_name, THEMES["Math"])
    colour = CALC_CAT_COLOURS.get(cat_name, CYAN)
    items = parse_inputs(row["example_inputs"])
    rlabel, rvalue = parse_result(row["example_result"])
    img = cartoon_bg(seed=100 + i, mood="burst", theme=theme)
    add_theme_mascot(img, theme)
    d = ImageDraw.Draw(img)
    draw_header(img, d)

    # category pill with a hard shadow, like the site's buttons
    cat = (row.get("category") or "Calculator").upper()
    f_cat = font(40)
    tw = d.textlength(cat, font=f_cat) + 70
    d.rounded_rectangle((96, 276, 96 + tw + 8, 340 + 8), radius=32, fill=INK_RGB)
    d.rounded_rectangle((90, 268, 90 + tw, 332), radius=32, fill=colour, outline=INK_RGB, width=6)
    d.text((90 + tw / 2, 300), cat, font=f_cat, fill=INK_RGB, anchor="mm")

    # calculator name, outlined for a cartoon title look
    name = row["name"]
    nf = font(74 if len(name) <= 18 else 62 if len(name) <= 24 else 52)
    _outlined_text(d, (90, 368), name, nf, WHITE, stroke=INK_RGB, sw=7)

    # hard-shadow card
    top, bot = 540, 1090
    d.rounded_rectangle((90, top + 14, W - 60, bot + 14), radius=56, fill=INK_RGB)
    d.rounded_rectangle((80, top, W - 70, bot), radius=56, fill=WHITE, outline=INK_RGB, width=8)

    # inputs as coloured rows
    ry = bot - 232
    gap = min(150, (ry - top - 40) / max(1, len(items)))
    y = top + 40
    for k, v in items:
        d.ellipse((120, y + 12, 146, y + 38), fill=colour, outline=INK_RGB, width=4)
        d.text((165, y), k.upper(), font=font(28), fill=(90, 96, 120), anchor="la")
        d.text((165, y + 38), trim_text(v, 24), font=font(54 if len(items) <= 2 else 46), fill=INK, anchor="la")
        y += gap

    # result: glowing badge (or a question mark when guessing)
    if reveal:
        d.rounded_rectangle((120, ry + 6, W - 120, ry + 176), radius=40, fill=(34, 197, 94), outline=INK_RGB, width=7)
        d.text((W / 2, ry + 40), rlabel.upper(), font=font(30), fill=WHITE, anchor="mm")
        _outlined_text(d, (W / 2, ry + 110), rvalue, font(66 if len(rvalue) <= 12 else 50), WHITE, stroke=(20, 83, 45), sw=5, anchor="mm")
    else:
        d.rounded_rectangle((120, ry + 6, W - 120, ry + 176), radius=40, fill=GOLD, outline=INK_RGB, width=7)
        d.text((W / 2, ry + 50), "WHAT IS THE ANSWER?", font=font(38), fill=INK_RGB, anchor="mm")
        d.text((W / 2, ry + 118), "?", font=font(78), fill=INK_RGB, anchor="mm")

    # FREE sticker on the card corner
    _sticker(img, 940, 520, 84, "FREE", "", GOLD)

    # formula strip
    formula = (row.get("formula") or "").replace("|", "  ").strip()
    if formula:
        d.rounded_rectangle((90, 1108, W - 90, 1158), radius=25, fill=INK_RGB)
        d.text((W / 2, 1133), trim_text(formula, 58), font=font(30, bold=False), fill=WHITE, anchor="mm")
    draw_footer(d)
    link = calc_page_url(row)
    if reveal:
        cap_head = f"{row['name']}: {row.get('description', '').rstrip('.')}."
        cap_body = "\n".join(f"{k}: {v}" for k, v in items)
        cap = (f"{cap_head}\n\nExample:\n{cap_body}\n{rlabel}: {rvalue}\n\n"
               f"See every step at {link}\n\n{hashtags_for(row)}")
    else:
        cap = (f"Can you guess the answer? {row['name']} example:\n"
               + "\n".join(f"{k}: {v}" for k, v in items)
               + f"\n\nType your guess in the comments. Check it at {link}\n\n{hashtags_for(row)}")
    return img, cap


def trim_text(t, n):
    return t if len(t) <= n else t[: n - 1] + "…"


def hashtags_for(row):
    cat = (row.get("category") or "").lower().replace("/", "")
    base = ["#calculator", "#learnonline", "#education", f"#{cat}"]
    return " ".join(base + [f"#{FACTS['site_name'].replace(' ', '').lower()}"])


# ============================================================ TWO FEATURE POSTS
import random as _rand


def site_card_post():
    """ONE post that tells people what the website is: all six categories, each with its own mini object."""
    theme_for = {"Math": "Math", "Physics": "Physics", "Chemistry": "Chemistry",
                 "Finance": "Finance", "Health": "Health", "Converters": "Conversion"}
    img = cartoon_bg(seed=7, mood="burst", theme=THEMES["Math"])
    d = ImageDraw.Draw(img)
    draw_header(img, d)
    d.text((W / 2, 300), "ONE SITE. SIX SUBJECTS.", font=font(64), fill=WHITE, anchor="mt", stroke_width=5, stroke_fill=INK_RGB)
    d.text((W / 2, 378), "Free calculators with every step shown", font=font(40, bold=False), fill=GOLD, anchor="mt")
    tiles = FACTS["categories"]
    tw, th, gap = 300, 250, 24
    x0 = (W - (3 * tw + 2 * gap)) // 2
    for idx, c in enumerate(tiles):
        col, row = idx % 3, idx // 3
        x = x0 + col * (tw + gap)
        y = 460 + row * (th + gap)
        key = theme_for.get(c["name"], "Math")
        theme = THEMES[{"Converters": "Conversion"}.get(c["name"], c["name"])]
        d.rounded_rectangle((x + 8, y + 10, x + tw + 8, y + th + 10), radius=38, fill=INK_RGB)
        d.rounded_rectangle((x, y, x + tw, y + th), radius=38, fill=theme["top"], outline=INK_RGB, width=7)
        prop = cartoon_prop(theme["prop"], theme["accent"], scale=0.5)
        img.alpha_composite(prop, (int(x + tw / 2 - prop.width / 2), y + 12))
        d.text((x + tw / 2, y + 190), c["name"].upper(), font=font(40), fill=WHITE, anchor="mt", stroke_width=4, stroke_fill=INK_RGB)
        d.text((x + tw / 2, y + 240), c["detail"].split(",")[0], font=font(24, bold=False), fill=WHITE, anchor="mt")
    d.rounded_rectangle((90, 1030, W - 90, 1150), radius=40, fill=WHITE, outline=INK_RGB, width=7)
    d.text((W / 2, 1058), "Every answer shows the formula", font=font(38), fill=INK_RGB, anchor="mt")
    d.text((W / 2, 1104), "and a step-by-step solution", font=font(38), fill=INK_RGB, anchor="mt")
    draw_footer(d)
    cap = ("ONE site. SIX subjects. Free calculators with every step shown:\n"
           "Math, Physics, Chemistry, Finance, Health and Converters.\n\n"
           f"Try them now: {FACTS['url_full']}\n\n#calculator #education #learnonline #math #physics #finance")
    return img, cap


ACTIVITY_KINDS = ["subtraction", "division", "multiplication", "percent", "addition"]


def activity_problem(i):
    """Builds a maths activity from a seeded random generator and computes the answer in code."""
    r = _rand.Random(5000 + i)
    kind = ACTIVITY_KINDS[i % len(ACTIVITY_KINDS)]
    if kind == "subtraction":
        a, b = r.randint(300, 900), r.randint(120, 280)
        return f"{a} - {b} = ?", a - b, "Subtraction"
    if kind == "addition":
        a, b = r.randint(150, 700), r.randint(150, 700)
        return f"{a} + {b} = ?", a + b, "Addition"
    if kind == "division":
        b, q = r.randint(3, 12), r.randint(4, 30)
        return f"{b * q} ÷ {b} = ?", q, "Division"
    if kind == "multiplication":
        a, b = r.randint(6, 25), r.randint(3, 12)
        return f"{a} × {b} = ?", a * b, "Multiplication"
    pct = r.choice([10, 15, 20, 25, 50])
    base = r.choice([80, 120, 200, 240, 400])
    return f"What is {pct}% of {base}?", round(base * pct / 100, 2), "Percentage"


def activity_post(i, reveal=False):
    prob, ans, label = activity_problem(i)
    shown = f"{ans:,}" if float(ans).is_integer() else f"{ans:,.2f}"
    theme = THEMES[["Math", "Math", "Finance", "Math", "Physics"][i % 5]]
    img = cartoon_bg(seed=300 + i, mood="burst", theme=theme)
    add_theme_mascot(img, theme)
    d = ImageDraw.Draw(img)
    draw_header(img, d)
    d.text((90, 330), "ACTIVITY TIME!", font=font(78), fill=GOLD, anchor="la", stroke_width=6, stroke_fill=INK_RGB)
    d.text((90, 420), label + " challenge", font=font(40, bold=False), fill=WHITE, anchor="la")
    d.rounded_rectangle((100, 508, W - 40, 1000), radius=56, fill=INK_RGB)
    d.rounded_rectangle((90, 500, W - 60, 992), radius=56, fill=WHITE, outline=INK_RGB, width=8)
    d.text((W / 2 - 15, 620), prob, font=font(120 if len(prob) <= 12 else 84), fill=INK, anchor="mm")
    if reveal:
        d.rounded_rectangle((180, 800, W - 180, 940), radius=40, fill=(34, 197, 94), outline=INK_RGB, width=7)
        d.text((W / 2, 870), f"= {shown}", font=font(88), fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=(20, 83, 45))
    else:
        d.rounded_rectangle((180, 800, W - 180, 940), radius=40, fill=GOLD, outline=INK_RGB, width=7)
        d.text((W / 2, 870), "Type your answer below!", font=font(44), fill=INK_RGB, anchor="mm")
    d.rounded_rectangle((90, 1030, W - 90, 1150), radius=40, fill=INK_RGB)
    d.text((W / 2, 1090), "Check the steps at " + FACTS["url_short"], font=font(40), fill=WHITE, anchor="mm")
    draw_footer(d)
    if reveal:
        cap = (f"Answer: {prob.replace(' = ?', '')} = {shown}.\n\n"
               f"See how it's solved step by step at {FACTS['url_full']}\n\n#mathactivity #math #education #learnonline")
    else:
        cap = (f"Activity time! {prob}\n\nType your answer in the comments. "
               f"Check it at {FACTS['url_full']}\n\n#mathchallenge #math #education #learnonline")
    return img, cap


# ============================================================ SITE STYLE (light blue and white, like the website)
SITE_STYLE = True


def make_site_style(post_type, index):
    import site_style as ss
    if post_type == "site":
        return ss.site_post(seed=7), site_card_caption()
    if post_type in ("calc", "guess"):
        rows = calc_rows()
        row = rows[index % len(rows)]
        items = parse_inputs(row["example_inputs"])
        rlabel, rvalue = parse_result(row["example_result"])
        formula = (row.get("formula") or "").replace("|", "  ").strip()
        link = calc_page_url(row)
        img = ss.calc_post(row, items, rlabel, rvalue, formula, link, reveal=(post_type == "calc"), seed=100 + index)
        if post_type == "calc":
            cap = (f"{row['name']}: {row.get('description', '').rstrip('.')}.\n\nExample:\n"
                   + "\n".join(f"{k}: {v}" for k, v in items) + f"\n{rlabel}: {rvalue}\n\n"
                   f"See every step at {link}\n\n{hashtags_for(row)}")
        else:
            cap = (f"Can you guess the answer? {row['name']} example:\n"
                   + "\n".join(f"{k}: {v}" for k, v in items)
                   + f"\n\nType your guess in the comments. Check it at {link}\n\n{hashtags_for(row)}")
        return img, cap
    if post_type in ("activity", "activity_answer"):
        prob, ans, label = activity_problem(index)
        shown = f"{ans:,}" if float(ans).is_integer() else f"{ans:,.2f}"
        img = ss.activity(prob.replace(" = ?", " = ?"), shown, label, reveal=(post_type == "activity_answer"), seed=300 + index)
        if post_type == "activity_answer":
            cap = f"Answer: {prob.replace(' = ?', '')} = {shown}.\n\nSee the steps at {FACTS['url_full']}\n\n#mathactivity #math #education"
        else:
            cap = f"Activity time! {prob}\n\nType your answer in the comments. Check it at {FACTS['url_full']}\n\n#mathchallenge #math #education"
        return img, cap
    return None


def site_card_caption():
    return ("ONE site. SIX subjects. Free calculators with every step shown:\n"
            "Math, Physics, Chemistry, Finance, Health and Converters.\n\n"
            f"Try them now: {FACTS['url_full']}\n\n#calculator #education #learnonline #math #physics #finance")


def make(post_type, index):
    if SITE_STYLE:
        out = make_site_style(post_type, index)
        if out is not None:
            return out
    if post_type == "intro":
        img, cap = post_intro()
    elif post_type == "reasons":
        img, cap = post_reasons(index)
    elif post_type == "category":
        img, cap = post_category(index)
    elif post_type == "challenge":
        img, cap = post_challenge(index, reveal=False)
    elif post_type == "answer":
        img, cap = post_challenge(index, reveal=True)
    elif post_type == "calc":
        img, cap = post_calc(index, reveal=True)
    elif post_type == "guess":
        img, cap = post_calc(index, reveal=False)
    elif post_type == "site":
        img, cap = site_card_post()
    elif post_type == "activity":
        img, cap = activity_post(index, reveal=False)
    elif post_type == "activity_answer":
        img, cap = activity_post(index, reveal=True)
    else:
        raise SystemExit(f"unknown type {post_type}")
    return img, cap


ROTATION = ["site", "calc", "activity", "guess", "reasons", "calc", "category", "activity_answer", "guess", "calc"]


def pick_for_today():
    day = datetime.date.today().toordinal()
    t = ROTATION[day % len(ROTATION)]
    return t, day // len(ROTATION)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", default=None)
    ap.add_argument("--index", type=int, default=None)
    a = ap.parse_args()
    if a.type:
        t, idx = a.type, a.index or 0
    else:
        t, idx = pick_for_today()
    OUT.mkdir(exist_ok=True)
    img, caption = make(t, idx)
    stamp = datetime.date.today().isoformat()
    name = f"post_{stamp}_{t}_{idx}"
    img.save(OUT / f"{name}.png", optimize=True)
    (OUT / f"{name}.txt").write_text(caption, encoding="utf-8")
    print(f"made {name}.png ({W}x{H}) and {name}.txt")


if __name__ == "__main__":
    main()
