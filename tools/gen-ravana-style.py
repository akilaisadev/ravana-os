#!/usr/bin/env python3
"""Make the Ravana look from one palette: colours, Plasma surfaces, window
frames and app icons, each in night (dark) and day (light).

Surfaces are solid. Nothing is blurred, which keeps edges sharp and saves
graphics memory. Only frames are drawn here; buttons, sliders and switches
come from Breeze, which follows the same colours.

Usage:  python3 tools/gen-ravana-style.py
Needs:  python3-cairo, python3-pil
"""
import gzip
import importlib.util
import os
import re
import shutil

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF = os.path.join(REPO, "system_files")
SHARE = os.path.join(SF, "usr", "share")

_spec = importlib.util.spec_from_file_location("ui", os.path.join(REPO, "tools", "gen-ui-assets.py"))
ui = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ui)

NIGHT = dict(bar="#0E0E10", window="#17171A", view="#1B1B1F", alt="#202024", button="#26262B", line="#2D2D32",
             text="#F4F4F6", muted="#A6A6AF", accent="#D91F42", bright="#F0405E", link="#FF7088",
             bad="#FF8078", warn="#F2B04B", good="#4FCB6B", seen="#E59ABB")
DAY = dict(bar="#ECECEF", window="#F7F7F9", view="#FFFFFF", alt="#F1F1F4", button="#FFFFFF", line="#DEDEE3",
           text="#18181B", muted="#585861", accent="#C81E3C", bright="#C81E3C", link="#B0183A",
           bad="#B3261E", warn="#8A5200", good="#17713A", seen="#8B2F5D")


def rgb(h):
    return ",".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5))


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = text.encode()
    if path.endswith(".svgz"):
        with gzip.GzipFile(path, "wb", mtime=0) as f:
            f.write(data)
    else:
        with open(path, "wb") as f:
            f.write(data)


# ---------------------------------------------------------------- colours
def color_sections(p, other):
    def group(bg, alt, q=p):
        return dict(BackgroundNormal=q[bg] if bg in q else bg, BackgroundAlternate=q[alt] if alt in q else alt,
                    DecorationFocus=q["accent"], DecorationHover=q["bright"], ForegroundNormal=q["text"],
                    ForegroundInactive=q["muted"], ForegroundActive=q["link"], ForegroundLink=q["link"],
                    ForegroundVisited=q["seen"], ForegroundNegative=q["bad"], ForegroundNeutral=q["warn"],
                    ForegroundPositive=q["good"])
    sel = group("accent", "bright")
    sel.update({k: "#FFFFFF" for k in sel if k.startswith("Foreground")}, ForegroundInactive="#FFE4E8")
    header = group("bar", "window")
    return {"Window": group("window", "alt"), "View": group("view", "alt"), "Button": group("button", "alt"),
            "Header": header, "Header][Inactive": header, "Tooltip": group("window", "alt"),
            "Complementary": group("bar", "window", NIGHT), "Selection": sel}


def write_colors():
    for name, title, p, q in (("RavanaDark", "Ravana Night", NIGHT, DAY), ("RavanaLight", "Ravana Day", DAY, NIGHT)):
        body = []
        for sec, vals in color_sections(p, q).items():
            body.append(f"[Colors:{sec}]\n" + "".join(f"{k}={rgb(v)}\n" for k, v in sorted(vals.items())))
        effects = ("[ColorEffects:Disabled]\nColor=56,56,56\nColorAmount=0\nColorEffect=0\nContrastAmount=0.65\n"
                   "ContrastEffect=1\nIntensityAmount=0.1\nIntensityEffect=2\n\n[ColorEffects:Inactive]\n"
                   "ChangeSelectionColor=false\nEnable=false\n\n")
        colors = effects + "\n".join(body)
        wm = (f"[WM]\nactiveFont=Inter,10,-1,5,600,0,0,0,0,0,0,0,0,0,0,1\nactiveBackground={rgb(p['bar'])}\nactiveBlend={rgb(p['text'])}\nactiveForeground={rgb(p['text'])}\n"
              f"inactiveBackground={rgb(p['bar'])}\ninactiveBlend={rgb(p['muted'])}\ninactiveForeground={rgb(p['muted'])}\n")
        put(os.path.join(SHARE, "color-schemes", name + ".colors"),
            f"# Made by tools/gen-ravana-style.py. Change the palette there, not here.\n{colors}\n"
            f"[General]\nColorScheme={name}\nName={title}\nshadeSortColumn=true\n\n[KDE]\ncontrast=4\n\n{wm}")
        if name == "RavanaDark":
            for f in ("etc/xdg/kdeglobals", "etc/skel/.config/kdeglobals"):
                path = os.path.join(SF, f)
                s = open(path).read()
                # keep every section that is not a colour, then add the colours again
                keep = [b for b in re.split(r"(?m)^(?=\[)", s) if b.strip() and not re.match(r"\[(Colors:|ColorEffects:|WM\])", b)
                        and not b.startswith("#")]
                put(path, "".join(b.rstrip() + "\n\n" for b in keep) + colors + "\n" + wm)


