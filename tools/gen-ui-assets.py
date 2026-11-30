#!/usr/bin/env python3
"""Ravana OS UI asset generator.

Every visual asset is drawn from vector geometry at its exact output size
(no raster upscaling, no palette quantisation), so edges stay razor sharp
on every display density.

Design language:
  * Continuous-curvature ("squircle") corners via Figma-style corner
    smoothing instead of plain circular arcs, so curves flow into edges
    without the visible "kink" of a quarter circle.
  * True-black boot surfaces, a single crisp mark, a thin pill progress bar.
  * Frosted-glass Plasma surfaces with a 1px inner hairline highlight.

Usage:  python3 tools/gen-ui-assets.py            (writes into system_files/)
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

CRIMSON_HI = "#FF5A76"
CRIMSON = "#E8274B"
CRIMSON_LO = "#A8102E"
CRIMSON_DEEP = "#7A0A22"
INK = "#000000"
SURFACE = "#121214"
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
# The Ravana crown mark (100 x 100 design grid, precision-cut tips for crisp 22px+ rendering)
# ----------------------------------------------------------------------------
CROWN_BODY = [
    (16.5, 70.0),
    (7.0, 29.0), (9.0, 28.0), (24.5, 47.0),
    (29.0, 16.0), (31.0, 16.0), (40.5, 39.5),
    (49.0, 4.5), (51.0, 4.5), (59.5, 39.5),
    (69.0, 16.0), (71.0, 16.0), (75.5, 47.0),
    (91.0, 28.0), (93.0, 29.0),
    (83.5, 70.0),
]
CROWN_GEM = [(50.0, 39.5), (57.5, 52.5), (50.0, 65.5), (42.5, 52.5)]
CROWN_BAND = (16.5, 78.5, 67.0, 10.5, 3.5)   # x, y, w, h, radius
CROWN_BBOX = (7.0, 4.5, 93.0, 89.0)          # tight bounds of the mark


def _poly(ctx, pts):
    ctx.move_to(*pts[0])
    for pt in pts[1:]:
        ctx.line_to(*pt)
    ctx.close_path()


def crown_paths(ctx):
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    _poly(ctx, CROWN_BODY)
    _poly(ctx, CROWN_GEM)
    x, y, w, h, r = CROWN_BAND
    smooth_rect(ctx, x, y, w, h, r)


def clip_poly(subject, clip):
    """Sutherland-Hodgman: intersect any polygon with a convex clockwise/ccw polygon."""
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0

    def inter(p, q, a, b):
        x1, y1, x2, y2 = p[0], p[1], q[0], q[1]
        x3, y3, x4, y4 = a[0], a[1], b[0], b[1]
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        tt = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + tt * (x2 - x1), y1 + tt * (y2 - y1))

    # orient clip polygon so "inside" is the left side
    area = sum(clip[i][0] * clip[(i + 1) % len(clip)][1] - clip[(i + 1) % len(clip)][0] * clip[i][1]
               for i in range(len(clip)))
    cp = clip if area > 0 else clip[::-1]
    out_ = list(subject)
    for i in range(len(cp)):
        a, b = cp[i], cp[(i + 1) % len(cp)]
        inp, out_ = out_, []
        if not inp:
            break
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b):
                    out_.append(inter(s, e, a, b))
                out_.append(e)
            elif inside(s, a, b):
                out_.append(inter(s, e, a, b))
            s = e
    return out_


def draw_crown(ctx, cx, cy, size, style="color", crisp_small=False):
    """Draw the mark centred at (cx, cy); `size` = width of the mark."""
    x0, y0, x1, y1 = CROWN_BBOX
    k = size / (x1 - x0)
    ctx.save()
    ctx.translate(cx - (x0 + x1) / 2 * k, cy - (y0 + y1) / 2 * k)
    ctx.scale(k, k)
    if style == "white":
        crown_paths(ctx)
        ctx.set_source_rgba(*rgb(TEXT))
        ctx.fill()
    elif style == "ink":
        crown_paths(ctx)
        ctx.set_source_rgba(*rgb("#1D1D1F"))
        ctx.fill()
    else:
        # Rich jewel-ruby base gradient (vivid at small panel sizes without milky pink wash)
        crown_paths(ctx)
        g = cairo.LinearGradient(0, 4.5, 0, 89)
        g.add_color_stop_rgba(0.0, *rgb("#FF3B5C"))
        g.add_color_stop_rgba(0.55, *rgb("#E0193C"))
        g.add_color_stop_rgba(1.0, *rgb("#A30B27"))
        ctx.set_source(g)
        ctx.fill()
        # Cut-crystal architectural facets (exact polygon clipping; no horizontal mid-cut seam)
        if crisp_small:
            facets = [
                ([(0, 0), (50, 0), (50, 100), (0, 100)], (1, 1, 1), 0.10),
                ([(50, 0), (100, 0), (100, 100), (50, 100)], rgb("#5C0416")[:3], 0.28),
            ]
        else:
            facets = [
                ([(0, 0), (30, 16), (35, 100), (0, 100)], (1, 1, 1), 0.06),
                ([(30, 16), (50, 0), (50, 100), (35, 100)], (1, 1, 1), 0.13),
                ([(50, 0), (70, 16), (65, 100), (50, 100)], rgb("#5C0416")[:3], 0.36),
                ([(70, 16), (100, 0), (100, 100), (65, 100)], rgb("#5C0416")[:3], 0.18),
            ]
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        for pts, col, a in facets:
            for sub in (clip_poly(CROWN_BODY, pts), clip_poly(CROWN_GEM, pts)):
                if len(sub) >= 3:
                    _poly(ctx, sub)
            ctx.set_source_rgba(*col, a)
            ctx.fill()
        ctx.new_path()
    ctx.restore()


# ----------------------------------------------------------------------------
# Helpers for raster surfaces
# ----------------------------------------------------------------------------
def surface(w, h, fmt=cairo.FORMAT_ARGB32):
    s = cairo.ImageSurface(fmt, int(w), int(h))
    ctx = cairo.Context(s)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    return s, ctx


def noise_tile(seed, size=256):
    """Premultiplied tile of a single colour with uniformly random alpha."""
    rnd = random.Random(seed)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    stride = s.get_stride()
    data = bytearray(stride * size)
    for yy in range(size):
        row = yy * stride
        for xx in range(size):
            data[row + xx * 4 + 3] = rnd.randrange(256)
    return cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, size, size, stride)


def dither(ctx, w, h, levels=1.0):
    """Add +/- `levels` of 8-bit noise. Apply on a float surface *before*
    quantising so gradients come out band-free even in near-black areas."""
    for seed, white in ((11, True), (23, False)):
        tile = noise_tile(seed)
        # recolour: alpha-only tile becomes white or black premultiplied noise
        col = cairo.ImageSurface(cairo.FORMAT_ARGB32, tile.get_width(), tile.get_height())
        c = cairo.Context(col)
        c.set_source_rgb(1, 1, 1) if white else c.set_source_rgb(0, 0, 0)
        c.mask_surface(tile)
        pat = cairo.SurfacePattern(col)
        pat.set_extend(cairo.EXTEND_REPEAT)
        if not white:
            pat.set_matrix(cairo.Matrix(x0=97, y0=61))
        ctx.save()
        ctx.rectangle(0, 0, w, h)
        ctx.set_source(pat)
        ctx.paint_with_alpha(levels / 255 * 2)
        ctx.restore()


def quantise(fs):
    """Convert a float surface to 8-bit ARGB32."""
    s, ctx = surface(fs.get_width(), fs.get_height())
    ctx.set_source_surface(fs)
    ctx.paint()
    return s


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
# 1. Icons (hicolor PNG at every size + scalable SVG)
# ----------------------------------------------------------------------------
ICON_SIZES = [16, 22, 24, 32, 48, 64, 128, 256, 512]


def render_logo(ctx, size, style):
    pad = size * (0.06 if size >= 32 else 0.04)
    draw_crown(ctx, size / 2, size / 2, size - 2 * pad, style, crisp_small=(size <= 32))


def render_os_tile(ctx, size):
    """iOS-style app tile: continuous-corner squircle, obsidian glass, crimson mark."""
    m = size * 0.0625 if size >= 32 else size * 0.03
    w = size - 2 * m
    r = w * 0.2237  # Apple's icon corner ratio
    smooth_rect(ctx, m, m, w, w, r)
    g = cairo.LinearGradient(0, m, 0, m + w)
    g.add_color_stop_rgba(0, *rgb("#2A2A2F"))
    g.add_color_stop_rgba(1, *rgb("#0B0B0D"))
    ctx.set_source(g)
    ctx.fill_preserve()
    # subtle crimson aura behind the mark
    rg = cairo.RadialGradient(size / 2, size * 0.56, 0, size / 2, size * 0.56, w * 0.55)
    rg.add_color_stop_rgba(0, *rgb(CRIMSON, 0.30))
    rg.add_color_stop_rgba(1, *rgb(CRIMSON, 0.0))
    ctx.set_source(rg)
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
    draw_crown(ctx, size / 2, size / 2 + w * 0.01, w * 0.62, "color")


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
# 2. Plymouth boot theme (script module, iOS-style: black, mark, pill bar)
# ----------------------------------------------------------------------------
PLY_LOGO = 112       # logical crown width (px)
PLY_CANVAS = 144     # crown + room for the tracing glow
PLY_BLOOM = 320      # soft light pool behind the crown
PLY_BAR_W = 168
PLY_BAR_H = 4
PLY_FRAMES = 48
FPS = 50
INTRO_S = 1.8        # trace -> liquid fill -> sheen
SHEEN_FRAMES = 36    # idle shimmer (played every few seconds)


def _ease_io(x):
    x = min(1.0, max(0.0, x))
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def _ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def _seg(t, t0, t1):
    return min(1.0, max(0.0, (t - t0) / (t1 - t0)))


def crown_transform(ctx, cx, cy, size):
    x0, y0, x1, y1 = CROWN_BBOX
    k = size / (x1 - x0)
    ctx.translate(cx - (x0 + x1) / 2 * k, cy - (y0 + y1) / 2 * k)
    ctx.scale(k, k)


def crown_clip(ctx, cx, cy, size):
    ctx.save()
    crown_transform(ctx, cx, cy, size)
    ctx.new_path()
    crown_paths(ctx)
    ctx.restore()
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.clip()


def crown_outlines(cx, cy, size):
    """Flattened outline subpaths (body, gem, band) in device units, with lengths."""
    rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    c = cairo.Context(rs)
    c.set_tolerance(0.02)
    crown_transform(c, cx, cy, size)
    crown_paths(c)
    c.identity_matrix()
    subs, cur = [], None
    for kind, pts in c.copy_path_flat():
        if kind == cairo.PATH_MOVE_TO:
            cur = [pts]
            subs.append(cur)
        elif kind == cairo.PATH_LINE_TO:
            cur.append(pts)
        elif kind == cairo.PATH_CLOSE_PATH:
            cur.append(cur[0])
    out_ = []
    for sp in subs:
        L = sum(math.dist(sp[i], sp[i + 1]) for i in range(len(sp) - 1))
        if L > 0.5:  # drop the degenerate move-to cairo emits after close_path
            out_.append((sp, L))
    return out_


def _partial(ctx, pts, frac):
    """Draw the first `frac` of a polyline; returns the head point."""
    total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    want = total * frac
    ctx.move_to(*pts[0])
    acc = 0.0
    for i in range(len(pts) - 1):
        d = math.dist(pts[i], pts[i + 1])
        if acc + d >= want:
            r = (want - acc) / d if d else 0
            hx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r
            hy = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r
            ctx.line_to(hx, hy)
            return hx, hy
        ctx.line_to(*pts[i + 1])
        acc += d
    return pts[-1]


def render_ignition(ctx, size_px, scale, t, sheen=None):
    """One frame of the Ravana ignition sequence at time t (seconds).

    0.00-0.90  a light stroke traces the crown (comet head + glow)
    0.55-1.35  liquid crimson fills the crystal bottom-up, bright meniscus
    1.20-1.60  the outline dissolves into the solid crown
    1.25-1.75  a specular sheen sweeps across the facets
    `sheen` overrides the sheen position (0..1) for idle shimmer frames."""
    cx = cy = size_px / 2
    L = PLY_LOGO * scale
    p_trace = _ease_io(_seg(t, 0.0, 0.9))
    p_fill = _ease_out(_seg(t, 0.55, 1.35))
    a_line = 1 - _ease_io(_seg(t, 1.2, 1.6))
    a_head = 1 - _seg(t, 0.85, 1.05)
    x0, y0, x1, y1 = CROWN_BBOX
    k = L / (x1 - x0)
    top = cy - (y1 - y0) / 2 * k
    bot = cy + (y1 - y0) / 2 * k

    # liquid fill
    if p_fill > 0:
        level = bot - (bot - top + 2 * scale) * p_fill
        ctx.save()
        ctx.rectangle(0, level, size_px, size_px)
        ctx.clip()
        draw_crown(ctx, cx, cy, L, "color")
        ctx.restore()
        if p_fill < 1:
            ctx.save()
            crown_clip(ctx, cx, cy, L)
            g = cairo.LinearGradient(0, level, 0, level + 10 * scale)
            g.add_color_stop_rgba(0, 1, 0.86, 0.9, 0.55)
            g.add_color_stop_rgba(1, 1, 0.86, 0.9, 0.0)
            ctx.rectangle(0, level, size_px, 10 * scale)
            ctx.set_source(g)
            ctx.fill()
            ctx.rectangle(0, level - 0.75 * scale, size_px, 1.5 * scale)
            ctx.set_source_rgba(1, 1, 1, 0.95)
            ctx.fill()
            ctx.restore()

    # traced outline with glow
    if a_line > 0 and p_trace > 0:
        heads = []
        ctx.set_line_join(cairo.LINE_JOIN_MITER)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for width, col, alpha in ((7.0, (1.0, 0.25, 0.40), 0.10), (4.2, (1.0, 0.35, 0.48), 0.20),
                                  (2.4, (1.0, 0.55, 0.64), 0.45), (1.25, (1.0, 0.92, 0.94), 1.0)):
            heads = []
            for pts, _ in crown_outlines(cx, cy, L):
                ctx.new_path()
                heads.append(_partial(ctx, pts, p_trace))
                ctx.set_line_width(width * scale)
                ctx.set_source_rgba(*col, alpha * a_line)
                ctx.stroke()
        if a_head > 0 and p_trace < 1.0:
            for hx, hy in heads:
                rg = cairo.RadialGradient(hx, hy, 0, hx, hy, 9 * scale)
                rg.add_color_stop_rgba(0, 1, 1, 1, 0.95 * a_head)
                rg.add_color_stop_rgba(0.25, 1, 0.6, 0.7, 0.55 * a_head)
                rg.add_color_stop_rgba(1, 1, 0.2, 0.35, 0)
                ctx.arc(hx, hy, 9 * scale, 0, 2 * math.pi)
                ctx.set_source(rg)
                ctx.fill()

    # specular sheen
    sp = sheen if sheen is not None else (_seg(t, 1.25, 1.75) if 1.25 <= t <= 1.75 else None)
    if sp is not None and 0 < sp < 1:
        sp = _ease_io(sp)
        ctx.save()
        crown_clip(ctx, cx, cy, L)
        pos = cx - L + sp * 2 * L
        g = cairo.LinearGradient(pos - 0.28 * L, top, pos + 0.28 * L, bot - 0.3 * L)
        g.add_color_stop_rgba(0, 1, 1, 1, 0)
        g.add_color_stop_rgba(0.5, 1, 1, 1, 0.55)
        g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.rectangle(0, 0, size_px, size_px)
        ctx.set_source(g)
        ctx.fill()
        ctx.restore()


def bloom_opacity(t):
    """Opacity of the light pool behind the crown (intro), settles at 0.36."""
    if t < 0.6:
        return 0.0
    if t < 1.4:
        return 0.62 * _ease_out(_seg(t, 0.6, 1.4))
    return 0.36 + 0.26 * (1 - _ease_io(_seg(t, 1.4, INTRO_S)))


def render_bloom(ctx, size_px, scale):
    c = size_px / 2
    rg = cairo.RadialGradient(c, c + 4 * scale, 0, c, c + 4 * scale, size_px / 2)
    for off, a in ((0, 0.55), (0.25, 0.32), (0.5, 0.12), (0.75, 0.03), (1, 0)):
        rg.add_color_stop_rgba(off, *rgb(CRIMSON)[:3], a)
    ctx.rectangle(0, 0, size_px, size_px)
    ctx.set_source(rg)
    ctx.fill()


def gen_plymouth():
    d = os.path.join(USR, "plymouth", "themes", "ravana")
    if os.path.isdir(d):
        for f in os.listdir(d):
            if f.endswith(".png"):
                os.remove(os.path.join(d, f))
    for scale, sfx in ((1, ""), (2, "-2x")):
        cs = PLY_CANVAS * scale
        n_intro = int(INTRO_S * FPS)
        for i in range(n_intro + 1):
            s, ctx = surface(cs, cs)
            render_ignition(ctx, cs, scale, i / FPS)
            save_png(s, os.path.join(d, f"intro-{i:03d}{sfx}.png"))
        for i in range(SHEEN_FRAMES):
            s, ctx = surface(cs, cs)
            render_ignition(ctx, cs, scale, 99.0, sheen=(i + 1) / (SHEEN_FRAMES + 1))
            save_png(s, os.path.join(d, f"sheen-{i:02d}{sfx}.png"))
        bs = PLY_BLOOM * scale
        s, ctx = surface(bs, bs)
        render_bloom(ctx, bs, scale)
        save_png(s, os.path.join(d, f"bloom{sfx}.png"))

        bw, bh = PLY_BAR_W * scale, PLY_BAR_H * scale
        s, ctx = surface(bw, bh)
        pill(ctx, 0, 0, bw, bh)
        ctx.set_source_rgba(1, 1, 1, 0.16)
        ctx.fill()
        save_png(s, os.path.join(d, f"track{sfx}.png"))
        for i in range(PLY_FRAMES + 1):
            s, ctx = surface(bw, bh)
            fw = bh + (bw - bh) * i / PLY_FRAMES
            pill(ctx, 0, 0, fw, bh)
            ctx.set_source_rgba(1, 1, 1, 0.96)
            ctx.fill()
            save_png(s, os.path.join(d, f"fill-{i:02d}{sfx}.png"))

        # password field
        fw_, fh_ = 280 * scale, 40 * scale
        s, ctx = surface(fw_, fh_)
        smooth_rect(ctx, 0.5 * scale, 0.5 * scale, fw_ - scale, fh_ - scale, 12 * scale)
        ctx.set_source_rgba(1, 1, 1, 0.10)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.18)
        ctx.set_line_width(scale)
        ctx.stroke()
        save_png(s, os.path.join(d, f"field{sfx}.png"))
        bsz = 8 * scale
        s, ctx = surface(bsz, bsz)
        ctx.arc(bsz / 2, bsz / 2, bsz / 2, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 1)
        ctx.fill()
        save_png(s, os.path.join(d, f"bullet{sfx}.png"))
        # lock glyph
        lz = 18 * scale
        s, ctx = surface(lz, lz)
        k = scale
        smooth_rect(ctx, 3 * k, 8 * k, 12 * k, 9 * k, 2.5 * k)
        ctx.set_source_rgba(1, 1, 1, 0.9)
        ctx.fill()
        ctx.set_line_width(1.8 * k)
        ctx.arc(9 * k, 8 * k, 3.6 * k, math.pi, 0)
        ctx.move_to(5.4 * k, 8 * k)
        ctx.line_to(5.4 * k, 9 * k)
        ctx.move_to(12.6 * k, 8 * k)
        ctx.line_to(12.6 * k, 9 * k)
        ctx.stroke()
        save_png(s, os.path.join(d, f"lock{sfx}.png"))


# ----------------------------------------------------------------------------
# 3. Plasma login splash images (vector mark consumed by QML)
# ----------------------------------------------------------------------------
def gen_splash():
    d = os.path.join(USR, "plasma", "look-and-feel", "org.ravana.desktop", "contents", "splash", "images")
    if os.path.isdir(d):
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    p = out(d, "crown.svg")
    svg = cairo.SVGSurface(p, 256, 256)
    svg.set_document_unit(cairo.SVGUnit.PX)
    ctx = cairo.Context(svg)
    draw_crown(ctx, 128, 128, 256, "color")
    svg.finish()
    p = out(d, "crown-mask.svg")
    svg = cairo.SVGSurface(p, 256, 256)
    svg.set_document_unit(cairo.SVGUnit.PX)
    ctx = cairo.Context(svg)
    draw_crown(ctx, 128, 128, 256, "white")
    svg.finish()
    # soft bloom (smooth radial light; rendered at 2x of its 320px logical size)
    s, ctx = surface(PLY_BLOOM * 2, PLY_BLOOM * 2)
    render_bloom(ctx, PLY_BLOOM * 2, 2)
    save_png(s, os.path.join(d, "bloom.png"))
    # exact outline geometry for the QML trace animation (112 px crown box)
    lines = ["// Generated by tools/gen-ui-assets.py — crown outline paths for Splash.qml",
             ".pragma library", "var size = %d;" % PLY_LOGO, "var paths = ["]
    for pts, L in crown_outlines(PLY_LOGO / 2, PLY_LOGO / 2, PLY_LOGO):
        dpath = "M" + " L".join("%.2f %.2f" % pt for pt in pts) + " Z"
        lines.append('    { d: "%s", len: %.2f },' % (dpath, L))
    lines.append("];")
    with open(out(os.path.dirname(d), "crown.js"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


# ----------------------------------------------------------------------------
# 4. Wallpapers (layered glass ribbons, dithered gradients, no banding)
# ----------------------------------------------------------------------------
def ramp_alphas(steps, curve):
    """Per-layer alphas so `steps` stacked OVER fills reproduce curve(x) exactly.

    The last layer is opaque, so 8-bit rounding can never stall short of the
    target colour (which is what turns many faint layers muddy grey)."""
    out_, prev = [], 0.0
    for k in range(1, steps + 1):
        f = curve(k / steps)
        out_.append(1.0 if k == steps else (f - prev) / max(1e-6, 1 - prev))
        prev = f
    return out_


def ribbon(ctx, W, H, y0, amp, phase, thickness):
    """A sweeping smooth band built from cubic beziers across the canvas."""
    def edge(offset):
        pts = []
        for i in range(0, 5):
            x = -0.15 * W + i * 0.325 * W
            y = y0 + offset + amp * math.sin(phase + i * 1.15)
            pts.append((x, y))
        return pts
    top, bot = edge(0), edge(thickness)
    ctx.move_to(*top[0])
    for a_, b_ in zip(top, top[1:]):
        mx = (b_[0] - a_[0]) / 2
        ctx.curve_to(a_[0] + mx, a_[1], b_[0] - mx, b_[1], b_[0], b_[1])
    ctx.line_to(W * 1.2, H * 1.3)
    ctx.line_to(-W * 0.2, H * 1.3)
    ctx.close_path()
    return top


WALLPAPER_SIZES = [
    (1920, 1080), (2560, 1440), (3840, 2160), (5120, 2880),   # 16:9
    (1920, 1200), (2560, 1600), (2880, 1800),                 # 16:10 laptops
    (3440, 1440),                                             # 21:9 ultrawide
]


def gen_wallpaper(name, light=False, W=3840, H=2160):
    """Satin folds: each ribbon is lit at its crest and falls into shadow.

    Rendered in 32-bit float per channel, dithered, then quantised to 8-bit."""
    fs, ctx = surface(W, H, cairo.FORMAT_RGBA128F)
    if light:
        bg = cairo.LinearGradient(0, 0, 0, H)
        bg.add_color_stop_rgba(0, *rgb("#FCF8FA"))
        bg.add_color_stop_rgba(1, *rgb("#F1E7EE"))
        # (crest colour, trough colour)
        layers = [("#FFE3E9", "#F6C9D4"), ("#FFC4D0", "#EE9DB0"), ("#FF93A8", "#DD5F7C"),
                  ("#FF5F7F", "#C42A4E"), ("#F23A5E", "#9E1335")]
        glow = [("#FFD1DB", 0.8, 0.20, 0.10, 0.55), ("#E6DAFF", 0.9, 0.88, 0.05, 0.50)]
        shadow_a, rim_a = 0.12, 0.65
    else:
        bg = cairo.LinearGradient(0, 0, 0, H)
        bg.add_color_stop_rgba(0, *rgb("#060507"))
        bg.add_color_stop_rgba(1, *rgb("#020102"))
        layers = [("#3B0D20", "#0B0306"), ("#621230", "#0D0407"), ("#A0183A", "#110509"),
                  ("#DA2449", "#16060B"), ("#FF4468", "#1A060C")]
        glow = [("#5A0C26", 0.55, 0.25, 0.12, 0.55), ("#24154D", 0.70, 0.86, 0.04, 0.50)]
        shadow_a, rim_a = 0.55, 0.38
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(bg)
    ctx.fill()
    for col, a, fx, fy, rr in glow:
        rg = cairo.RadialGradient(W * fx, H * fy, 0, W * fx, H * fy, W * rr)
        rg.add_color_stop_rgba(0, *rgb(col, a))
        rg.add_color_stop_rgba(1, *rgb(col, 0))
        ctx.rectangle(0, 0, W, H)
        ctx.set_source(rg)
        ctx.fill()
    n = len(layers)
    for i, (c0, c1) in enumerate(layers):
        y0 = H * (0.34 + i * 0.098)
        amp = H * (0.10 - i * 0.010)
        phase = 0.9 + i * 0.55
        # soft cast shadow onto the fold behind: many hairline offsets = smooth blur
        steps = 48
        for k, a in enumerate(ramp_alphas(steps, lambda x: x * x)):
            # far (faint) offsets first, nearest offset last
            ctx.save()
            ctx.translate(0, -H * 0.030 * (steps - k) / steps)
            ribbon(ctx, W, H, y0, amp, phase, 0)
            ctx.set_source_rgba(0, 0, 0, shadow_a * a)
            ctx.fill()
            ctx.restore()
        # fold body: bright crest whose light decays with depth below the edge
        ribbon(ctx, W, H, y0, amp, phase, 0)
        ctx.set_source_rgba(*rgb(c0))
        ctx.fill()
        ctx.save()
        ribbon(ctx, W, H, y0, amp, phase, 0)
        ctx.clip()
        steps = 90
        depth = H * 0.16
        for k, a in enumerate(ramp_alphas(steps, lambda x: 1 - (1 - x) ** 2)):
            ctx.save()
            ctx.translate(0, depth * (k + 1) / steps)
            ribbon(ctx, W, H, y0, amp, phase, 0)
            ctx.set_source_rgba(*rgb(c1, a))
            ctx.fill()
            ctx.restore()
        ctx.restore()
        ribbon(ctx, W, H, y0, amp, phase, 0)
        # lateral key light from the upper left; falls off to the right
        side = cairo.LinearGradient(0, 0, W, 0)
        side.add_color_stop_rgba(0.0, 1, 1, 1, 0.06 if light else 0.05)
        side.add_color_stop_rgba(0.45, 1, 1, 1, 0.0)
        side.add_color_stop_rgba(1.0, *rgb("#3A0614" if light else "#120206", 0.12 if light else 0.40))
        ctx.set_source(side)
        ctx.fill()
        # crisp specular rim along the crest
        top = ribbon(ctx, W, H, y0, amp, phase, 0)
        ctx.new_path()
        ctx.move_to(*top[0])
        for a_, b_ in zip(top, top[1:]):
            mx = (b_[0] - a_[0]) / 2
            ctx.curve_to(a_[0] + mx, a_[1], b_[0] - mx, b_[1], b_[0], b_[1])
        rim = cairo.LinearGradient(0, 0, W, 0)
        ra = rim_a * (0.45 + 0.55 * i / (n - 1))
        rim.add_color_stop_rgba(0.0, 1, 1, 1, ra * 0.3)
        rim.add_color_stop_rgba(0.35, 1, 1, 1, ra)
        rim.add_color_stop_rgba(1.0, 1, 1, 1, ra * 0.15)
        ctx.set_source(rim)
        ctx.set_line_width(max(2, H / 1000))
        ctx.stroke()
    # gentle vignette
    vg = cairo.RadialGradient(W / 2, H * 0.45, H * 0.3, W / 2, H * 0.45, W * 0.75)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(1, 0, 0, 0, 0.10 if light else 0.45)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(vg)
    ctx.fill()
    dither(ctx, W, H)
    s = quantise(fs)
    del fs
    d = os.path.join(USR, "wallpapers", name, "contents")
    save_png(s, os.path.join(d, "images", f"{W}x{H}.png"))
    if (W, H) != (3840, 2160):
        return s
    # thumbnail
    thumb_w, thumb_h = 400, 225
    t, tctx = surface(thumb_w, thumb_h)
    tctx.scale(thumb_w / W, thumb_h / H)
    tctx.set_source_surface(s)
    tctx.get_source().set_filter(cairo.FILTER_BEST)
    tctx.paint()
    save_png(t, os.path.join(d, "screenshot.png"))
    return s


# ----------------------------------------------------------------------------
# 5. Bootloader splash (GRUB / ISOLINUX, 640x480) and Calamares artwork
# ----------------------------------------------------------------------------
def gen_boot_and_installer(wall):
    # GRUB / isolinux: black, mark top-centre, menu sits underneath
    s, ctx = surface(640, 480)
    ctx.set_source_rgba(*rgb(INK))
    ctx.paint()
    draw_crown(ctx, 320, 120, 84, "color")
    save_png(s, os.path.join(USR, "ravana", "boot-splash.png"))
    # 1x1 transparent watermark kept for compatibility
    s, ctx = surface(1, 1)
    save_png(s, os.path.join(USR, "ravana", "plymouth-watermark.png"))

    # Calamares welcome (457x300)
    W, H = 457, 300
    s, ctx = surface(W, H)
    smooth_rect(ctx, 0, 0, W, H, 22)
    ctx.clip()
    ctx.scale(W / 3840 * 2.2, H / 2160 * 2.2)
    ctx.set_source_surface(wall, -3840 * 0.35, -2160 * 0.25)
    ctx.get_source().set_filter(cairo.FILTER_BEST)
    ctx.paint()
    ctx.identity_matrix()
    ctx.reset_clip()
    draw_crown(ctx, W / 2, H / 2 - 6, 120, "white")
    save_png(s, os.path.join(USR, "ravana", "calamares", "welcome.png"))

    # Calamares slide (800x480) — cover full canvas edge-to-edge
    W, H = 800, 480
    s, ctx = surface(W, H)
    ctx.set_source_rgba(*rgb("#0B0B0D"))
    ctx.paint()
    ctx.save()
    sc = max(W / 3840, H / 2160)
    ctx.scale(sc, sc)
    ctx.set_source_surface(wall, (W / sc - 3840) / 2, (H / sc - 2160) / 2)
    ctx.get_source().set_filter(cairo.FILTER_BEST)
    ctx.paint_with_alpha(0.92)
    ctx.restore()
    draw_crown(ctx, W / 2, 150, 104, "color")
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    fo = cairo.FontOptions()
    fo.set_antialias(cairo.ANTIALIAS_GRAY)
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    ctx.set_font_options(fo)
    for text, size, y, a in (("Welcome to Ravana OS", 34, 262, 1.0),
                             ("Fast. Focused. Beautifully engineered for developers.", 16, 300, 0.7)):
        ctx.set_font_size(size)
        ext = ctx.text_extents(text)
        ctx.move_to(W / 2 - ext.width / 2 - ext.x_bearing, y)
        ctx.set_source_rgba(1, 1, 1, a)
        ctx.show_text(text)
        ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    save_png(s, os.path.join(USR, "ravana", "calamares", "slide1.png"))


# ----------------------------------------------------------------------------
# 6. Plasma desktop theme "ravana": glass surfaces with smooth corners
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


def tasks_svg(R=10):
    """Squircle-rounded glass task items for the Plasma dock & panel."""
    s_ = 0.6
    p = min((1 + s_) * R, 1e9)
    B = int(math.ceil(p))
    C = 16
    F = 2 * B + C
    order = {"topright": 0, "bottomright": 1, "bottomleft": 2, "topleft": 3}
    inner = {"topleft": (B, B), "topright": (B + C, B), "bottomright": (B + C, B + C),
             "bottomleft": (B, B + C)}
    cells = {
        "topleft": (0, 0, B, B), "top": (B, 0, C, B), "topright": (B + C, 0, B, B),
        "left": (0, B, B, C), "center": (B, B, C, C), "right": (B + C, B, B, C),
        "bottomleft": (0, B + C, B, B), "bottom": (B, B + C, C, B),
        "bottomright": (B + C, B + C, B, B),
    }

    def corner_fill(name):
        def fn(c):
            Cc, u, v = rect_corners(0, 0, F, F)[order[name]]
            c.move_to(*inner[name])
            c.line_to(Cc[0] - B * u[0], Cc[1] - B * u[1])
            _corner(c, Cc, u, v, R, s_, F / 2, move=False)
            c.line_to(Cc[0] + B * v[0], Cc[1] + B * v[1])
            c.close_path()
        return _svg_path_from_cairo(fn)

    states = [
        ("normal", "#ffffff", 0.0, None),
        ("minimized", "#ffffff", 0.03, None),
        ("hover", "#ffffff", 0.12, None),
        ("focus", "#ffffff", 0.17, CRIMSON),
        ("attention", CRIMSON, 0.34, CRIMSON_HI),
    ]
    els = ['<rect id="hint-stretch-borders" x="0" y="0" width="2" height="2" fill="none"/>']
    ox_base = 10
    for idx, (prefix, fill_hex, alpha, accent) in enumerate(states):
        ox = ox_base + idx * (F + 24)
        oy = 10
        for name, (x, y, w, h) in cells.items():
            g = [f'<g id="{prefix}-{name}">']
            if name in order:
                g.append(f'<rect x="{ox + x}" y="{oy + y}" width="{w}" height="{h}" fill="#000" fill-opacity="0"/>')
                g.append(f'<path transform="translate({ox},{oy})" d="{corner_fill(name)}" fill="{fill_hex}" fill-opacity="{alpha}"/>')
            else:
                g.append(f'<rect x="{ox + x}" y="{oy + y}" width="{w}" height="{h}" fill="{fill_hex}" fill-opacity="{alpha}"/>')
                if accent and name == "bottom":
                    g.append(f'<rect x="{ox + x}" y="{oy + F - 2}" width="{w}" height="2" fill="{accent}" fill-opacity="0.95"/>')
            g.append('</g>')
            els.append("".join(g))
        # Margins per prefix
        for edge, mx, my, mw, mh in (
            ("top", ox, oy + F + 6, 4, 4),
            ("bottom", ox + 8, oy + F + 6, 4, 4),
            ("left", ox + 16, oy + F + 6, 6, 4),
            ("right", ox + 26, oy + F + 6, 6, 4),
        ):
            els.append(f'<rect id="{prefix}-hint-{edge}-margin" x="{mx}" y="{my}" width="{mw}" height="{mh}" fill="none"/>')
    total_w = ox_base + len(states) * (F + 24) + 20
    total_h = F + 40
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
            f'viewBox="0 0 {total_w} {total_h}">{"".join(els)}</svg>\n')


def prefixed_ninepatch_svg(R, states, margins=(6, 6, 8, 8), smoothing=0.35, extra_els=None):
    """Build a multi-state 9-patch SVG (buttons, lineedits, viewitems, scrollbars).

    `states` is a list of (prefix, fill_hex, fill_alpha, border_hex, border_alpha).
    """
    p = min((1 + smoothing) * R, 1e9)
    B = int(math.ceil(p))
    C = 16
    F = 2 * B + C
    order = {"topright": 0, "bottomright": 1, "bottomleft": 2, "topleft": 3}
    inner = {"topleft": (B, B), "topright": (B + C, B), "bottomright": (B + C, B + C),
             "bottomleft": (B, B + C)}
    cells = {
        "topleft": (0, 0, B, B), "top": (B, 0, C, B), "topright": (B + C, 0, B, B),
        "left": (0, B, B, C), "center": (B, B, C, C), "right": (B + C, B, B, C),
        "bottomleft": (0, B + C, B, B), "bottom": (B, B + C, C, B),
        "bottomright": (B + C, B + C, B, B),
    }

    def subpath(c, name, inset, ox, oy):
        Cc0, u, v = rect_corners(ox, oy, F, F)[order[name]]
        Cc, _, _ = rect_corners(ox + inset, oy + inset, F - 2 * inset, F - 2 * inset)[order[name]]
        ix, iy = inner[name]
        c.move_to(ox + ix, oy + iy)
        if inset > 0:
            c.line_to(Cc0[0] - B * u[0], Cc0[1] - B * u[1])
        c.line_to(Cc[0] - (B - inset) * u[0], Cc[1] - (B - inset) * u[1])
        _corner(c, Cc, u, v, max(1.0, R - inset), smoothing, F / 2 - inset, move=False)
        c.line_to(Cc[0] + (B - inset) * v[0], Cc[1] + (B - inset) * v[1])
        if inset > 0:
            c.line_to(Cc0[0] + B * v[0], Cc0[1] + B * v[1])
        c.close_path()

    els = ['<rect id="hint-stretch-borders" x="0" y="0" width="2" height="2" fill="none"/>']
    if extra_els:
        els.extend(extra_els)
    edge_band = {"top": (B, 0, C, 1), "bottom": (B, F - 1, C, 1),
                 "left": (0, B, 1, C), "right": (F - 1, B, 1, C)}
    ox_base = 10
    mt, mb, ml, mr = margins
    for idx, (prefix, fill_hex, f_alpha, rim_hex, r_alpha) in enumerate(states):
        ox = ox_base + idx * (F + 24)
        oy = 10
        for name, (x, y, w, h) in cells.items():
            g = [f'<g id="{prefix}-{name}">']
            if name in order:
                d_fill = _svg_path_from_cairo(lambda c, n=name, x0=ox, y0=oy: subpath(c, n, 0.0, x0, y0))
                g.append(f'<path d="{d_fill}" fill="{fill_hex}" fill-opacity="{f_alpha}"/>')
                if r_alpha > 0:
                    def band_fn(c, n=name, x0=ox, y0=oy):
                        subpath(c, n, 0.0, x0, y0)
                        subpath(c, n, 1.0, x0, y0)
                    d_rim = _svg_path_from_cairo(band_fn)
                    g.append(f'<path d="{d_rim}" fill="{rim_hex}" fill-opacity="{r_alpha}" fill-rule="evenodd"/>')
            else:
                g.append(f'<rect x="{ox + x}" y="{oy + y}" width="{w}" height="{h}" fill="{fill_hex}" fill-opacity="{f_alpha}"/>')
                if r_alpha > 0 and name in edge_band:
                    bx, by, bw, bh = edge_band[name]
                    g.append(f'<rect x="{ox + bx}" y="{oy + by}" width="{bw}" height="{bh}" fill="{rim_hex}" fill-opacity="{r_alpha}"/>')
            g.append('</g>')
            els.append("".join(g))
        for edge, mx, my, mw, mh in (
            ("top", ox, oy + F + 6, 4, mt),
            ("bottom", ox + 8, oy + F + 6, 4, mb),
            ("left", ox + 16, oy + F + 6, ml, 4),
            ("right", ox + 28, oy + F + 6, mr, 4),
        ):
            els.append(f'<rect id="{prefix}-hint-{edge}-margin" x="{mx}" y="{my}" width="{mw}" height="{mh}" fill="none"/>')
    total_w = ox_base + len(states) * (F + 24) + 20
    total_h = F + 40
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
            f'viewBox="0 0 {total_w} {total_h}">{"".join(els)}</svg>\n')


def switch_svg():
    """Ravana crimson/obsidian Plasma 6 Switch matching Breeze SVG IDs."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="140" height="80" viewBox="0 0 140 80">
  <defs>
    <linearGradient id="swOn" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{CRIMSON}"/><stop offset="1" stop-color="{CRIMSON_HI}"/>
    </linearGradient>
  </defs>
  <rect id="hint-stretch-borders" x="0" y="0" width="2" height="2" fill="none"/>
  <rect id="hint-bar-size" x="4" y="4" width="38" height="20" fill="none"/>
  <g id="inactive-left"><path d="M 10,0 A 10,10 0 0 0 0,10 A 10,10 0 0 0 10,20 Z" fill="#181922"/><path d="M 10,0.5 A 9.5,9.5 0 0 0 0.5,10 A 9.5,9.5 0 0 0 10,19.5" fill="none" stroke="#32364A" stroke-width="1"/></g>
  <g id="inactive-center"><rect x="10" y="0" width="18" height="20" fill="#181922"/><rect x="10" y="0" width="18" height="1" fill="#32364A"/><rect x="10" y="19" width="18" height="1" fill="#32364A"/></g>
  <g id="inactive-right"><path d="M 28,0 A 10,10 0 0 1 38,10 A 10,10 0 0 1 28,20 Z" fill="#181922"/><path d="M 28,0.5 A 9.5,9.5 0 0 1 37.5,10 A 9.5,9.5 0 0 1 28,19.5" fill="none" stroke="#32364A" stroke-width="1"/></g>
  <g id="active-left"><path d="M 10,26 A 10,10 0 0 0 0,36 A 10,10 0 0 0 10,46 Z" fill="{CRIMSON}"/></g>
  <g id="active-center"><rect x="10" y="26" width="18" height="20" fill="url(#swOn)"/></g>
  <g id="active-right"><path d="M 28,26 A 10,10 0 0 1 38,36 A 10,10 0 0 1 28,46 Z" fill="{CRIMSON_HI}"/></g>
  <g id="handle"><circle cx="64" cy="14" r="8.5" fill="#F5F5F7"/><circle cx="64" cy="14" r="8.5" fill="none" stroke="#0B0C10" stroke-opacity="0.25"/></g>
  <g id="handle-hover"><circle cx="90" cy="14" r="9.5" fill="#FFFFFF"/><circle cx="90" cy="14" r="9.5" fill="none" stroke="{CRIMSON_HI}" stroke-opacity="0.65" stroke-width="1.5"/></g>
  <g id="handle-pressed"><circle cx="116" cy="14" r="8.5" fill="#FFFFFF"/><circle cx="116" cy="14" r="8.5" fill="none" stroke="{CRIMSON}" stroke-width="2"/></g>
  <g id="handle-focus"><circle cx="64" cy="42" r="9.5" fill="#FFFFFF"/><circle cx="64" cy="42" r="9.5" fill="none" stroke="{CRIMSON}" stroke-width="1.8"/></g>
  <g id="handle-shadow"><circle cx="90" cy="42" r="10.5" fill="#000" fill-opacity="0.28"/></g>
