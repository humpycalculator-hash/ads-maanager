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


def facebook_cover():
    W, H = 1640, 624
    base = pb.themed_gradient(pb.THEMES["Math"]).resize((W, H)).convert("RGBA")
    base.alpha_composite(pb.theme_doodles("chalk", pb.THEMES["Math"]["accent"], 4).resize((W, H)))
    d = ImageDraw.Draw(base)
    # the profile picture covers the lower-left, so the H and text sit to the right of it
    h = pb.logo(max_w=230, max_h=230)
    base.alpha_composite(h, (560, 200))
    x = 830
    d.text((x, 150), "HUMPY", font=pb.font(150), fill=pb.WHITE, anchor="lt", stroke_width=8, stroke_fill=pb.INK_RGB)
    d.text((x, 318), "CALCULATOR", font=pb.font(96), fill=pb.CYAN, anchor="lt", stroke_width=6, stroke_fill=pb.INK_RGB)
    d.text((x, 438), "Free calculators with steps", font=pb.font(44, bold=False), fill=pb.GOLD, anchor="lt")
    d.rounded_rectangle((x, 500, x + 700, 580), radius=40, fill=pb.GOLD, outline=pb.INK_RGB, width=7)
    d.text((x + 350, 540), pb.FACTS["url_short"], font=pb.font(46), fill=pb.INK_RGB, anchor="mm")
    # six category objects across the top right
    keys = ["Math", "Physics", "Chemistry", "Finance", "Health", "Conversion"]
    for i, k in enumerate(keys):
        prop = pb.cartoon_prop(pb.THEMES[k]["prop"], pb.THEMES[k]["accent"], scale=0.34)
        base.alpha_composite(prop, (1020 + i * 100, 10))
    return base.convert("RGB"), [("HUMPY", x, 150, 150), ("CALCULATOR", x, 318, 96)]


def profile_picture(size, theme_key):
    """Square picture with the H badge large and centred; circular crops keep it inside."""
    th = pb.THEMES[theme_key]
    base = pb.themed_gradient(th).resize((size, size)).convert("RGBA")
    base.alpha_composite(pb.theme_doodles(th["doodle"], th["accent"], 9).resize((size, size)))
    h = pb.logo(max_w=int(size * 0.62), max_h=int(size * 0.62))
    base.alpha_composite(h, ((size - h.width) // 2, (size - h.height) // 2))
    return base.convert("RGB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fb, boxes = facebook_cover()
    fb.save(OUT / "facebook_cover_1640x624.png", optimize=True)
    profile_picture(1080, "Math").save(OUT / "instagram_profile_1080.png", optimize=True)
    profile_picture(1080, "Chemistry").save(OUT / "tiktok_profile_1080.png", optimize=True)
    print("made 3 images in", OUT)


if __name__ == "__main__":
    main()