# ---------------------------------------------------------------- Plasma surfaces
def flat_bar():
    """The bottom bar: one flat colour, edge to edge, no shadow and no line."""
    cells = {"topleft": (0, 0), "top": (4, 0), "topright": (20, 0), "left": (0, 4), "center": (4, 4), "right": (20, 4),
             "bottomleft": (0, 20), "bottom": (4, 20), "bottomright": (20, 20)}
    size = lambda v: 16 if v == 4 else 4
    r = "".join(f'<rect id="{n}" x="{x}" y="{y}" width="{size(x)}" height="{size(y)}" class="ColorScheme-HeaderBackground" fill="currentColor"/>'
                for n, (x, y) in cells.items())
    for i, e in enumerate(("top", "bottom", "left", "right")):
        r += f'<rect id="hint-{e}-margin" x="{40 + i * 8}" y="0" width="4" height="4" fill="none"/>'
        r += f'<rect id="thick-hint-{e}-margin" x="{40 + i * 8}" y="10" width="4" height="4" fill="none"/>'
    return svg(90, 30, r + '<rect id="hint-stretch-borders" x="80" y="0" width="2" height="2" fill="none"/>')


CLASSES = ('<style type="text/css" id="current-color-scheme">.ColorScheme-Background{color:#17171a}.ColorScheme-Text{color:#f4f4f6}'
           '.ColorScheme-Highlight{color:#d91f42}.ColorScheme-HeaderBackground{color:#0e0e10}</style>')


def svg(w, h, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}"><defs>{CLASSES}{defs}</defs>{body}</svg>\n')


def patch(prefix, ox, oy, R, role, alpha, margins, under=None):
    """Nine-piece rounded box in one colour role; `under` adds a short bar at the bottom edge."""
    B, C = R, 16
    F = 2 * B + C
    k = R * .5523
    f = f'class="ColorScheme-{role}" fill="currentColor" fill-opacity="{alpha}"'
    x0, y0, x1, y1 = ox, oy, ox + F, oy + F
    arc = {
        "topleft": f"M{x0} {y0 + R}C{x0} {y0 + R - k} {x0 + R - k} {y0} {x0 + R} {y0}V{y0 + R}Z",
        "topright": f"M{x1 - R} {y0}C{x1 - R + k} {y0} {x1} {y0 + R - k} {x1} {y0 + R}H{x1 - R}Z",
        "bottomright": f"M{x1} {y1 - R}C{x1} {y1 - R + k} {x1 - R + k} {y1} {x1 - R} {y1}V{y1 - R}Z",
        "bottomleft": f"M{x0 + R} {y1}C{x0 + R - k} {y1} {x0} {y1 - R + k} {x0} {y1 - R}H{x0 + R}Z"}
    box = {"top": (x0 + B, y0, C, B), "left": (x0, y0 + B, B, C), "center": (x0 + B, y0 + B, C, C),
           "right": (x1 - B, y0 + B, B, C), "bottom": (x0 + B, y1 - B, C, B)}
    p = prefix + "-" if prefix else ""
    out = [f'<path id="{p}{n}" d="{d}" {f}/>' for n, d in arc.items()]
    for n, (x, y, w, h) in box.items():
        r = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {f}/>'
        if n == "bottom" and under:
            r += f'<rect x="{x}" y="{y1 - 3}" width="{w}" height="3" class="ColorScheme-{under}" fill="currentColor"/>'
        out.append(f'<g id="{p}{n}">{r}</g>')
    for i, (e, m) in enumerate(zip(("top", "bottom", "left", "right"), margins)):
        out.append(f'<rect id="{p}hint-{e}-margin" x="{ox + i * 12}" y="{y1 + 6}" width="{m}" height="{m}" fill="none"/>')
    return "".join(out), F


