#!/usr/bin/env python3
"""Draw the Ravana wallpaper: ten blades, one per space.

The live wallpaper (org.ravana.ten) shows a base picture with no blade lit and
lays one small picture, the lit blade of the current space, exactly on top.
Everything is vector until the last step and dithered, so there is no banding.

Usage:  python3 tools/gen-ten-wallpaper.py
Needs:  python3-cairo, python3-pil
"""
import json
import math
import os
import shutil

import cairo
from PIL import Image, ImageChops

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARE = os.path.join(REPO, "system_files", "usr", "share")
TEN = os.path.join(SHARE, "plasma", "wallpapers", "org.ravana.ten", "contents", "images")

# Drawn in units of a 900 px high screen. 21:9 wide, so narrower screens only
# lose the sides and the fan always stands on the bottom bar.
H, W, SCALE = 900, 2100, 2.4
BLADES, STEP, HALF = 10, 12.6, 108

THEMES = {
    "dark": dict(top="#17171B", low="#0B0B0D", a="#40404A", b="#0E0E11", edge=(1, 1, 1, .26),
                 lit_a="#FF5670", lit_b="#8E0A22", lit_edge=(1, .80, .84, .9), foot="#0E0E10"),
    "light": dict(top="#F7F7F9", low="#E3E3E8", a="#FFFFFF", b="#C6C6CF", edge=(1, 1, 1, 1),
                  lit_a="#F23A58", lit_b="#A80F2B", lit_edge=(1, .75, .8, .9), foot="#ECECEF"),
}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def blade(c, length, w):
    c.new_path()
    c.move_to(0, 0)
    c.line_to(-w, -.64 * length)
    c.curve_to(-w * 1.17, -.749 * length, -w * .42, -.92 * length, 0, -length)
    c.curve_to(w * .42, -.92 * length, w * 1.17, -.749 * length, w, -.64 * length)
    c.close_path()


def place(c, i):
    k = i - (BLADES - 1) / 2
    c.translate(W / 2, 1085)
    c.rotate(math.radians(k * STEP))
    return 985 - abs(k) * 9


def draw(theme, lit, noise):
    t = THEMES[theme]
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, round(W * SCALE), round(H * SCALE))
    c = cairo.Context(s)
    c.scale(SCALE, SCALE)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *rgb(t["top"]))
    g.add_color_stop_rgb(1, *rgb(t["low"]))
    c.set_source(g)
    c.paint()
    for i in range(BLADES):
        on = i == lit
        c.save()
        length = place(c, i)
        blade(c, length, HALF)
        c.clip_preserve()
        g = cairo.LinearGradient(-HALF, 0, HALF, 0)
        g.add_color_stop_rgb(0, *rgb(t["lit_a" if on else "a"]))
        g.add_color_stop_rgb(1, *rgb(t["lit_b" if on else "b"]))
        c.set_source(g)
        c.fill()
        blade(c, length, HALF)
        c.set_line_width(2.4)
        e = t["lit_edge" if on else "edge"]
        g = cairo.LinearGradient(0, -length, 0, -.3 * length)
        g.add_color_stop_rgba(0, *e)
        g.add_color_stop_rgba(1, *e[:3], 0)
        c.set_source(g)
        c.stroke()
        c.restore()
    foot = rgb(t["foot"])
    g = cairo.LinearGradient(0, H * .60, 0, H - 56)
    g.add_color_stop_rgba(0, *foot, 0)
    g.add_color_stop_rgba(1, *foot, 1)
    c.set_source(g)
    c.paint()
    im = Image.frombuffer("RGB", (s.get_width(), s.get_height()), bytes(s.get_data()), "raw", "BGRX", s.get_stride(), 1)
    return ImageChops.add(im, noise, 1, -128)


def blade_box(i):
    """Pixel box round blade i, grown to whole multiples of 16 (JPEG blocks)."""
    c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))
    length = place(c, i)
    blade(c, length, HALF + 2)
    path = c.copy_path_flat()
    pts = [c.user_to_device(*p) for k, p in path if k != cairo.PATH_CLOSE_PATH]
    xs, ys = [p[0] * SCALE for p in pts], [p[1] * SCALE for p in pts]
    pw, ph = round(W * SCALE), round(H * SCALE)
    x0, y0 = max(0, int(min(xs) - 8) // 16 * 16), max(0, int(min(ys) - 8) // 16 * 16)
    x1, y1 = min(pw, -(-int(max(xs) + 8) // 16) * 16), min(ph, -(-int(max(ys) + 8) // 16) * 16)
    return x0, y0, x1, y1


def save_both(im, name, **jpg):
    """The 4K picture, and one at half the size for screens up to 1080 pixels high.

    A small screen that decodes the big one needs tens of megabytes more, for nothing."""
    im.save(os.path.join(TEN, name + ".jpg"), **jpg)
    im.resize((im.width // 2, im.height // 2), Image.BOX).save(os.path.join(TEN, name + "-half.jpg"), **jpg)


def main():
    shutil.rmtree(TEN, ignore_errors=True)
    os.makedirs(TEN)
    size = (round(W * SCALE), round(H * SCALE))
    grain = Image.effect_noise(size, 2.2)
    grain = Image.merge("RGB", (grain, grain, grain))
    jpg = dict(quality=93, subsampling=0, optimize=True)
    boxes = [blade_box(i) for i in range(BLADES)]
    for theme, pack in (("dark", "Ravana"), ("light", "RavanaLight")):
        base = draw(theme, None, grain)
        save_both(base, theme, **jpg)
        for i, box in enumerate(boxes):
            save_both(draw(theme, i, grain).crop(box), f"{theme}-{i}", **jpg)
        # still versions, for the sign-in screen and for people who pick a normal wallpaper
        folder = os.path.join(SHARE, "wallpapers", pack, "contents")
        shutil.rmtree(os.path.join(folder, "images"), ignore_errors=True)
        os.makedirs(os.path.join(folder, "images"))
        first = draw(theme, 1, grain)
        for w, h in ((5040, 2160), (3840, 2160), (3456, 2160), (1920, 1080)):
            hh = size[1]
            ww = round(hh * w / h)
            x = (size[0] - ww) // 2
            cut = first.crop((x, 0, x + ww, hh))
            if cut.size != (w, h):
                cut = cut.resize((w, h), Image.LANCZOS)
            cut.save(os.path.join(folder, "images", f"{w}x{h}.jpg"), **jpg)
        cut.resize((640, 360), Image.LANCZOS).save(os.path.join(folder, "screenshot.png"), optimize=True)
        x = (size[0] - 3840) // 2
        base.crop((x, 0, x + 3840, size[1])).save(os.path.join(folder, "images", "..", "quiet.jpg"), **jpg)
    with open(os.path.join(TEN, "blades.js"), "w") as f:
        f.write("// Made by tools/gen-ten-wallpaper.py. Where each lit blade sits, in picture pixels.\n.pragma library\n"
                f"const width = {size[0]}, height = {size[1]};\nconst boxes = {json.dumps([[x0, y0, x1 - x0, y1 - y0] for x0, y0, x1, y1 in boxes])};\n")


if __name__ == "__main__":
    main()
