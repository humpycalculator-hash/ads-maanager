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
# The H badge is built into this file, so it works even if no image file is uploaded.
LOGO_H_B64 = (
    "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"
    "pa9cl2TWciC+LSazvvbYc1RlF+Eq07UBw9c6k9vLkiSkChC0W2jOz6G9sozoxKJtrizGpz5zX/jg5x6jIek1FQb/yir8m8TmF9ev"
    "BHz3c//nvnzfj62BC/t8+/K2ffgrXxmc/e1ff/Xnv3jju6zEd3Wk3pg/fYrueezh7srZ0zKc69iw0+aw2fRzdf34kHI0ZVErbacX"
    "VMBPfyhIr0X5fS213FTZa9/toGsuhq5V97IzsUUQIGw2EXbaHM517MrZ0/Kexx7uzp8+RTpSb7AS3/35L9747tnf/vVXH/7KVwbb"
    "l7ftfn3fKlw+jt9OOMdE56l8wlf/w18+uDLXfWK7t/WHp9rzq2/95BW89eNX0uGlD4Px2lUx/OgqkkEfeTqGQQ5L1vkKrCBYlowF"
    "k0ltotTEZfDLYjIUa5aPGLUPXcuN7PiZAS4zN4pMydS+Aya9vexmQlu2sGRgScOyhWABiQBB1EKjO4fOqWW0Vpdt5/Sd+f1ffCy6"
    "/wuP4aNRb21hfvFb6/3Bi4/897/9Rrllz7HAeZez2e/b+VjTCQlgnCfmb39bXg3vbC3/j18eEtEbz3/nO9v3d1cf10p+JVzo3n3i"
    "9B2KshQmSWw2HAutM1idgw0A1n7ExG7zgnY5Ympc1vKpBauw+8CNHRz/BGLhh6QoSBlANV2TfjTXsd3VJSyevsOGC92BVvJ9CoP/"
    "8qO1t7/71Ne/vsbMdPUvXuosZx+O6RtkPu5L/WQ26dNP21d+nMdEji//qa9/fU20oj/JrP0jNKM377jvHlo6cxeaS4u6tbRgmwvz"
    "iDpdhFELiiIIhOWMXOaibto6Rg9jwMZOLlv8zpWssfUT8Irw/ewEiFpq2RWck5SPq8/3EWXLU3tsau/5WcXM1v8dynGxAiEURQij"
    "FqJO11VXLS3Y5tKiXjpzF+647x5CM3ozs/aPRCv6k6e+/vU1b1nyKz/OYzz99CeK3KpP8sceuJrPvaBeflS3v/SN3+nd95W///pf"
    "ffs/mRPd1v9675l7Gnk8xuZHV3KdpMIW7c+DAGKsYHINtsYD0PpJdtYrXl9DaitUJT52Nc20W0eyavkkYsv/CZNyZpoZcsflBDDv"
    "DJOAIAIJCRkoBK0mwm4LzaVFbpxYsI3FufzE3XeG9z7yUOOdrXXx1pW1l37zG//dmwTgv377+/OPX1AjOv+kxvlP9urVgazBq+us"
    "fnNeF/rv7gfuanOmW+Gpk2i9fwKtkysZg0hGYSDDUGXtIaW9PrJxAp2lsJmGyTN3wsFgklWjku7PTSEphnHvNi922rdhuh4hcS3H"
    "3gyufvwzHF2867TJYoTs7LRI9lUL5CeQCMfhHCqoMELYaiCan0M41+HW0oJunFjIWyeXs9bqiXZ450m0RN5q36HaxaOpeavx6vqB"
    "mIsHA+BHnmZ114Wcz7G4+MSLYSQiYSLxV+NR3waL8w/d/6ufWxxd2cDmBx9i4/0PMVy7yhRIksMx0sEQOcVgo2GM9gC2uwCTAMhS"
    "M+8kWp8mFBc1gGsAT1nOOxj2Z+7HJf0TPP3NNNALckYJIYQr0mg1EXU7CDotNE8scGd1mZbuvjM4cdedQfvkUitYnMd41H89iMK/"
    "lhSId154oXH2xSeyC3ddyPHIf3t4AEznyZ7DOf0oHoVcXyc6depNJPjjhPnL1Gn+i/sf+MzJ0aXLoChATmRFoLSMQpX3h0JI6SJ+"
    "xoAzA2sEaAevdDFP1YJZeSOmAKzTybNzfomoBm4tFZU7GTheBKCchTfJalgQQMYbzHYKvkWoSkgJFYYI2y005ufQWl5EMNex7eUT"
    "unPHSbV07xlx36MPo336Dlz66NKVhPlPALxEkXlPrq8TADz33HP6sfOP2UMDYMDlsJ4996xIOh175uGHBwAuvPT8S+tnltpfMtCf"
    "H8Iwt6PG/Jk7Prt6cjX86K13sPHeJW1yLQEmNq4qyyY+iHDNyfWzFeS058lbq+DbHLm8176oTpushJ15d+dMQEKIADKMELSbaMx3"
    "Ec13OVqcM0tnTqtT998bppFkbkc/G8IkDWhCKH/6iw+ufPfLT315DQDe+I//MSqwclDvkg52yZicMizzw/TWD3/22fvOnmn0Ln/E"
    "H7373uetMf/y9PzS6us//inee+W1QXx1q5X3BnJ0dQNxb4BsMIRJU2id7yDFI0g3FLnglyYq+C5LH2f2LVFl4Gctt5cQsOd8Z/ZF"
    "ReTneDEXBrRjkJyIGweqVAAZRQi7HTTnu2gvLyGY75rm8uL4zGMPdx/64udxqbexJqT8p6fuOfPT+TtO0dsX30vu/43P/bx4UmYW"
    "IJd8Oqj3qA52wYhB4HPnzomnn35aPfroo5qIflb8/qMf/vC9YV9/KVf01e7J5YdO6we6G+9ewiZBRyYXkJKEkKTjFHKcwlgNZu3f"
    "vQWzH5DM5Eoui+KOkri2OtCihm0tO4OcJbT9Xiqq/sgyBBEYAkTKUcUCIFJuDGgrgmpGiBa6HM21OVjo2hOn71BL95zudk8uI1f0"
    "etjt/KAzp/79wq/+ypWK7y0uXLgQPPfcc7qi2A70kLo5BgwzFfnhybMRLv3grx9Ulp7YWr/6hycbndU3X3mVL73+Zj/e3A71aKTS"
    "3lDpOKV8FEPnGYzOYI2F1dqZ1tq6WD9b93PjqmJAxsGWq6wIdu+ZO7VJfUydXdplg/t+9KL3HAT46j8h3QUSgCCQcgyTQik3w0i5"
    "OdhBuwnVjDia72jVbuvmiYXs9EMPzD3w2CN0JRmuLa4sf0sLfvH0V3/9jR3TPHbDwmEHcPHC8fLLCtmqevnSX4d/7xvf6APg5//s"
    "z1ZPn7z3D5c7809sfrT2YLrVQ7rdQ2/9KnpX1jHu9VmPEzJ5jjxJYLIMOslg8xwm0+DcwOocNjfQuYa1VfLsSW1qqZmpBvBtCWAu"
    "mDF8AMp/LV0x4aZtikC6wQSBhAwVRBBANUJHQNdouJG6rQa35udo/uQK5leWES3MI1qcx4lTq29cHfZevHTlnW899fu/vwaA/u7b"
    "3557/PSvZwjXNB5/XN8s8B64Cb3jdCBiZtYAzODFt/JilZ/6/d9fe+27/9+fmEC9LBe7/+LRBz9zsr++jotvvQ00GzbY3tZ6nCqb"
    "5yIbjZHHY+SjGDpOoeMUJs2hU/cVlMHkBOvGMnnvxQLk/WfiSibveif13tviUJyIxwhmn3Q9r2dZOW2LydhAFt6f9eCVgZ91HUJG"
    "bua1jNzEBNV0gaqg2ULYbkEEgVWtSLcWFtTSXafE2fvvw9zKCt5Z/+iKCdS/FjL8gQcvAPBgZWWE37jbAnfzzQTvTQdwAWK/upa/"
    "/W35i/DO1iP/028NHv7af/P683/+na17V1e+lAj+/Fgwc7fZWLj3rs/eJe4NNz9aQ29jQ6vRWOg4pqw/JD1OkA9j5HEKEStolTpC"
    "bSFgM3KamKtBiSJNwNfdGgcFvBrAt9pErAC4YIP0WleQgiQFIRREGEJFrnZZNSIEzSaCZoSg03Qzi+Y6rJpNDtstO7+0pE6cWg1H"
    "NmOOwp+NBSehYEIY/PTnl97/7lO/9/U1IsKr/89/7v5K9uGYnnxSf1rroz7VT+Ppp+1Hz74YF0n1p37v6+tv/b8//NOo3WzIuM3R"
    "4sLnlaR/ed/qnavvtJswgRhlo3Fo4lglzaYy44TS1gj5OEY2iqDHKfJGDJ1msGkGk2vIPIM1Gqw1rKma1LUGvt00cDV3S0o5Wtcg"
    "hAwUhB+qHTSbUK0IYbvlCzPakK0GN+Y7WjabOmy3spUzd8/f+8B9eHvtw3Vt+E9lp/3TqN0kOQiSp37v6+veXcRHP87jX3n26U+V"
    "leJTBXBRO33u3Dnx9KOPqkcvXND0D36jjFK/9cOfvSfi/peyQHy1fXLpoTPd9nw+GGJwdRPbaxuIe31Lzh8h1Yg4byZQcQSTZjBp"
    "Bptp6CyDzbW7tG+IsLbCVzQD4Lrb6WirZt4DwOQsM5ICQkmIQLmZRGEIEbpB9dIDOGg1EHRapBoNDrttNOfnxMLqUtBdPhEE3U4z"
    "aDWQBeL1xlznB7Y59+/v/I3PTaLM586JC48+Gjx34YJ+8gBqm4+MxbdnlPpvfvJQJ5BfHQzG/+L0nadPJlc38O5bF7H50RU73h5k"
    "+TiGTRPKhmPoOGWdJDBpDpNlMFkOm2lYrWHyHNa6bhKYSR/xhLMXNwfA9UHw6ey43dr9UCm9JQFIOAALX7uslANvGECG3vdtNKCa"
    "EYWdFkTU4KDVRGuhG544dVLcc/9ZNJaXcOnDS1e63dY/H+bmB6d/7Quvf5pR5sNlQu8McNHLL7+sHs8y9fZoFN7/O7/TO/33P//6"
    "S9/5ztbp1bu+lOXp5/tpAq0oaq0sffbOM2ca6WiEeDh0g9TSHCZNnbbNchhjnOmsDazRsJbBxvh5y5Ouk5lPvAbwcQBwmTAqvvWN"
    "+VJCCIKQCkI5U1pKCREGEIGCLIJXjQjNTgdRu43teMRa0c/6aZKKPIUl+9MLb7/+3S/7VsC3vv/9+fva7ezlMNSP3+Qo86EFcAXE"
    "GoC578UXyxlMX/7619ff/+HLfxq2Gw3ZakJ12p8LO/Qv77nvgdV00Mf6+jrIWnBuYPIc0MbxblkL1gbWuvwwfH9nkTeetrimAbxn"
    "K/E+Pxque5Kv95kfCOBpFsA7mDZ8Xtd/FV4Tk3LNCEIpQEnIwKWPWAisrKwg6s4he/vNdQv+U9lq/ixsNyC2g+TLX3e+LgDcp9QI"
    "v/Eb9nGAbyV4bzmAK34xA7DON35aPXrhOU2/8Xilgutn76ZJ/KVUZ18Y5BlGbFKrdchsyJIBhAFLN66FARgmQEpHYcuF9pXTGtje"
    "4LrXAD6UAN4hYkYDexA7ADttLAkgySDBIGEAAgQDpC2LQGWNPIugM0St5k+iRvPfL3/psRlf9+nguQvP6U8zynzkgqbX8o3vWlqd"
    "7/U30NsaGm2M0EnsXn/u1jMHAO0UeV7q83z3Jyp+HFz7bvsXXaP009AZwR6f4x53DIrfq2By18C9FtVospLSzi925PzcEj7YWOsd"
    "Nl/3yAC4WKiXX35ZLQ2WJHAR9z75ZFJv/Fo+bXnnhRcawFlsdDfMrfZ1j5wwMzGz4HPnai7ZWm7NHjx3TjCzYOZDm94/EnUHhW/c"
    "XmkL4CLyOOYPrly59mu/WG/AWipy9tq/vuvkSQ6aTQLOYrQ+ss9deE4fZN/ubQ3gQiMDIDz77HXv+2y9XWv5uPvC7S+uzeVaaqml"
    "llpqqaWWWmqppZZaaqmlllpqOSD5/wG7W9UjMkifLQAAAABJRU5ErkJggg=="
)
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


def _builtin_h():
    import base64
    import io
    return Image.open(io.BytesIO(base64.b64decode(LOGO_H_B64))).convert("RGBA")


def logo(max_w=520, max_h=170):
    for p in LOGO_H:
        if p.exists():
            im = Image.open(p).convert("RGBA")
            im.thumbnail((max_w, max_h))
            return im
    im = _builtin_h()                              # no file uploaded: use the built-in H
    im.thumbnail((max_w, max_h))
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
