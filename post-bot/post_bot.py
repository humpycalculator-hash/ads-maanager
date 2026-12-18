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
LOGO_CANDIDATES = [ROOT / "logo.png", ROOT / "logo.jpg", ROOT / "logo.jpeg",
                   ROOT.parent / "logo.png", ROOT.parent / "logo.jpg"]   # the first one found is used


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
    "Math":       {"top": (40, 22, 90), "bot": (20, 14, 50), "accent": (167, 139, 250), "doodle": "chalk"},
    "Physics":    {"top": (8, 30, 70), "bot": (6, 14, 40), "accent": (34, 211, 238), "doodle": "space"},
    "Chemistry":  {"top": (6, 64, 66), "bot": (6, 28, 40), "accent": (45, 212, 191), "doodle": "lab"},
    "Finance":    {"top": (60, 46, 8), "bot": (28, 22, 10), "accent": (255, 214, 64), "doodle": "coins"},
    "Health":     {"top": (80, 10, 36), "bot": (34, 8, 22), "accent": (251, 113, 133), "doodle": "pulse"},
    "Conversion": {"top": (8, 52, 84), "bot": (8, 26, 52), "accent": (125, 211, 252), "doodle": "globe"},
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


def logo(max_w=520, max_h=170):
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
    elif kind == "lab":                                    # bubbles rising like a lab experiment
        for _ in range(26):
            x, y = rnd.randint(40, W - 40), rnd.randint(260, H - 260)
            r = rnd.randint(10, 46)
            d.ellipse((x - r, y - r, x + r, y + r), outline=col2, width=5)
    elif kind == "coins":                                  # stacked coins and bars
        for i in range(3):
            x = 880 + i * 46
            d.ellipse((x - 40, 1080 - i * 22, x + 40, 1120 - i * 22), fill=col2, outline=None)
        for i, h in enumerate([120, 200, 280]):
            d.rectangle((70 + i * 60, 1290 - h, 110 + i * 60, 1290), fill=col2)
    elif kind == "pulse":                                  # heartbeat line across the back
        pts = []
        for x in range(40, W - 40, 6):
            y = 1280 - 60 * (1 if (x // 6) % 60 == 30 else 0)
            pts.append((x, y))
        d.line(pts, fill=col2, width=6)
    elif kind == "globe":                                  # globe and arrows
        d.ellipse((60, 1000, 300, 1240), outline=col2, width=6)
        d.line((60, 1120, 300, 1120), fill=col2, width=4)
        d.line((180, 1000, 180, 1240), fill=col2, width=4)
        d.line((700, 1120, 1020, 1120), fill=col2, width=8)
        d.polygon([(1020, 1120), (990, 1100), (990, 1140)], fill=col2)
    return L


def cartoon_bg(seed=1, mood="burst", theme=None):
    """Gradient + cartoon decoration as RGBA, ready for drawing text on top."""
    if theme:
        base = themed_gradient(theme).convert("RGBA")
        base.alpha_composite(theme_doodles(theme["doodle"], theme["accent"], seed))
    else:
        base = gradient_bg().convert("RGBA")
    base.alpha_composite(cartoon_layer(seed=seed, mood=mood))
    return base


def draw_header(img, d):
    lg = logo()
    if lg is not None:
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


def make(post_type, index):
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
    else:
        raise SystemExit(f"unknown type {post_type}")
    return img, cap


ROTATION = ["calc", "intro", "guess", "reasons", "calc", "category", "answer", "guess", "calc", "challenge"]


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
