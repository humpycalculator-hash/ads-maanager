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
LOGO_CANDIDATES = ["logo.png", "logo.jpg", "logo.jpeg"]   # put your real logo file here (see README)


def font(size, bold=True):
    names = (["DejaVuSans-Bold.ttf", "arialbd.ttf", "LiberationSans-Bold.ttf"] if bold
             else ["DejaVuSans.ttf", "arial.ttf", "LiberationSans-Regular.ttf"])
    for base in ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation", "C:/Windows/Fonts"]:
        for n in names:
            p = Path(base) / n
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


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
    for n in LOGO_CANDIDATES:
        p = ROOT / n
        if p.exists():
            im = Image.open(p).convert("RGBA")
            im.thumbnail((max_w, max_h))
            return im
    return None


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
    img = gradient_bg()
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
    img = gradient_bg()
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
    img = gradient_bg()
    d = ImageDraw.Draw(img)
    draw_header(img, d)
    d.text((W / 2, 330), c["name"].upper(), font=font(120), fill=CYAN, anchor="mt")
    block(d, 500, c["detail"], font(54), fill=WHITE)
    d.text((W / 2, 760), "Free, with step-by-step solutions", font=font(44), fill=GOLD, anchor="mt")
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
    img = gradient_bg()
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
    else:
        raise SystemExit(f"unknown type {post_type}")
    return img, cap


ROTATION = ["intro", "challenge", "reasons", "category", "answer", "reasons", "category"]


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