def states(R, rows, margins):
    body, x = '<rect id="hint-stretch-borders" x="0" y="0" width="2" height="2" fill="none"/>', 10
    for prefix, role, alpha, under in rows:
        part, F = patch(prefix, x, 10, R, role, alpha, margins, under)
        body += part
        x += F + 40
    return svg(x, 2 * R + 60, body)


def write_plasma():
    root = os.path.join(SHARE, "plasma", "desktoptheme", "ravana")
    shutil.rmtree(root, ignore_errors=True)
    put(os.path.join(root, "widgets", "panel-background.svgz"), flat_bar())
    for f, R, pad, shadow in (("dialogs/background", 20, 10, (26, 8, .42)), ("widgets/background", 20, 10, (22, 6, .36)),
                              ("widgets/tooltip", 12, 7, (12, 3, .30))):
        put(os.path.join(root, f + ".svgz"), ui.frame_svg(R=R, smoothing=.35, margins=(pad,) * 4, alpha=1.0, shadow_size=shadow[0],
                                                          shadow_dy=shadow[1], shadow_opacity=shadow[2]))
    rows = [("normal", "Text", 0, "Text"), ("minimized", "Text", 0, "Text"), ("hover", "Text", .09, "Text"), ("focus", "Text", .14, "Highlight"),
            ("attention", "Highlight", .35, None), ("progress", "Highlight", .30, None)]
    put(os.path.join(root, "widgets", "tasks.svgz"), states(14, rows, (4, 4, 6, 6)))
    rows = [("normal", "Text", 0, None), ("hover", "Text", .08, None), ("selected", "Text", .12, None), ("selected+hover", "Text", .16, None)]
    put(os.path.join(root, "widgets", "viewitem.svgz"), states(10, rows, (5, 5, 8, 8)))
    # the widget that is open in the bar, and the chosen tab
    rows = [(f"{side}-active-tab", "Text", .13, None) for side in ("north", "south", "east", "west")]
    put(os.path.join(root, "widgets", "tabbar.svgz"), states(12, rows, (5, 5, 8, 8)))
    put(os.path.join(root, "metadata.json"), """{
    "KPlugin": {
        "Authors": [{ "Name": "NVYLO" }],
        "Description": "Solid, sharp surfaces that follow the night and day colours",
        "Id": "ravana",
        "License": "GPL-2.0-or-later",
        "Name": "Ravana",
        "Version": "2.0"
    },
    "X-Plasma-API-Minimum-Version": "6.0"
}
""")
    put(os.path.join(root, "plasmarc"), "[Settings]\nFallbackTheme=default\n\n[BlurBehindEffect]\nenabled=false\n\n"
        "[ContrastEffect]\nenabled=false\n\n[AdaptiveTransparency]\nenabled=false\n")


