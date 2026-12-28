#!/usr/bin/env python3
"""Draw the Ravana crown icons, and hold the drawing helpers the other tools use.

The three that draw the rest of the look import this file:
  tools/gen-ravana-style.py    colours, Plasma theme, window shadow, app icons
  tools/gen-ten-wallpaper.py   the ten blades
  tools/gen-ten-startup.py     start-up, boot menu and installer pictures

Everything is drawn from vector geometry at its exact output size.

Usage:  python3 tools/gen-ui-assets.py
Needs:  python3-cairo, python3-pil
"""
import base64
import gzip
import io
import math
import os
import random
import shutil
import sys

import cairo
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF = os.path.join(REPO, "system_files")
USR = os.path.join(SF, "usr", "share")

# ----------------------------------------------------------------------------
# Palette
# ----------------------------------------------------------------------------
def rgb(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

CRIMSON = "#E8274B"
TEXT = "#F5F5F7"


def out(*parts):
    p = os.path.join(*parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def save_png(surface, path):
    """Write a cairo surface as an optimised, full-colour PNG (never palette)."""
    buf = io.BytesIO()
    surface.write_to_png(buf)
    buf.seek(0)
    im = Image.open(buf)
    im.load()
    if im.mode == "RGBA" and im.getextrema()[3] == (255, 255):
        im = im.convert("RGB")
    im.save(out(path), optimize=True)


# ----------------------------------------------------------------------------
# Geometry: continuous-curvature corners (Figma corner smoothing algorithm)
# ----------------------------------------------------------------------------
def _corner_params(r, s, limit):
    p = min((1 + s) * r, limit)
    arc_measure = 90 * (1 - s)
    arc_len = math.sin(math.radians(arc_measure / 2)) * r * math.sqrt(2)
    alpha = (90 - arc_measure) / 2
    p3p4 = r * math.tan(math.radians(alpha / 2))
    beta = 45 * s
    c = p3p4 * math.cos(math.radians(beta))
    d = c * math.tan(math.radians(beta))
    b = (p - arc_len - c - d) / 3
    a = 2 * b
    return p, a, b, c, d, arc_len, arc_measure


def _corner(ctx, C, u, v, r, s, limit, move):
    """Append one smooth corner at corner point C, travelling along u then turning to v.

    Starts at C - p*u and ends at C + p*v (p = (1+s)*r, clamped to limit)."""
    p, a, b, c, d, arc_len, _ = _corner_params(r, s, limit)

    def P(X, Y):
        return (C[0] + (X - p) * u[0] + Y * v[0], C[1] + (X - p) * u[1] + Y * v[1])

    (ctx.move_to if move else ctx.line_to)(*P(0, 0))
    ctx.curve_to(*P(a, 0), *P(a + b, 0), *P(a + b + c, d))
    cx = C[0] - r * u[0] + r * v[0]
    cy = C[1] - r * u[1] + r * v[1]
    ax, ay = P(a + b + c, d)
    bx, by = P(a + b + c + arc_len, d + arc_len)
    a0 = math.atan2(ay - cy, ax - cx)
    a1 = math.atan2(by - cy, bx - cx)
    if a1 < a0:
        a1 += 2 * math.pi
    ctx.arc(cx, cy, r, a0, a1)
    X0, Y0 = a + b + c + arc_len, d + arc_len
    ctx.curve_to(*P(X0 + d, Y0 + c), *P(X0 + d, Y0 + b + c), *P(X0 + d, Y0 + a + b + c))


def rect_corners(x, y, w, h):
    """(corner point, travel dir, turn dir) clockwise from the top-right."""
    return [((x + w, y), (1, 0), (0, 1)),
            ((x + w, y + h), (0, 1), (-1, 0)),
            ((x, y + h), (-1, 0), (0, -1)),
            ((x, y), (0, -1), (1, 0))]


def smooth_rect(ctx, x, y, w, h, r, s=0.6):
    """Append a closed continuous-curvature rounded rectangle path to ctx."""
    if r <= 0:
        ctx.rectangle(x, y, w, h)
        return
    limit = min(w, h) / 2
    r = min(r, limit)
    for i, (C, u, v) in enumerate(rect_corners(x, y, w, h)):
        _corner(ctx, C, u, v, r, s, limit, move=(i == 0))
    ctx.close_path()


def pill(ctx, x, y, w, h):
    r = h / 2
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, math.pi / 2)
    ctx.arc(x + r, y + r, r, math.pi / 2, 3 * math.pi / 2)
    ctx.close_path()


# ----------------------------------------------------------------------------
# The Ravana crown: five of the wallpaper's blades standing in one band.
# 100 x 100 design grid. Only plain paths and gradients (no masks, no clipping),
# because Qt's SVG reader ignores the rest.
# ----------------------------------------------------------------------------
CROWN_FOOT = 77.0            # lowest point of the blades
CROWN_ARC = 165.0            # radius of the foot and the band
CROWN_BAND = (4.0, 7.4)      # air above the band, height of the band
CROWN_SIDE = 36.5            # half the width at the foot
# foot centre, half foot, tip x, tip y, and how far each edge swells
CROWN_BLADES = {
    0: dict(foot=(-11.5, 11.5), tip=(0, 9), left=((-14.4, -24), (-10, 19)), right=((14.4, -24), (10, 19))),
    1: dict(foot=(5, 27.5), tip=(25.5, 21.5), left=((5.5, -22), (13.5, 14)), right=((32, -22), (29.6, 17))),
    2: dict(foot=(19, CROWN_SIDE), tip=(45.5, 35.5), left=((21, -14), (33, 10)), right=((41, -14), (46.6, 13))),
}
CROWN_LIGHT = ((0, "#FF6E84"), (.36, "#EE2C4C"), (1, "#7A0A20"))
CROWN_LIGHT_SMALL = ((0, "#FF5A74"), (1, "#C4183A"))   # tiny sizes need brighter blades


def _crown_foot(x):
    return CROWN_FOOT - CROWN_ARC + math.sqrt(CROWN_ARC ** 2 - x * x)


def _crown_edges(k):
    """Left and right edge of blade k (-2..2) as cubic curves from the tip down to the foot."""
    b = CROWN_BLADES[abs(k)]
    tx, ty = b["tip"]
    edges = []
    for side, foot in (("left", b["foot"][0]), ("right", b["foot"][1])):
        (ax, ay), (cx, cy) = b[side]
        fy = _crown_foot(foot)
        edges.append([(tx, ty), (cx, ty + cy), (ax, fy + ay), (foot, fy)])
    if k < 0:
        edges = [[(-x, y) for x, y in e] for e in reversed(edges)]
    return edges


def _bezier(p, t):
    u = 1 - t
    return tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d for a, b, c, d in zip(*p))


