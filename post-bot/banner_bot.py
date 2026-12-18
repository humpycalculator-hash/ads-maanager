"""Humpy Calculator - profile banners and profile pictures.

Makes three images in output/banners/:
  facebook_cover_1640x624.png   Facebook Page/profile cover (2.63:1, same ratio as the 851x315 spec)
  instagram_profile_1080.png    Instagram profile picture (shown as a circle at 320x320)
  tiktok_profile_1080.png       TikTok profile picture (shown as a circle)

Instagram and TikTok have no banner image on profiles, only the round profile picture.
Usage: python banner_bot.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

import post_bot as pb

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output" / "banners"


# Site theme, taken from the homepage screenshot: light blue-white background, royal blue accents, navy text
SITE_BG_TOP = (246, 249, 255)
SITE_BG_BOT = (219, 231, 251)
SITE_BLUE = (29, 78, 216)
SITE_BLUE_DARK = (0, 58, 178)
SITE_NAVY = (15, 23, 42)
SITE_MUTED = (71, 85, 105)
WHITE = (255, 255, 255)


def site_logo_h(size=480):
    """The site's H logo: a royal-blue rounded square with a white H (as shown on humpycalculator.com)."""
    S = size * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.22), fill=SITE_BLUE + (255,))
    bar, inset = int(S * 0.11), int(S * 0.27)
    top, bot = int(S * 0.25), int(S * 0.75)
    cy0, cy1 = int(S * 0.45), int(S * 0.55)
    d.rounded_rectangle((inset, top, inset + bar, bot), radius=bar // 3, fill=WHITE + (255,))
    d.rounded_rectangle((S - inset - bar, top, S - inset, bot), radius=bar // 3, fill=WHITE + (255,))
    d.rounded_rectangle((inset, cy0, S - inset, cy1), radius=(cy1 - cy0) // 2, fill=WHITE + (255,))
    return im.resize((size, size), Image.LANCZOS)


def _gradient(W, H, top, bot):
    img = Image.new("RGB", (W, H), bot)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / max(1, H - 1)
        d.line((0, y, W, y), fill=tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3)))
    return img


def fit_font(d, text, max_w, size, bold=True):
    """Largest font size (from `size` down) at which `text` fits in max_w pixels."""
    while size > 10:
        f = pb.font(size, bold=bold)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return pb.font(10, bold=bold)


def wide_banner(W, H):
    """Full-width banner in the site's light theme. Every text line is fitted to its box."""
    img = _gradient(W, H, SITE_BG_TOP, SITE_BG_BOT).convert("RGBA")
    d = ImageDraw.Draw(img)
    # left block: logo + the hero headline
    h = site_logo_h(480)
    h = h.resize((int(H * 0.36), int(H * 0.36)), Image.LANCZOS)
    hx, hy = int(W * 0.06), int(H * 0.12)
    img.alpha_composite(h, (hx, hy))
    tx = hx + h.width + int(W * 0.025)
    tw = int(W * 0.5) - (tx - hx)
    d = ImageDraw.Draw(img)
    f1 = fit_font(d, "Compute Anything", tw, int(H * 0.17))
    f2 = fit_font(d, "Understand Everything", tw, int(H * 0.17))
    d.text((tx, int(H * 0.10)), "Compute Anything", font=f1, fill=SITE_NAVY, anchor="la")
    d.text((tx, int(H * 0.10) + int(H * 0.19)), "Understand Everything", font=f2, fill=SITE_BLUE, anchor="la")
    d.text((tx, int(H * 0.56)), "Free calculators with every step shown", font=fit_font(d, "Free calculators with every step shown", tw, int(H * 0.075), bold=False), fill=SITE_MUTED, anchor="la")
    # website button, like the site's "Start Calculating" button
    btn = fit_font(d, pb.FACTS["url_short"], int(W * 0.25), int(H * 0.085))
    bx0, by0 = tx, int(H * 0.72)
    bx1, by1 = bx0 + int(W * 0.26), by0 + int(H * 0.15)
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=int(H * 0.075), fill=SITE_BLUE)
    d.text(((bx0 + bx1) // 2, (by0 + by1) // 2), pb.FACTS["url_short"], font=btn, fill=WHITE, anchor="mm")
    # category cards on the right, matching the site's six cards
    cats = [("Math", "Σ", SITE_BLUE), ("Physics", "Ω", (22, 163, 74)), ("Chemistry", "pH", (22, 163, 74)),
            ("Finance", "$", (22, 163, 74)), ("Health", "♥", (220, 38, 38)), ("Converters", "⇄", (234, 88, 12))]
    cx0, cy0 = int(W * 0.60), int(H * 0.14)
    cw, ch, g = int(W * 0.115), int(H * 0.36), int(W * 0.012)
    for i, (name, sym, col) in enumerate(cats):
        col_i, row_i = i % 3, i // 3
        x = cx0 + col_i * (cw + g)
        y = cy0 + row_i * (ch + g)
        d.rounded_rectangle((x, y, x + cw, y + ch), radius=int(H * 0.05), fill=WHITE, outline=(219, 228, 245), width=3)
        d.text((x + int(cw * 0.12), y + int(ch * 0.14)), sym, font=pb.font(int(ch * 0.30)), fill=col, anchor="la")
        d.text((x + int(cw * 0.12), y + int(ch * 0.62)), name, font=fit_font(d, name, int(cw * 0.78), int(ch * 0.16)), fill=SITE_NAVY, anchor="la")
    return img.convert("RGB")


def facebook_cover():
    """Facebook cover: 1640 x 624, full-bleed (Facebook shows it at 851 x 315 on desktop)."""
    return wide_banner(1640, 624), []


def wide_1920():
    """Wide horizontal banner, 1920 x 1080, for YouTube-style or website headers."""
    return wide_banner(1920, 1080)


def profile_picture(size, theme_key=None):
    """Profile picture: the site's blue H on the light site background, centred (circles crop the edges)."""
    base = _gradient(size, size, SITE_BG_TOP, SITE_BG_BOT).convert("RGBA")
    h = site_logo_h(480).resize((int(size * 0.62), int(size * 0.62)), Image.LANCZOS)
    base.alpha_composite(h, ((size - h.width) // 2, (size - h.height) // 2))
    return base.convert("RGB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fb, _ = facebook_cover()
    fb.save(OUT / "facebook_cover_1640x624.png", optimize=True)
    wide_1920().save(OUT / "wide_banner_1920x1080.png", optimize=True)
    profile_picture(1080).save(OUT / "instagram_profile_1080.png", optimize=True)
    profile_picture(1080).save(OUT / "tiktok_profile_1080.png", optimize=True)
    print("made 3 images in", OUT)


if __name__ == "__main__":
    main()
