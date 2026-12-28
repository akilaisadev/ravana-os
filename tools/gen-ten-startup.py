#!/usr/bin/env python3
"""Draw the start-up and installer pictures: the crown and ten waking bars.

Usage:  python3 tools/gen-ten-startup.py
Needs:  python3-cairo, python3-pil, gir1.2-rsvg-2.0
"""
import importlib.util
import os
import shutil

import cairo
import gi
gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARE = os.path.join(REPO, "system_files", "usr", "share")
_spec = importlib.util.spec_from_file_location("ui", os.path.join(REPO, "tools", "gen-ui-assets.py"))
ui = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ui)

GROUND, OFF, MARK = "#0B0B0D", "#2A2A30", "#F0405E"
HEIGHTS = [19, 26, 32, 40, 48]  # the five heights of the ten mirrored bars
WIDE, STEPS = 10, 9             # bar width; pictures from asleep to awake
CROWN = 148


def mix(a, b, t):
    a, b = ui.rgb(a), ui.rgb(b)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def logo(ctx, name, x, y, w, h):
    svg = Rsvg.Handle.new_from_file(os.path.join(SHARE, "ravana-os", "images", name))
    box = Rsvg.Rectangle()
    box.x, box.y, box.width, box.height = x, y, w, h
    svg.render_document(ctx, box)


def plymouth():
    d = os.path.join(SHARE, "plymouth", "themes", "ravana")
    for f in os.listdir(d):
        if f.endswith(".png"):
            os.remove(os.path.join(d, f))
    for k, end in ((1, ""), (2, "-2x")):
        s, c = ui.surface(CROWN * k, CROWN * k)
        ui.draw_crown(c, CROWN * k / 2, CROWN * k / 2, CROWN * k * .94, "color")
        ui.save_png(s, os.path.join(d, f"crown{end}.png"))

        s, c = ui.surface(98 * k, 28 * k)
        logo(c, "nvylo-night.svg", 0, 0, 98 * k, 28 * k)
        ui.save_png(s, os.path.join(d, f"nvylo{end}.png"))

        for n, tall in enumerate(HEIGHTS):
            for i in range(STEPS):
                t = i / (STEPS - 1)
                s, c = ui.surface(WIDE * k, 48 * k)
                h = tall * k * (.55 + .45 * t)
                c.set_source_rgba(*mix(OFF, MARK, t))
                # whole pixels at rest and awake, so both ends stay crisp
                h = round(h) if i in (0, STEPS - 1) else h
                r = min(WIDE * k / 2, h / 2)
                c.arc(WIDE * k / 2, 48 * k - h + r, r, ui.math.pi, 0)
                c.arc(WIDE * k / 2, 48 * k - r, r, 0, ui.math.pi)
                c.close_path()
                c.fill()
                ui.save_png(s, os.path.join(d, f"bar-{n}-{i}{end}.png"))

        # password field, dot and lock
        s, c = ui.surface(360 * k, 56 * k)
        ui.pill(c, k / 2, k / 2, 359 * k, 55 * k)
        c.set_source_rgba(*ui.rgb("#232327"))
        c.fill_preserve()
        c.set_source_rgba(*ui.rgb(MARK))
        c.set_line_width(k)
        c.stroke()
        ui.save_png(s, os.path.join(d, f"field{end}.png"))
        s, c = ui.surface(10 * k, 10 * k)
        c.arc(5 * k, 5 * k, 5 * k, 0, 2 * ui.math.pi)
        c.set_source_rgba(*ui.rgb("#F4F4F6"))
        c.fill()
        ui.save_png(s, os.path.join(d, f"dot{end}.png"))
        s, c = ui.surface(20 * k, 20 * k)
        c.scale(k, k)
        c.set_source_rgba(*ui.rgb("#A6A6AF"))
        c.set_line_width(1.8)
        ui.smooth_rect(c, 4, 9, 12, 8, 2)
        c.stroke()
        c.move_to(6.5, 9)
        c.line_to(6.5, 6.5)
        c.arc(10, 6.5, 3.5, ui.math.pi, 0)
        c.line_to(13.5, 9)
        c.stroke()
        ui.save_png(s, os.path.join(d, f"lock{end}.png"))


def splash():
    d = os.path.join(SHARE, "plasma", "look-and-feel", "org.ravana.desktop", "contents", "splash")
    shutil.rmtree(os.path.join(d, "images"), ignore_errors=True)
    if os.path.exists(os.path.join(d, "crown.js")):
        os.remove(os.path.join(d, "crown.js"))
    path = ui.out(SHARE, "ravana-os", "images", "crown.svg")
    svg = cairo.SVGSurface(path, 256, 256)
    svg.set_document_unit(cairo.SVGUnit.PX)
    ui.draw_crown(cairo.Context(svg), 128, 128, 256 * .94, "color")
    svg.finish()


def boot_menu():
    s, c = ui.surface(640, 480)
    c.set_source_rgba(*ui.rgb(GROUND))
    c.paint()
    ui.draw_crown(c, 320, 112, 84, "color")
    ui.save_png(s, os.path.join(SHARE, "ravana", "boot-splash.png"))


def installer():
    shutil.rmtree(os.path.join(SHARE, "ravana", "calamares"), ignore_errors=True)
    d = os.path.join(REPO, "system_files", "etc", "calamares", "branding", "ravana")
    s, c = ui.surface(256, 256)
    ui.draw_crown(c, 128, 128, 240, "color")
    ui.save_png(s, os.path.join(d, "crown.png"))


if __name__ == "__main__":
    plymouth()
    splash()
    boot_menu()
    installer()
    print("start-up and installer pictures drawn")