def _edge_at(edge, y):
    """x of an edge at height y, and how much wider a gap must be there to look even."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _bezier(edge, mid)[1] < y else (lo, mid)
    x, yy = _bezier(edge, lo)
    x2, y2 = _bezier(edge, max(0, lo - .01))
    return x, math.hypot(1, (x - x2) / ((yy - y2) or 1))


def _foot_curve(ctx, x0, x1):
    """The arc from x0 to x1 along the foot, as one cubic curve."""
    d = (x1 - x0) / 3
    slope = lambda x: -x / math.sqrt(CROWN_ARC ** 2 - x * x)
    ctx.curve_to(50 + x0 + d, _crown_foot(x0) + d * slope(x0), 50 + x1 - d, _crown_foot(x1) - d * slope(x1),
                 50 + x1, _crown_foot(x1))


def _blade_path(ctx, k):
    left, right = _crown_edges(k)
    ctx.new_path()
    ctx.move_to(50 + left[0][0], left[0][1])
    ctx.curve_to(*[v for x, y in right[1:] for v in (50 + x, y)])
    _foot_curve(ctx, right[3][0], left[3][0])
    ctx.curve_to(*[v for x, y in (left[2], left[1], left[0]) for v in (50 + x, y)])
    ctx.close_path()


def _blade_apart(ctx, k, gap):
    """The part of blade k that shows, with clear air between it and the blade in front."""
    s = -1 if k < 0 else 1
    near, far = _crown_edges(abs(k))
    front = _crown_edges(abs(k) - 1)[1] if k else None
    top, inner, outer = near[0][1], [], []
    for i in range(81):
        y = top + (CROWN_FOOT + 2 - top) * i / 80
        a = _edge_at(near, y)[0]
        b = _edge_at(far, y)[0]
        if front and y > front[0][1]:
            x, wide = _edge_at(front, y)
            a = max(a, x + gap * wide)
        inner.append((a, min(y, _crown_foot(a))))
        outer.append((b, min(y, _crown_foot(b))))
    ctx.new_path()
    for i, (x, y) in enumerate(inner + outer[::-1]):
        (ctx.line_to if i else ctx.move_to)(50 + s * x, y)
    ctx.close_path()


def _band_path(ctx, air=0.0):
    a, h = CROWN_BAND
    a += air
    ctx.new_path()
    # the ends carry on the slant of the outer blades
    lean = .30
    top, low = CROWN_SIDE - a * lean * .5, CROWN_SIDE - (a + h) * lean
    d, e = 2 * top / 3, 2 * low / 3
    st, sl = top / math.sqrt(CROWN_ARC ** 2 - top * top), low / math.sqrt(CROWN_ARC ** 2 - low * low)
    yt, yl = _crown_foot(top) + a, _crown_foot(low) + a + h
    ctx.move_to(50 - top, yt)
    ctx.curve_to(50 - top + d, yt + d * st, 50 + top - d, yt + d * st, 50 + top, yt)
    ctx.line_to(50 + low, yl)
    ctx.curve_to(50 + low - e, yl + e * sl, 50 - low + e, yl + e * sl, 50 - low, yl)
    ctx.close_path()


def _light(ctx, x0, y0, x1, y1, light):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for at, colour in light:
        g.add_color_stop_rgb(at, *rgb(colour)[:3])
    ctx.set_source(g)


def _blade_light(ctx, k, light):
    """Light comes from the left and runs straight across the blade."""
    left, right = _crown_edges(k)
    (lx, ly), (rx, ry) = _bezier(left, .62), _bezier(right, .62)
    ax, ay = left[0][0] - (left[3][0] + right[3][0]) / 2, left[0][1] - CROWN_FOOT
    n = math.hypot(ax, ay)
    nx, ny = -ay / n, ax / n
    w = ((rx - lx) * nx + (ry - ly) * ny) / 2 * 1.04
    mx, my = 50 + (lx + rx) / 2, (ly + ry) / 2
    _light(ctx, mx - nx * w, my - ny * w, mx + nx * w, my + ny * w, light)


def _blade_rim(ctx, k, thick):
    """A thread of light on the edges, thin at the foot."""
    for edge, way, strength in zip(_crown_edges(k), (1, -1), (.60, .22)):
        pts, back = [], []
        for i in range(33):
            t = i / 32 * .8
            x, y = _bezier(edge, t)
            x2, y2 = _bezier(edge, t + .01)
            n = math.hypot(x2 - x, y2 - y)
            w = thick * math.sin(math.pi * (i / 32) ** .55) * way
            pts.append((50 + x, y))
            back.append((50 + x + (y2 - y) / n * w, y - (x2 - x) / n * w))
        ctx.new_path()
        for i, p in enumerate(pts + back[::-1]):
            (ctx.line_to if i else ctx.move_to)(*p)
        ctx.close_path()
        ctx.set_source_rgba(1, .86, .89, strength)
        ctx.fill()


CROWN_BBOX = (3.6, 9.0, 96.4, 88.4)          # tight bounds of the mark


def draw_crown(ctx, cx, cy, size, style="color", crisp_small=False):
    """Draw the mark centred at (cx, cy); `size` = width of the mark."""
    x0, y0, x1, y1 = CROWN_BBOX
    k = size / (x1 - x0)
    ctx.save()
    ctx.translate(cx - (x0 + x1) / 2 * k, cy - (y0 + y1) / 2 * k)
    ctx.scale(k, k)
    flat = {"white": TEXT, "ink": "#1D1D1F"}.get(style)
    apart = flat or crisp_small
    light = CROWN_LIGHT_SMALL if crisp_small else CROWN_LIGHT
    # on tiny sizes the air between the blades is close to one pixel
    gap = max(1.9, min(4.2, 1.0 / k)) if apart else 0
    for i in (-2, 2, -1, 1, 0):
        if apart:
            _blade_apart(ctx, i, gap)
        else:
            _blade_path(ctx, i)
        if flat:
            ctx.set_source_rgba(*rgb(flat))
        else:
            _blade_light(ctx, i, light)
        ctx.fill()
        if not apart:
            _blade_rim(ctx, i, .55)
    _band_path(ctx)
    if flat:
        ctx.set_source_rgba(*rgb(flat))
    else:
        _light(ctx, 50 - CROWN_SIDE, 0, 50 + CROWN_SIDE, 0, light)
    ctx.fill()
    ctx.restore()


# ----------------------------------------------------------------------------
# Helpers for raster surfaces
# ----------------------------------------------------------------------------
def surface(w, h, fmt=cairo.FORMAT_ARGB32):
    s = cairo.ImageSurface(fmt, int(w), int(h))
    ctx = cairo.Context(s)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    return s, ctx


def box_blur_alpha(buf, w, h, radius, passes=3):
    """Separable box blur on a list of floats (alpha channel)."""
    for _ in range(passes):
        for horizontal in (True, False):
            n, m = (w, h) if horizontal else (h, w)
            res = [0.0] * (w * h)
            win = 2 * radius + 1
            for j in range(m):
                idx = (lambda i: j * w + i) if horizontal else (lambda i: i * w + j)
                acc = 0.0
                line = [buf[idx(i)] for i in range(n)]
                pad = [line[0]] * radius + line + [line[-1]] * radius
                acc = sum(pad[0:win])
                for i in range(n):
                    res[idx(i)] = acc / win
                    acc += pad[i + win] - pad[i] if i + win < len(pad) else -pad[i]
            buf = res
    return buf


# ----------------------------------------------------------------------------
# Icons (hicolor PNG at every size + scalable SVG)
# ----------------------------------------------------------------------------
ICON_SIZES = [16, 22, 24, 32, 48, 64, 128, 256, 512]


def render_logo(ctx, size, style):
    pad = size * (0.06 if size >= 32 else 0.04)
    draw_crown(ctx, size / 2, size / 2, size - 2 * pad, style, crisp_small=(size <= 32))


def render_os_tile(ctx, size):
    """App tile: solid dark square with smooth corners, and the crown."""
    m = size * 0.0625 if size >= 32 else size * 0.03
    w = size - 2 * m
    r = w * 0.2237  # Apple's icon corner ratio
    smooth_rect(ctx, m, m, w, w, r)
    g = cairo.LinearGradient(0, m, 0, m + w)
    g.add_color_stop_rgba(0, *rgb("#2A2A2F"))
    g.add_color_stop_rgba(1, *rgb("#0B0B0D"))
    ctx.set_source(g)
    ctx.fill()
    # inner hairline (light from above)
    if size >= 32:
        lw = max(1.0, size / 256)
        smooth_rect(ctx, m + lw / 2, m + lw / 2, w - lw, w - lw, r - lw / 2)
        hg = cairo.LinearGradient(0, m, 0, m + w)
        hg.add_color_stop_rgba(0, 1, 1, 1, 0.22)
        hg.add_color_stop_rgba(0.5, 1, 1, 1, 0.05)
        hg.add_color_stop_rgba(1, 1, 1, 1, 0.10)
        ctx.set_source(hg)
        ctx.set_line_width(lw)
        ctx.stroke()
    draw_crown(ctx, size / 2, size / 2, w * 0.70, "color", crisp_small=(size <= 32))


def gen_icons():
    base = os.path.join(USR, "icons", "hicolor")
    for size in ICON_SIZES:
        for name, fn in (
            ("ravana-logo", lambda c, s: render_logo(c, s, "color")),
            ("ravana-logo-white", lambda c, s: render_logo(c, s, "white")),
            ("ravana-os", render_os_tile),
        ):
            s, ctx = surface(size, size)
            fn(ctx, size)
            save_png(s, os.path.join(base, f"{size}x{size}", "apps", f"{name}.png"))
    # Scalable SVGs: infinitely sharp at any scale factor
    for name, fn in (
        ("ravana-logo", lambda c: render_logo(c, 256, "color")),
        ("ravana-logo-white", lambda c: render_logo(c, 256, "white")),
        ("ravana-os", lambda c: render_os_tile(c, 256)),
    ):
        p = out(base, "scalable", "apps", f"{name}.svg")
        svg = cairo.SVGSurface(p, 256, 256)
        svg.set_document_unit(cairo.SVGUnit.PX)
        ctx = cairo.Context(svg)
        fn(ctx)
        svg.finish()
    # pixmaps + calamares logo
    for name in ("ravana-logo", "ravana-os"):
        shutil.copy(os.path.join(base, "512x512", "apps", f"{name}.png"),
                    out(USR, "pixmaps", f"{name}.png"))
    shutil.copy(os.path.join(base, "256x256", "apps", "ravana-os.png"),
                out(USR, "ravana", "calamares", "ravana-logo.png"))


# ----------------------------------------------------------------------------
# Nine-part SVG frames for the Plasma theme
# ----------------------------------------------------------------------------
STYLE = """<style type="text/css" id="current-color-scheme">
.ColorScheme-Background { color:#121214; stop-color:#121214; }
.ColorScheme-Text { color:#f5f5f7; stop-color:#f5f5f7; }
</style>"""


def _svg_path_from_cairo(fn):
    """Run a path-building fn on a recording context and return SVG path data."""
    rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    c = cairo.Context(rs)
    fn(c)
    raw = list(c.copy_path())
    while raw and raw[-1][0] == cairo.PATH_MOVE_TO:
        raw.pop()
    parts = []
    for kind, pts in raw:
        if kind == cairo.PATH_MOVE_TO:
            parts.append("M%.3f %.3f" % pts)
        elif kind == cairo.PATH_LINE_TO:
            parts.append("L%.3f %.3f" % pts)
        elif kind == cairo.PATH_CURVE_TO:
            parts.append("C%.3f %.3f %.3f %.3f %.3f %.3f" % pts)
        elif kind == cairo.PATH_CLOSE_PATH:
            parts.append("Z")
    return " ".join(parts)


def _shadow_png(R, B, C, S, dy, opacity, scale=2):
    """Raster blurred shadow of a smooth rect, interior erased. Returns PIL image + geometry."""
    full = 2 * (S + B) + C
    W = H = full * scale
    blur_r = max(1, int(S * scale / 3.2))
    s, ctx = surface(W, H)
    ctx.scale(scale, scale)
    smooth_rect(ctx, S, S + dy, 2 * B + C, 2 * B + C, R)
    ctx.set_source_rgba(0, 0, 0, 1)
    ctx.fill()
    s.flush()
    stride = s.get_stride()
    data = s.get_data()
    alpha = [data[y * stride + x * 4 + 3] / 255.0 for y in range(H) for x in range(W)]
    alpha = box_blur_alpha(alpha, W, H, blur_r)
    im = Image.new("RGBA", (W, H))
    im.putdata([(0, 0, 0, int(min(1.0, a) * opacity * 255)) for a in alpha])
    # erase the shape interior so glass never looks dirty
    mask_s, mctx = surface(W, H)
    mctx.scale(scale, scale)
    smooth_rect(mctx, S, S, 2 * B + C, 2 * B + C, R)
    mctx.set_source_rgba(1, 1, 1, 1)
    mctx.fill()
    mbuf = io.BytesIO()
    mask_s.write_to_png(mbuf)
    mbuf.seek(0)
    m = Image.open(mbuf).split()[3]
    a = im.split()[3]
    a = Image.composite(Image.new("L", a.size, 0), a, m)
    im.putalpha(a)
    return im, full, scale


def _img_tag(im, x, y, w, h):
    b = io.BytesIO()
    im.save(b, format="PNG", optimize=True)
    data = base64.b64encode(b.getvalue()).decode()
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" '
            f'xlink:href="data:image/png;base64,{data}"/>')


def frame_svg(R, margins, alpha, shadow=True, shadow_size=22, shadow_dy=5,
              shadow_opacity=0.55, hairline=True, center=16, smoothing=0.35):
    s_ = smoothing
    p = min((1 + s_) * R, 1e9)
    B = int(math.ceil(p))
    C = center
    F = 2 * B + C
    els = []

    # piece cells: name -> (x, y, w, h) in the "frame" coordinate system (origin 0,0)
    cells = {
        "topleft": (0, 0, B, B), "top": (B, 0, C, B), "topright": (B + C, 0, B, B),
        "left": (0, B, B, C), "center": (B, B, C, C), "right": (B + C, B, B, C),
        "bottomleft": (0, B + C, B, B), "bottom": (B, B + C, C, B),
        "bottomright": (B + C, B + C, B, B),
    }
    defs = [STYLE,
            '<linearGradient id="hl" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="%d">'
            '<stop offset="0" stop-color="#fff" stop-opacity="0.12"/>'
            '<stop offset="0.4" stop-color="#fff" stop-opacity="0.07"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0.06"/></linearGradient>' % F]
    order = {"topright": 0, "bottomright": 1, "bottomleft": 2, "topleft": 3}
    inner = {"topleft": (B, B), "topright": (B + C, B), "bottomright": (B + C, B + C),
             "bottomleft": (B, B + C)}

    def corner_subpath(c, name, inset=0.0, y_off=0.0):
        Cc0, u, v = rect_corners(0, y_off, F, F)[order[name]]
        Cc, _, _ = rect_corners(inset, y_off + inset, F - 2 * inset, F - 2 * inset)[order[name]]
        ix, iy = inner[name]
        c.move_to(ix, y_off + iy)
        if inset > 0:
            # Touch exact outer cell boundary edges so bounding box stays BxB (KDE Breeze trick)
            c.line_to(Cc0[0] - B * u[0], Cc0[1] - B * u[1])
        c.line_to(Cc[0] - (B - inset) * u[0], Cc[1] - (B - inset) * u[1])
        _corner(c, Cc, u, v, max(1.0, R - inset), s_, F / 2 - inset, move=False)
        c.line_to(Cc[0] + (B - inset) * v[0], Cc[1] + (B - inset) * v[1])
        if inset > 0:
            c.line_to(Cc0[0] + B * v[0], Cc0[1] + B * v[1])
        c.close_path()

    def corner_fill(name):
        return _svg_path_from_cairo(lambda c: corner_subpath(c, name, 0.0, 0.0))

    def corner_band(name):
        """1px band hugging the curve, as a filled even-odd region."""
        def fn(c):
            corner_subpath(c, name, 0.0, 0.0)
            corner_subpath(c, name, 1.0, 0.0)
        return _svg_path_from_cairo(fn)

    edge_band = {"top": (B, 0, C, 1), "bottom": (B, F - 1, C, 1),
                 "left": (0, B, 1, C), "right": (F - 1, B, 1, C)}
    fill_attr = f'class="ColorScheme-Background" fill="currentColor" fill-opacity="{alpha}"'
    for name, (x, y, w, h) in cells.items():
        g = [f'<g id="{name}">']
        if name in order:
            g.append(f'<path d="{corner_fill(name)}" {fill_attr}/>')
            if hairline:
                g.append(f'<path d="{corner_band(name)}" fill="url(#hl)" fill-rule="evenodd"/>')
        else:
            g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {fill_attr}/>')
            if hairline and name in edge_band:
                bx, by, bw, bh = edge_band[name]
                g.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="url(#hl)"/>')
        g.append('</g>')
        els.append("".join(g))
    # stretch (never tile) the borders: pieces are uniform, stretching is seamless
    els.append(f'<rect id="hint-stretch-borders" x="{F + 120}" y="0" width="2" height="2" fill="none"/>')

    # margin hints (placed away from the frame)
    ox = F + 40
    t, b, l, r = margins
    els += [
        f'<rect id="hint-top-margin" x="{ox}" y="0" width="4" height="{t}" fill="none"/>',
        f'<rect id="hint-bottom-margin" x="{ox + 8}" y="0" width="4" height="{b}" fill="none"/>',
        f'<rect id="hint-left-margin" x="{ox}" y="20" width="{l}" height="4" fill="none"/>',
        f'<rect id="hint-right-margin" x="{ox}" y="30" width="{r}" height="4" fill="none"/>',
    ]

    # Bare 1px-inset mask-* elements (Breeze spec: exact BxB cell bounds, inset curve)
    my = F + 30
    for name, (x, y, w, h) in cells.items():
        if name in order:
            d = _svg_path_from_cairo(lambda c, n=name: corner_subpath(c, n, 1.0, my))
            els.append(f'<path id="mask-{name}" d="{d}" fill="#000"/>')
        else:
            els.append(f'<rect id="mask-{name}" x="{x}" y="{my + y}" width="{w}" height="{h}" fill="#000"/>')

    if shadow:
        S, dy = shadow_size, shadow_dy
        im, full, sc = _shadow_png(R, B, C, S, dy, shadow_opacity)
        oy = my + F + 40  # place shadow pieces below the mask frame
        sh = {  # name -> rect in shadow-image coords (1x units)
            "shadow-topleft": (0, 0, S + B, S + B),
            "shadow-top": (S + B, 0, C, S + B),
            "shadow-topright": (S + B + C, 0, S + B, S + B),
            "shadow-left": (0, S + B, S + B, C),
            "shadow-right": (S + B + C, S + B, S + B, C),
            "shadow-bottomleft": (0, S + B + C, S + B, S + B),
            "shadow-bottom": (S + B, S + B + C, C, S + B),
            "shadow-bottomright": (S + B + C, S + B + C, S + B, S + B),
        }
        els.append(f'<rect id="shadow-center" x="{S + B}" y="{oy + S + B}" width="{C}" height="{C}" fill="#000" fill-opacity="0.001"/>')
        for name, (x, y, w, h) in sh.items():
            crop = im.crop((x * sc, y * sc, (x + w) * sc, (y + h) * sc))
            els.append(f'<g id="{name}">{_img_tag(crop, x, oy + y, w, h)}</g>')
        hx = full + 20
        els += [
            f'<rect id="shadow-hint-top-margin" x="{hx}" y="{oy}" width="2" height="{S}" fill="none"/>',
            f'<rect id="shadow-hint-bottom-margin" x="{hx + 4}" y="{oy}" width="2" height="{S}" fill="none"/>',
            f'<rect id="shadow-hint-left-margin" x="{hx}" y="{oy + 40}" width="{S}" height="2" fill="none"/>',
            f'<rect id="shadow-hint-right-margin" x="{hx}" y="{oy + 44}" width="{S}" height="2" fill="none"/>',
            f'<rect id="shadow-hint-top-inset" x="{hx + 8}" y="{oy}" width="2" height="{S}" fill="none"/>',
            f'<rect id="shadow-hint-bottom-inset" x="{hx + 12}" y="{oy}" width="2" height="{S}" fill="none"/>',
            f'<rect id="shadow-hint-left-inset" x="{hx}" y="{oy + 48}" width="{S}" height="2" fill="none"/>',
            f'<rect id="shadow-hint-right-inset" x="{hx}" y="{oy + 52}" width="{S}" height="2" fill="none"/>',
        ]
        total_h = oy + full + 10
        total_w = max(hx + S + 10, ox + 40)
    else:
        total_h, total_w = my + F + 10, ox + 40

    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">'
            f'<defs>{"".join(defs)}</defs>{"".join(els)}</svg>\n')


def write_svgz(path, text):
    with gzip.GzipFile(out(path), "wb", mtime=0) as f:
        f.write(text.encode())


if __name__ == "__main__":
    gen_icons()
    print("icons drawn")