</svg>
"""


def slider_svg():
    """Ravana crimson/obsidian Plasma 6 Slider handles & groove matching Breeze IDs."""
    handles = "".join(
        f'<g id="{name}"><circle cx="{x}" cy="{y}" r="8" fill="{CRIMSON if "focus" in name or "hover" in name else "#F5F5F7"}" stroke="#0B0C10" stroke-width="1.5"/>'
        f'<circle cx="{x}" cy="{y}" r="3" fill="{TEXT if "focus" in name or "hover" in name else CRIMSON}"/></g>'
        for name, x, y in (
            ("horizontal-slider-handle", 16, 16),
            ("horizontal-slider-hover", 40, 16),
            ("horizontal-slider-focus", 64, 16),
            ("vertical-slider-handle", 16, 44),
            ("vertical-slider-hover", 40, 44),
            ("vertical-slider-focus", 64, 44),
        )
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="120" height="80" viewBox="0 0 120 80">
  <rect id="hint-handle-size" x="84" y="8" width="18" height="18" fill="none"/>
  <rect id="hint-tile-center" x="0" y="0" width="2" height="2" fill="none"/>
  <g id="horizontal-slider-shadow"><circle cx="88" cy="44" r="9.5" fill="#000" fill-opacity="0.30"/></g>
  <g id="vertical-slider-shadow"><circle cx="108" cy="44" r="9.5" fill="#000" fill-opacity="0.30"/></g>
  {handles}
  <g id="groove-center"><rect x="16" y="64" width="16" height="4" rx="2" fill="#232533"/></g>
  <g id="groove-highlight-center"><rect x="40" y="64" width="16" height="4" rx="2" fill="{CRIMSON}"/></g>
</svg>
"""


