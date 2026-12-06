#!/usr/bin/env python3
"""Draw entry.png: the world news of Saturday 5 December 2026 in one picture.

Run with Pillow installed (development only -- the entry itself only copies the
PNG this script produces):

    python3 tools/render.py

Output: entry.png (1024x1024) next to the repository root, plus preview_300.png
for checking how the picture reads at thumbnail size.

Composition: a full-bleed editorial illustration of the lead story -- the
contested Strait of Hormuz, after Iran's foreign minister told the Doha Forum
the war with the United States could "go out of control at any moment" -- under
a red date plate, with four accent-coloured chips along the foot for the day's
other stories. Everything is drawn from primitives; no photographs or outside
artwork are used.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ----------------------------------------------------------------------------
# geometry
# ----------------------------------------------------------------------------

W = H = 1024          # final canvas
SS = 2                # supersampling factor for drawing

BAR_H = 92            # red date plate
ART_TOP = BAR_H
ART_BOT = 720         # lead illustration ends here
CHIPS_TOP = ART_BOT

FONT_DIR = Path("/usr/share/fonts/truetype/sand-box/google")
ANTON = FONT_DIR / "Anton" / "Anton-Regular.ttf"
SOURCE = FONT_DIR / "Source Sans 3" / "SourceSans3-VariableFont_wght.ttf"

# ----------------------------------------------------------------------------
# palette
# ----------------------------------------------------------------------------

RED_PLATE = (198, 22, 28)
INK = (9, 10, 14)
CHIP_BG = (22, 24, 31)
WHITE = (255, 255, 255)

AMBER = (255, 190, 92)        # lead story accent
CRIMSON = (233, 62, 58)       # Ukraine
STEEL = (140, 183, 222)       # United States
ORANGE = (255, 138, 36)       # China
GOLD = (245, 201, 58)         # Venezuela

RNG = random.Random(20261205)


# ----------------------------------------------------------------------------
# small drawing helpers (all coordinates in final-canvas units)
# ----------------------------------------------------------------------------


class Pen:
    """ImageDraw wrapper that scales design units up to the supersampled grid."""

    def __init__(self, img: Image.Image, ox: float = 0.0, oy: float = 0.0):
        self.img = img
        self.d = ImageDraw.Draw(img, "RGBA")
        self.ox = ox
        self.oy = oy

    def p(self, xy):
        return [((x + self.ox) * SS, (y + self.oy) * SS) for x, y in xy]

    def box(self, x0, y0, x1, y1):
        a, b = self.p([(x0, y0), (x1, y1)])
        return [a, b]

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1, radius=0):
        bb = self.box(x0, y0, x1, y1)
        if radius:
            self.d.rounded_rectangle(bb, radius=radius * SS, fill=fill,
                                     outline=outline, width=int(width * SS))
        else:
            self.d.rectangle(bb, fill=fill, outline=outline, width=int(width * SS))

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        self.d.ellipse(self.box(x0, y0, x1, y1), fill=fill, outline=outline,
                       width=int(width * SS))

    def circle(self, cx, cy, r, **kw):
        self.ellipse(cx - r, cy - r, cx + r, cy + r, **kw)

    def poly(self, pts, fill=None, outline=None, width=1):
        self.d.polygon(self.p(pts), fill=fill, outline=outline, width=int(width * SS))

    def line(self, pts, fill=None, width=1, joint="curve"):
        self.d.line(self.p(pts), fill=fill, width=max(1, int(width * SS)), joint=joint)

    def text(self, x, y, s, font, fill=WHITE, anchor="la", spacing=0.0):
        if spacing:
            total = self.measure(s, font) + spacing * max(0, len(s) - 1)
            cx = {"l": x, "m": x - total / 2, "r": x - total}[anchor[0]]
            per = "l" + anchor[1]
            for ch in s:
                self.d.text(self.p([(cx, y)])[0], ch, font=font, fill=fill,
                            anchor=per)
                cx += self.d.textlength(ch, font=font) / SS + spacing
            return
        self.d.text(self.p([(x, y)])[0], s, font=font, fill=fill, anchor=anchor)

    def spaced_width(self, s, font, spacing):
        return self.measure(s, font) + spacing * max(0, len(s) - 1)

    def measure(self, s, font):
        return self.d.textlength(s, font=font) / SS


def font_anton(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(ANTON), int(round(size * SS)))


def font_sans(size: float, weight: int = 600) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(SOURCE), int(round(size * SS)))
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(lerp(c1[i], c2[i], t))) for i in range(3))


def ramp(stops, t):
    """Piecewise colour ramp. stops = [(pos, colour), ...] sorted by pos."""
    t = max(0.0, min(1.0, t))
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        if t <= p1:
            span = max(1e-6, p1 - p0)
            return mix(c0, c1, (t - p0) / span)
    return stops[-1][1]


def vgradient(pen: Pen, x0, y0, x1, y1, stops):
    """Horizontal scan-line vertical gradient, drawn in design units."""
    h = y1 - y0
    step = 1.0 / SS
    n = int(h * SS)
    for i in range(n):
        y = y0 + i * step
        pen.rect(x0, y, x1, y + step * 1.02, fill=ramp(stops, i / max(1, n - 1)))


# ----------------------------------------------------------------------------
# lead illustration: the Strait of Hormuz at dusk
# ----------------------------------------------------------------------------

SKY = [
    (0.00, (10, 15, 44)),
    (0.26, (38, 22, 70)),
    (0.50, (96, 30, 70)),
    (0.70, (166, 56, 50)),
    (0.86, (221, 106, 42)),
    (1.00, (250, 192, 110)),
]

SEA = [
    (0.00, (116, 72, 50)),
    (0.10, (58, 54, 60)),
    (0.35, (24, 34, 50)),
    (0.70, (12, 18, 31)),
    (1.00, (6, 9, 16)),
]


def draw_cloud_streak(pen, cx, cy, w, h, dark, lit):
    """A long lenticular dusk cloud with a lit underside."""
    pen.ellipse(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, fill=dark)
    pen.ellipse(cx - w / 2 * 0.72, cy + h * 0.10, cx + w / 2 * 0.86,
                cy + h / 2 * 1.05, fill=lit)


def draw_tanker(pen, x, base, length, scale, body, deck_light=None, detail=True):
    """Laden tanker in profile, stern (superstructure) to the left."""
    hull_h = 18.0 * scale
    bow = x + length
    pts = [
        (x + 3 * scale, base - hull_h),
        (bow - 14 * scale, base - hull_h),
        (bow, base - hull_h * 0.72),
        (bow - 2 * scale, base - hull_h * 0.18),
        (bow - 7 * scale, base),
        (x + 5 * scale, base),
    ]
    pen.poly(pts, fill=body)
    # deck line
    pen.rect(x + 3 * scale, base - hull_h - 2.4 * scale, bow - 10 * scale,
             base - hull_h, fill=body)
    if not detail:
        return
    # stern superstructure: stepped block + funnel + mast
    sx = x + 6 * scale
    sw = 20 * scale
    pen.rect(sx, base - hull_h - 22 * scale, sx + sw, base - hull_h - 2 * scale,
             fill=body)
    pen.rect(sx + 2 * scale, base - hull_h - 29 * scale, sx + sw - 4 * scale,
             base - hull_h - 22 * scale, fill=body)
    pen.rect(sx + sw * 0.30, base - hull_h - 36 * scale, sx + sw * 0.72,
             base - hull_h - 29 * scale, fill=body)          # funnel
    pen.line([(sx + sw * 0.5, base - hull_h - 36 * scale),
              (sx + sw * 0.5, base - hull_h - 52 * scale)], fill=body,
             width=max(1, 1.6 * scale))
    pen.line([(sx + sw * 0.18, base - hull_h - 23 * scale),
              (sx + sw * 0.86, base - hull_h - 23 * scale)], fill=body,
             width=max(1, 1.4 * scale))                       # bridge wing
    # deck furniture: manifold kingpost amidships + derrick posts
    for i in range(6):
        px = x + (0.30 + i * 0.105) * length
        pen.line([(px, base - hull_h - 2 * scale),
                  (px, base - hull_h - 11 * scale)], fill=body,
                 width=max(1, 1.5 * scale))
    mid = x + 0.56 * length
    pen.rect(mid - 11 * scale, base - hull_h - 13 * scale, mid + 11 * scale,
             base - hull_h - 2 * scale, fill=body)            # cargo manifold
    pen.line([(mid, base - hull_h - 13 * scale), (mid, base - hull_h - 28 * scale)],
             fill=body, width=max(1, 2.4 * scale))
    # bow mast
    pen.line([(bow - 18 * scale, base - hull_h - 2 * scale),
              (bow - 18 * scale, base - hull_h - 22 * scale)], fill=body,
             width=max(1, 1.8 * scale))
    if deck_light:
        for i in range(5):
            px = x + (0.22 + i * 0.14) * length
            pen.rect(px, base - hull_h - 4.0 * scale, px + 1.6 * scale,
                     base - hull_h - 2.4 * scale, fill=deck_light)


def draw_destroyer(pen, x, base, length, s, body):
    """Warship in profile, bow to the left, standing off the tanker lane."""
    L = length
    pen.poly([(x, base - 26 * s), (x + 16 * s, base - 13 * s),
              (x + L, base - 13 * s), (x + L - 9 * s, base), (x + 20 * s, base),
              (x + 6 * s, base - 9 * s)], fill=body)
    # forward gun turret
    pen.poly([(x + 30 * s, base - 12 * s), (x + 48 * s, base - 12 * s),
              (x + 48 * s, base - 20 * s), (x + 34 * s, base - 20 * s)], fill=body)
    pen.line([(x + 48 * s, base - 17 * s), (x + 62 * s, base - 17 * s)],
             fill=body, width=max(1, 2.0 * s))
    # bridge block, stepped
    pen.rect(x + 56 * s, base - 30 * s, x + 92 * s, base - 12 * s, fill=body)
    pen.rect(x + 62 * s, base - 40 * s, x + 86 * s, base - 30 * s, fill=body)
    # lattice mast with radar arrays
    mx = x + 76 * s
    pen.line([(mx, base - 40 * s), (mx + 4 * s, base - 84 * s)], fill=body,
             width=max(1, 3.0 * s))
    for dy, half in ((-52, 13), (-64, 10), (-74, 7)):
        pen.line([(mx - half * s, base + dy * s), (mx + half * s, base + dy * s)],
                 fill=body, width=max(1, 2.2 * s))
    pen.circle(mx + 4 * s, base - 88 * s, 4.5 * s, fill=body)
    # funnel + aft hangar + helipad rail
    pen.poly([(x + 104 * s, base - 12 * s), (x + 126 * s, base - 12 * s),
              (x + 122 * s, base - 34 * s), (x + 108 * s, base - 34 * s)],
             fill=body)
    pen.rect(x + 134 * s, base - 24 * s, x + 176 * s, base - 12 * s, fill=body)
    pen.line([(x + 180 * s, base - 14 * s), (x + L - 6 * s, base - 14 * s)],
             fill=body, width=max(1, 1.6 * s))
    # bow wave
    pen.line([(x - 22 * s, base + 3 * s), (x + 6 * s, base - 1 * s),
              (x + 40 * s, base + 2 * s)], fill=(198, 160, 140, 170),
             width=max(1, 2.2 * s))


def draw_lead(w: int, h: int) -> Image.Image:
    img = Image.new("RGB", (w * SS, h * SS), (0, 0, 0))
    pen = Pen(img)
    hz = h * 0.445                      # horizon

    vgradient(pen, 0, 0, w, hz, SKY)
    sun_x, sun_r = w * 0.215, 60.0

    # sun glow, then the disc half sunk in haze
    glow = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    gp = Pen(glow)
    for i in range(26):
        t = i / 25.0
        gp.circle(sun_x, hz - 6, sun_r + t * 300,
                  fill=(255, 176, 96, int(round(30 * (1 - t) ** 2.1))))
    glow = glow.filter(ImageFilter.GaussianBlur(10 * SS))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"), (0, 0))
    pen = Pen(img)
    pen.circle(sun_x, hz - 6, sun_r, fill=(255, 226, 170))
    pen.circle(sun_x, hz - 6, sun_r * 0.72, fill=(255, 243, 214))

    # dusk cloud streaks
    for cx, cy, cw, ch, t in (
        (w * 0.22, h * 0.04, 540, 26, 0.0),
        (w * 0.70, h * 0.07, 470, 22, 0.0),
        (w * 0.14, h * 0.12, 660, 32, 0.1),
        (w * 0.78, h * 0.17, 560, 26, 0.25),
        (w * 0.34, h * 0.21, 740, 24, 0.45),
        (w * 0.86, h * 0.27, 440, 20, 0.65),
        (w * 0.26, h * 0.30, 620, 18, 0.75),
        (w * 0.60, h * 0.355, 900, 16, 0.92),
    ):
        draw_cloud_streak(pen, cx, cy, cw, ch,
                          mix((26, 20, 48), (120, 48, 52), t),
                          mix((78, 40, 72), (236, 140, 78), t))

    # haze band hugging the horizon
    for i in range(30):
        t = i / 29.0
        pen.rect(0, hz - 46 + i * 1.6, w, hz - 44 + i * 1.6,
                 fill=(255, 170, 104, int(round(8 + 46 * t))))

    # headlands framing the narrows
    pen.poly([(-10, hz + 2), (-10, hz - 44), (30, hz - 52), (66, hz - 30),
              (104, hz - 38), (134, hz - 18), (158, hz + 2)],
             fill=(13, 12, 22))
    pen.poly([(w + 10, hz + 2), (w + 10, hz - 70), (986, hz - 78), (944, hz - 44),
              (902, hz - 52), (864, hz - 28), (830, hz - 14), (806, hz + 2)],
             fill=(11, 11, 20))
    pen.line([(-10, hz - 44), (30, hz - 52), (66, hz - 30), (104, hz - 38),
              (134, hz - 18)], fill=(116, 60, 58), width=2)
    pen.line([(w + 10, hz - 70), (986, hz - 78), (944, hz - 44), (902, hz - 52),
              (864, hz - 28), (830, hz - 14)], fill=(104, 54, 52), width=2)

    # sea
    vgradient(pen, 0, hz, w, h, SEA)

    # sun glitter column: broken horizontal dashes widening toward the viewer
    for i in range(130):
        t = i / 129.0
        y = hz + 2 + (h - hz) * (t ** 1.35)
        spread = 26 + 250 * t ** 1.2
        n = 1 + int(5 * t)
        for _ in range(n):
            cx = sun_x + RNG.uniform(-spread, spread)
            ln = RNG.uniform(6, 20 + 90 * t)
            th = 1.0 + 3.4 * t
            fall = max(0.0, 1.0 - abs(cx - sun_x) / (spread + 40))
            a = int(round(210 * fall * (1 - t * 0.72)))
            if a <= 3:
                continue
            col = mix((255, 214, 150), (236, 122, 70), t)
            pen.rect(cx - ln / 2, y, cx + ln / 2, y + th, fill=col + (a,))

    # cross-swell: faint horizontal strokes over the whole sea
    for i in range(90):
        t = i / 89.0
        y = hz + 4 + (h - hz) * (t ** 1.4)
        x0 = RNG.uniform(-60, w - 120)
        ln = RNG.uniform(70, 300) * (0.5 + t)
        pen.rect(x0, y, x0 + ln, y + 1.0 + 2.2 * t,
                 fill=(118, 132, 158, int(round(26 + 34 * (1 - t)))))

    # the tanker queue held up in the strait, receding into the haze
    draw_tanker(pen, 648, hz + 2, 78, 0.32, (20, 18, 28), detail=False)
    draw_tanker(pen, 560, hz + 6, 96, 0.40, (17, 16, 25), detail=False)
    draw_tanker(pen, 28, hz + 4, 70, 0.30, (19, 18, 27), detail=False)

    # the warship standing off them, to the right
    draw_destroyer(pen, 700, hz + 30, 290, 1.38, (8, 9, 15))

    # hero tanker, stopped broadside across the lane
    draw_tanker(pen, 110, hz + 56, 520, 2.00, (7, 8, 13),
                deck_light=(255, 214, 158))

    # reflections under the hulls
    for x0, x1, y, a in ((110, 630, hz + 58, 135), (700, 990, hz + 32, 95)):
        for i in range(18):
            t = i / 17.0
            pen.rect(x0 + RNG.uniform(0, 44), y + 2 + i * 2.8,
                     x1 - RNG.uniform(0, 44), y + 3.6 + i * 2.8,
                     fill=(0, 0, 0, int(round(a * (1 - t)))))

    # fast patrol boat crossing the foreground
    bx, by = 236, hz + 132
    pen.poly([(bx, by), (bx + 76, by - 6), (bx + 84, by - 19), (bx + 28, by - 21),
              (bx + 14, by - 8)], fill=(6, 7, 12))
    pen.line([(bx + 36, by - 21), (bx + 36, by - 44)], fill=(6, 7, 12), width=3.2)
    pen.line([(bx - 64, by + 7), (bx + 6, by + 1)], fill=(186, 158, 148, 180),
             width=3.4)

    # edge vignette
    vig = Image.new("L", (w * SS, h * SS), 0)
    vd = ImageDraw.Draw(vig)
    m = 150 * SS
    vd.rectangle([m, m, w * SS - m, h * SS - m], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120 * SS // 2))
    dark = Image.new("RGB", (w * SS, h * SS), (4, 5, 10))
    img = Image.composite(img, Image.blend(img, dark, 0.34), vig)
    return img


# ----------------------------------------------------------------------------
# pictograms for the four supporting stories
# ----------------------------------------------------------------------------


def pg_kyiv(pen, w, h, accent):
    """Missiles falling on a city skyline for the fifth day."""
    base = h * 0.90
    sky = Image.new("RGB", (1, 1))
    # impact flash behind the skyline
    for i in range(16):
        t = i / 15.0
        pen.circle(w * 0.70, base - 4, 18 + t * 86,
                   fill=(255, 150, 70, int(round(34 * (1 - t) ** 1.6))))
    blocks = [(0.03, 0.40, 0.11), (0.14, 0.62, 0.15), (0.30, 0.30, 0.10),
              (0.56, 0.52, 0.13), (0.70, 0.34, 0.10), (0.82, 0.66, 0.16)]
    for x, hh, ww in blocks:
        pen.rect(w * x, base - h * hh, w * (x + ww), base, fill=(236, 240, 247))
        for r in range(int(h * hh / (h * 0.085))):
            yy = base - h * hh + 7 + r * h * 0.085
            if yy < base - 6:
                pen.rect(w * x + 4, yy, w * (x + ww) - 4, yy + h * 0.030,
                         fill=(26, 28, 36))
    # a domed church between the blocks
    cx = w * 0.455
    pen.rect(cx - w * 0.055, base - h * 0.42, cx + w * 0.055, base,
             fill=(236, 240, 247))
    pen.ellipse(cx - w * 0.055, base - h * 0.56, cx + w * 0.055, base - h * 0.34,
                fill=(236, 240, 247))
    pen.line([(cx, base - h * 0.52), (cx, base - h * 0.68)], fill=(236, 240, 247),
             width=3.2)
    pen.rect(cx - w * 0.020, base - h * 0.655, cx + w * 0.020, base - h * 0.635,
             fill=(236, 240, 247))
    # three missile trails coming in from the upper right
    for i, (tx, ty, ln) in enumerate(((0.74, 0.05, 0.34), (0.90, 0.20, 0.26),
                                      (0.58, 0.00, 0.22))):
        x0, y0 = w * tx, h * ty
        x1, y1 = x0 - w * ln * 0.70, y0 + h * ln * 1.55
        pen.line([(x0, y0), (x1, y1)], fill=accent + (235,), width=5.0 - i * 0.9)
        pen.circle(x1, y1, 5.4 - i * 1.2, fill=(255, 236, 198))
    pen.rect(0, base, w, h, fill=(12, 13, 18))
    del sky


def pg_firing_squad(pen, w, h, accent):
    """Rifles levelled at a target: the firing squad at Fort Hood."""
    cx, cy = w * 0.77, h * 0.50
    for i in range(10):
        t = i / 9.0
        pen.circle(cx, cy, 52 + t * 56, fill=accent + (int(round(16 * (1 - t))),))
    for r, col in ((50, (236, 241, 248)), (38, (26, 29, 37)), (27, (236, 241, 248)),
                   (15, (26, 29, 37))):
        pen.circle(cx, cy, r, fill=col)
    pen.circle(cx, cy, 7, fill=accent)
    for dx, dy in ((-9, -6), (5, -11), (10, 7), (-4, 10)):
        pen.circle(cx + dx, cy + dy, 3.4, fill=(12, 13, 18))

    # three rifles levelled from the left
    # one rifle, levelled at the target
    steel = (223, 231, 243)
    x, y = w * 0.02, h * 0.50
    pen.rect(x + 60, y - 6, x + 112, y + 3, fill=steel)                  # barrel
    pen.rect(x + 78, y - 14, x + 100, y - 6, fill=steel)                 # sight rail
    pen.rect(x + 26, y - 14, x + 66, y + 12, fill=steel)                 # receiver
    pen.poly([(x - 4, y + 30), (x + 26, y - 12), (x + 26, y + 14),
              (x + 10, y + 32)], fill=steel)                             # stock
    pen.poly([(x + 32, y + 12), (x + 52, y + 12), (x + 46, y + 36),
              (x + 28, y + 36)], fill=steel)                             # grip
    pen.poly([(x + 54, y + 10), (x + 70, y + 10), (x + 76, y + 38),
              (x + 60, y + 38)], fill=steel)                             # magazine
    pen.circle(x + 118, y - 1.5, 8.0, fill=(255, 240, 200))              # flash
    pen.poly([(x + 114, y - 10), (x + 142, y - 2), (x + 114, y + 7)],
             fill=(255, 226, 160, 210))


def pg_tunnel_fire(pen, w, h, accent):
    """Flames and smoke pouring from a road-tunnel portal."""
    base = h * 0.94
    # concrete hillside face, with strata
    pen.rect(0, 0, w, base, fill=(104, 108, 120))
    for i in range(6):
        y = h * 0.14 * i + 6
        pen.line([(0, y), (w, y + 7)], fill=(86, 90, 101), width=3)
    # the arched mouth cut into it
    px0, px1 = w * 0.26, w * 0.74
    arch_r = (px1 - px0) / 2.0
    spring = h * 0.26 + arch_r
    pen.rect(px0, spring, px1, base, fill=(10, 11, 15))
    pen.ellipse(px0, spring - arch_r, px1, spring + arch_r, fill=(10, 11, 15))
    pen.rect(px0 - 7, spring, px0, base, fill=(198, 204, 218))
    pen.rect(px1, spring, px1 + 7, base, fill=(198, 204, 218))
    pen.ellipse(px0 - 7, spring - arch_r - 7, px1 + 7, spring + arch_r + 7,
                outline=(198, 204, 218), width=7)
    # fire filling the mouth
    ix0, ix1 = px0 + 7, px1 - 7
    for i in range(20):
        t = i / 19.0
        pen.ellipse(lerp(ix0, w * 0.5, t * 0.82), lerp(base - 6, h * 0.24, t * 0.92),
                    lerp(ix1, w * 0.5, t * 0.82), base,
                    fill=ramp([(0.0, (128, 26, 8)), (0.5, (240, 112, 22)),
                               (1.0, (255, 232, 160))], t) + (225,))
    for fx, fh, fw2 in ((0.38, 0.40, 0.07), (0.50, 0.60, 0.09), (0.62, 0.44, 0.07)):
        x = w * fx
        pen.poly([(x - w * fw2, base), (x, base - h * fh), (x + w * fw2, base)],
                 fill=accent + (235,))
        pen.poly([(x - w * fw2 * 0.4, base), (x, base - h * fh * 0.66),
                  (x + w * fw2 * 0.4, base)], fill=(255, 244, 204, 240))
    # the truck, stopped in the mouth, black against the fire
    tx = w * 0.31
    pen.rect(tx, base - h * 0.32, tx + w * 0.12, base - 8, fill=(8, 9, 13))
    pen.rect(tx + w * 0.12, base - h * 0.23, tx + w * 0.38, base - 8,
             fill=(8, 9, 13))
    for wx in (tx + w * 0.045, tx + w * 0.21, tx + w * 0.33):
        pen.circle(wx, base - 8, 7.5, fill=(8, 9, 13))
    # black smoke boiling up out of the portal
    for sx, sy, sr in ((0.50, 0.02, 24), (0.31, 0.05, 20), (0.69, 0.04, 19),
                       (0.14, 0.02, 15), (0.87, 0.01, 14)):
        pen.circle(w * sx, h * sy, sr, fill=(38, 38, 44, 248))
        pen.circle(w * sx - sr * 0.55, h * sy + sr * 0.35, sr * 0.68,
                   fill=(50, 50, 57, 240))
    pen.rect(0, base, w, h, fill=(12, 13, 18))


def pg_convoy(pen, w, h, accent):
    """Stones and bottles thrown at a car in a convoy."""
    base = h * 0.84
    # road
    pen.rect(0, base, w, h, fill=(12, 13, 18))
    pen.rect(0, base - 5, w, base, fill=(52, 54, 62))
    # second car behind, smaller
    def car(x, y, s, col):
        pen.rect(x, y - 22 * s, x + 118 * s, y, fill=col)
        pen.poly([(x + 20 * s, y - 22 * s), (x + 38 * s, y - 42 * s),
                  (x + 86 * s, y - 42 * s), (x + 100 * s, y - 22 * s)], fill=col)
        pen.circle(x + 28 * s, y, 11 * s, fill=(10, 11, 16))
        pen.circle(x + 92 * s, y, 11 * s, fill=(10, 11, 16))
        pen.circle(x + 28 * s, y, 4.6 * s, fill=col)
        pen.circle(x + 92 * s, y, 4.6 * s, fill=col)

    car(w * 0.04, base - 6, 0.62, (120, 126, 140))
    car(w * 0.30, base - 2, 1.0, (238, 242, 249))
    # windscreen crack starburst
    hx, hy = w * 0.30 + 118 * 0.86, base - 2 - 34
    for a in range(9):
        ang = a * (2 * math.pi / 9) + 0.3
        pen.line([(hx, hy), (hx + math.cos(ang) * 17, hy + math.sin(ang) * 13)],
                 fill=(40, 44, 54), width=2.2)
    pen.circle(hx, hy, 4.4, fill=(40, 44, 54))
    # stones and a bottle in flight, with motion streaks
    for sx, sy, sr in ((0.86, 0.22, 9), (0.74, 0.40, 7), (0.92, 0.52, 6),
                       (0.66, 0.16, 6)):
        x, y = w * sx, h * sy
        pen.line([(x + 46, y - 22), (x, y)], fill=accent + (170,), width=3.0)
        pen.circle(x, y, sr, fill=accent)
    bx, by = w * 0.56, h * 0.30
    pen.line([(bx + 52, by - 26), (bx + 10, by - 4)], fill=accent + (150,),
             width=3.0)
    pen.poly([(bx, by + 10), (bx - 2, by - 8), (bx + 8, by - 16), (bx + 20, by - 10),
              (bx + 16, by + 8)], fill=accent)
    pen.rect(bx + 14, by - 20, bx + 24, by - 12, fill=accent)


# ----------------------------------------------------------------------------
# text helpers
# ----------------------------------------------------------------------------


def fit_font(pen, lines, maker, size, max_w, min_size=10):
    """Shrink a font until the widest line fits max_w design units."""
    while size > min_size:
        f = maker(size)
        if max(pen.measure(s, f) for s in lines) <= max_w:
            return f, size
        size -= 1
    return maker(min_size), min_size


# ----------------------------------------------------------------------------
# page assembly
# ----------------------------------------------------------------------------

DATE_LINE = "SATURDAY 5 DECEMBER 2026"

LEAD_HEAD = ["IRAN WARNS WAR WITH US", "COULD GO OUT OF CONTROL"]
LEAD_KICK = "IRAN SETS TERMS TO REOPEN HORMUZ"

CHIPS = [
    (CRIMSON, pg_kyiv, ["RUSSIA POUNDS", "KYIV FOR A", "FIFTH DAY"]),
    (STEEL, pg_firing_squad, ["FIRING SQUAD", "EXECUTES FORT", "HOOD GUNMAN"]),
    (ORANGE, pg_tunnel_fire, ["CHINA TUNNEL", "FIRE KILLS 26"]),
    (GOLD, pg_convoy, ["STONES HIT", "MACHADO CONVOY", "IN VENEZUELA"]),
]


def build() -> Image.Image:
    img = Image.new("RGB", (W * SS, H * SS), INK)
    pen = Pen(img)

    # ---- lead illustration ----
    art = draw_lead(W, ART_BOT - ART_TOP)
    img.paste(art, (0, ART_TOP * SS))
    pen = Pen(img)

    # ---- red date plate ----
    pen.rect(0, 0, W, BAR_H, fill=RED_PLATE)
    f_date, _ = fit_font(pen, [DATE_LINE], font_anton, 62, W - 56 - 1.4 * len(DATE_LINE))
    pen.text(W / 2, BAR_H / 2 + 4, DATE_LINE, f_date, WHITE, anchor="mm",
             spacing=1.4)

    # ---- scrim under the headline ----
    scrim_h = 330
    scrim_top = ART_BOT - scrim_h
    for i in range(scrim_h * SS):
        t = i / float(scrim_h * SS - 1)
        y = scrim_top + i / SS
        pen.rect(0, y, W, y + 1.05 / SS, fill=(3, 4, 8, int(round(252 * t ** 1.75))))

    # ---- lead headline + single kicker ----
    f_head, hs = fit_font(pen, LEAD_HEAD, font_anton, 102, W - 56)
    f_kick, ks = fit_font(pen, [LEAD_KICK], lambda s: font_sans(s, 700), 48,
                          W - 70 - 0.6 * len(LEAD_KICK))
    kick_base = ART_BOT - 22
    lh = hs * 0.96
    base = kick_base - ks * 0.74 - 22 - lh * (len(LEAD_HEAD) - 1)
    for line in LEAD_HEAD:
        pen.text(28, base, line, f_head, WHITE, anchor="ls")
        base += lh
    pen.text(30, kick_base, LEAD_KICK, f_kick, AMBER, anchor="ls", spacing=0.6)

    # ---- chips ----
    margin, gutter = 18, 10
    cw = (W - 2 * margin - 3 * gutter) / 4.0
    top = CHIPS_TOP + 14
    bot = H - 16
    pen.rect(0, CHIPS_TOP, W, H, fill=INK)
    pen.rect(0, CHIPS_TOP, W, CHIPS_TOP + 3, fill=(44, 47, 58))

    all_lines = [line for _, _, lab in CHIPS for line in lab]
    f_lab, ls = fit_font(pen, all_lines, font_anton, 40, cw - 16)

    for i, (accent, pictogram, label) in enumerate(CHIPS):
        x0 = margin + i * (cw + gutter)
        x1 = x0 + cw
        pen.rect(x0, top, x1, bot, fill=CHIP_BG, radius=6)
        pen.rect(x0, top, x1, top + 9, fill=accent, radius=4)
        pen.rect(x0, top + 5, x1, top + 9, fill=accent)

        art_h = 128
        sub = Image.new("RGB", (int(cw) * SS, art_h * SS), CHIP_BG)
        pictogram(Pen(sub), int(cw), art_h, accent)
        img.paste(sub, (int(round(x0 * SS)), int(round((top + 9) * SS))))
        pen = Pen(img)

        ly = top + 9 + art_h + 14
        for line in label:
            pen.text(x0 + cw / 2, ly, line, f_lab, WHITE, anchor="ma")
            ly += ls * 1.0

    return img.resize((W, H), Image.LANCZOS)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    img = build()
    out = root / "entry.png"
    img.save(out, "PNG", optimize=True)
    img.resize((300, 300), Image.LANCZOS).save(root / "preview_300.png", "PNG")
    print(f"{out}: {img.size[0]}x{img.size[1]}, {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
