"""Site-style post drawing: light blue-white background, royal blue accents, white cards, soft textures.
Used by post_bot.py when SITE_STYLE is on. No animation: every post is a single still image."""
import math
import random

from PIL import Image, ImageDraw

BG_TOP, BG_BOT = (246, 249, 255), (219, 231, 251)
BLUE, BLUE_DARK, BLUE_SOFT = (29, 78, 216), (0, 58, 178), (219, 231, 251)
NAVY, MUTED, WHITE = (15, 23, 42), (71, 85, 105), (255, 255, 255)
GREEN, ORANGE, RED = (22, 163, 74), (234, 88, 12), (220, 38, 38)
W, H = 1080, 1350


def _grad(top, bot):
    img = Image.new("RGB", (W, H), bot)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line((0, y, W, y), fill=tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3)))
    return img.convert("RGBA")


def texture(img, seed=1):
    """Soft site-style texture: dot grid, faint glow circles and light maths symbols."""
    rnd = random.Random(seed)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    for y in range(40, H, 56):                     # dot grid
        for x in range(40, W, 56):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=BLUE + (30,))
    for _ in range(4):                             # soft glows
        cx, cy, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(260, 460)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 110))
    for sym in ["π", "Σ", "√", "÷", "×", "∞", "%", "="]:   # faint maths symbols, at the edges
        x = rnd.choice([rnd.randint(30, 140), rnd.randint(940, 1050)])
        y = rnd.randint(40, H - 40)
        d.text((x, y), sym, font=_f(rnd.randint(70, 110)), fill=BLUE + (34,), anchor="mm")
    img.alpha_composite(L)
    return img


def _f(size, bold=True):
    from post_bot import font
    return font(size, bold)