def tabbar_svg():
    """Minimal crimson active-tab accent bars for Plasma 6 TabBar."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="160" height="80" viewBox="0 0 160 80">
  <rect id="hint-stretch-borders" x="0" y="0" width="2" height="2" fill="none"/>
  <g id="north-active-tab-center"><rect x="10" y="10" width="20" height="12" fill="{CRIMSON}" fill-opacity="0.16"/></g>
  <g id="north-active-tab-bottom"><rect x="10" y="22" width="20" height="2.5" fill="{CRIMSON}"/></g>
  <g id="north-active-tab-hint-top-margin"><rect x="10" y="10" width="2" height="6" fill="none"/></g>
  <g id="north-active-tab-hint-bottom-margin"><rect x="14" y="10" width="2" height="6" fill="none"/></g>
  <g id="north-active-tab-hint-left-margin"><rect x="10" y="28" width="10" height="2" fill="none"/></g>
  <g id="north-active-tab-hint-right-margin"><rect x="10" y="32" width="10" height="2" fill="none"/></g>
  <g id="south-active-tab-center"><rect x="50" y="10" width="20" height="12" fill="{CRIMSON}" fill-opacity="0.16"/></g>
  <g id="south-active-tab-top"><rect x="50" y="7.5" width="20" height="2.5" fill="{CRIMSON}"/></g>
  <g id="south-active-tab-hint-top-margin"><rect x="50" y="10" width="2" height="6" fill="none"/></g>
  <g id="south-active-tab-hint-bottom-margin"><rect x="54" y="10" width="2" height="6" fill="none"/></g>
  <g id="south-active-tab-hint-left-margin"><rect x="50" y="28" width="10" height="2" fill="none"/></g>
  <g id="south-active-tab-hint-right-margin"><rect x="50" y="32" width="10" height="2" fill="none"/></g>
</svg>
"""


