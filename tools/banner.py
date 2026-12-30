#!/usr/bin/env python3
"""Procedural pixel-art banner: Vitebsk embankment at four times of day.

Everything is drawn in code with Pillow (no generated or photographic pixels);
the four reference mood boards were used only as a guide for layout and colour.
Renders a 24-second seamless loop per phase at 12 fps, upscales x4 (nearest)
and encodes WebM/MP4 plus WebP posters into assets/banner/.

    python3 tools/banner.py            # full build
    python3 tools/banner.py --preview  # 1280x720 preview stills
"""
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw

W, H = 320, 180
SCALE = 4
FPS = 12
FRAMES = 96
LOOP_FRAMES = FRAMES * 3
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "banner")
PREVIEW = "/tmp/opencode/banner/preview"
TAU = 2 * math.pi

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def bayer(x, y):
    return (BAYER[y & 3][x & 3] + 0.5) / 16.0


def hash2(x, y, seed=0):
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) & 0xFFFF


def hrand(x, y, seed=0):
    return hash2(x, y, seed) / 65535.0


# ---------------------------------------------------------------------------
# Palettes, tuned against the four reference mood boards
# (bright saturated cyan days, pastel dawn, magenta-orange dusk, deep navy night)

PAL = {
    "day": dict(
        sky=[(0.0, "#0d93ef"), (0.22, "#15a3f9"), (0.55, "#1aaef8"), (0.82, "#34bcf5"), (1.0, "#6dd2f8")],
        cloud=("#7f9fdf", "#9cb6ec", "#c3dcf2", "#eef7f5", "#fffdee"),
        far_tree=("#083f47", "#0e5c49", "#1c7a47", "#3a9b3f", "#6ebb3a"),
        tree=("#06343f", "#0a4b41", "#12693c", "#2a8a34", "#55ae28", "#8fcd25"),
        conifer=("#06293d", "#0a3f42", "#0f5844", "#197347", "#2e904b"),
        trunk=("#5f3e2a", "#3a251d"),
        grass=("#115a38", "#1c7638", "#2e8a33", "#4fa32c", "#79bd25", "#a7d633"),
        flowers=("#fff8e6", "#ffe067", "#ff9fb0"),
        water=("#0a3980", "#0e5299", "#136db9", "#1983cb", "#35a7e0", "#9fe4fb"),
        spark="#bfeeff", refl=0.15, gain=1.0, wt=(2.20, 0.55, 0.82),
        cath=("#ffffff", "#fbfbf3", "#e4e9f1", "#bdcce6", "#899dd0"),
        cath_roof="#3d568a", cath_win=("#1b4a7a", "#4f93c2"), cath_lit=False,
        gold=("#fff9cc", "#ffe571", "#ffc320", "#de8c0e", "#98560a"),
        br=dict(deck_hi="#e46c4a", deck="#b9483c", deck_dk="#6e2b38", rail="#8b3a34", under="#2c1f33",
                arch_hi="#ffd65a", arch="#d48b32", arch_dk="#7c452a",
                pier_hi="#ffe45a", pier="#f6b22c", pier_sh="#cf8421", pier_dk="#8a551d"),
        stone=("#e3bfa8", "#a98a8c", "#6b5f7a", "#454463"),
        path=("#dcc1b0", "#bea197", "#9c7f82", "#f08066", "#ad585b"),
        wall=("#dcb6a0", "#a4858a", "#5e5878"),
        rail=("#f5dccd", "#7f7892"),
        iron=("#1b1d38", "#46506b"),
        lamp=("#d8e4ec", "#a8bccb", "#6f8598"), glow=None, glow_alpha=0.0,
        boat=("#d96046", "#383d58", "#1b1f38", "#ffffff", "#e9edf2", "#aab6d0", "#c9573e",
              "#1f4a6e", "#c07e46", "#8a5638", "#463540", "#f08a55"),
        bld=dict(
            white=("#ffffff", "#edf0f4", "#b7c1d9", "#8f4145"),
            grey=("#d9dfea", "#b6c1d4", "#8795b4", "#565a78"),
            cream=("#faf0df", "#dfcfbf", "#b9a59a", "#94564c"),
            red=("#ff7e58", "#e55440", "#a83238", "#74263a"),
            brick=("#d46a48", "#ac4c35", "#7d3130", "#1f4c5a"),
            teal=("#2e6d7c", "#215165", "#173b54", "#0f2a42"),
            blue=("#8d9be0", "#6677c4", "#4658a5", "#26336f"),
            win=("#214e73", "#3a7093", "#ffea9e", "#ffc05a"), lit=0.03,
            sign=("#2b52e8", "#eaf2ff", "#7ba5ff", "#4b7bff"),
        ),
    ),
    "dawn": dict(
        sky=[(0.0, "#8fcbf5"), (0.24, "#a4cff0"), (0.44, "#c3cae0"), (0.60, "#ecc3c1"),
             (0.76, "#ffc4a3"), (0.90, "#ffd0a8"), (1.0, "#ffe3bd")],
        cloud=("#796fbd", "#9887cc", "#c99bd8", "#f6b9c4", "#ffe4cf"),
        far_tree=("#1d3563", "#29457a", "#3d5c8c", "#5c7896", "#8f9c94"),
        tree=("#082b52", "#0e3b55", "#1b4d53", "#326350", "#5a8249", "#a6a83b"),
        conifer=("#0a2a50", "#123c55", "#1d5054", "#2f654f", "#4d7c50"),
        trunk=("#5d405b", "#392c50"),
        grass=("#1f534c", "#2f664c", "#467a4c", "#638848", "#879644", "#b8b03a"),
        flowers=("#fff0d8", "#ffd27a", "#ffc0c9"),
        water=("#1d2478", "#2c3598", "#3d45b8", "#5656c8", "#9a68bc", "#ffb0a0"),
        spark="#ffd2c0", refl=0.22, gain=0.97, wt=(1.50, 0.32, 0.42),
        cath=("#fff6e4", "#ffe3c0", "#f3c2b8", "#cd9bc4", "#8f72b4"),
        cath_roof="#4e4a8a", cath_win=("#3e4a8f", "#7f83c4"), cath_lit=False,
        gold=("#fff5c4", "#ffd875", "#f5a233", "#b96124", "#7a3b1c"),
        br=dict(deck_hi="#f08368", deck="#c95656", deck_dk="#7a3858", rail="#8c4058", under="#34204c",
                arch_hi="#ffd47c", arch="#e39a58", arch_dk="#8c4a52",
                pier_hi="#ffd95a", pier="#efad42", pier_sh="#bd7a42", pier_dk="#74424a"),
        stone=("#f0c6b2", "#b492ae", "#76629a", "#4c4480"),
        path=("#efc7a8", "#c99c9c", "#9a7a94", "#f08a6d", "#b05e6c"),
        wall=("#f2c2ac", "#b4899f", "#69588a"),
        rail=("#ffe6d8", "#8b7fb4"),
        iron=("#211f48", "#565288"),
        lamp=("#d8e4ec", "#a8bccb", "#6f8598"), glow=None, glow_alpha=0.0,
        boat=("#e88d72", "#4a3e68", "#27214c", "#fff0e2", "#e9ccd6", "#b096c4", "#b85e62",
              "#564584", "#c48766", "#8e5e62", "#46365f", "#f2a060"),
        bld=dict(
            white=("#fff0e2", "#ead3df", "#b6a5cf", "#8a4d5c"),
            grey=("#ddcfe8", "#bdaad4", "#8f81ba", "#5f5488"),
            cream=("#ffe2c6", "#e6c2ba", "#ba96bb", "#8c5e84"),
            red=("#f28a6e", "#cc666d", "#994878", "#6d3b6c"),
            brick=("#ca7060", "#a0506e", "#733b6c", "#21426e"),
            teal=("#3d6484", "#2f4f72", "#223c62", "#162b50"),
            blue=("#a397d8", "#8075be", "#6056a2", "#3d3780"),
            win=("#4e4f8b", "#6f66a8", "#ffe1a0", "#ffbb70"), lit=0.08,
            sign=("#6f5cc4", "#ffe2d6", "#b09ae8", "#ffb7a8"),
        ),
    ),
    "dusk": dict(
        sky=[(0.0, "#303a9a"), (0.20, "#4540a0"), (0.38, "#7e449a"), (0.50, "#b84788"),
             (0.60, "#e6586c"), (0.70, "#fb7360"), (0.80, "#ff9558"), (0.92, "#ffb866"), (1.0, "#ffd080")],
        cloud=("#3f3a92", "#624295", "#9a488c", "#e36a7c", "#ff9f70"),
        far_tree=("#1c295f", "#2a3973", "#3d4b7f", "#59627e", "#837878"),
        tree=("#04182f", "#0a2635", "#143534", "#254735", "#435c34", "#7f7a35"),
        conifer=("#071c33", "#0e2c3a", "#183d3e", "#285341", "#426a47"),
        trunk=("#412a4d", "#271d42"),
        grass=("#0f3438", "#1a443b", "#284f3c", "#3a5e3f", "#566b3f", "#8c7e3f"),
        flowers=("#ffd9c4", "#ffbf6a", "#f7a08d"),
        water=("#12134f", "#1e1f78", "#2c339a", "#3f45b2", "#8e4a9a", "#ff8a5c"),
        spark="#ffb562", refl=0.22, gain=0.98, wt=(1.45, 0.32, 0.40),
        cath=("#ffe5be", "#ffc98f", "#f8a377", "#d67e8a", "#8c5590"),
        cath_roof="#3c337a", cath_win=("#ffdd8a", "#ff9e42"), cath_lit=True,
        gold=("#fff0a8", "#ffc94c", "#f28a20", "#b24e16", "#74310f"),
        br=dict(deck_hi="#e65c40", deck="#b43c36", deck_dk="#4c1e38", rail="#7a2f42", under="#241538",
                arch_hi="#ffb04a", arch="#d9682c", arch_dk="#6a2c2b",
                pier_hi="#ffb33e", pier="#ee8529", pier_sh="#b15524", pier_dk="#6c2f2a"),
        stone=("#e8a385", "#a5749d", "#66508c", "#3e3274"),
        path=("#e19a88", "#b37687", "#7f577d", "#ee6d55", "#a33f51"),
        wall=("#e39c87", "#9f6789", "#533d77"),
        rail=("#f0ac9e", "#7b5b97"),
        iron=("#18183f", "#4d3f72"),
        lamp=("#fff4bc", "#ffca5e", "#c97d2c"), glow="#ff9a4a", glow_alpha=0.50,
        boat=("#f07a4e", "#3e2650", "#201638", "#ffe0ba", "#f2b088", "#b57395", "#963e4c",
              "#ffd27a", "#a85a40", "#733c46", "#361f43", "#ff9a4a"),
        bld=dict(
            white=("#ffd2a8", "#eba68a", "#b47696", "#8a3d4e"),
            grey=("#d9a4b8", "#a67aa4", "#78598e", "#4e3a7c"),
            cream=("#f8bd96", "#d28f94", "#966688", "#6a3d72"),
            red=("#ff6a44", "#c94640", "#913049", "#5d2144"),
            brick=("#cf5a42", "#9a3c47", "#6b2d4b", "#1f2c5e"),
            teal=("#55628f", "#414c7c", "#2e3765", "#1a2350"),
            blue=("#a382bd", "#7e60a2", "#5e4886", "#3d2f68"),
            win=("#3a2f6a", "#53417f", "#ffdd8d", "#ff9f50"), lit=0.44,
            sign=("#c33e72", "#ffe09a", "#ff8d7c", "#ffc45c"),
        ),
    ),
    "night": dict(
        sky=[(0.0, "#020c3b"), (0.24, "#041545"), (0.50, "#06224f"), (0.76, "#0a2f5a"), (1.0, "#12406f")],
        cloud=("#0b1548", "#192666", "#2c3a80", "#3e4f98", "#6274bd"),
        far_tree=("#071b43", "#0c2850", "#143660", "#1e446d", "#2b5776"),
        tree=("#030f1c", "#05201e", "#0a2c1f", "#123a20", "#1f4b21", "#365c2b"),
        conifer=("#05141f", "#081f24", "#0c2c29", "#143b30", "#22513a"),
        trunk=("#232651", "#13163b"),
        grass=("#03201d", "#082c1f", "#123a21", "#1d4621", "#2c541f", "#446520"),
        flowers=("#b9c6f2", "#ffe08a", "#dcb5f2"),
        water=("#030b36", "#041449", "#061f5b", "#0a2f6f", "#125090", "#4aa5d2"),
        spark="#f7d488", refl=0.20, gain=0.95, wt=(1.98, 0.55, 0.62),
        cath=("#d6d2e6", "#b2a8c2", "#958ca8", "#6e6b92", "#4c4c7c"),
        cath_roof="#27326a", cath_win=("#ffe089", "#ffad4d"), cath_lit=True,
        gold=("#ffeaa0", "#f6c95a", "#cc9235", "#8e5a22", "#583616"),
        br=dict(deck_hi="#805a68", deck="#4e3454", deck_dk="#241b45", rail="#2b2554", under="#0c1438",
                arch_hi="#bd8a50", arch="#74525c", arch_dk="#2c224e",
                pier_hi="#c88a32", pier="#9a642a", pier_sh="#67442c", pier_dk="#332b54"),
        stone=("#8274a0", "#5a5488", "#3a3a70", "#222556"),
        path=("#8f7b96", "#665c83", "#48446f", "#a2677b", "#5e4065"),
        wall=("#8d7f9f", "#5d5787", "#2c2e63"),
        rail=("#b8c3e8", "#4e5a94"),
        iron=("#0a0e32", "#374279"),
        lamp=("#fff6c8", "#ffd26e", "#c08636"), glow="#ffb85c", glow_alpha=0.56,
        boat=("#8c6a94", "#2e2a5c", "#14143c", "#dce2f8", "#b4b4d8", "#7775a6", "#7e4a6c",
              "#ffd88a", "#6e5670", "#4a3a5e", "#211f49", "#c8804e"),
        bld=dict(
            white=("#b8b6d6", "#8a8ab6", "#5d6094", "#3a365e"),
            grey=("#8f92ba", "#6d719d", "#4c5080", "#262c5c"),
            cream=("#a9a2c0", "#827c9f", "#5a5884", "#302e5e"),
            red=("#b2668e", "#834b79", "#563563", "#262654"),
            brick=("#9d587a", "#73406c", "#4a2f5c", "#122650"),
            teal=("#37507a", "#293f68", "#1c2d55", "#12203f"),
            blue=("#6672b2", "#4c5696", "#36407c", "#212a5c"),
            win=("#1d285a", "#2f3a70", "#ffe39a", "#ffb358"), lit=0.54,
            sign=("#1a2f7c", "#9ff1ff", "#3a8fe8", "#66d7ff"),
        ),
    ),
}

PHASES = ("dawn", "day", "dusk", "night")


def cpal(P, key):
    return [rgb(c) for c in P[key]]


# ---------------------------------------------------------------------------
# Geometry: river edge + promenade ribbon, water/grass/path masks

RIVER_EDGE = [(126, 119), (150, 122), (175, 125), (200, 128), (222, 131), (238, 133.5),
              (246, 137), (247, 141), (243, 145), (235, 149), (224, 154), (211, 159),
              (197, 165), (183, 171), (170, 176), (160, 180)]
PATH_WIDTH = [5, 5.5, 6, 6.5, 7, 7, 7, 6.5, 7, 8, 8.5, 9, 9, 9, 9, 9]
WALL_H = 3
WATER_TOP = 114