def card(img, box, radius=36):
    """White card with a light blue border and a soft shadow, like the site's calculator cards."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0 + 10, x1, y1 + 10), radius=radius, fill=(190, 208, 240, 150))
    d.rounded_rectangle(box, radius=radius, fill=WHITE, outline=(203, 216, 240), width=3)


def logo(img, x, y, size):
    from banner_bot import site_logo_h
    img.alpha_composite(site_logo_h(480).resize((size, size), Image.LANCZOS), (x, y))


def header(img, d):
    logo(img, 70, 62, 92)
    d.text((182, 108), "Humpy Calculator", font=_f(44), fill=NAVY, anchor="lm")
    d.line((70, 190, W - 70, 190), fill=(203, 216, 240), width=2)


def footer(img, d, url):
    d.rounded_rectangle((70, H - 130, W - 70, H - 46), radius=42, fill=BLUE)
    d.text((W / 2, H - 88), url, font=_f(44), fill=WHITE, anchor="mm")


def wrap_fit(d, text, max_w, size, bold=False):
    f = _f(size, bold)
    while size > 22 and d.textlength(text, font=f) > max_w:
        size -= 2
        f = _f(size, bold)
    return f


def base(seed):
    img = texture(_grad(BG_TOP, BG_BOT), seed)
    return img


def calc_post(row, items, rlabel, rvalue, formula, link, reveal, seed):
    img = base(seed)
    d = ImageDraw.Draw(img)
    header(img, d)
    cat = (row.get("category") or "Calculator").upper()
    f = _f(34)
    tw = d.textlength(cat, font=f) + 56
    d.rounded_rectangle((70, 230, 70 + tw, 290), radius=30, fill=BLUE)
    d.text((70 + tw / 2, 260), cat, font=f, fill=WHITE, anchor="mm")
    name = row["name"]
    d.text((70, 320), name, font=wrap_fit(d, name, W - 140, 76, True), fill=NAVY, anchor="la")
    card(img, (70, 430, W - 70, 1070), 44)
    y = 480
    gap = min(150, (760 - 480) / max(1, len(items)))
    for k, v in items:
        d.text((120, y), k.upper(), font=_f(28, False), fill=MUTED, anchor="la")
        d.text((120, y + 40), v, font=wrap_fit(d, v, W - 240, 56, True), fill=NAVY, anchor="la")
        y += gap
    ry = 790
    if reveal:
        d.rounded_rectangle((120, ry, W - 120, ry + 220), radius=34, fill=BLUE)
        d.text((W / 2, ry + 52), rlabel.upper(), font=_f(30), fill=WHITE, anchor="mm")
        d.text((W / 2, ry + 135), rvalue, font=wrap_fit(d, rvalue, W - 300, 88, True), fill=WHITE, anchor="mm")
    else:
        d.rounded_rectangle((120, ry, W - 120, ry + 220), radius=34, fill=BLUE_SOFT, outline=BLUE, width=4)
        d.text((W / 2, ry + 110), "What is the answer?", font=_f(50), fill=BLUE_DARK, anchor="mm")
    if formula:
        d.rounded_rectangle((70, 1100, W - 70, 1160), radius=30, fill=(232, 240, 255), outline=(203, 216, 240), width=2)
        d.text((W / 2, 1130), formula[:60], font=_f(30, False), fill=BLUE_DARK, anchor="mm")
    footer(img, d, "humpycalculator.com")
    return img.convert("RGB")


def site_post(seed):
    img = base(seed)
    d = ImageDraw.Draw(img)
    header(img, d)
    d.text((W / 2, 290), "Compute Anything", font=wrap_fit(d, "Compute Anything", W - 140, 92, True), fill=NAVY, anchor="mt")
    d.text((W / 2, 395), "Understand Everything", font=wrap_fit(d, "Understand Everything", W - 140, 92, True), fill=BLUE, anchor="mt")
    d.text((W / 2, 500), "Free calculators with every step shown", font=_f(40, False), fill=MUTED, anchor="mt")
    cats = [("Math", "Σ", BLUE, "Percentages, roots, GPA"), ("Physics", "Ω", GREEN, "Speed, force, energy"),
            ("Chemistry", "pH", GREEN, "Molar mass, pH, gas law"), ("Finance", "$", GREEN, "EMI, interest, tax"),
            ("Health", "♥", RED, "BMI, calories, body fat"), ("Converters", "⇄", ORANGE, "Length, weight, currency")]
    tw, th, g = 300, 250, 24
    x0 = (W - (3 * tw + 2 * g)) // 2
    for i, (name, sym, col, sub) in enumerate(cats):
        x = x0 + (i % 3) * (tw + g)
        y = 580 + (i // 3) * (th + g)
        card(img, (x, y, x + tw, y + th), 30)
        d = ImageDraw.Draw(img)
        d.text((x + 34, y + 30), sym, font=_f(64), fill=col, anchor="la")
        d.text((x + 34, y + 130), name, font=_f(40), fill=NAVY, anchor="la")
        d.text((x + 34, y + 186), sub, font=wrap_fit(d, sub, tw - 60, 22, False), fill=MUTED, anchor="la")
    d.rounded_rectangle((70, 1116, W - 70, 1190), radius=36, fill=WHITE, outline=(203, 216, 240), width=3)
    d.text((W / 2, 1140), "Every answer shows the formula and a step-by-step solution", font=wrap_fit(d, "Every answer shows the formula and a step-by-step solution", W - 200, 30, True), fill=NAVY, anchor="mm")
    footer(img, d, "humpycalculator.com")
    return img.convert("RGB")


def activity(prob, shown, label, reveal, seed):
    img = base(seed)
    d = ImageDraw.Draw(img)
    header(img, d)
    d.text((70, 290), "Activity time!", font=_f(84), fill=NAVY, anchor="la")
    d.text((70, 392), label + " challenge", font=_f(40, False), fill=MUTED, anchor="la")
    card(img, (70, 470, W - 70, 930), 44)
    d.text((W / 2, 610), prob, font=wrap_fit(d, prob, W - 220, 130, True), fill=NAVY, anchor="mm")
    if reveal:
        d.rounded_rectangle((170, 760, W - 170, 900), radius=36, fill=GREEN)
        d.text((W / 2, 830), f"= {shown}", font=wrap_fit(d, f"= {shown}", W - 400, 84, True), fill=WHITE, anchor="mm")
    else:
        d.rounded_rectangle((170, 760, W - 170, 900), radius=36, fill=BLUE_SOFT, outline=BLUE, width=4)
        d.text((W / 2, 830), "Type your answer in the comments", font=wrap_fit(d, "Type your answer in the comments", W - 380, 38, True), fill=BLUE_DARK, anchor="mm")
    d.text((W / 2, 1000), "Check the steps on the website", font=_f(36, False), fill=MUTED, anchor="mm")
    footer(img, d, "humpycalculator.com")
    return img.convert("RGB")