# ---------------------------------------------------------------- window shadow
def write_shadow():
    """One soft shadow for the window frame (kwin4_decoration_qml_ravana); the frame itself is drawn live."""
    from PIL import Image, ImageDraw, ImageFilter
    pad, edge, r, k = 36, 24, 14, 4
    size = 2 * (pad + edge) + 8
    im = Image.new("L", (size * k, size * k), 0)
    # 8 px lower than the window, and pulled in a little so it never shows at the top
    ImageDraw.Draw(im).rounded_rectangle([(pad + 2) * k, (pad + 8) * k, (size - pad - 2) * k, (size - pad + 6) * k], r * k, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(11 * k)).resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.putalpha(im)
    path = os.path.join(SHARE, "kwin", "decorations", "kwin4_decoration_qml_ravana", "contents", "ui", "shadow.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path, optimize=True)


# ---------------------------------------------------------------- app icons
ICONS = {
    # picture: (colour, one stroke path on a 24 px grid, icon names)
    "files": ("#2F6FE4", "M3.5 7.5a2 2 0 0 1 2-2h3.8l2.2 2.500h7a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z",
              "pcmanfm-qt org.kde.dolphin system-file-manager file-manager"),
    "terminal": ("#3A3A42", "M5.500 7.500 10 12l-4.500 4.500M12.500 17h6", "utilities-terminal org.kde.konsole konsole terminal"),
    "editor": ("#0B8A6A", "M9 7.500 4.500 12 9 16.500M15 7.500 19.500 12 15 16.500", "kate org.kde.kate accessories-text-editor kwrite"),
    "settings": ("#62626D", "M4 8h8.500M16.500 8H20M4 16h3.500M11.500 16H20M16.500 8a2 2 0 1 1-4 0 2 2 0 0 1 4 0zM11.500 16a2 2 0 1 1-4 0 2 2 0 0 1 4 0z",
                 "systemsettings org.kde.systemsettings"),
    "photos": ("#C2571A", "M4.500 5.500h15v13h-15zM4.500 16.500l4.500-5 3.800 4.300 2.700-3 4 4.200", "gwenview org.kde.gwenview"),
    "network": ("#4A53C9", "M4 10a11.500 11.500 0 0 1 16 0M7 13.500a7 7 0 0 1 10 0M12 17.800v.01", "ravana-network"),
    "update": ("#1B7F8C", "M19 12a7 7 0 1 1-2.200-5.100M19 4.500v4h-4", "ravana-update"),
    "typing": ("#6B4F9E", "M4 7.500h16v9.500H4zM7.500 11v.01M10.500 11v.01M13.500 11v.01M16.500 11v.01M8.500 14h7", "ravana-typing"),
    "monitor": ("#7A4BC2", "M5 19.500V10M10 19.500V4.500M15 19.500V13M20 19.500V8", "utilities-system-monitor org.kde.plasma-systemmonitor btop htop"),
    "archive": ("#8A6A10", "M4.500 5.500h15v4h-15zM6 9.500v9h12v-9M10 13h4", "ark org.kde.ark"),
    "capture": ("#A8327A", "M4.500 8.500v-4h4M15.500 4.500h4v4M19.500 15.500v4h-4M8.500 19.500h-4v-4M12 9.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5z", "spectacle org.kde.spectacle"),
    "player": ("#B8323A", "M8.500 5.500v13l10.500-6.500z", "org.kde.haruna haruna"),
    "calculator": ("#46708F", "M6 4h12v16H6zM9 8h6M9 12.500v.01M12 12.500v.01M15 12.500v.01M9 16v.01M12 16v.01M15 16v.01", "kcalc org.kde.kcalc accessories-calculator"),
    "store": ("#2A8C4A", "M5.500 9h13l-1 10.500h-11zM9 11.500V8a3 3 0 0 1 6 0v3.500", "plasmadiscover org.kde.discover muondiscover"),
    "find": ("#2C7BB8", "M10.500 17a6.500 6.500 0 1 0 0-13 6.500 6.500 0 0 0 0 13zM15.500 15.500 20 20", "io.github.cboxdoerfer.FSearch fsearch"),
    "about": ("#4F6272", "M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM12 11.500V16M12 8v.01", "hwinfo org.kde.kinfocenter"),
    "menu": ("#5B6470", "M5 7h14M5 12h14M5 17h9", "kmenuedit org.kde.kmenuedit"),
    "emoji": ("#B7791F", "M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM9 10v.01M15 10v.01M8.800 14a4 4 0 0 0 6.400 0", "preferences-desktop-emoticons"),
    "install": ("#C81E3C", "M12 4.500v10M8 10.800l4 4 4-4M5 19.500h14", "ravana-install calamares"),
}


def tile(color, path):
    c = ui.cairo.Context(ui.cairo.RecordingSurface(ui.cairo.CONTENT_COLOR_ALPHA, None))
    shape = ui._svg_path_from_cairo(lambda c: ui.smooth_rect(c, 3, 3, 58, 58, 17, .6))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><path d="{shape}" fill="{color}"/>'
            f'<path transform="translate(14 14) scale(1.5)" d="{path}" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>\n')


def write_icons():
    for theme, title, parent in (("Ravana", "Ravana Night", "Papirus-Dark"), ("RavanaLight", "Ravana Day", "Papirus-Light")):
        root = os.path.join(SHARE, "icons", theme)
        shutil.rmtree(root, ignore_errors=True)
        put(os.path.join(root, "index.theme"), f"[Icon Theme]\nName={title}\nComment=Ravana app icons\nInherits={parent},breeze,hicolor\nExample=pcmanfm-qt\nFollowsColorScheme=true\n"
            "Directories=apps/scalable\n\n[apps/scalable]\nSize=64\nMinSize=16\nMaxSize=512\nType=Scalable\nContext=Applications\n")
        for color, path, names in ICONS.values():
            for n in names.split():
                put(os.path.join(root, "apps", "scalable", n + ".svg"), tile(color, path))


if __name__ == "__main__":
    write_colors()
    write_plasma()
    write_shadow()
    write_icons()
