#!/usr/bin/env python3
"""Draws the start menu (GRUB theme): system_files/usr/share/grub/themes/ravana.

Usage: gen-start-menu.py [path to an Inter font file]
The font is only made again when a path is given; it needs grub-mkfont.
"""
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent / "system_files/usr/share"
OUT = ROOT / "grub/themes/ravana"
HEIGHT, RADIUS, SCALE = 40, 10, 8
RED = (217, 31, 66, 255)

THEME = '''# Ravana OS start menu. With Secure Boot on, GRUB only allows its own font.
title-text: ""
desktop-color: "#000000"
terminal-font: "Unifont Regular 16"
terminal-left: "10%"
terminal-top: "10%"
terminal-width: "80%"
terminal-height: "80%"

+ image {
    left = 50%-74
    top = 18%
    width = 148
    height = 148
    file = "crown.png"
}

+ boot_menu {
    left = 50%-260
    top = 18%+188
    width = 520
    height = 80%-188
    item_font = "Inter Regular 18"
    item_color = "#A6A6AF"
    selected_item_font = "Inter Regular 18"
    selected_item_color = "#FFFFFF"
    selected_item_pixmap_style = "select_*.png"
    item_height = 40
    item_padding = 14
    item_spacing = 4
    icon_width = 0
    icon_height = 0
    item_icon_space = 0
    scrollbar = false
}

+ label {
    id = "__timeout__"
    left = 0
    top = 100%-52
    width = 100%
    align = "center"
    font = "Inter Regular 14"
    color = "#8A8A94"
    text = "Starting in %d. Press an arrow key to choose."
}
'''


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "theme.txt").write_text(THEME)
    shutil.copyfile(ROOT / "plymouth/themes/ravana/crown.png", OUT / "crown.png")
    big = Image.new("RGBA", (HEIGHT * 2 * SCALE, HEIGHT * SCALE), (*RED[:3], 0))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, big.width - 1, big.height - 1), RADIUS * SCALE, fill=RED)
    pill = big.resize((HEIGHT * 2, HEIGHT), Image.LANCZOS)
    # GRUB stretches the middle and keeps the ends
    pill.crop((0, 0, RADIUS, HEIGHT)).save(OUT / "select_w.png")
    pill.crop((RADIUS, 0, RADIUS + 8, HEIGHT)).save(OUT / "select_c.png")
    pill.crop((pill.width - RADIUS, 0, pill.width, HEIGHT)).save(OUT / "select_e.png")
    if len(sys.argv) > 1:
        for size in (14, 18):
            subprocess.run(["grub-mkfont", "-s", str(size), "-n", "Inter", "-r", "0x20-0x24F,0x2010-0x2026",
                            "-o", str(OUT / f"inter-{size}.pf2"), sys.argv[1]], check=True)


if __name__ == "__main__":
    main()