def bank_curve():
    pts, ws = RIVER_EDGE, PATH_WIDTH
    raw = []
    n = len(pts)
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
        for s in range(10):
            t = s / 10.0
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            raw.append((x, y, ws[i] + (ws[i + 1] - ws[i]) * t))
    raw.append((pts[-1][0], pts[-1][1], ws[-1]))
    out = []
    for i, (x, y, w) in enumerate(raw):
        a, b = raw[max(0, i - 1)], raw[min(len(raw) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1.0
        out.append((x, y, dy / ln, -dx / ln, w))
    return out


BANK = bank_curve()


def bank_at(t):
    f = clamp(t, 0, 1) * (len(BANK) - 1)
    i = min(int(f), len(BANK) - 2)
    k = f - i
    a, b = BANK[i], BANK[i + 1]
    return tuple(a[j] + (b[j] - a[j]) * k for j in range(5))


OUTER = [(x + nx * (w + 0.3), y + ny * (w + 0.3)) for x, y, nx, ny, w in BANK]
OUTER_EDGE = [(x, y) for x, y, *_ in BANK] + [(x + nx * w, y + ny * w) for x, y, nx, ny, w in BANK][::-1]
WATER_POLY = [(0, WATER_TOP), (127, WATER_TOP)] + [(x, y + WALL_H) for x, y, *_ in BANK] + [(0, 180)]
HILL_TOP = [(320, 110), (310, 101), (300, 92), (288, 83), (276, 79), (264, 79), (252, 82),
            (240, 88), (228, 93), (214, 96), (200, 94), (180, 91), (162, 94), (148, 100), (136, 106)]
GRASS_POLY = ([(OUTER[0][0], OUTER[0][1])] + [(136, 106), (148, 100), (162, 94), (180, 91), (200, 94),
              (214, 96), (228, 93), (240, 88), (252, 82), (264, 79), (276, 79), (288, 83), (300, 92),
              (310, 101), (320, 110), (320, 180), (320, 186)]
              + [tuple(p) for p in reversed(OUTER)])


def poly_mask(points):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(points, fill=255)
    return m


WATER_MASK = poly_mask(WATER_POLY)
WATER_PIXELS = [(x, y) for y in range(H) for x in range(W) if WATER_MASK.getpixel((x, y))]
GRASS_MASK = poly_mask(GRASS_POLY)
PATH_MASK = poly_mask(OUTER_EDGE)
WALL_MASK = poly_mask([(x, y) for x, y, *_ in BANK] + [(x, y + WALL_H) for x, y, *_ in BANK][::-1])
WALL_COLS = []
for _x in range(W):
    _ys = [_y for _y in range(H) if WALL_MASK.getpixel((_x, _y))]
    _start = None
    for _i, _y in enumerate(_ys):
        if _start is None:
            _start = _y
        if _i == len(_ys) - 1 or _ys[_i + 1] != _y + 1:
            WALL_COLS.append((_x, _start, _y))
            _start = None

GRASS_TOP = [H] * W
for _x in range(W):
    for _y in range(H):
        if GRASS_MASK.getpixel((_x, _y)):
            GRASS_TOP[_x] = _y
            break


def edge_point(t, extra):
    x, y, nx, ny, w = bank_at(t)
    return x + nx * (w + 0.3 + extra), y + ny * (w + 0.3 + extra)


# ---------------------------------------------------------------------------
# Pixel helpers

def put(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = (c[0], c[1], c[2], 255)


def hline(px, x0, x1, y, c):
    x0, x1, y = int(round(x0)), int(round(x1)), int(round(y))
    if 0 <= y < H:
        for x in range(max(0, x0), min(W - 1, x1) + 1):
            px[x, y] = (c[0], c[1], c[2], 255)


def vline(px, x, y0, y1, c):
    x, y0, y1 = int(round(x)), int(round(y0)), int(round(y1))
    if 0 <= x < W:
        for y in range(max(0, y0), min(H - 1, y1) + 1):
            px[x, y] = (c[0], c[1], c[2], 255)


def box(px, x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    for y in range(max(0, y0), min(H - 1, y1) + 1):
        for x in range(max(0, x0), min(W - 1, x1) + 1):
            px[x, y] = (c[0], c[1], c[2], 255)


def put_line(px, x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        put(px, x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def sample_stops(stops, t):
    t = clamp(t, 0.0, 1.0)
    for i in range(len(stops) - 1):
        a, b = stops[i], stops[i + 1]
        if t <= b[0]:
            k = (t - a[0]) / (b[0] - a[0] or 1.0)
            return mix(a[1], b[1], k)
    return stops[-1][1]


def dither_fill(img, stops, y0, y1, amount=1.0):
    stops = [(p, rgb(c)) for p, c in stops]
    px = img.load()
    for y in range(y0, y1):
        base = (y - y0) / max(1, (y1 - y0 - 1))
        for x in range(W):
            t = base + (bayer(x, y) - 0.5) / 10.0 * amount
            px[x, y] = sample_stops(stops, t)


# ---------------------------------------------------------------------------
# Sky, moon, stars, clouds

def draw_sky(P, phase):
    img = Image.new("RGB", (W, H), rgb(P["sky"][0][1]))
    dither_fill(img, P["sky"], 0, 132, amount=1.15)
    px = img.load()
    if phase == "night":
        cx, cy = 118, 24
        halo = (rgb("#2c4c92"), rgb("#1e3a7e"), rgb("#16306c"))
        for y in range(cy - 22, cy + 23):
            for x in range(cx - 22, cx + 23):
                dist = math.hypot(x - cx, y - cy) - 7
                if 0 < dist <= 16:
                    dens = (1 - dist / 16.0) ** 1.6
                    if bayer(x, y) < dens * 0.72:
                        px[x, y] = halo[min(2, int(dist / 16.0 * 3))]
        for y in range(cy - 8, cy + 9):
            for x in range(cx - 8, cx + 9):
                if (x - cx) ** 2 + (y - cy) ** 2 <= 7.4 ** 2 and \
                        (x - (cx + 3.2)) ** 2 + (y - (cy + 2.0)) ** 2 > 6.3 ** 2:
                    px[x, y] = rgb("#fff5c6") if (x - cx) ** 2 + (y - cy) ** 2 > 4.2 ** 2 else rgb("#fffbe4")
    return img


STARS = []
_r = random.Random(11)
for _ in range(112):
    _x, _y = _r.randint(0, W - 1), _r.randint(1, 92)
    if (_x - 118) ** 2 + (_y - 24) ** 2 < 15 ** 2:
        continue
    STARS.append((_x, _y, _r.choice((0, 0, 0, 1, 1, 1, 2, 2, 3)), _r.random() * TAU,
                  _r.choice((1, 1, 2, 2, 3)), _r.choice(("#dbe8ff", "#ffffff", "#fff2c0", "#bdefff"))))


def draw_stars(px, f):
    ph = TAU * f / FRAMES
    for x, y, base, ph0, k, hx in STARS:
        tw = 0.5 + 0.5 * math.sin(k * ph + ph0)
        level = base + int(round(tw * 1.5))
        if level <= 0:
            if tw > 0.45:
                px[x, y] = (46, 68, 128)
        elif level == 1:
            px[x, y] = (104, 128, 194)
        elif level == 2:
            px[x, y] = (164, 184, 234)
        elif level == 3:
            px[x, y] = rgb(hx)
        else:
            px[x, y] = (255, 250, 232)
            if x % 4 == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= x + dx < W and 0 <= y + dy < H and hrand(x + dx, y + dy, 5) < 0.6:
                        px[x + dx, y + dy] = (132, 160, 222)


CLOUDS = [
    # the huge cumulus towering over the right bank
    dict(discs=[(252, 35, 10, 6), (258, 30, 10, 8), (267, 26, 11, 9), (277, 23, 12, 11),
                (287, 27, 11, 9), (296, 32, 10, 7), (303, 38, 6, 4), (264, 39, 22, 6),
                (286, 39, 18, 5), (276, 43, 14, 2.5)],
         base=44, amp=3, ph=0.3),
    dict(discs=[(57, 41, 6, 4), (63, 36, 8, 7), (71, 34, 9, 7), (79, 35, 9, 7), (86, 40, 7, 5),
                (72, 44, 16, 2.5)], base=46, amp=2, ph=1.8),
    dict(discs=[(9, 55, 5, 3), (15, 52, 7, 5), (22, 53, 6, 4), (27, 57, 4, 3), (18, 58, 10, 2)],
         base=59, amp=2, ph=3.0),
    dict(discs=[(38, 57, 3, 2), (42, 55, 4, 3), (46, 57, 3, 2), (42, 59, 5, 1.5)], base=59, amp=1, ph=0.7),
    dict(discs=[(107, 49, 6, 4), (113, 45, 8, 6), (121, 43, 9, 7), (129, 45, 9, 6), (136, 50, 6, 4),
                (122, 54, 16, 2.5)], base=55, amp=3, ph=4.1),
    dict(discs=[(95, 66, 4, 3), (101, 62, 6, 5), (108, 63, 5, 4), (111, 66, 3, 2), (103, 68, 10, 2)],
         base=69, amp=2, ph=0.9),
    dict(discs=[(141, 66, 4, 3), (147, 63, 6, 5), (154, 64, 5, 4), (149, 68, 9, 2)], base=69, amp=2, ph=2.5),
    dict(discs=[(175, 47, 4, 3), (181, 44, 5, 4), (187, 46, 4, 3), (181, 49, 8, 2), (176, 49, 5, 2)],
         base=50, amp=2, ph=5.2),
]


def cloud_pixels(discs, base, dx):
    vals = {}
    for cx, cy, rx, ry in discs:
        cx += dx
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            if y > base or y < 0:
                continue
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if not (0 <= x < W):
                    continue
                q = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if q > 1.0:
                    continue
                # each puff is its own little sphere lit from the upper left
                local = 0.46 - 0.44 * ((y - cy) / ry) - 0.24 * ((x - cx) / rx) - 0.16 * q
                if local > vals.get((x, y), -9.0):
                    vals[(x, y)] = local
    if not vals:
        return vals

    # Close enclosed gaps where neighbouring puffs touch only diagonally or
    # leave a one-pixel pinch. The sky must never show through the body.
    xs = [p[0] for p in vals]
    ys = [p[1] for p in vals]
    x0, x1 = min(xs) - 1, max(xs) + 1
    y0, y1 = min(ys) - 1, max(ys) + 1
    occ = set(vals)
    outside = set()
    stack = []
    for x in range(x0, x1 + 1):
        for y in (y0, y1):
            if (x, y) not in occ and (x, y) not in outside:
                outside.add((x, y))
                stack.append((x, y))
    for y in range(y0, y1 + 1):
        for x in (x0, x1):
            if (x, y) not in occ and (x, y) not in outside:
                outside.add((x, y))
                stack.append((x, y))
    while stack:
        x, y = stack.pop()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if x0 <= nx <= x1 and y0 <= ny <= y1 and (nx, ny) not in occ and (nx, ny) not in outside:
                outside.add((nx, ny))
                stack.append((nx, ny))
    holes = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
             if (x, y) not in occ and (x, y) not in outside]
    while holes:
        filled = False
        for h in list(holes):
            x, y = h
            neigh = [vals[(x + dx, y + dy)]
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                                    (1, 1), (1, -1), (-1, 1), (-1, -1))
                     if (x + dx, y + dy) in vals]
            if neigh:
                vals[h] = sum(neigh) / len(neigh)
                holes.remove(h)
                filled = True
        if not filled:
            break
    return vals


def draw_clouds(px, P, f):
    pal = [rgb(c) for c in P["cloud"]]  # deep, shade, mid, light, highlight
    ph = TAU * f / FRAMES
    for ci, cl in enumerate(CLOUDS):
        dx = int(round(cl["amp"] * math.sin(ph + cl["ph"])))
        vals = cloud_pixels(cl["discs"], cl["base"], dx)
        if not vals:
            continue
        occ = set(vals)
        xs = [p[0] for p in occ]
        ys = [p[1] for p in occ]
        x0, x1 = min(xs) - 2, max(xs) + 2
        y0, y1 = min(ys) - 2, max(ys) + 2
        # lighting from the whole silhouette instead of each puff separately:
        # distance to the cloud edge gives a smooth top-left rim and underside
        inf = 99.0
        dist = {}
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                dist[(x, y)] = inf if (x, y) in occ else 0.0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if (x, y) not in occ:
                    continue
                d = dist[(x, y)]
                if x > x0:
                    d = min(d, dist[(x - 1, y)] + 1.0)
                if y > y0:
                    d = min(d, dist[(x, y - 1)] + 1.0)
                if x > x0 and y > y0:
                    d = min(d, dist[(x - 1, y - 1)] + 1.414)
                if x < x1 and y > y0:
                    d = min(d, dist[(x + 1, y - 1)] + 1.414)
                dist[(x, y)] = d
        for y in range(y1, y0 - 1, -1):
            for x in range(x1, x0 - 1, -1):
                if (x, y) not in occ:
                    continue
                d = dist[(x, y)]
                if x < x1:
                    d = min(d, dist[(x + 1, y)] + 1.0)
                if y < y1:
                    d = min(d, dist[(x, y + 1)] + 1.0)
                if x < x1 and y < y1:
                    d = min(d, dist[(x + 1, y + 1)] + 1.414)
                if x > x0 and y < y1:
                    d = min(d, dist[(x - 1, y + 1)] + 1.414)
                dist[(x, y)] = d
        for _ in range(2):
            nd = {}
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    ns = [dist[(x + ox, y + oy)]
                          for ox in (-1, 0, 1) for oy in (-1, 0, 1)
                          if x0 <= x + ox <= x1 and y0 <= y + oy <= y1]
                    nd[(x, y)] = sum(ns) / len(ns)
            dist = nd
        span = max(1, cl["base"] - y0)
        for x, y in occ:
            ny = (y - y0) / span
            gx = dist.get((x + 1, y), 0) - dist.get((x - 1, y), 0)
            gy = dist.get((x, y + 1), 0) - dist.get((x, y - 1), 0)
            v = 0.72 - 0.72 * ny + 0.10 * (gx + gy)
            if y >= cl["base"] - 1:
                v -= 0.30
            elif y >= cl["base"] - 3:
                v -= 0.10
            v += (hrand(x >> 1, y >> 1, ci * 17 + 3) - 0.5) * 0.14
            if v > 0.56:
                c = pal[4]
            elif v > 0.36:
                c = pal[3]
            elif v > 0.14:
                c = pal[2]
            elif v > -0.06:
                c = pal[1]
            else:
                c = pal[0]
            px[x, y] = c


# ---------------------------------------------------------------------------
# Foreground helpers: leafy blobs, lamps, glows

def blob(px, cx, cy, rx, ry, pal, seed, contrast=0.62, lift=0.0, edge_wobble=0.075):
    """Leafy canopy pixel blob, palette ordered deep..highlight."""
    n = len(pal)
    for y in range(max(0, int(cy - ry - 2)), min(H, int(cy + ry + 3))):
        for x in range(max(0, int(cx - rx - 2)), min(W, int(cx + rx + 3))):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            th = math.atan2(dy, dx)
            edge = 1.0 + edge_wobble * math.sin(5 * th + seed * 1.7) + 0.045 * math.sin(9 * th + seed * 2.3)
            d = math.hypot(dx, dy)
            if d > edge:
                continue
            nz = 0.60 * hrand(x >> 1, y >> 1, seed) + 0.40 * hrand(x >> 2, y >> 2, seed + 5)
            t = 0.50 - 0.34 * dx - 0.44 * dy + (nz - 0.5) * contrast + 0.10 * (1 - d) + lift
            idx = clamp(int(t * n), 0, n - 1)
            put(px, x, y, pal[idx])


def glow_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def add_glow(layer, cx, cy, radius, color, strength, power=1.7):
    """Soft circular light bloom composited over the finished foreground."""
    px = layer.load()
    r, g, b = color
    for y in range(max(0, int(cy - radius)), min(H, int(cy + radius) + 1)):
        for x in range(max(0, int(cx - radius)), min(W, int(cx + radius) + 1)):
            d = math.hypot(x - cx, y - cy) / radius
            if d >= 1:
                continue
            a = clamp((1 - d) ** power * strength * 0.62, 0, 0.70)
            if a <= 0.012:
                continue
            old = px[x, y]
            oa = old[3] / 255.0
            na = a + oa * (1 - a)
            px[x, y] = (int((r * a + old[0] * oa * (1 - a)) / na),
                        int((g * a + old[1] * oa * (1 - a)) / na),
                        int((b * a + old[2] * oa * (1 - a)) / na),
                        int(na * 255))


# ---------------------------------------------------------------------------
# City skyline behind the bridge (only the buildings visible in the references)

def draw_city(px, P, phase):
    b = P["bld"]
    wd, wd2, wl1, wl2 = [rgb(c) for c in b["win"]]

    def lit_win(seed_x, seed_y, lit_mul=1.0, dark_shift=0.0):
        if hrand(seed_x, seed_y, 19) < b["lit"] * lit_mul:
            return wl2 if hrand(seed_x, seed_y, 41) < 0.32 else wl1
        d = mix(wd, wd2, dark_shift)
        return d

    def face(x, y, w, h, pal, row_top=None):
        hi, mid, sh, roof = pal
        box(px, x, y, x + w - 1, y + h - 1, mid)
        vline(px, x, y, y + h - 1, hi)
        vline(px, x + w - 1, y, y + h - 1, sh)

    def house(x, top, w, key, seed, lit_mul=1.0, roof_rows=2, floors=None, lit_side=0):
        hi, mid, sh, roof = [rgb(c) for c in b[key]]
        base = 94
        h = base - top
        split = x + int(w * 0.64)
        # walls: sunlit front + shaded right face
        for y in range(top + roof_rows, base):
            for xx in range(x, x + w):
                if xx < split:
                    c = hi if xx == x else (mid if (xx - x) > w * 0.28 else mix(hi, mid, 0.55))
                else:
                    c = sh if xx < x + w - 1 else mix(sh, roof, 0.45)
                px[xx, y] = (*c, 255)
        # roof/cornice
        for rr in range(roof_rows):
            for xx in range(x, x + w + 1):
                c = roof
                if rr == 0:
                    c = mix(roof, (255, 255, 255), 0.22)
                elif rr == roof_rows - 1:
                    c = mix(roof, sh, 0.38)
                if xx == x + w:
                    c = mix(roof, (0, 0, 0), 0.25)
                px[xx, top + rr] = (*c, 255)
        # windows
        nfl = floors or max(1, (h - roof_rows - 3) // 4)
        y0 = top + roof_rows + 2
        cols = []
        xx = x + 2
        while xx + 1 < split - 1:
            cols.append((xx, False))
            xx += 3
        xx = split + 1
        while xx + 1 < x + w - 1:
            cols.append((xx, True))
            xx += 3
        for fl in range(nfl):
            wy = y0 + fl * 4
            if wy + 1 >= base - 1:
                break
            for ci, (wx, shaded) in enumerate(cols):
                c = lit_win(wx * 3 + seed, fl * 5 + seed * 2, lit_mul, 0.45 if shaded else 0.0)
                if shaded and c in (wl1, wl2):
                    c = mix(c, wd2, 0.22)
                px[wx, wy] = (*c, 255)
                px[wx + 1, wy] = (*c, 255)
                px[wx, wy + 1] = (*mix(c, wd, 0.42 if c in (wl1, wl2) else 0.25), 255)
                px[wx + 1, wy + 1] = (*mix(c, wd, 0.42 if c in (wl1, wl2) else 0.25), 255)
            # floor ledge line every second storey
            if fl < nfl - 1:
                hline(px, x + 1, x + w - 2, wy + 3, mix(mid, sh, 0.35))

    # 1. tall white five-storey block on the far left
    house(3, 67, 18, "white", 1, lit_mul=1.1, roof_rows=2, floors=5)
    # 2. small pale houses with pitched roofs
    for cx, top, key, seed in ((26, 82, "grey", 2), (33, 83, "cream", 3)):
        hi, mid, sh, roof = [rgb(c) for c in b[key]]
        box(px, cx - 3, top + 2, cx + 3, 92, mid)
        vline(px, cx - 3, top + 2, 92, hi)
        vline(px, cx + 3, top + 2, 92, sh)
        for k in range(5):
            hline(px, cx - 3 - k // 2, cx + 3 + k // 2, top - 2 + k, roof if k < 4 else mix(roof, sh, 0.4))
        for k in range(3):
            hline(px, cx - 2 + k // 2, cx + 2 - k // 2, top - 2 + k, mix(roof, hi, 0.25) if k == 0 else roof)
        box(px, cx - 1, top + 4, cx, top + 5, lit_win(cx, seed, 0.8))
        box(px, cx + 2, top + 4, cx + 3, top + 5, lit_win(cx + 3, seed, 0.8, 0.5))
    # 3. low blocks behind the trees
    house(38, 85, 8, "grey", 4, lit_mul=0.7, roof_rows=1, floors=2)
    house(47, 86, 7, "cream", 5, lit_mul=0.7, roof_rows=1, floors=2)

    # 4. red-brick church with dark slate spire
    brick = [rgb(c) for c in b["brick"]]
    teal = [rgb(c) for c in b["teal"]]
    # red gabled annex
    for y in range(81, 86):
        half = int(round((y - 80) * 3.0))
        hline(px, 56 - half, 68 + half, y, mix(brick[1], brick[0], (y - 81) / 5.0))
    hline(px, 53, 69, 85, brick[2])
    box(px, 55, 86, 69, 93, brick[1])
    vline(px, 55, 86, 93, brick[0])
    hline(px, 61, 63, 86, brick[0])
    box(px, 65, 86, 68, 93, brick[2])
    for wx in (57, 67):
        box(px, wx, 87, wx + 1, 88, lit_win(wx, 6, 0.8))
    # brick tower
    box(px, 59, 72, 63, 87, brick[1])
    vline(px, 59, 72, 87, brick[0])
    vline(px, 60, 72, 87, mix(brick[0], brick[1], 0.5))
    vline(px, 63, 72, 87, brick[2])
    hline(px, 58, 64, 72, brick[2])
    hline(px, 58, 64, 73, brick[0])
    box(px, 60, 75, 61, 78, lit_win(5, 20, 1.3))
    put(px, 61, 76, brick[2])
    box(px, 60, 82, 62, 84, lit_win(7, 22, 1.2))
    # slender slate spire
    for i, y in enumerate(range(61, 72)):
        t = i / 11.0
        hw = 2 if t > 0.35 else 1
        if y >= 69:
            hw = 3
        cx = 61
        hline(px, cx - hw, cx + hw, y, teal[1])
        put(px, cx - hw, y, teal[0])
        put(px, cx + hw, y, teal[2])
        put(px, cx, y, mix(teal[0], teal[1], 0.45))
    put(px, 61, 59, rgb(P["gold"][2]))
    put(px, 61, 60, rgb(P["gold"][1]))

    # 5. building with the bright blue rooftop sign
    blue = [rgb(c) for c in b["blue"]]
    sbg, shi, smid, sglow = [rgb(c) for c in b["sign"]]
    box(px, 77, 77, 88, 94, blue[1])
    vline(px, 77, 77, 94, blue[0])
    vline(px, 78, 77, 94, mix(blue[0], blue[1], 0.55))
    box(px, 84, 77, 88, 94, blue[2])
    vline(px, 88, 77, 94, blue[3])
    for rx in (80, 82, 85, 87):
        for ry in (80, 84, 88):
            c = lit_win(rx, ry, 0.8, 0.35 if rx > 83 else 0.0)
            px[rx, ry] = (*c, 255)
            px[rx, ry + 1] = (*mix(c, wd, 0.3), 255)
    # rooftop billboard
    box(px, 77, 72, 89, 77, sbg)
    hline(px, 77, 89, 72, mix(sbg, (255, 255, 255), 0.35))
    hline(px, 77, 89, 77, mix(sbg, (0, 0, 0), 0.35))
    hline(px, 77, 89, 78, blue[3])
    for gx, gy, k in ((80, 73, 0), (81, 74, 1), (82, 73, 2), (83, 75, 1), (84, 73, 0), (84, 75, 2),
                      (85, 74, 1), (86, 73, 2), (87, 74, 1)):
        put(px, gx, gy, (shi, sglow, smid)[k])
    put(px, 78, 73, sglow)
    put(px, 88, 76, smid)
    # 6. pale low buildings in the middle distance
    house(91, 85, 8, "cream", 7, lit_mul=0.7, roof_rows=1, floors=2)
    hi, mid, sh, roof = [rgb(c) for c in b["blue"]]
    box(px, 99, 82, 107, 94, mix(hi, (255, 255, 255), 0.18))
    box(px, 103, 82, 107, 94, sh)
    hline(px, 98, 108, 81, roof)
    hline(px, 98, 108, 82, hi)
    for ry in (84, 87, 90):
        for rx in (100, 103, 105):
            c = lit_win(rx, ry, 0.9, 0.3 if rx > 102 else 0.0)
            px[rx, ry] = (*c, 255)
            px[rx + 1, ry] = (*c, 255)
    house(109, 86, 8, "grey", 9, lit_mul=0.7, roof_rows=1, floors=2)
    house(118, 86, 9, "cream", 10, lit_mul=0.8, roof_rows=1, floors=2)
    house(128, 85, 9, "blue", 11, lit_mul=0.8, roof_rows=1, floors=2)

    # 7. red-and-white apartment blocks on the right end of the bridge
    red = [rgb(c) for c in b["red"]]
    box(px, 138, 79, 146, 92, red[1])
    vline(px, 138, 79, 92, red[0])
    box(px, 143, 79, 146, 92, red[2])
    box(px, 138, 79, 146, 80, red[0])
    for ry in (82, 85, 88):
        hline(px, 139, 143, ry, mix(red[0], (255, 255, 255), 0.30))
        hline(px, 139, 143, ry + 1, red[2])
        c = lit_win(1, ry, 1.0)
        px[140, ry] = (*c, 255)
        px[142, ry] = (*c, 255)
    house(146, 80, 7, "white", 12, lit_mul=1.0, roof_rows=1, floors=3)
    box(px, 153, 82, 159, 92, red[1])
    vline(px, 153, 82, 92, red[0])
    box(px, 156, 82, 159, 92, red[2])
    for ry in (84, 87, 90):
        hline(px, 154, 155, ry, mix(red[0], (255, 255, 255), 0.3))
        c = lit_win(3, ry, 1.0)
        px[154, ry + 1] = (*c, 255)

    # distant park behind bridge spans, then tree canopies over the building bases
    far = cpal(P, "far_tree")
    for y in range(95, 116):
        for x in range(0, 172):
            t = (y - 95) / 21.0
            idx = clamp(int(t * 2.6 + (bayer(x, y) - 0.5) * 1.15), 0, 2)
            put(px, x, y, far[idx])
    rnd = random.Random(5)
    # lower, darker canopies
    for i in range(42):
        x = rnd.randint(-5, 166)
        yr = rnd.choice((96, 98, 100, 102, 103))
        r = rnd.uniform(4.0, 8.0)
        blob(px, x, yr, r * 1.25, r * 0.82, far[:4], seed=200 + i, contrast=0.56, lift=0.03)
    # bright upper canopy line in front of the buildings
    for i in range(58):
        x = rnd.randint(-6, 168)
        yr = rnd.choice((86, 88, 90, 91, 92, 93))
        r = rnd.uniform(3.5, 6.2)
        blob(px, x, yr, r * 1.28, r * 0.85, far, seed=i + 3, contrast=0.64, lift=0.06)
    # a few sunlit crown clumps
    for i in range(26):
        x = rnd.randint(0, 166)
        blob(px, x, rnd.choice((84, 86, 89)), rnd.uniform(2.6, 4.2), rnd.uniform(1.8, 2.8), far[1:],
             seed=90 + i, contrast=0.62, lift=0.10)
    # bright green bank at the right foot of the bridge
    for cx, cy, rx, ry, seed in ((158, 93, 8, 7, 311), (165, 97, 9, 7, 312), (153, 99, 7, 6, 313)):
        blob(px, cx, cy, rx, ry, cpal(P, "tree"), seed, contrast=0.62)


# ---------------------------------------------------------------------------
# Bridge: golden arches, stone piers, lattice railing, ornate double lamps

BRIDGE_LAMPS = ((18, 79), (36, 79), (54, 79), (72, 79), (90, 79), (108, 79), (126, 79), (144, 79))
BRIDGE_SPANS = ((8, 43, 7.0, 112.0), (59, 97, 7.0, 112.0), (111, 160, 9.0, 113.0))
BRIDGE_PIERS = (52, 104)


def arch_y(x, a, b, rise, base):
    mid = (a + b) / 2.0
    half = (b - a) / 2.0
    t = (x - mid) / half
    return int(round(base - rise * (1 - t * t)))


def draw_vehicle(px, P, phase, x, y, kind):
    b = P["bld"]
    wd, wd2, wl1, wl2 = [rgb(c) for c in b["win"]]
    lit = phase in ("dusk", "night") or (phase == "dawn" and False)
    iron = rgb(P["iron"][0])
    if kind == "bus":
        body = rgb(b["white"][0]) if phase == "day" else mix(rgb(b["white"][0]), rgb(b["white"][1]), 0.25)
        stripe = rgb(b["blue"][1]) if phase == "day" else rgb(b["sign"][0])
        box(px, x, y + 1, x + 13, y + 4, body)
        hline(px, x + 1, x + 12, y, mix(body, (255, 255, 255), 0.3))
        hline(px, x, x + 13, y + 4, stripe)
        for wx in (x + 2, x + 5, x + 8, x + 11):
            box(px, wx, y + 1, wx + 1, y + 2, (wl1 if lit else wd))
        for wx in (x + 2, x + 10):
            put(px, wx, y + 5, iron)
            put(px, wx + 1, y + 5, iron)
    else:
        body = rgb(b["red"][1]) if phase != "night" else rgb(P["br"]["deck"])
        box(px, x, y + 2, x + 6, y + 4, body)
        box(px, x + 2, y + 1, x + 4, y + 1, body)
        box(px, x + 1, y, x + 4, y, rgb(b["blue"][0]) if phase != "night" else rgb(b["white"][0]))
        put(px, x + 6, y + 3, wl1 if lit else body)
        put(px, x + 1, y + 5, iron)
        put(px, x + 5, y + 5, iron)


def draw_bridge_lamps(px, P, phase, glow):
    iron = [rgb(c) for c in P["iron"]]
    glass = [rgb(c) for c in P["lamp"]]
    # sagging wires first
    wire_c = mix(iron[0], iron[1], 0.45)
    for (x0, t0), (x1, t1) in zip(BRIDGE_LAMPS, BRIDGE_LAMPS[1:]):
        y0, y1 = t0 + 6, t1 + 6
        for x in range(x0 + 2, x1 - 1):
            t = (x - x0) / float(x1 - x0)
            y = int(round(y0 + (y1 - y0) * t + 2.4 * math.sin(math.pi * t)))
            put(px, x, y, wire_c)
    for x, top in BRIDGE_LAMPS:
        # slender post down to the deck
        vline(px, x, top + 6, 94, iron[0])
        vline(px, x, top + 6, 86, iron[1])
        put(px, x, 95, iron[0])
        # little double bracket: two arms reaching out to the lanterns
        hline(px, x - 4, x + 4, top + 6, iron[0])
        put(px, x - 4, top + 6, iron[1])
        put(px, x + 4, top + 6, iron[1])
        put(px, x - 1, top + 5, iron[0])
        put(px, x + 1, top + 5, iron[0])
        put(px, x, top + 4, iron[0])
        for lx in (x - 3, x + 3):
            # lantern: dark cap, glass core 3 rows, dark tip
            hline(px, lx - 1, lx + 1, top, iron[0])
            put(px, lx, top - 1, iron[0])
            put(px, lx - 1, top + 5, iron[0])
            put(px, lx + 1, top + 5, iron[0])
            for r in range(3):
                yy = top + 1 + r
                for dx in (-1, 0, 1):
                    if dx == 0:
                        c = glass[0] if r < 2 else glass[1]
                    elif r == 2 or (r == 0 and dx == 1):
                        c = glass[2]
                    else:
                        c = glass[1]
                    put(px, lx + dx, yy, c)
            put(px, lx, top + 4, iron[0])
            put(px, lx, top + 5, iron[1])
        put(px, x - 1, 94, iron[0])
        put(px, x + 1, 94, iron[0])
    if P["glow"]:
        gc = rgb(P["glow"])
        st = P["glow_alpha"] * 0.95
        for x, top in BRIDGE_LAMPS:
            add_glow(glow, x - 3, top + 2, 5, gc, st)
            add_glow(glow, x + 3, top + 2, 5, gc, st)
            add_glow(glow, x, top + 2, 7, gc, st * 0.34)


BRIDGE_TRAFFIC = ((27, 89, "car"), (68, 90, "bus"), (119, 89, "car"))


def draw_traffic(px, P, phase, f):
    for start, y, kind in BRIDGE_TRAFFIC:
        width = 13 if kind == "bus" else 6
        left = -(width + 1)
        length = 160 - left
        x = left + ((start - left + f * length / float(LOOP_FRAMES)) % length)
        draw_vehicle(px, P, phase, int(round(x)), y, kind)


def draw_bridge(px, P, phase):
    br = {k: rgb(v) for k, v in P["br"].items()}
    st = [rgb(c) for c in P["stone"]]
    iron = [rgb(c) for c in P["iron"]]

    # --- left bank: stone abutment + smooth sloped revetment (smooth lawn edge) ---
    box(px, 0, 96, 8, 117, br["pier"])
    for x in range(0, 9):
        if x <= 2:
            c = br["pier_hi"]
        elif x <= 5:
            c = br["pier"]
        elif x <= 7:
            c = br["pier_sh"]
        else:
            c = br["pier_dk"]
        vline(px, x, 97, 117, c)
    hline(px, 0, 9, 96, br["pier_hi"])
    hline(px, 0, 9, 95, br["deck_hi"])
    hline(px, 0, 8, 118, br["pier_dk"])
    # sloping stone ramp into the water
    ramp = [(7, 102), (17, 102), (35, 114), (35, 117), (7, 117)]
    m = poly_mask(ramp)
    for y in range(101, 119):
        for x in range(5, 37):
            if not m.getpixel((x, y)):
                continue
            t = (x - 7) / 28.0
            u = (y - 102) / 16.0
            c = mix(st[0], st[1], clamp(0.15 + 0.65 * u + 0.25 * t, 0, 1))
            if (x - 2 * (y - 102)) % 11 in (0, 1) and y > 103:
                c = mix(c, st[2], 0.62)
            elif (x - 2 * (y - 102)) % 11 == 5 and y > 104:
                c = mix(c, st[0], 0.5)
            put(px, x, y, c)
    for x in range(8, 33):
        y_top = 102 + (x - 7) * 12.0 / 28.0
        put(px, x, int(round(y_top)), st[0])
        put(px, x, int(round(y_top)) + 1, mix(st[1], (0, 0, 0), 0.18))
    # grassy patch at the far-left water edge
    grass_far = cpal(P, "far_tree")
    for y in range(112, 118):
        for x in range(0, 10):
            if x + (117 - y) < 11:
                put(px, x, y, grass_far[clamp(1 + (y - 112) // 3, 0, 3)])

    # --- open spandrel arch ribs and lattice ---
    for a, bb, rise, base in BRIDGE_SPANS:
        for x in range(a, bb + 1):
            yc = arch_y(x, a, bb, rise, base)
            put(px, x, yc, br["arch_hi"])
            put(px, x, yc + 1, br["arch"])
            put(px, x, yc + 2, br["arch_dk"])
            if (x - a) % 6 == 2:
                put(px, x, yc + 3, mix(br["arch_dk"], br["under"], 0.35))
        # hangers and diagonal lattice between deck underside and arch rib
        for x in range(a + 2, bb - 1, 4):
            yc = arch_y(x, a, bb, rise, base)
            if yc - 102 <= 0:
                continue
            vline(px, x, 101, yc - 1, br["arch"])
            put(px, x, 101, br["arch_hi"])
            for y in range(101, yc - 1):
                if (y + x) % 3 == 0:
                    put(px, x + 1, y, br["arch_dk"])
                if (y - x) % 3 == 0 and x + 2 < bb:
                    put(px, x + 2, y, mix(br["arch"], br["arch_dk"], 0.5))
        # spring blocks at both ends
        for ex in (a, bb):
            yc = arch_y(ex, a, bb, rise, base)
            box(px, ex - 1, yc - 2, ex + 1, yc + 2, br["arch"])

    # --- piers ---
    for cx in BRIDGE_PIERS:
        # cap (meets the deck underside)
        for x in range(cx - 9, cx + 10):
            c_top = br["pier_hi"] if x < cx + 2 else br["pier"]
            put(px, x, 101, c_top)
            put(px, x, 102, c_top)
            put(px, x, 103, c_top)
            put(px, x, 104, br["pier_hi"] if x < cx - 2 else (br["pier"] if x < cx + 4 else br["pier_sh"]))
        for y in range(105, 120):
            for x in range(cx - 7, cx + 8):
                d = (x - cx) / 7.0
                if d < -0.42:
                    c = br["pier_hi"]
                elif d < -0.05:
                    c = mix(br["pier_hi"], br["pier"], 0.55)
                elif d < 0.30:
                    c = br["pier"]
                elif d < 0.72:
                    c = br["pier_sh"]
                else:
                    c = br["pier_dk"]
                # vertical light streak on the lit face
                if x == cx - 4 and 106 <= y <= 117:
                    c = mix(br["pier_hi"], (255, 255, 255), 0.26)
                if y == 105 and d < 0.25:
                    c = br["pier_hi"]
                if y == 108 or y == 113:
                    c = mix(c, br["pier_dk"], 0.28)
                put(px, x, y, c)
        # rounded foot in the water
        for x in range(cx - 6, cx + 7):
            for y in (120, 121):
                if y == 121 and abs(x - cx) > 4:
                    continue
                c = mix(br["pier_sh"] if x > cx - 2 else br["pier"], br["pier_dk"], 0.35 + (y - 120) * 0.25)
                put(px, x, y, c)
        put(px, cx - 6, 119, br["pier_hi"])
        put(px, cx + 6, 119, br["pier_dk"])
        put(px, cx + 7, 108, br["pier_dk"])
        vline(px, cx - 8, 105, 119, br["pier_hi"])

    # right end hidden in bank trees / grass
    box(px, 157, 100, 164, 113, br["pier"])
    vline(px, 157, 100, 113, br["pier_hi"])
    vline(px, 164, 100, 113, br["pier_dk"])
    hline(px, 157, 164, 100, br["pier_hi"])

    # --- railing and deck fascia ---
    box(px, 0, 92, 160, 94, br["deck_dk"])
    for cell in range(2, 160, 8):
        for k in range(3):
            put(px, cell + k, 92 + k, br["deck_hi"] if k != 1 else br["deck"])
            put(px, cell + 5 - k, 92 + k, br["deck"] if k != 1 else br["deck_hi"])
        for yy in (92, 93, 94):
            put(px, cell, yy, br["deck_dk"])
    hline(px, 0, 160, 91, br["rail"])
    hline(px, 0, 160, 92, mix(br["rail"], br["deck_hi"], 0.35))
    hline(px, 0, 161, 95, br["deck_hi"])
    hline(px, 0, 161, 96, br["deck"])
    hline(px, 0, 161, 97, br["deck"])
    hline(px, 0, 161, 98, br["deck_dk"])
    hline(px, 0, 161, 99, br["under"])
    hline(px, 0, 161, 100, mix(br["under"], br["deck_dk"], 0.25))
    for x in range(8, 160, 13):
        put(px, x, 96, br["deck_dk"])
        put(px, x, 97, br["deck_dk"])
    # subtle road highlight along the deck
    for x in range(0, 161, 2):
        put(px, x, 96, mix(br["deck_hi"], br["deck"], 0.35))

# ---------------------------------------------------------------------------
# Hillside lawn

def draw_grass(px, P, phase):
    g = cpal(P, "grass")
    for y in range(H):
        for x in range(W):
            if not GRASS_MASK.getpixel((x, y)):
                continue
            ty = GRASS_TOP[x]
            if ty >= H:
                continue
            val = (3.05
                   + 1.35 * math.exp(-((x - 204) / 56.0) ** 2 - ((y - 108) / 16.0) ** 2)
                   - 1.05 * math.exp(-((x - 266) / 40.0) ** 2 - ((y - 133) / 17.0) ** 2)
                   + 1.10 * math.exp(-((x - 304) / 36.0) ** 2 - ((y - 164) / 15.0) ** 2)
                   + 0.62 * math.sin(x * 0.052 - y * 0.112 + 0.7)
                   + 0.34 * math.sin(x * 0.115 + y * 0.058 + 1.9)
                   + 0.20 * (x / 320.0)
                   + (bayer(x, y) - 0.5) * 0.62)
            put(px, x, y, g[clamp(int(val), 0, 5)])
    # soft sunlit ribbons and shadow dapples made of leaf-like dashes
    rnd = random.Random(23)
    for _ in range(44):
        x = rnd.randint(135, 325)
        y = rnd.randint(98, 181)
        rx, ry = rnd.uniform(4, 11), rnd.uniform(1.8, 4.0)
        up = rnd.random() < 0.5
        for yy in range(max(0, int(y - ry)), min(H, int(y + ry) + 1)):
            for xx in range(max(0, int(x - rx)), min(W, int(x + rx) + 1)):
                if not GRASS_MASK.getpixel((xx, yy)):
                    continue
                q = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2
                if q <= 1.0 and bayer(xx, yy) < 0.30 and hrand(xx >> 1, yy, 7) < 0.72:
                    # nudge one palette step, never a harsh jump
                    cur = g.index(px[xx, yy][:3]) if px[xx, yy][:3] in g else 3
                    nxt = clamp(cur + (1 if up else -1), 0, 5)
                    put(px, xx, yy, g[nxt])
    # grass tufts
    for _ in range(230):
        x, y = rnd.randint(130, W - 1), rnd.randint(96, H - 1)
        if not GRASS_MASK.getpixel((x, y)) or y - 1 < 0:
            continue
        if not GRASS_MASK.getpixel((x, min(H - 1, y + 1))):
            continue
        base = px[x, y][:3]
        cur = g.index(base) if base in g else 3
        col = g[clamp(cur + rnd.choice((-2, -1, 1, 1, 2)), 0, 5)]
        put(px, x, y, g[clamp(cur - 1, 0, 5)])
        put(px, x, y - 1, col)
        if rnd.random() < 0.35:
            put(px, x + 1, y - 1, g[clamp(cur + 1, 0, 5)])
    # wildflowers, mostly on the sunny foreground and a few on the upper lawn
    fl = [rgb(c) for c in P["flowers"]]
    placed, tries = 0, 0
    while placed < 96 and tries < 5000:
        tries += 1
        if placed < 66:
            x, y = rnd.randint(236, W - 2), rnd.randint(136, H - 3)
        else:
            x, y = rnd.randint(150, 300), rnd.randint(96, 150)
        if not (GRASS_MASK.getpixel((x, y)) and GRASS_MASK.getpixel((x, min(H - 1, y + 2)))):
            continue
        if PATH_MASK.getpixel((x, y)) or y - GRASS_TOP[x] < 2:
            continue
        col = fl[rnd.choice((0, 0, 0, 1, 1, 2))]
        put(px, x, y, col)
        if rnd.random() < 0.35:
            put(px, x + 1, y, col)
        elif rnd.random() < 0.25:
            put(px, x, y - 1, col)
        put(px, x, y + 1, g[1])
        placed += 1


# ---------------------------------------------------------------------------
# Promenade: paving, curbs, sea wall, rotunda, balustrade, lamps

def draw_rotunda(px, P, phase):
    roof = rgb(P["cath_roof"])
    wall_top, wall_face, wall_dk = [rgb(c) for c in P["wall"]]
    st = [rgb(c) for c in P["stone"]]
    gold = rgb(P["gold"][1])
    # retaining end-wall where the embankment meets the bridge
    vline(px, 124, 114, 121, wall_top)
    vline(px, 125, 114, 121, wall_face)
    vline(px, 126, 115, 122, wall_dk)
    put(px, 124, 113, wall_top)
    # round gazebo / rotunda
    cx = 131
    # dome roof
    for i, hw in enumerate((3, 5, 6, 6)):
        y = 116 - i
        for x in range(cx - hw, cx + hw + 1):
            u = (x - cx) / max(1, hw)
            c = roof
            if u < -0.15:
                c = mix(roof, gold, 0.42 if phase in ("day", "dawn") else 0.25)
            elif u > 0.35:
                c = mix(roof, (0, 0, 0), 0.32)
            put(px, x, y, c)
    put(px, cx, 111, gold)
    put(px, cx, 112, mix(gold, (255, 255, 255), 0.3))
    # cornice + body
    hline(px, cx - 7, cx + 7, 117, mix(wall_top, (255, 255, 255), 0.25))
    hline(px, cx - 6, cx + 6, 118, wall_dk)
    box(px, cx - 6, 118, cx + 6, 123, wall_face)
    vline(px, cx - 6, 118, 123, wall_top)
    vline(px, cx - 5, 118, 123, wall_top)
    vline(px, cx + 5, 118, 123, wall_dk)
    vline(px, cx + 6, 118, 123, wall_dk)
    # arched dark doorway + tiny windows
    box(px, cx - 1, 120, cx + 1, 123, rgb(P["cath"][4]))
    put(px, cx, 119, rgb(P["cath"][4]))
    box(px, cx - 4, 120, cx - 3, 121, rgb(P["cath"][4]))
    box(px, cx + 3, 120, cx + 4, 121, rgb(P["cath"][4]))
    hline(px, cx - 6, cx + 6, 124, wall_dk)


def draw_promenade(px, P, phase):
    path_hi, path_mid, path_dk, curb, curb_dk = [rgb(c) for c in P["path"]]
    wall_top, wall_face, wall_dk = [rgb(c) for c in P["wall"]]
    rail_hi, rail_dk = [rgb(c) for c in P["rail"]]
    st = [rgb(c) for c in P["stone"]]
    iron = [rgb(c) for c in P["iron"]]

    # --- paving ---
    for y in range(H):
        for x in range(W):
            if PATH_MASK.getpixel((x, y)):
                put(px, x, y, path_mid)
    n = len(BANK)
    # curved paving courses following the promenade
    for frac, col, period, duty in ((0.28, path_hi, 6, 4), (0.52, path_dk, 7, 3), (0.74, path_hi, 5, 3)):
        for i in range(n):
            x, y, nx, ny, w = BANK[i]
            if w < 5.6 and frac > 0.6:
                continue
            if (i + int(frac * 10)) % period < duty:
                put(px, int(round(x + nx * w * frac)), int(round(y + ny * w * frac)), col)
    # brick joints across the path every 8 samples
    for i in range(4, n - 2, 8):
        x, y, nx, ny, w = BANK[i]
        for k in range(1, int(w) - 2):
            f = k / float(w)
            put(px, int(round(x + nx * w * f)), int(round(y + ny * w * f)), mix(path_mid, path_dk, 0.52))
    # highlights and wear dither on the paving
    for y in range(H):
        for x in range(W):
            if PATH_MASK.getpixel((x, y)) and px[x, y][:3] == path_mid and bayer(x, y) < 0.07:
                put(px, x, y, path_hi)

    # --- outer curb (grass side): bright salmon 2px strip + shadow seam ---
    for i in range(n - 1):
        x0, y0, nx0, ny0, w0 = BANK[i]
        x1, y1, nx1, ny1, w1 = BANK[i + 1]
        put_line(px, x0 + nx0 * w0, y0 + ny0 * w0, x1 + nx1 * w1, y1 + ny1 * w1, curb)
        put_line(px, x0 + nx0 * (w0 - 1.05), y0 + ny0 * (w0 - 1.05),
                 x1 + nx1 * (w1 - 1.05), y1 + ny1 * (w1 - 1.05), curb)
        put_line(px, x0 + nx0 * (w0 + 0.35), y0 + ny0 * (w0 + 0.35),
                 x1 + nx1 * (w1 + 0.35), y1 + ny1 * (w1 + 0.35), mix(curb, path_hi, 0.35))
        put_line(px, x0 + nx0 * (w0 - 2.1), y0 + ny0 * (w0 - 2.1),
                 x1 + nx1 * (w1 - 2.1), y1 + ny1 * (w1 - 2.1), curb_dk)
    # inner rim light
    for i in range(n - 1):
        x0, y0, nx0, ny0, w0 = BANK[i]
        x1, y1, nx1, ny1, w1 = BANK[i + 1]
        put_line(px, x0 + nx0 * 1.15, y0 + ny0 * 1.15, x1 + nx1 * 1.15, y1 + ny1 * 1.15, path_hi)

    # --- sea wall: light coping, dusky face, dark waterline ---
    for xi, ytop, ybot in WALL_COLS:
        for yy in range(ytop, ybot + 1):
            if yy == ytop:
                c = wall_top
            elif yy == ybot:
                c = wall_dk
            elif yy == ybot - 1:
                c = mix(wall_face, wall_dk, 0.34)
            else:
                c = wall_face
            put(px, xi, yy, c)
        if xi % 9 == 2:
            put(px, xi, ybot - 1, wall_dk)
            put(px, xi, ybot - 2, mix(wall_face, wall_dk, 0.48))
    for xi, ytop, ybot in WALL_COLS:
        if xi % 3 == 0:
            put(px, xi, ytop, mix(wall_top, (255, 255, 255), 0.18))
        if xi % 11 == 5:
            put(px, xi, ytop + 1, wall_top)

    # --- low balustrade along the far upper promenade ---
    limit = int(n * 0.50)
    rail_off = 1.15
    tops = []
    for i in range(limit):
        x, y, nx, ny, w = BANK[i]
        bx, by = x + nx * rail_off, y + ny * rail_off
        tx, ty = bx, by - 3.3
        tops.append((tx, ty, bx, by))
    for i, (tx, ty, bx, by) in enumerate(tops):
        if i > 0:
            ptx, pty, pbx, pby = tops[i - 1]
            put_line(px, ptx, pty, tx, ty, rail_hi)
            put_line(px, ptx, pty + 1.0, tx, ty + 1.0, mix(rail_dk, rail_hi, 0.30))
        if i % 5 == 0:
            put_line(px, tx, ty + 1, bx, by - 0.4, rail_hi)
            put(px, int(round(tx)), int(round(ty)) + 1, rail_dk)
        elif i % 5 in (2, 3):
            put(px, int(round(tx)), int(round(ty)) + 1, mix(rail_hi, rail_dk, 0.42))

    draw_rotunda(px, P, phase)

    # --- quiet strollers on the promenade ---
    coats = [rgb(P["bld"]["blue"][1]), rgb(P["bld"]["red"][1]), rgb(P["bld"]["white"][0]),
             rgb(P["bld"]["cream"][1]), rgb(P["bld"]["sign"][0]), rgb(P["bld"]["teal"][1])]
    skin = rgb(P["bld"]["cream"][0]) if phase != "night" else rgb(P["cath"][2])
    people = [(0.16, 0.55, 0), (0.24, 0.45, 2), (0.34, 0.62, 1), (0.55, 0.48, 3), (0.60, 0.72, 5),
              (0.655, 0.55, 4), (0.78, 0.56, 0), (0.83, 0.68, 2), (0.91, 0.46, 1), (0.94, 0.65, 3)]
    for t, frac, ci in people:
        bx, by, nx, ny, w = bank_at(t)
        fx, fy = bx + nx * w * frac, by + ny * w * frac
        x, y = int(round(fx)), int(round(fy))
        col = coats[ci % len(coats)]
        if not (1 <= x < W - 2 and 1 <= y < H - 1):
            continue
        if t < 0.5:
            # far, smaller figures standing on the upper walkway
            put(px, x, y, mix(path_mid, path_dk, 0.55))
            put(px, x + 1, y, mix(path_mid, path_dk, 0.55))
            put(px, x, y - 1, iron[0])
            put(px, x + 1, y - 1, iron[0])
            box(px, x, y - 4, x + 1, y - 2, col)
            put(px, x + 1, y - 3, mix(col, iron[0], 0.35))
            put(px, x, y - 5, skin)
            put(px, x + 1, y - 5, mix(skin, col, 0.25))
        else:
            put(px, x - 1, y, mix(path_mid, path_dk, 0.62))
            put(px, x, y, mix(path_mid, path_dk, 0.62))
            put(px, x + 1, y, mix(path_mid, path_dk, 0.62))
            put(px, x, y - 1, iron[0])
            put(px, x + 1, y - 1, iron[0])
            box(px, x, y - 5, x + 1, y - 2, col)
            put(px, x + 1, y - 4, mix(col, iron[0], 0.35))
            put(px, x, y - 6, col)
            put(px, x + 1, y - 6, mix(col, iron[0], 0.25))
            put(px, x, y - 7, skin)
            put(px, x + 1, y - 7, mix(skin, col, 0.3))
            if ci % 3 == 0:  # a small bag or scarf
                put(px, x - 1, y - 4, rgb(P["gold"][2]))


# --- promenade lamps ---

PROM_LAMPS = ((0.10, 8, 1), (0.26, 9, 1), (0.53, 15, 1), (0.64, 21, 1), (0.73, 26, 1), (0.84, 27, 1))
PROM_LAMP_INFO = []


def _lantern(px, P, cx, ly, tall=False):
    iron = [rgb(c) for c in P["iron"]]
    glass = [rgb(c) for c in P["lamp"]]
    rows = 5 if tall else 4
    # cap
    hline(px, cx - 1, cx + 1, ly - 1, iron[0])
    put(px, cx, ly - 2, iron[0])
    put(px, cx - 2, ly, iron[0])
    put(px, cx + 2, ly, iron[0])
    for r in range(rows):
        y = ly + r
        for dx in (-1, 0, 1):
            if r == 0 and dx != 0:
                c = glass[2]
            elif r == rows - 1:
                c = glass[1] if dx == 0 else glass[2]
            elif dx == 0:
                c = glass[0] if r < rows - 2 else mix(glass[0], glass[1], 0.45)
            else:
                c = glass[1] if dx == -1 else mix(glass[1], glass[2], 0.35)
            put(px, cx + dx, y, c)
    put(px, cx, ly + rows, iron[0])
    put(px, cx - 2, ly + rows - 1, iron[0])
    put(px, cx + 2, ly + rows - 1, iron[0])
    return cx, ly + rows // 2


def draw_promenade_lamps(px, P, phase, glow):
    iron = [rgb(c) for c in P["iron"]]
    gc = rgb(P["glow"]) if P["glow"] else None
    info = []
    for t, h, double in PROM_LAMPS:
        rx, ry, nx, ny, w = bank_at(t)
        fx = int(round(rx + nx * 1.5))
        fy = int(round(ry + ny * 1.5))
        ly = fy - h + 2
        arm_y = ly + 1
        tall = h >= 16
        wide = h >= 12
        # carved post
        if wide:
            vline(px, fx - 1, arm_y, fy, iron[0])
            vline(px, fx, arm_y, fy, iron[0])
            vline(px, fx - 1, arm_y, fy - 2, iron[1])
        else:
            vline(px, fx, arm_y, fy, iron[0])
            vline(px, fx, arm_y, fy - 2, iron[1])
        # plinth / base
        if wide:
            hline(px, fx - 2, fx + 1, fy, iron[0])
            put(px, fx - 2, fy - 1, iron[1])
            put(px, fx + 1, fy - 1, iron[0])
            put(px, fx - 1, fy - 3, iron[1])
            put(px, fx, fy - 3, iron[0])
            put(px, fx - 1, fy - 5, iron[0])
        else:
            put(px, fx - 1, fy, iron[0])
            put(px, fx + 1, fy, iron[0])
            put(px, fx - 1, fy - 1, iron[1])
            put(px, fx + 1, fy - 1, iron[0])
        if double:
            lx, rx2 = fx - 4, fx + 4
            # bracket bar + scrolls
            hline(px, lx - 1, rx2 + 1, arm_y, iron[0])
            hline(px, lx, rx2, arm_y, iron[1])
            put(px, fx - 1, arm_y - 1, iron[0])
            put(px, fx, arm_y - 1, iron[0])
            put(px, fx - 2, arm_y - 2, iron[1])
            put(px, fx + 1, arm_y - 2, iron[1])
            for s in (-1, 1):
                bx = fx + (1 if s > 0 else -2)
                put(px, bx + s, arm_y + 1, iron[0])
                put(px, bx + s * 2, arm_y + 2, iron[0])
                put(px, bx + s * 3, arm_y + 1, iron[0])
            c1 = _lantern(px, P, lx, ly, tall)
            c2 = _lantern(px, P, rx2, ly, tall)
            info.append((c1[0], c1[1], 1.0, fx, fy, t))
            info.append((c2[0], c2[1], 1.0, fx, fy, t))
            if gc:
                st = P["glow_alpha"] * 1.25
                rad = 4 + int(h * 0.15)
                add_glow(glow, lx, ly + 2, rad, gc, st)
                add_glow(glow, rx2, ly + 2, rad, gc, st)
                add_glow(glow, fx, ly + 2, rad + 1, gc, st * 0.26)
        else:
            hline(px, fx - 1, fx + 1, arm_y, iron[0])
            c1 = _lantern(px, P, fx, ly, tall)
            info.append((fx, ly + 2, 0.65, fx, fy, t))
            if gc:
                st = P["glow_alpha"] * 1.2
                add_glow(glow, fx, ly + 2, 4 + int(h * 0.18), gc, st)
    # two small mooring bollards on the near river edge
    for t in (0.88, 0.965):
        bx, by, nx, ny, w = bank_at(t)
        x, y = int(round(bx + nx * 0.8)), int(round(by + ny * 0.8))
        vline(px, x, y - 3, y - 1, iron[0])
        vline(px, x - 1, y - 2, y - 1, iron[0])
        put(px, x, y - 4, iron[1])
        put(px, x - 1, y - 2, iron[1])
        put(px, x, y, mix(px[x, y][:3], (0, 0, 0), 0.25))
    PROM_LAMP_INFO[:] = info
    return info

# ---------------------------------------------------------------------------
# Holy Assumption Cathedral: five-tier bell tower, gilded onion domes, pilasters

def cath_glass(P, phase, key):
    cat = cpal(P, "cath")
    win = [rgb(c) for c in P["cath_win"]]
    gold = cpal(P, "gold")
    if phase == "day":
        return win[0], win[1]
    if phase == "dawn":
        if hrand(key * 3, key * 7, 91) < 0.34:
            return mix(win[0], gold[1], 0.72), mix(win[1], gold[1], 0.55)
        return win[0], win[1]
    if hrand(key * 5, key * 11, 93) < 0.86:
        return win[0], win[1]
    return mix(win[0], cat[4], 0.68), mix(win[1], cat[3], 0.58)


def arch_window(px, P, phase, x, y, w, h, key, grid=False, arch=None):
    """Arched window with a dark stone surround, lit or moonlit glass."""
    cat = cpal(P, "cath")
    main, accent = cath_glass(P, phase, key)
    frame = cat[4]
    if arch is None:
        arch = 2 if w <= 4 else 3 if w <= 6 else 4
    insets = []
    for r in range(h):
        if r < arch:
            insets.append(int(round((w / 2.0) * (1 - ((r + 1) / float(arch)) ** 0.7))))
        else:
            insets.append(0)
    # stone surround
    for r in range(h):
        ins = insets[r]
        for xx in range(x + ins - 1, x + w - ins + 1):
            put(px, xx, y + r, frame if r > 0 else cat[3])
        if r < arch:
            put(px, x + ins - 2, y + r, cat[3])
            put(px, x + w - ins + 1, y + r, cat[3])
    # glass
    for r in range(h):
        ins = insets[r]
        for xx in range(x + ins, x + w - ins):
            yy = y + r
            lit = P["cath_lit"] or phase == "dawn"
            c = main
            if xx == x + ins and w >= 4:
                c = accent if (phase != "day" or w >= 5) else mix(main, accent, 0.5)
            elif r == 0 and yy < y + arch:
                c = accent
            elif w >= 5 and hrand(xx, yy, key + 3) < 0.16:
                c = accent if (phase != "day") else mix(main, accent, 0.55)
            put(px, xx, yy, c)
    if grid and w >= 7:
        mcol = mix(cat[1], main, 0.30)
        # mullions
        for mx in (x + w // 3, x + w - 1 - w // 3):
            for r in range(2, h):
                ins = insets[r]
                if x + ins < mx < x + w - 1 - ins:
                    put(px, mx, y + r, mcol)
        for frac in (0.36, 0.60, 0.82):
            ry = y + int(h * frac)
            ins = insets[min(h - 1, ry - y)]
            hline(px, x + ins, x + w - 1 - ins, ry, mcol)
    elif w >= 5:
        # single central mullion for medium lancets
        mx = x + w // 2
        for r in range(1, h):
            ins = insets[r]
            if x + ins < mx < x + w - 1 - ins and r % 4 != 0:
                put(px, mx, y + r, mix(cat[1], main, 0.42))
    # sill
    hline(px, x - 1, x + w, y + h, cat[1])
    hline(px, x, x + w - 1, y + h + 1, cat[3])
    put(px, x - 1, y + h + 1, cat[2])
    put(px, x + w, y + h + 1, cat[4])


def gold_onion(px, cx, base_y, halfwidths, gold, light_bias=0.0, sweep=0.0):
    """Gilded onion dome, rows listed bottom-up, lit hard from the upper left."""
    n = len(halfwidths)
    for i, hw in enumerate(halfwidths):
        y = base_y - i
        for dx in range(-hw, hw + 1):
            u = dx / float(max(1, hw))
            v = -0.98 * u + 0.20 * ((i / float(n)) - 0.35) + light_bias - 0.02
            if v > 0.50:
                c = gold[0]
            elif v > 0.08:
                c = gold[1]
            elif v > -0.40:
                c = gold[2]
            elif v > -0.74:
                c = gold[3]
            else:
                c = gold[4]
            # specular streak on the lit shoulder
            if -0.80 < u < -0.36 and 0.24 < i / float(n) < 0.64 and (i * 2 + dx * 3 + int(sweep)) % 5 != 0:
                c = gold[0]
            if i == 0 and dx > hw * 0.15:
                c = gold[4] if dx > hw * 0.55 else gold[3]
            if i == 0 and dx < -hw * 0.35:
                c = gold[1]
            # tiny hammered-metal pixels
            if hrand(dx + 40, y, 61) < 0.07 and 0.12 < i / float(n) < 0.8:
                c = gold[3] if u > -0.1 else gold[1]
            put(px, cx + dx, y, c)


def draw_cathedral(px, P, phase):
    cat = cpal(P, "cath")  # highlight, lit, mid, shade, deep
    hi, lit, mid, shade, deep = cat
    roof = rgb(P["cath_roof"])
    roof_hi = mix(roof, (255, 255, 255), 0.30)
    roof_dk = mix(roof, deep, 0.42)
    gold = cpal(P, "gold")

    def roof_band(x0, x1, y_top, rows=4):
        hline(px, x0, x1, y_top, roof_hi)
        for r in range(1, rows):
            c = roof if r < rows - 1 else roof_dk
            hline(px, x0, x1, y_top + r, c)
        hline(px, x0 + 1, x1 - 1, y_top + rows, mix(roof_dk, shade, 0.45))
        put(px, x0, y_top, roof_hi)
        put(px, x1, y_top, roof_dk)

    # ---------------- left nave wing ----------------
    for y in range(61, 100):
        for x in range(196, 214):
            if x == 196:
                c = hi
            elif x <= 199:
                c = mix(hi, lit, 0.35)
            elif x <= 207:
                c = lit
            elif x <= 210:
                c = mid
            elif x <= 212:
                c = shade
            else:
                c = deep
            put(px, x, y, c)
    roof_band(195, 214, 55, 5)
    box(px, 196, 61, 213, 61, shade)
    hline(px, 196, 213, 62, mix(mid, hi, 0.45))
    # pilasters and cornice dentils
    vline(px, 198, 62, 89, mix(hi, lit, 0.4))
    vline(px, 199, 62, 89, shade)
    vline(px, 204, 64, 88, mid)
    vline(px, 209, 63, 89, mix(hi, lit, 0.5))
    vline(px, 210, 63, 89, shade)
    hline(px, 196, 213, 82, mid)
    hline(px, 196, 213, 83, shade)
    hline(px, 196, 213, 84, mix(hi, lit, 0.5))
    arch_window(px, P, phase, 200, 65, 4, 12, 21, arch=2)
    arch_window(px, P, phase, 206, 65, 4, 12, 22, arch=2)
    # protruding side chapel at the base
    for y in range(85, 92):
        for x in range(201, 211):
            put(px, x, y, hi if x <= 202 else (lit if x <= 207 else shade))
    box(px, 204, 86, 208, 91, lit)
    vline(px, 203, 85, 91, mid)
    vline(px, 204, 85, 91, shade)
    hline(px, 200, 211, 84, roof_hi)
    hline(px, 200, 211, 85, roof_dk)
    arch_window(px, P, phase, 205, 87, 3, 4, 23, arch=1)
    hline(px, 196, 213, 94, mid)
    hline(px, 196, 213, 95, shade)
    hline(px, 196, 213, 96, mix(hi, lit, 0.5))
    hline(px, 196, 213, 97, shade)
    hline(px, 196, 213, 98, mix(mid, shade, 0.5))
    hline(px, 196, 213, 99, deep)

    # ---------------- right wing / apse ----------------
    for y in range(62, 100):
        for x in range(233, 252):
            if x <= 235:
                c = hi
            elif x <= 242:
                c = lit
            elif x <= 246:
                c = mid
            elif x <= 249:
                c = shade
            else:
                c = deep
            put(px, x, y, c)
    roof_band(235, 253, 58, 4)
    box(px, 233, 62, 251, 62, shade)
    hline(px, 233, 251, 63, mix(mid, hi, 0.4))
    vline(px, 236, 63, 85, mix(hi, lit, 0.5))
    vline(px, 237, 63, 85, shade)
    vline(px, 243, 64, 85, mid)
    vline(px, 248, 63, 85, deep)
    arch_window(px, P, phase, 239, 66, 4, 11, 25, arch=2)
    arch_window(px, P, phase, 244, 67, 4, 10, 26, arch=2)
    hline(px, 233, 251, 82, mid)
    hline(px, 233, 251, 83, shade)
    hline(px, 233, 251, 94, mid)
    hline(px, 233, 251, 95, shade)
    hline(px, 233, 251, 96, mix(hi, lit, 0.5))
    hline(px, 233, 251, 97, shade)
    hline(px, 233, 251, 98, mix(mid, shade, 0.5))
    hline(px, 233, 251, 99, deep)

    # ---------------- drum, main dome, lantern, cross ----------------
    # drum
    for y in range(46, 55):
        for x in range(210, 235):
            if x <= 212:
                c = hi
            elif x <= 219:
                c = lit
            elif x <= 222:
                c = mid
            elif x <= 227:
                c = lit
            elif x <= 232:
                c = shade
            else:
                c = deep
            put(px, x, y, c)
    vline(px, 213, 47, 53, shade)
    vline(px, 218, 47, 53, hi)
    vline(px, 226, 47, 53, hi)
    vline(px, 227, 47, 53, shade)
    vline(px, 232, 47, 53, deep)
    hline(px, 210, 234, 53, shade)
    hline(px, 210, 234, 54, mix(mid, lit, 0.4))
    for k, wx in enumerate((215, 221, 229)):
        arch_window(px, P, phase, wx, 48, 2, 4, 30 + k, arch=1)
    # dome rim + onion
    hline(px, 208, 236, 46, gold[2])
    hline(px, 209, 235, 45, gold[1])
    gold_onion(px, 222, 44, [9, 10, 11, 12, 13, 13, 13, 12, 12, 11, 10, 9, 8, 7, 5, 4, 2], gold,
               light_bias=0.04, sweep=3)
    # lantern
    for i, hw in enumerate((5, 4, 3, 2, 1)):
        y = 26 - i
        for dx in range(-hw, hw + 1):
            u = dx / float(hw)
            v = -0.9 * u + 0.15 * (i / 5.0)
            c = gold[0] if v > 0.45 else gold[1] if v > 0.0 else gold[2] if v > -0.45 else gold[3]
            put(px, 222 + dx, y, c)
    for y in range(27, 33):
        for x in range(218, 227):
            if x <= 219:
                c = hi
            elif x <= 221:
                c = lit
            elif x <= 224:
                c = lit
            elif x <= 226:
                c = shade
            else:
                c = deep
            put(px, x, y, c)
    hline(px, 217, 227, 33, gold[1])
    hline(px, 217, 227, 34, mix(gold[2], shade, 0.4))
    vline(px, 218, 28, 32, hi)
    vline(px, 226, 28, 32, deep)
    # lantern windows
    for wx in (220, 223):
        arch_window(px, P, phase, wx, 28, 2, 4, 40 + wx, arch=1)
    # spire + cross
    for i, hw in enumerate((2, 2, 1, 1, 1)):
        y = 21 - i
        for dx in range(-hw, hw + 1):
            c = gold[0] if dx < 0 else gold[1] if dx == 0 else gold[2]
            put(px, 222 + dx, y, c)
    vline(px, 222, 14, 18, gold[1])
    put(px, 221, 16, gold[0])
    put(px, 221, 15, gold[0])
    put(px, 221, 14, gold[0])
    put(px, 222, 13, gold[0])
    hline(px, 219, 224, 16, gold[1])
    put(px, 219, 16, gold[0])
    put(px, 224, 16, gold[2])
    put(px, 222, 17, gold[2])

    # ---------------- central facade with gable ----------------
    # the bay wall rises to the drum so no sky shows around the gable
    for y in range(55, 100):
        for x in range(209, 238):
            if x <= 211:
                c = hi
            elif x <= 214:
                c = mix(hi, lit, 0.45)
            elif x <= 228:
                c = lit
            elif x <= 232:
                c = mid
            elif x <= 235:
                c = shade
            elif x == 236:
                c = shade
            else:
                c = deep
            put(px, x, y, c)
    # gable triangle
    apex_y = 53
    for y in range(apex_y, 63):
        t = (y - apex_y) / 9.0
        hw = int(round(t * 14))
        for x in range(222 - hw, 222 + hw + 1):
            dx = x - 222
            if dx < -hw + 3:
                c = hi
            elif dx > hw - 4:
                c = shade if dx < hw - 1 else deep
            else:
                c = lit if dx < hw * 0.25 else mid
            put(px, x, y, c)
    # gilded gable eaves and cornice
    for y in range(apex_y, 63):
        t = (y - apex_y) / 9.0
        hw = int(round(t * 14))
        put(px, 222 - hw - 1, y, gold[1] if y < 59 else gold[2])
        put(px, 222 - hw - 2, y, gold[2] if y < 59 else gold[3])
        put(px, 222 + hw + 1, y, gold[2] if y < 60 else gold[3])
        put(px, 222 + hw + 2, y, gold[4] if y > 55 else gold[3])
    hline(px, 207, 238, 62, mix(hi, lit, 0.5))
    hline(px, 207, 238, 63, gold[1])
    hline(px, 207, 238, 64, gold[2])
    hline(px, 209, 236, 65, shade)
    hline(px, 209, 236, 66, lit)
    # apex finial + oculus in the gable
    put(px, 222, apex_y - 1, gold[1])
    put(px, 222, apex_y - 2, gold[0])
    put(px, 222, apex_y - 3, gold[1])
    box(px, 220, 55, 224, 59, shade)
    box(px, 221, 56, 223, 58, deep)
    px_box = [(221, 57), (222, 56), (223, 57), (222, 58)]
    for x, y in px_box:
        put(px, x, y, gold[1] if phase != "day" else mix(gold[1], hi, 0.45))
    put(px, 222, 56, gold[0])

    # pilasters and horizontal mouldings on the facade
    for x, c1, c2 in ((210, hi, shade), (214, hi, shade), (215, hi, shade),
                      (228, mid, shade), (229, hi, shade), (235, shade, deep), (236, shade, deep)):
        vline(px, x, 67, 96, c1 if x < 230 else c2)
        if x < 229:
            vline(px, x + 1, 67, 96, c2)
    hline(px, 209, 237, 85, mid)
    hline(px, 209, 237, 86, shade)
    hline(px, 209, 237, 87, mix(hi, lit, 0.5))
    hline(px, 209, 237, 88, shade)
    hline(px, 207, 239, 89, hi)
    hline(px, 206, 240, 90, shade)
    hline(px, 209, 237, 94, mid)
    hline(px, 209, 237, 95, shade)
    hline(px, 209, 237, 96, mix(hi, lit, 0.5))
    hline(px, 209, 237, 97, shade)
    hline(px, 209, 237, 98, mix(mid, shade, 0.5))
    hline(px, 209, 237, 99, deep)
    hline(px, 207, 239, 100, mix(shade, deep, 0.45))
    # central tall window and flanking lancets
    arch_window(px, P, phase, 218, 67, 8, 17, 50, grid=True, arch=4)
    arch_window(px, P, phase, 212, 70, 3, 12, 51, arch=2)
    arch_window(px, P, phase, 232, 70, 3, 12, 52, arch=2)

    # ---------------- bell tower ----------------
    # wide cornice bands first
    for y, cols in ((67, (mid, hi, hi, hi, shade, deep)), (68, (shade, mid, hi, mid, deep, deep))):
        for x in range(180, 200):
            put(px, x, y, cols[0] if x <= 180 else cols[1] if x < 185 else cols[2] if x < 191 else cols[3] if x < 195 else cols[4] if x < 199 else cols[5])
    # lower tier y=69..99
    for y in range(69, 100):
        for x in range(183, 199):
            if x == 183:
                c = hi
            elif x <= 185:
                c = mix(hi, lit, 0.35)
            elif x <= 191:
                c = lit
            elif x <= 195:
                c = mid
            elif x <= 197:
                c = shade
            else:
                c = deep
            put(px, x, y, c)
    vline(px, 186, 69, 96, mix(hi, lit, 0.5))
    vline(px, 187, 69, 96, shade)
    vline(px, 196, 69, 96, shade)
    vline(px, 197, 69, 96, deep)
    hline(px, 182, 200, 69, mix(mid, shade, 0.35))
    hline(px, 183, 199, 70, hi)
    arch_window(px, P, phase, 188, 72, 5, 12, 60, arch=2)
    arch_window(px, P, phase, 189, 85, 3, 5, 61, arch=1)
    hline(px, 183, 199, 84, mid)
    hline(px, 183, 199, 85, shade)
    hline(px, 183, 199, 94, mid)
    hline(px, 183, 199, 95, shade)
    hline(px, 183, 199, 96, mix(hi, lit, 0.5))
    hline(px, 183, 199, 97, shade)
    hline(px, 183, 199, 98, mid)
    hline(px, 182, 200, 99, deep)
    hline(px, 181, 201, 100, mix(deep, shade, 0.4))
    # middle cornice band
    hline(px, 180, 200, 65, hi)
    hline(px, 180, 200, 66, mid)
    for x in range(180, 201):
        put(px, x, 64, shade if x < 197 else deep)
    hline(px, 181, 199, 65, mix(hi, lit, 0.3))
    # middle tier y=54..64
    for y in range(54, 65):
        for x in range(183, 199):
            if x == 183:
                c = hi
            elif x <= 185:
                c = mix(hi, lit, 0.3)
            elif x <= 191:
                c = lit
            elif x <= 195:
                c = mid
            elif x <= 197:
                c = shade
            else:
                c = deep
            put(px, x, y, c)
    vline(px, 186, 54, 64, mix(hi, lit, 0.55))
    vline(px, 187, 54, 64, shade)
    vline(px, 196, 54, 64, shade)
    arch_window(px, P, phase, 188, 55, 5, 8, 62, arch=2)
    # upper cornice y=50..53, wider than the belfry
    hline(px, 180, 200, 50, mix(hi, (255, 255, 255), 0.2))
    hline(px, 180, 200, 51, mid)
    hline(px, 180, 200, 52, hi if phase == "day" else lit)
    for x in range(180, 201):
        put(px, x, 53, shade if x < 196 else deep)
    for x in (180, 181, 199, 200):
        put(px, x, 50, mid)
        put(px, x, 51, shade)
        put(px, x, 52, shade)
    # belfry tier y=35..49
    for y in range(35, 50):
        for x in range(183, 199):
            if x == 183:
                c = hi
            elif x <= 185:
                c = mix(hi, lit, 0.4)
            elif x <= 193:
                c = lit
            elif x <= 195:
                c = mid
            elif x <= 197:
                c = shade
            else:
                c = deep
            put(px, x, y, c)
    vline(px, 184, 35, 49, hi)
    vline(px, 185, 35, 49, mix(hi, lit, 0.5))
    vline(px, 195, 35, 49, shade)
    vline(px, 196, 35, 49, shade)
    vline(px, 197, 35, 49, deep)
    # grand arched belfry opening with bells and golden glints
    for r in range(13):
        y = 36 + r
        yy = r / 12.0
        if r < 3:
            ins = (2, 1, 0)[r]
        else:
            ins = 0
        x0, x1 = 187 + ins, 193 - ins
        frame = deep if r < 2 else shade
        for xx in range(x0 - 1, x1 + 2):
            put(px, xx, y, frame)
    gmain, gacc = cath_glass(P, phase, 63)
    for r in range(11):
        y = 38 + r
        if r < 2:
            ins = 1 - r
        else:
            ins = 0
        for xx in range(188 + ins, 193 - ins + 1):
            c = gmain
            if xx == 188 + ins:
                c = gacc
            elif r == 0:
                c = gacc
            elif (xx + r) % 5 == 0:
                c = mix(gmain, gacc, 0.5)
            put(px, xx, y, c)
    # small bell hanging in the belfry opening
    bell = mix(gold[2], gold[3], 0.30) if phase == "day" else gold[1]
    chain = mix(shade, deep, 0.45)
    put(px, 190, 38, chain)
    put(px, 190, 39, chain)
    put(px, 190, 40, mix(chain, bell, 0.45))
    put(px, 190, 41, bell)
    put(px, 189, 42, bell)
    put(px, 190, 42, gold[0] if phase != "day" else bell)
    put(px, 191, 42, bell)
    hline(px, 189, 191, 43, bell)
    put(px, 190, 44, mix(bell, gold[3], 0.5))
    put(px, 190, 43, gold[0] if phase != "day" else bell)
    # gilded tower cap
    hline(px, 183, 198, 34, gold[2])
    hline(px, 184, 197, 35, gold[1])
    gold_onion(px, 190, 33, [7, 8, 7, 6, 5, 4, 3, 2], gold, light_bias=0.08, sweep=1)
    # small white lantern above the cap
    box(px, 188, 21, 193, 25, lit)
    vline(px, 188, 21, 25, hi)
    vline(px, 189, 21, 25, hi)
    vline(px, 193, 21, 25, shade)
    vline(px, 194, 21, 25, deep)
    box(px, 190, 22, 191, 24, mix(gacc, gold[2], 0.35) if phase in ("dusk", "night") else gmain)
    hline(px, 187, 194, 26, gold[1])
    hline(px, 187, 194, 27, shade)
    # lantern cap onion + spire + cross
    gold_onion(px, 190, 20, [4, 4, 3, 2, 1], gold, light_bias=0.1, sweep=2)
    for i, hw in enumerate((2, 1, 1, 1)):
        y = 15 - i
        hline(px, 190 - hw, 190 + hw, y, gold[1])
        put(px, 190 - hw, y, gold[0])
        put(px, 190 + hw, y, gold[2])
    vline(px, 190, 9, 12, gold[1])
    put(px, 189, 10, gold[0])
    put(px, 189, 9, gold[0])
    put(px, 190, 8, gold[0])
    hline(px, 188, 193, 11, gold[1])
    put(px, 188, 11, gold[0])
    put(px, 193, 11, gold[2])
    put(px, 190, 12, gold[2])

# ---------------------------------------------------------------------------
# Trees: lush right-bank forest, hillside cypresses, shrubs

FOREST = [
    (253, 86, 11, 10, 1), (272, 68, 14, 12, 2), (290, 56, 15, 14, 3), (308, 68, 16, 14, 4),
    (261, 91, 8, 7, 5), (284, 88, 10, 9, 6), (300, 96, 13, 11, 7),
    (311, 108, 14, 12, 8), (303, 123, 14, 12, 10), (291, 126, 11, 10, 11),
    (282, 139, 11, 9, 13), (314, 143, 14, 13, 14),
]
HILL_TREES = [(157, 97, 9, 8, 31), (165, 94, 10, 9, 32), (174, 93, 10, 9, 33), (183, 97, 8, 8, 34),
              (160, 103, 7, 5, 38), (170, 102, 7, 5, 39), (181, 103, 7, 5, 40),
              (244, 94, 7, 6, 35), (250, 100, 6, 5, 41),
              (256, 112, 7, 6, 44), (271, 121, 6, 5, 45), (239, 115, 4.5, 4, 46),
              (270, 107, 6, 5, 47),
              (196, 104, 8, 4.5, 42), (211, 104, 6, 4, 43)]
# darker canopy mass behind the main right-bank trees, kept clear of the open lawn
FOREST_BACK = [(261, 72, 13, 12, 210), (275, 74, 14, 11, 201), (293, 70, 18, 15, 202),
               (312, 82, 17, 14, 203), (309, 101, 17, 13, 206), (299, 114, 15, 11, 208),
               (317, 125, 13, 11, 209), (294, 108, 10, 9, 213)]
CYPRESSES = [(230, 164, 14, 51), (242, 154, 16, 52), (252, 148, 17, 53), (253, 166, 19, 54),
             (267, 161, 21, 55), (281, 154, 22, 56), (296, 167, 22, 57), (289, 135, 16, 58)]


def draw_trunk(px, P, cx, cy, rx, ry, base_y):
    trunk_hi, trunk_dk = [rgb(c) for c in P["trunk"]]
    tw = max(2, int(round(rx * 0.25)))
    tx0 = int(cx - tw / 2)
    vline(px, tx0, int(cy + ry * 0.15), base_y, trunk_dk)
    vline(px, tx0 + 1, int(cy + ry * 0.35), base_y, trunk_hi)
    if tw > 2:
        vline(px, tx0 + 2, int(cy + ry * 0.45), base_y, trunk_dk)
    if tw > 3:
        vline(px, tx0 - 1, base_y - 3, base_y, trunk_dk)
        vline(px, tx0 + tw, base_y - 2, base_y, trunk_dk)


def deciduous(px, P, phase, cx, cy, rx, ry, seed, base_y=None, pal_key="tree", trunks=None):
    pal = cpal(P, pal_key)
    if base_y is None:
        base_y = min(179, int(cy + ry + 11))
    if trunks is not None:
        draw_trunk(trunks, P, cx, cy, rx, ry, base_y)
    else:
        draw_trunk(px, P, cx, cy, rx, ry, base_y)
    # deep shadow mass on the lower right, sunlit crown on the upper left
    blob(px, cx + rx * 0.22, cy + ry * 0.26, rx * 0.78, ry * 0.70, pal[:max(3, len(pal) - 2)], seed + 3,
         contrast=0.52, lift=-0.12)
    blob(px, cx, cy, rx, ry, pal, seed, contrast=0.62)
    blob(px, cx + rx * 0.38, cy - ry * 0.14, rx * 0.52, ry * 0.52, pal[:max(4, len(pal) - 1)], seed + 2,
         contrast=0.55, lift=-0.02)
    blob(px, cx - rx * 0.36, cy - ry * 0.30, rx * 0.62, ry * 0.58, pal, seed + 1, contrast=0.62, lift=0.10)
    # a few loose highlight leaves on the sunlit rim
    for _ in range(int(rx * 1.3)):
        ang = -2.4 + hrand(seed, _, 5) * 1.5
        rad = 0.80 + hrand(_, seed, 7) * 0.18
        lx, ly = int(round(cx + math.cos(ang) * rx * rad)), int(round(cy + math.sin(ang) * ry * rad))
        if 0 <= lx < W and 0 <= ly < H:
            put(px, lx, ly, pal[-1] if hrand(lx, ly, seed) < 0.6 else pal[-2])


def cypress(px, P, phase, cx, base_y, h, seed, trunks=None):
    pal = cpal(P, "conifer")
    trunk_hi, trunk_dk = [rgb(c) for c in P["trunk"]]
    tp = trunks if trunks is not None else px
    vline(tp, cx - 1, base_y, base_y + 2, trunk_dk)
    vline(tp, cx, base_y, base_y + 2, trunk_hi)
    vline(tp, cx + 1, base_y, base_y + 2, trunk_dk)
    for i in range(h):
        t = i / float(max(1, h))
        half = int(round(h * 0.225 * ((1 - t) ** 0.60) * min(1.0, 0.40 + i / (h * 0.30))))
        if i == h - 1:
            half = 0
        half = max(0, half)
        y = base_y - i
        for dx in range(-half, half + 1):
            u = dx / float(max(1, half)) if half else 0.0
            nz = hrand(cx + dx, y, seed + 7) - 0.5
            v = -0.88 * u + 0.10 + 0.20 * (i / float(h)) + nz * 0.55
            if v > 0.44:
                c = pal[4]
            elif v > 0.14:
                c = pal[3]
            elif v > -0.24:
                c = pal[2]
            elif v > -0.58:
                c = pal[1]
            else:
                c = pal[0]
            put(px, cx + dx, y, c)
        if i % 3 == 1 and half > 1:
            if hrand(cx, y, seed + 3) < 0.7:
                put(px, cx - half - 1, y, pal[3] if i > h * 0.4 else pal[2])
            if hrand(cx + 1, y, seed + 5) < 0.6:
                put(px, cx + half + 1, y, pal[0])
        # dark core shadow down the right side of each tier
        if half >= 2 and i % 2 == 0:
            put(px, cx + max(1, half - 1), y, mix(pal[1], pal[0], 0.4))


def draw_forest(px, P, phase, trunks=None):
    for cx, cy, rx, ry, seed in HILL_TREES:
        deciduous(px, P, phase, cx, cy, rx, ry, seed, base_y=min(178, cy + ry + 5), trunks=trunks)
    tpal = cpal(P, "tree")
    for cx, cy, rx, ry, seed in FOREST_BACK:
        blob(px, cx, cy, rx, ry, tpal[:5], seed, contrast=0.58, lift=-0.07)
    for cx, cy, rx, ry, seed in FOREST:
        base = min(178, int(cy + ry + 11))
        deciduous(px, P, phase, cx, cy, rx, ry, seed, base_y=base, trunks=trunks)


def draw_cypresses(px, P, phase, trunks=None):
    for cx, base, h, seed in CYPRESSES:
        cypress(px, P, phase, cx, base, h, seed, trunks=trunks)


def draw_bushes(px, P, phase):
    pal = cpal(P, "tree")
    for t, extra, rx, ry, seed in ((0.22, 3.0, 5, 3, 71), (0.37, 3.4, 6, 3.5, 72), (0.66, 4.0, 7, 4, 73)):
        x, y = edge_point(t, extra)
        blob(px, x, y, rx, ry, pal, seed, contrast=0.58)
    # shrubs along the lawn edge, the rotunda and the hill crest
    for cx, cy, rx, ry, seed, lift in ((298, 112, 6, 3, 81, 0.03),
                                       (130, 126, 6, 3, 84, 0.04), (196, 107, 7, 3.2, 85, 0.02),
                                       (224, 108, 6, 3, 86, 0.02), (306, 140, 7, 4, 87, -0.04)):
        blob(px, cx, cy, rx, ry, pal, seed, contrast=0.58, lift=lift)

# ---------------------------------------------------------------------------
# Western Dvina: live mirrored scene, travelling ripples, broken sun/moon/lamp glints

_WATER_CACHE = {}


def water_static(phase):
    P = PAL[phase]
    ramp = cpal(P, "water")
    wb, wd, wo = P["wt"]
    cache = []
    for x, y in WATER_PIXELS:
        depth = (y - 114) / 66.0
        base = (wb - wd * depth + 0.34 * math.sin(x * 0.060 + y * 0.33 + 0.8)
                + 0.12 * math.sin(x * 0.155 - y * 0.21 + 0.3))
        sy = int(round(112.5 - (y - 114) * 0.60))
        sy = clamp(sy, 1, 111)
        sys = (clamp(sy - 2, 0, 111), sy, clamp(sy + 2, 0, 111))
        cache.append((x, y, base, sys, depth))
    return ramp, cache


def water_cached(phase):
    if phase not in _WATER_CACHE:
        _WATER_CACHE[phase] = water_static(phase)
    return _WATER_CACHE[phase]


def draw_water(px_bg, px_fg, P, phase, f, streaks, wake):
    ramp, cache = water_cached(phase)
    spark = rgb(P["spark"])
    refl = P["refl"]
    gain = P["gain"]
    ph = TAU * f / FRAMES
    n_ramp = len(ramp) - 1
    off_mul = P["wt"][2]
    for x, y, base, sys, depth in cache:
        # mirrored scene, sliced sideways by travelling ripple bands
        amp = 0.30 + 0.95 * depth
        wob = (math.sin(y * 0.95 + 2 * ph + x * 0.040) * 0.95
               + math.sin(y * 0.45 - 3 * ph + 1.7 + x * 0.015) * 0.50)
        sx = clamp(x + int(round(wob * amp)), 0, W - 1)
        rr = rg = rb = 0.0
        for sy in sys:
            fr, fg_, fb, fa = px_fg[sx, sy]
            if fa > 200:
                rr += fr
                rg += fg_
                rb += fb
            else:
                br2, bg2, bb2 = px_bg[sx, sy]
                rr += br2
                rg += bg2
                rb += bb2
        rr, rg, rb = rr / 3.0 * gain, rg / 3.0 * gain, rb / 3.0 * gain
        # reflection brightness selects a step on the river ramp, keeping the colour clean
        lum = 0.299 * rr + 0.587 * rg + 0.114 * rb
        off = clamp((lum - 128.0) / 44.0, -2.3, 1.45)
        # two travelling wave trains (both periodic over FRAMES) sweep smooth bands
        w = (0.66 * math.sin(y * 0.92 + x * 0.035 + 2 * ph + 0.2)
             + 0.40 * math.sin(y * 0.46 - x * 0.085 - 3 * ph + 1.1))
        fi = base + off * off_mul + w * 1.14
        ci = clamp(int(round(fi)), 0, n_ramp)
        c0, c1, c2 = ramp[ci]
        c0, c1, c2 = mix((c0, c1, c2), (rr, rg, rb), refl)
        if w > 0.80:
            a = min(0.42, (w - 0.80) * 1.05)
            c0, c1, c2 = mix((c0, c1, c2), spark, a)
        elif w < -0.82:
            c0, c1, c2 = mix((c0, c1, c2), ramp[0], min(0.40, (-w - 0.82) * 1.0))
        px_bg[x, y] = (int(clamp(c0, 0, 255) // 6 * 6 + 3), int(clamp(c1, 0, 255) // 6 * 6 + 3),
                       int(clamp(c2, 0, 255) // 6 * 6 + 3))
    # crisp, broken vertical glints from the sky, sun glow, moon and lamps
    for cx, y0, y1, base_w, col, ph0, power in streaks:
        col = rgb(col)
        for y in range(max(115, y0), min(H - 1, y1) + 1):
            t = (y - y0) / float(max(1, y1 - y0))
            gate = math.sin(y * 1.34 + ph0 + 2 * ph)
            if gate < -0.12:
                continue
            if gate < 0.24 and (y % 2 == 0):
                continue
            half = max(1, int(round(base_w * (1 - 0.42 * t) * (0.72 + 0.28 * math.sin(y * 0.7 + ph0 + 2 * ph)))))
            off = int(round(1.5 * math.sin(y * 1.05 + ph0 + 3 * ph)))
            for dx in range(-half, half + 1):
                x = cx + off + dx
                if 0 <= x < W and WATER_MASK.getpixel((x, y)):
                    edge = 0.88 if abs(dx) <= half // 2 else 0.52
                    a = power * edge * (0.82 + 0.18 * math.sin(2 * ph + ph0))
                    px_bg[x, y] = mix(px_bg[x, y], col, clamp(a, 0, 0.82))
    # foam and wake specks around the tugboat
    wc = rgb(P["water"][5])
    wc2 = mix(wc, (255, 255, 255), 0.55)
    for sx, sy, ph0, k, ln in wake:
        s = math.sin(k * ph + ph0)
        if s < 0.0:
            continue
        xx = sx + int(round(1.3 * math.sin(2 * ph + ph0)))
        for d in range(ln):
            x, y = xx + d, sy
            if 0 <= x < W and 115 <= y < H and WATER_MASK.getpixel((x, y)):
                px_bg[x, y] = mix(px_bg[x, y], wc2 if s > 0.6 else wc, 0.42 + 0.48 * s)

# ---------------------------------------------------------------------------
# River tugboat and long barge (as in the reference), wake and funnel smoke

def build_boat(P, phase, dy):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    (hull_hi, hull, hull_dk, cab_hi, cab_mid, cab_sh, roof, win,
     barge_hi, barge, barge_dk, accent) = cpal(P, "boat")
    iron = rgb(P["iron"][0])
    cream = rgb(P["gold"][1])

    def at(x, y, c):
        put(px, x, y + dy, c)

    # --- long, low cargo barge trailing to the right ---
    for x in range(75, 108):
        ty = 134 - int(round((x - 75) * 3.0 / 32.0))
        by = 140 - int(round((x - 75) * 2.0 / 32.0))
        for y in range(ty, by + 1):
            if y == ty:
                c = barge_hi
            elif y == ty + 1:
                c = mix(barge_hi, barge, 0.45)
            elif y == by:
                c = barge_dk
            elif y == by - 1:
                c = mix(barge, barge_dk, 0.45)
            else:
                c = barge
            if x >= 105:
                c = barge_dk if y > ty else mix(barge_hi, barge_dk, 0.35)
            if (x % 7 == 0) and ty + 2 <= y < by - 1:
                c = mix(c, barge_dk, 0.35)
            at(x, y, c)
    # cargo hatches / coaming along the barge deck
    for hx in (84, 91, 98):
        at(hx, 134 - int(round((hx - 75) * 3.0 / 32.0)) - 1, mix(barge_hi, (255, 255, 255), 0.22))
        at(hx + 1, 134 - int(round((hx + 1 - 75) * 3.0 / 32.0)) - 1, barge_hi)
        at(hx + 2, 134 - int(round((hx + 2 - 75) * 3.0 / 32.0)) - 1, barge_dk)
    # tow line to barge
    at(76, 135, iron)
    at(77, 135, iron)
    at(78, 135, barge_hi)

    # --- tugboat hull, bow pointing left ---
    rows = {136: (61, 78, "rim"), 137: (58, 80, "h"), 138: (56, 80, "h"),
            139: (56, 79, "d"), 140: (58, 77, "d"), 141: (61, 75, "d")}
    for y, (x0, x1, kind) in rows.items():
        for x in range(x0, x1 + 1):
            if kind == "rim":
                c = accent if 61 <= x <= 64 else mix(accent, hull_hi, 0.35)
            elif kind == "h":
                c = hull
                if x <= 58:
                    c = accent
                elif x >= 78:
                    c = hull_dk
                elif y == 138 and x <= 61:
                    c = hull_hi
            else:
                c = hull_dk if not (y == 139 and x <= 59) else hull
                if y == 141:
                    c = mix(hull_dk, (255, 255, 255), 0.10)
            at(x, y, c)
    at(56, 138, hull_hi)
    at(57, 139, hull_hi)
    at(80, 138, accent)

    # --- lower cabin ---
    for y in range(132, 137):
        for x in range(62, 76):
            if x == 62:
                c = cab_hi
            elif x == 63:
                c = cab_hi if y < 135 else cab_mid
            elif x <= 71:
                c = cab_mid if y < 136 else cab_sh
            elif x <= 74:
                c = cab_sh
            else:
                c = mix(cab_sh, hull_dk, 0.45)
            if y == 132 and x < 74:
                c = mix(cab_hi, cab_mid, 0.35)
            at(x, y, c)
    hline_pts = ((63, 75),)
    for x in range(63, 76):
        at(x, 137, hull_dk if x > 73 else hull)
    # windows (3x2 dark panes)
    for wx in (66, 70):
        for r in range(2):
            for dx in range(3):
                c = win
                if r == 0 and dx == 2:
                    c = mix(win, cab_sh, 0.45)
                elif r == 1 and dx == 0:
                    c = mix(win, cab_sh, 0.30)
                at(wx + dx, 133 + r, c)
        at(wx + 3, 133, cab_sh)
        at(wx + 3, 134, cab_sh)
        at(wx, 135, cab_sh)
        at(wx + 1, 135, cab_sh)
        at(wx + 2, 135, cab_sh)
    # door, life ring, rail
    at(64, 134, cab_sh)
    at(64, 135, accent)
    at(64, 136, accent)
    at(76, 132, hull_dk)
    at(77, 132, hull_dk)
    at(77, 131, hull_dk)

    # --- wheelhouse ---
    for x in range(65, 75):
        at(x, 128, roof)
        at(x, 127, mix(roof, cab_hi, 0.28) if 67 <= x <= 71 else roof)
    at(66, 126, cab_sh)
    at(70, 126, roof)
    at(71, 126, roof)
    for y in range(129, 133):
        for x in range(66, 74):
            if x == 66:
                c = cab_hi
            elif x <= 69:
                c = cab_mid
            elif x <= 72:
                c = cab_sh
            else:
                c = mix(cab_sh, hull_dk, 0.35)
            at(x, y, c)
    for x in (67, 68, 69):
        at(x, 130, win)
        at(x, 131, win)
    at(67, 130, mix(win, (255, 255, 255), 0.35) if phase in ("day", "dawn") else win)
    at(69, 131, mix(win, cab_sh, 0.35))
    at(70, 130, cab_sh)
    at(70, 131, cab_sh)
    at(71, 130, mix(cab_sh, win, 0.35) if phase in ("dusk", "night") else cab_sh)
    at(71, 131, mix(cab_sh, win, 0.25) if phase in ("dusk", "night") else cab_sh)

    # --- mast, stay and pennant ---
    for y in range(121, 129):
        at(68, y, iron)
    for k in range(5):
        at(69 + k, 127 - k // 2, iron if k % 2 else hull_dk)
    at(68, 120, cream if phase != "day" else mix(cream, (255, 255, 255), 0.4))
    at(69, 121, accent)
    return img


def draw_hull_shadow(px, P, phase, f, bob):
    hull_dk = rgb(P["boat"][2])
    barge_dk = rgb(P["boat"][10])
    ph = TAU * f / FRAMES
    for row in range(3):
        y = 141 + bob + row
        if y >= H:
            break
        for x in range(58 - row, 109):
            xx = x + int(round((1.2 + row * 0.45) * math.sin(y * 1.05 + 2 * ph + x * 0.07)))
            if 0 <= xx < W and WATER_MASK.getpixel((xx, y)):
                base = hull_dk if x < 76 else barge_dk
                px[xx, y] = mix(px[xx, y], base, 0.44 - row * 0.11)


SMOKE_COLS = {
    "day": ("#f6f7f2", "#d2dce8", "#a2b4cc"),
    "dawn": ("#ffe8dc", "#e0c0d0", "#b090bf"),
    "dusk": ("#f7c0a0", "#c98598", "#8a5a8c"),
    "night": ("#8088b8", "#5a6296", "#3a4276"),
}


def draw_smoke(px, P, phase, f, dy):
    cols = [rgb(c) for c in SMOKE_COLS[phase]]
    for k in range(4):
        life = (f / float(FRAMES) + k / 4.0) % 1.0
        x = 68 + int(round(life * 11 + 1.4 * math.sin(life * TAU + k * 1.4)))
        y = 120 + dy - int(round(life * 13 + 1.2 * math.sin(life * math.pi + k)))
        r = 1 if life < 0.22 else 2 if life < 0.72 else 1
        col = cols[0] if life < 0.34 else cols[1] if life < 0.68 else cols[2]
        for oy in range(-r, r + 1):
            for ox in range(-r, r + 1):
                if ox * ox + oy * oy > r * r + (1 if r >= 2 else 0):
                    continue
                if r >= 2 and (ox + oy + k) % 4 == 3 and oy > 0:
                    continue
                xx, yy = x + ox, y + oy
                if 0 <= xx < W and 0 <= yy < H:
                    px[xx, yy] = col if oy <= 0 else mix(col, cols[2], 0.45)


# ---------------------------------------------------------------------------
# Assembly

WAKE = []


def build_wake():
    rnd = random.Random(43)
    out = []
    # frothy wake trailing in front of the bow (left) and under the hull
    for _ in range(28):
        sx = rnd.randint(38, 62)
        sy = rnd.choice((139, 140, 140, 141, 142, 143))
        ln = 2 if sy >= 142 else rnd.choice((1, 2, 2, 3))
        out.append((sx, sy, rnd.random() * TAU, rnd.choice((1, 1, 2, 2, 3)), ln))
    for sx, sy, ln in ((110, 137, 2), (111, 138, 3), (112, 139, 2), (109, 139, 1)):
        out.append((sx, sy, rnd.random() * TAU, rnd.choice((1, 2)), ln))
    return out


WAKE[:] = build_wake()


def build_streaks(P, phase, lamp_info):
    """Explicit glints that should survive on top of the mirrored scene."""
    out = []
    if phase == "day":
        for x, y0, y1, w, p in ((22, 121, 136, 3, 0.26), (72, 125, 141, 3, 0.22)):
            out.append((x, y0, y1, w, "#a9e4f7", x * 0.17, p))
    elif phase == "dawn":
        for x, y0, y1, w, col, p in ((22, 118, 140, 4, "#ffbcb0", 0.42), (56, 121, 142, 3, "#f78fa8", 0.40),
                                     (88, 127, 146, 3, "#e39ac4", 0.35), (36, 136, 156, 3, "#ffcfba", 0.34)):
            out.append((x, y0, y1, w, col, x * 0.13, p))
    elif phase == "dusk":
        for x, y0, y1, w, col, p in ((24, 117, 150, 5, "#ff9a4a", 0.62), (52, 117, 156, 5, "#ff7646", 0.58),
                                     (82, 119, 150, 4, "#ff6a68", 0.50), (104, 121, 148, 3, "#e04c7c", 0.42),
                                     (12, 132, 160, 4, "#ffb04a", 0.48)):
            out.append((x, y0, y1, w, col, x * 0.19, p))
    elif phase == "night":
        for x, y0, y1, w, col, p in ((118, 117, 147, 3, "#d9e2ff", 0.72), (117, 124, 148, 2, "#9cc0f7", 0.42),
                                     (76, 126, 152, 2, "#4fc4e6", 0.36), (36, 130, 150, 2, "#45a8dc", 0.30),
                                     (12, 142, 168, 2, "#45a8dc", 0.28), (94, 144, 166, 2, "#5fc8e6", 0.30)):
            out.append((x, y0, y1, w, col, x * 0.15, p))
    if phase in ("dusk", "night"):
        gold = P["lamp"][1]
        for x, top in BRIDGE_LAMPS:
            for dx in (-3, 3):
                cx = x + dx
                y0 = 117 + (cx % 3)
                y1 = y0 + 7 + (cx % 4) + (2 if phase in ("dusk", "night") else 0)
                out.append((cx, y0, y1, 1, gold, cx * 0.21, 0.46 if phase != "dawn" else 0.30))
        for lx, ly, power, fx, fy, t in lamp_info:
            y0 = int(round(fy)) + 1
            length = int(6 + 22 * max(0.0, t - 0.15))
            bw = 2 if power >= 1.0 else 1
            pw = 0.74 if phase in ("dusk", "night") else 0.44
            out.append((lx, y0, min(H - 1, y0 + length), bw, gold, lx * 0.23, pw))
    return out


def build_scene(phase):
    P = PAL[phase]
    sky = draw_sky(P, phase)
    glow = glow_layer()
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bpx = base.load()
    draw_city(bpx, P, phase)
    draw_bridge(bpx, P, phase)
    ground = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gpx = ground.load()
    draw_bridge_lamps(gpx, P, phase, glow)
    draw_grass(gpx, P, phase)
    draw_promenade(gpx, P, phase)
    draw_cathedral(gpx, P, phase)
    trees = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_forest(trees.load(), P, phase, trunks=gpx)
    shrubs = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    spx = shrubs.load()
    draw_bushes(spx, P, phase)
    draw_cypresses(spx, P, phase, trunks=gpx)
    lamps = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lamp_info = draw_promenade_lamps(lamps.load(), P, phase, glow)
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for layer in (base, ground, trees, shrubs, lamps, glow):
        full = Image.alpha_composite(full, layer)
    streaks = build_streaks(P, phase, lamp_info)
    boats = {dy: build_boat(P, phase, dy) for dy in (0, 1)}
    tree_mask, shrub_mask = build_sway_masks()
    return dict(phase=phase, P=P, sky=sky, base=base, ground=ground, trees=trees,
                shrubs=shrubs, lamps=lamps, glow=glow, full=full, fg_px=full.load(),
                streaks=streaks, boats=boats, tree_mask=tree_mask, shrub_mask=shrub_mask)


def sway(layer, mask, f, shift, amp=1.0, cycles=2):
    dx = int(round(amp * math.sin(TAU * cycles * f / LOOP_FRAMES + shift)))
    if dx == 0:
        return layer
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(layer, (dx, 0))
    edge = layer.crop((0, 0, 1, H)) if dx > 0 else layer.crop((W - 1, 0, W, H))
    out.paste(edge, (0, 0) if dx > 0 else (W - 1, 0))
    return Image.composite(layer, out, mask)


def build_sway_masks():
    tree = Image.new("L", (W, H), 0)
    td = ImageDraw.Draw(tree)
    for cx, cy, rx, ry, seed in HILL_TREES:
        base_y = min(178, cy + ry + 5)
        tw = max(2, int(round(rx * 0.25)))
        tx0 = int(cx - tw / 2)
        td.rectangle([tx0 - 1, int(cy + ry * 0.15), tx0 + tw, base_y], fill=255)
    for cx, cy, rx, ry, seed in FOREST:
        base_y = min(178, int(cy + ry + 11))
        tw = max(2, int(round(rx * 0.25)))
        tx0 = int(cx - tw / 2)
        td.rectangle([tx0 - 1, int(cy + ry * 0.15), tx0 + tw, base_y], fill=255)
    shrub = tree.copy()
    sd = ImageDraw.Draw(shrub)
    for cx, base, h, seed in CYPRESSES:
        sd.rectangle([cx - 2, base - 3, cx + 2, base + 2], fill=255)
    return tree, shrub


def render_frame(scene, f):
    P, phase = scene["P"], scene["phase"]
    base_f = f % FRAMES
    bg = scene["sky"].copy()
    bgpx = bg.load()
    if phase == "night":
        draw_stars(bgpx, base_f)
    draw_clouds(bgpx, P, base_f)
    draw_water(bgpx, scene["fg_px"], P, phase, base_f, scene["streaks"], WAKE)
    bob = 1 if math.sin(2 * TAU * base_f / FRAMES + 0.5) > 0.55 else 0
    draw_hull_shadow(bgpx, P, phase, base_f, bob)
    im = bg.copy()
    im.paste(scene["base"], (0, 0), scene["base"])
    cars = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_traffic(cars.load(), P, phase, f)
    im.paste(cars, (0, 0), cars)
    im.paste(scene["ground"], (0, 0), scene["ground"])
    trees = sway(scene["trees"], scene["tree_mask"], f, 0.0)
    im.paste(trees, (0, 0), trees)
    shrubs = sway(scene["shrubs"], scene["shrub_mask"], f, 1.9, amp=0.8)
    im.paste(shrubs, (0, 0), shrubs)
    im.paste(scene["lamps"], (0, 0), scene["lamps"])
    im.paste(scene["glow"], (0, 0), scene["glow"])
    im.paste(scene["boats"][bob], (0, 0), scene["boats"][bob])
    draw_smoke(im.load(), P, phase, base_f, bob)
    return im


def upscale(img):
    return img.resize((W * SCALE, H * SCALE), Image.Resampling.NEAREST)


def preview(frames=(0,)):
    os.makedirs(PREVIEW, exist_ok=True)
    for phase in PHASES:
        scene = build_scene(phase)
        for f in frames:
            im = upscale(render_frame(scene, f))
            path = os.path.join(PREVIEW, f"{phase}-{f:02d}.png")
            im.save(path)
            print("preview", path)


def encode(frames_dir, phase):
    os.makedirs(OUT, exist_ok=True)
    src = os.path.join(frames_dir, "f_%03d.png")
    webm = os.path.join(OUT, f"{phase}.webm")
    mp4 = os.path.join(OUT, f"{phase}.mp4")
    webp = os.path.join(OUT, f"{phase}.webp")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src,
                    "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "36", "-row-mt", "1", "-pix_fmt", "yuv420p",
                    "-an", "-deadline", "good", "-cpu-used", "2", webm], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src,
                    "-c:v", "libx264", "-preset", "veryslow", "-crf", "25", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", "-an", mp4], check=True)
    poster = Image.open(os.path.join(frames_dir, "f_012.png")).convert("RGB")
    poster.save(webp, quality=88, method=6)
    sizes = {os.path.basename(p): os.path.getsize(p) // 1024 for p in (webm, mp4, webp)}
    print(f"{phase}: {sizes}")


def build():
    tmp = tempfile.mkdtemp(prefix="meo-banner-", dir="/tmp/opencode")
    try:
        for phase in PHASES:
            scene = build_scene(phase)
            d = os.path.join(tmp, phase)
            os.makedirs(d, exist_ok=True)
            for f in range(LOOP_FRAMES):
                upscale(render_frame(scene, f)).save(os.path.join(d, f"f_{f:03d}.png"))
            encode(d, phase)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if "--preview" in sys.argv:
        args = [int(a) for a in sys.argv[1:] if a.lstrip("-").isdigit()] or [0]
        preview(frames=tuple(args))
    else:
        build()