def gen_desktoptheme():
    root = os.path.join(USR, "plasma", "desktoptheme", "ravana")
    if os.path.isdir(root):
        shutil.rmtree(root)
    specs = {
        # file: (radius, margins t,b,l,r, shadow params). 2*ceil(1.25*11) = 28 < 32px top bar height.
        "widgets/panel-background.svgz": dict(R=11, smoothing=0.25, margins=(4, 4, 7, 7),
                                              shadow_size=6, shadow_dy=2, shadow_opacity=0.22),
        "dialogs/background.svgz": dict(R=14, smoothing=0.35, margins=(10, 10, 10, 10),
                                        shadow_size=20, shadow_dy=6, shadow_opacity=0.45),
        "widgets/background.svgz": dict(R=14, smoothing=0.35, margins=(10, 10, 10, 10),
                                        shadow_size=18, shadow_dy=5, shadow_opacity=0.40),
        "widgets/translucentbackground.svgz": dict(R=14, smoothing=0.35, margins=(10, 10, 10, 10),
                                                   shadow_size=16, shadow_dy=4, shadow_opacity=0.35),
        "widgets/tooltip.svgz": dict(R=9, smoothing=0.35, margins=(6, 6, 8, 8),
                                     shadow_size=10, shadow_dy=2, shadow_opacity=0.32),
    }
    variants = {"": 0.88, "translucent/": 0.68, "opaque/": 1.0, "solid/": 1.0}
    button_svg = prefixed_ninepatch_svg(
        8,
        [
            ("normal", "#1D1E28", 0.94, "#313447", 0.9),
            ("hover", "#262837", 0.96, "#4A4E69", 1.0),
            ("pressed", CRIMSON, 0.28, CRIMSON, 0.95),
            ("focus", "#1D1E28", 0.96, CRIMSON_HI, 0.95),
            ("toolbutton-hover", "#FFFFFF", 0.09, "#FFFFFF", 0.14),
            ("toolbutton-pressed", CRIMSON, 0.24, CRIMSON_HI, 0.85),
            ("toolbutton-focus", "#FFFFFF", 0.06, CRIMSON, 0.9),
        ],
        margins=(6, 6, 12, 12),
    )
    lineedit_svg = prefixed_ninepatch_svg(
        8,
        [
            ("base", "#0B0C10", 0.96, "#2B2E40", 0.95),
            ("hover", "#0E1016", 0.98, "#3F445E", 1.0),
            ("focus", "#0B0C10", 1.0, CRIMSON, 0.95),
        ],
        margins=(5, 5, 9, 9),
    )
    viewitem_svg = prefixed_ninepatch_svg(
        8,
        [
            ("normal", "#000000", 0.0, "#000000", 0.0),
            ("hover", "#FFFFFF", 0.07, "#FFFFFF", 0.08),
            ("selected", CRIMSON, 0.22, CRIMSON_HI, 0.60),
            ("selected+hover", CRIMSON, 0.30, CRIMSON_HI, 0.80),
        ],
        margins=(5, 5, 8, 8),
    )
    scrollbar_svg = prefixed_ninepatch_svg(
        3,
        [
            ("background-vertical", "#000000", 0.0, "#000000", 0.0),
            ("background-horizontal", "#000000", 0.0, "#000000", 0.0),
            ("slider", "#F5F5F7", 0.20, "#FFFFFF", 0.05),
            ("mouseover-slider", CRIMSON, 0.78, CRIMSON_HI, 0.9),
            ("sunken-slider", CRIMSON_HI, 0.92, CRIMSON_HI, 1.0),
        ],
        margins=(1, 1, 1, 1),
        smoothing=0.2,
    )
    sw_svg = switch_svg()
    sl_svg = slider_svg()
    tb_svg = tabbar_svg()
    for prefix, alpha in variants.items():
        for f, kw in specs.items():
            eff_alpha = 0.68 if f == "widgets/translucentbackground.svgz" and prefix == "" else alpha
            write_svgz(os.path.join(root, prefix + f), frame_svg(alpha=eff_alpha, **kw))
        write_svgz(os.path.join(root, prefix + "widgets/tasks.svgz"), tasks_svg())
        write_svgz(os.path.join(root, prefix + "widgets/button.svgz"), button_svg)
        write_svgz(os.path.join(root, prefix + "widgets/lineedit.svgz"), lineedit_svg)
        write_svgz(os.path.join(root, prefix + "widgets/viewitem.svgz"), viewitem_svg)
        write_svgz(os.path.join(root, prefix + "widgets/listitem.svgz"), viewitem_svg)
        write_svgz(os.path.join(root, prefix + "widgets/scrollbar.svgz"), scrollbar_svg)
        write_svgz(os.path.join(root, prefix + "widgets/switch.svgz"), sw_svg)
        write_svgz(os.path.join(root, prefix + "widgets/slider.svgz"), sl_svg)
        write_svgz(os.path.join(root, prefix + "widgets/tabbar.svgz"), tb_svg)
    colors_src = os.path.join(USR, "color-schemes", "RavanaDark.colors")
    if os.path.isfile(colors_src):
        shutil.copyfile(colors_src, out(root, "colors"))
    meta = """{
    "KPlugin": {
        "Authors": [{ "Name": "Ravana OS" }],
        "Category": "",
        "Description": "Ravana glass: frosted surfaces, continuous-curvature corners, hairline highlights",
        "EnabledByDefault": true,
        "Id": "ravana",
        "License": "GPL-2.0-or-later",
        "Name": "Ravana Glass",
        "Version": "1.0",
        "Website": "https://github.com/akilaisadev/ravana-os"
    },
    "X-Plasma-API": "5.0",
    "X-Plasma-API-Minimum-Version": "6.0"
}
"""
    with open(out(root, "metadata.json"), "w") as fh:
        fh.write(meta)
    with open(out(root, "plasmarc"), "w") as fh:
        fh.write("[Settings]\nFallbackTheme=breeze-dark\n\n"
                 "[ContrastEffect]\nenabled=true\ncontrast=0.25\nintensity=0.55\nsaturation=1.8\n\n"
                 "[AdaptiveTransparency]\nenabled=true\n")


# ----------------------------------------------------------------------------
def main():
    steps = sys.argv[1:] or ["icons", "plymouth", "splash", "wallpaper", "theme"]
    if "icons" in steps:
        gen_icons(); print("icons ok")
    if "plymouth" in steps:
        gen_plymouth(); print("plymouth ok")
    if "splash" in steps:
        gen_splash(); print("splash ok")
    if "wallpaper" in steps:
        # Native renders for every common panel so Plasma never rescales
        # (rescaling is what makes stock wallpapers look soft).
        for name, light in (("Ravana", False), ("RavanaLight", True)):
            img_dir = os.path.join(USR, "wallpapers", name, "contents", "images")
            if os.path.isdir(img_dir):
                shutil.rmtree(img_dir)
            for W, H in WALLPAPER_SIZES:
                surf = gen_wallpaper(name, light=light, W=W, H=H)
                if (W, H) == (3840, 2160) and not light:
                    wall = surf
                print("  %s %dx%d" % (name, W, H), flush=True)
        gen_boot_and_installer(wall)
        print("wallpapers + boot + installer ok")
    if "theme" in steps:
        gen_desktoptheme(); print("desktop theme ok")


if __name__ == "__main__":
    main()
